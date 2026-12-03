def clean_suppliers(suppliers: list[dict]) -> list[dict]:
    cleaned = []
    seen_phones = set()

    for supplier in suppliers:
        item = dict(supplier)
        item["phone"] = "".join(str(item.get("phone") or "").split())
        if item["phone"] and item["phone"] in seen_phones:
            continue
        if item["phone"]:
            seen_phones.add(item["phone"])
        if item.get("price") in (None, ""):
            item["price"] = 0
        cleaned.append(item)

    return cleaned
