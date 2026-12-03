import json
import logging
import os
from contextlib import closing
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app import database
from app.clean import clean_suppliers
from app.scoring import calculate_score


logger = logging.getLogger(__name__)


class ProcurementState(TypedDict, total=False):
    enquiry: dict
    suppliers: list[dict]
    best_supplier: dict | None
    score: float
    scored_suppliers: list[dict]
    decision: str


def analyze(state: ProcurementState) -> ProcurementState:
    enquiry = state["enquiry"]
    return {
        "enquiry": {
            "item": str(enquiry["item"]).strip(),
            "qty": int(enquiry["qty"]),
            "budget": float(enquiry["budget"]),
            "delivery_days": int(enquiry["delivery_days"]),
        }
    }


def search(state: ProcurementState) -> ProcurementState:
    item = state["enquiry"]["item"]
    with closing(database.connect()) as connection:
        rows = connection.execute(
            "SELECT * FROM Supplier WHERE LOWER(TRIM(item)) = LOWER(?)",
            (item,),
        ).fetchall()
    return {"suppliers": clean_suppliers([dict(row) for row in rows])}


def compare(state: ProcurementState) -> ProcurementState:
    result = calculate_score(
        state["suppliers"],
        state["enquiry"]["budget"],
        state["enquiry"]["delivery_days"],
    )
    return {
        "best_supplier": result["best_supplier"],
        "score": result["score"],
        "scored_suppliers": result["scored_suppliers"],
    }


def decide(state: ProcurementState) -> ProcurementState:
    decision = (
        "recommend"
        if state.get("best_supplier") and state["score"] > 70
        else "need_human"
    )
    return {"decision": decision}


def _build_graph():
    graph = StateGraph(ProcurementState)
    graph.add_node("analyze", analyze)
    graph.add_node("search", search)
    graph.add_node("compare", compare)
    graph.add_node("decide", decide)
    graph.set_entry_point("analyze")
    graph.add_edge("analyze", "search")
    graph.add_edge("search", "compare")
    graph.add_edge("compare", "decide")
    graph.add_edge("decide", END)
    return graph.compile()


procurement_graph = _build_graph()


def run_agent(enquiry: dict) -> dict:
    result = procurement_graph.invoke({"enquiry": enquiry})
    best_supplier = result.get("best_supplier")
    if not best_supplier:
        summary = "No matching supplier was found. A manager should review this enquiry."
    else:
        api_key = os.getenv("GOOGLE_API_KEY", "").strip()
        if not api_key:
            logger.warning("GOOGLE_API_KEY is not set; returning a setup reminder instead of a Gemini summary.")
            summary = "Gemini summary unavailable. Set GOOGLE_API_KEY to generate the supplier comparison."
        else:
            import google.generativeai as genai

            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.0-flash")
            comparison = [
                {
                    "supplier": supplier["name"],
                    "price": supplier["price"],
                    "budget": result["enquiry"]["budget"],
                    "delivery_days": supplier["delivery_days"],
                    "needed_days": result["enquiry"]["delivery_days"],
                    "quality": supplier["quality"],
                    "warranty": supplier["warranty"],
                    "risk": supplier["risk"],
                    "score": supplier["score"],
                }
                for supplier in result["scored_suppliers"]
            ]
            prompt = (
                "Write exactly two short lines for a B2B procurement manager. "
                "Name the best supplier and compare suppliers on budget, quality, "
                "delivery, warranty, and risk. Do not calculate or change scores. "
                f"Decision: {result['decision']}. Comparison: {json.dumps(comparison)}"
            )
            response = model.generate_content(prompt)
            summary = (response.text or "").strip()
            if not summary:
                raise RuntimeError("Gemini returned an empty supplier comparison summary.")

    return {
        "decision": result["decision"],
        "best_supplier": best_supplier,
        "score": result["score"],
        "summary": summary,
    }
