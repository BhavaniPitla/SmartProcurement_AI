def calculate_score(
    suppliers: list[dict], budget: float, needed_days: int
) -> dict:
    scored_suppliers = []

    for supplier in suppliers:
        price_score = 100 if supplier["price"] <= budget else 0
        delivery_score = 100 if supplier["delivery_days"] <= needed_days else 50
        # Risk is not stored in the requested schema, so use a neutral baseline.
        risk = 100
        score = (
            price_score * 0.4
            + delivery_score * 0.25
            + supplier["quality"] * 0.2
            + supplier["warranty"] * 0.1
            + risk * 0.05
        )
        scored_suppliers.append({**supplier, "risk": risk, "score": score})

    best_supplier = max(scored_suppliers, key=lambda supplier: supplier["score"], default=None)
    return {
        "best_supplier": best_supplier,
        "score": best_supplier["score"] if best_supplier else 0,
        "scored_suppliers": scored_suppliers,
    }
