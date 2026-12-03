from dataclasses import dataclass


@dataclass
class Supplier:
    id: int
    name: str
    item: str
    price: float
    delivery_days: int
    quality: float
    warranty: float
    phone: str
    email: str


@dataclass
class Enquiry:
    id: int
    item: str
    qty: int
    budget: float
    delivery_days: int
    status: str
    recommendation: str
    score: float


@dataclass
class PurchaseOrder:
    id: int
    enquiry_id: int
    supplier_id: int
    total_price: float
    status: str
