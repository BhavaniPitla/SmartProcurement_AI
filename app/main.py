import json
import logging
import os
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import database
from app.n8n import send_webhook


load_dotenv()
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="SmartProcurement AI")
database.create_tables()


class SupplierInput(BaseModel):
    name: str = Field(min_length=1)
    item: str = Field(min_length=1)
    price: float | None = Field(default=0, ge=0)
    delivery_days: int = Field(ge=0)
    quality: float = Field(default=0, ge=0, le=100)
    warranty: float = Field(default=0, ge=0, le=100)
    phone: str = ""
    email: str = ""


class EnquiryInput(BaseModel):
    item: str = Field(min_length=1)
    qty: int = Field(gt=0)
    budget: float = Field(ge=0)
    delivery_days: int = Field(ge=0)


class ApprovalInput(BaseModel):
    decision: str = Field(default="approve", pattern="^(approve|reject)$")


@app.post("/suppliers")
def add_supplier(supplier: SupplierInput) -> dict:
    with closing(database.connect()) as connection:
        cursor = connection.execute(
            """
            INSERT INTO Supplier (name, item, price, delivery_days, quality, warranty, phone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                supplier.name.strip(),
                supplier.item.strip(),
                supplier.price if supplier.price is not None else 0,
                supplier.delivery_days,
                supplier.quality,
                supplier.warranty,
                supplier.phone,
                supplier.email,
            ),
        )
        connection.commit()
        row = connection.execute(
            "SELECT * FROM Supplier WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return dict(row)


@app.get("/suppliers")
def list_suppliers() -> list[dict]:
    with closing(database.connect()) as connection:
        rows = connection.execute("SELECT * FROM Supplier ORDER BY id").fetchall()
    return [dict(row) for row in rows]


@app.post("/enquiries")
def create_enquiry(enquiry: EnquiryInput) -> dict:
    from app.agent import run_agent

    with closing(database.connect()) as connection:
        cursor = connection.execute(
            """
            INSERT INTO Enquiry (item, qty, budget, delivery_days)
            VALUES (?, ?, ?, ?)
            """,
            (enquiry.item.strip(), enquiry.qty, enquiry.budget, enquiry.delivery_days),
        )
        connection.commit()
        enquiry_id = cursor.lastrowid
        row = connection.execute(
            "SELECT * FROM Enquiry WHERE id = ?", (enquiry_id,)
        ).fetchone()

    agent_result = run_agent(dict(row))
    best_supplier = agent_result["best_supplier"]
    recommendation = json.dumps(
        {
            "decision": agent_result["decision"],
            "supplier_id": best_supplier["id"] if best_supplier else None,
            "supplier_name": best_supplier["name"] if best_supplier else None,
            "summary": agent_result["summary"],
        }
    )
    status = "recommended" if agent_result["decision"] == "recommend" else "needs_human"

    with closing(database.connect()) as connection:
        connection.execute(
            "UPDATE Enquiry SET status = ?, recommendation = ?, score = ? WHERE id = ?",
            (status, recommendation, agent_result["score"], enquiry_id),
        )
        connection.commit()

    return {
        "id": enquiry_id,
        "item": enquiry.item,
        "qty": enquiry.qty,
        "budget": enquiry.budget,
        "delivery_days": enquiry.delivery_days,
        "status": status,
        "recommendation": json.loads(recommendation),
        "best_supplier": best_supplier["name"] if best_supplier else None,
        "score": agent_result["score"],
        "summary": agent_result["summary"],
    }


@app.get("/enquiries")
def list_enquiries() -> list[dict]:
    with closing(database.connect()) as connection:
        rows = connection.execute("SELECT * FROM Enquiry ORDER BY id DESC").fetchall()

    enquiries = []
    for row in rows:
        enquiry = dict(row)
        try:
            recommendation = json.loads(enquiry["recommendation"] or "{}")
        except json.JSONDecodeError:
            recommendation = {}
        enquiry["recommendation"] = recommendation
        enquiry["best_supplier"] = recommendation.get("supplier_name")
        enquiry["summary"] = recommendation.get("summary", "")
        enquiries.append(enquiry)
    return enquiries


@app.post("/enquiries/{enquiry_id}/approve")
def approve_enquiry(
    enquiry_id: int, action: ApprovalInput | None = None
) -> dict:
    with closing(database.connect()) as connection:
        row = connection.execute(
            "SELECT * FROM Enquiry WHERE id = ?", (enquiry_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Enquiry not found.")
        if row["status"] in ("approved", "rejected"):
            raise HTTPException(status_code=409, detail="This enquiry is already decided.")

        if action and action.decision == "reject":
            connection.execute(
                "UPDATE Enquiry SET status = 'rejected' WHERE id = ?", (enquiry_id,)
            )
            connection.commit()
            return {
                "enquiry_id": enquiry_id,
                "status": "rejected",
                "n8n_sent": False,
            }

        try:
            recommendation = json.loads(row["recommendation"] or "{}")
        except json.JSONDecodeError:
            recommendation = {}
        supplier_id = recommendation.get("supplier_id")
        if not supplier_id or recommendation.get("decision") != "recommend":
            raise HTTPException(
                status_code=409,
                detail="This enquiry has no recommended supplier to approve.",
            )

        supplier = connection.execute(
            "SELECT * FROM Supplier WHERE id = ?", (supplier_id,)
        ).fetchone()
        if supplier is None:
            raise HTTPException(status_code=409, detail="The recommended supplier no longer exists.")

        total_price = float(supplier["price"]) * int(row["qty"])
        cursor = connection.execute(
            """
            INSERT INTO PurchaseOrder (enquiry_id, supplier_id, total_price, status)
            VALUES (?, ?, ?, ?)
            """,
            (enquiry_id, supplier_id, total_price, "approved"),
        )
        connection.execute(
            "UPDATE Enquiry SET status = 'approved' WHERE id = ?", (enquiry_id,)
        )
        connection.commit()
        purchase_order_id = cursor.lastrowid
        employee_email = os.getenv("EMPLOYEE_EMAIL", "")

    webhook_sent = send_webhook(
        {
            "approved": True,
            "purchase_order_id": purchase_order_id,
            "enquiry_id": enquiry_id,
            "supplier_id": supplier_id,
            "supplier_name": supplier["name"],
            "supplier_email": supplier["email"],
            "employee_email": employee_email,
            "item": row["item"],
            "qty": row["qty"],
            "total_price": total_price,
        }
    )
    return {
        "id": purchase_order_id,
        "enquiry_id": enquiry_id,
        "supplier_id": supplier_id,
        "total_price": total_price,
        "status": "approved",
        "n8n_sent": webhook_sent,
    }


app.mount(
    "/",
    StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True),
    name="frontend",
)
