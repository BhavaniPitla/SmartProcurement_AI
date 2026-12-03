import sqlite3
from contextlib import closing
from pathlib import Path


DB_PATH = Path(__file__).with_name("procurement.db")


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables() -> None:
    with closing(connect()) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS Supplier (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                item TEXT NOT NULL,
                price REAL NOT NULL DEFAULT 0,
                delivery_days INTEGER NOT NULL,
                quality REAL NOT NULL DEFAULT 0,
                warranty REAL NOT NULL DEFAULT 0,
                phone TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT ''
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS Enquiry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item TEXT NOT NULL,
                qty INTEGER NOT NULL,
                budget REAL NOT NULL,
                delivery_days INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                recommendation TEXT NOT NULL DEFAULT '',
                score REAL NOT NULL DEFAULT 0
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS PurchaseOrder (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                enquiry_id INTEGER NOT NULL,
                supplier_id INTEGER NOT NULL,
                total_price REAL NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (enquiry_id) REFERENCES Enquiry (id),
                FOREIGN KEY (supplier_id) REFERENCES Supplier (id)
            )
            """
        )
        connection.commit()
