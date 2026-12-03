import json
from contextlib import closing

import pytest

from app import database, main
from app.scoring import calculate_score


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.create_tables()
    yield


def test_scoring_returns_best_supplier(test_database):
    suppliers = [
        {
            "id": 1,
            "name": "Slow Supplier",
            "price": 80,
            "delivery_days": 12,
            "quality": 85,
            "warranty": 70,
        },
        {
            "id": 2,
            "name": "Fast Supplier",
            "price": 95,
            "delivery_days": 3,
            "quality": 90,
            "warranty": 90,
        },
    ]

    result = calculate_score(suppliers, budget=100, needed_days=5)

    assert result["best_supplier"]["name"] == "Fast Supplier"
    assert result["score"] == pytest.approx(97)


def test_approve_creates_purchase_order(test_database, monkeypatch):
    with closing(database.connect()) as connection:
        supplier_id = connection.execute(
            """
            INSERT INTO Supplier (name, item, price, delivery_days, quality, warranty, phone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Good Supplier", "Paper", 4.5, 2, 90, 80, "123", "supplier@example.com"),
        ).lastrowid
        enquiry_id = connection.execute(
            """
            INSERT INTO Enquiry (item, qty, budget, delivery_days, status, recommendation, score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Paper",
                10,
                5,
                5,
                "recommended",
                json.dumps(
                    {
                        "decision": "recommend",
                        "supplier_id": supplier_id,
                        "supplier_name": "Good Supplier",
                        "summary": "Good match.",
                    }
                ),
                90,
            ),
        ).lastrowid
        connection.commit()
    monkeypatch.setattr(main, "send_webhook", lambda payload: True)

    purchase_order = main.approve_enquiry(enquiry_id)

    assert purchase_order["status"] == "approved"
    assert purchase_order["total_price"] == 45
    with closing(database.connect()) as connection:
        row = connection.execute(
            "SELECT * FROM PurchaseOrder WHERE enquiry_id = ?", (enquiry_id,)
        ).fetchone()
    assert row is not None

    with closing(database.connect()) as connection:
        rejected_enquiry_id = connection.execute(
            """
            INSERT INTO Enquiry (item, qty, budget, delivery_days, status, recommendation, score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            ("Paper", 3, 5, 5, "needs_human", "", 0),
        ).lastrowid
        connection.commit()
    rejected = main.approve_enquiry(
        rejected_enquiry_id, main.ApprovalInput(decision="reject")
    )
    assert rejected["status"] == "rejected"
