"""
Column Mapper
Different businesses name columns differently ("Qty", "Quantity", "Units Sold").
This renames every column to ONE standard name so all agents work with any dataset.

Step 1: match known names (fast, free, no internet).
Step 2: for unknown columns, optionally ask the AI to suggest a match.
"""

import json
import re

# Standard name  ->  names people commonly use for it
STANDARD_COLUMNS = {
    "order_id":      ["order id", "order no", "order number", "invoice", "invoice no", "invoice id", "bill no", "transaction id"],
    "order_date":    ["order date", "date", "sale date", "purchase date", "transaction date", "invoice date", "date purchase"],
    "product":       ["product", "product name", "item", "item name", "item purchased", "product title"],
    "product_id":    ["product id", "item id", "sku", "product code", "item code"],
    "category":      ["category", "product category", "item category", "department"],
    "sub_category":  ["sub category", "subcategory", "sub-category", "product subcategory"],
    "customer_id":   ["customer id", "customer reference id", "client id", "buyer id"],
    "customer_name": ["customer name", "customer", "client", "client name", "buyer"],
    "segment":       ["segment", "customer segment", "customer type"],
    "region":        ["region", "zone", "area"],
    "city":          ["city", "town"],
    "state":         ["state", "province"],
    "country":       ["country"],
    "quantity":      ["quantity", "qty", "units", "units sold", "sales quantity", "quantity sold", "qty sold"],
    "unit_price":    ["unit price", "price", "selling price", "sale price", "rate", "price per unit"],
    "sales":         ["sales", "revenue", "amount", "total amount", "sales amount", "total sales",
                      "purchase amount", "purchase amount usd", "total price", "net sales"],
    "unit_cost":     ["unit cost", "cost price", "purchase price", "cost per unit", "buying price"],
    "total_cost":    ["cost", "total cost", "cogs", "cost of goods sold"],
    "profit":        ["profit", "net profit", "gross profit", "margin amount"],
    "discount":      ["discount", "discount rate", "discount percent", "discount applied"],
    "stock":         ["stock", "stock level", "inventory", "stock quantity", "quantity in stock", "on hand", "available stock"],
    "rating":        ["rating", "review rating", "customer rating", "review score", "stars", "score"],
    "review":        ["review", "review text", "comment", "comments", "feedback", "review comment message"],
    "payment_method": ["payment method", "payment type", "payment mode"],
    "ship_mode":     ["ship mode", "shipping mode", "delivery type", "shipping type"],
}


def _normalize(name):
    """'Units_Sold ' -> 'unitssold' so small spelling differences still match."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# Quick lookup table: normalized synonym -> standard name
_LOOKUP = {}
for standard, synonyms in STANDARD_COLUMNS.items():
    _LOOKUP[_normalize(standard)] = standard
    for synonym in synonyms:
        _LOOKUP[_normalize(synonym)] = standard


def _ask_ai_for_mapping(unknown_columns, sample_values):
    """Ask the AI to map columns we could not recognise. Returns {} on any failure."""
    try:
        from core.llm import ask_llm
    except Exception:
        return {}

    prompt = (
        "Map each dataset column to ONE of these standard names, or null if none fits.\n"
        f"Standard names: {list(STANDARD_COLUMNS.keys())}\n"
        f"Columns with sample values: {json.dumps(sample_values, default=str)}\n"
        'Reply ONLY with JSON like {"Column A": "quantity", "Column B": null}'
    )
    try:
        reply = ask_llm(prompt, system="You map spreadsheet columns. Reply with JSON only.")
        reply = reply.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        suggestions = json.loads(reply)
        return {col: std for col, std in suggestions.items()
                if col in unknown_columns and std in STANDARD_COLUMNS}
    except Exception:
        return {}


def map_columns(df, use_ai=True):
    """
    Rename the DataFrame's columns to standard names.

    Returns: (renamed_df, info)
      info["mapping"]  -> {original column: standard name}
      info["by_ai"]    -> columns the AI matched (show these to the user to confirm)
      info["unmapped"] -> columns kept with their original names
    """
    mapping, used = {}, set()

    # Step 1: known names
    for column in df.columns:
        standard = _LOOKUP.get(_normalize(column))
        if standard and standard not in used:
            mapping[column] = standard
            used.add(standard)

    # Step 2: AI for the rest
    unknown = [c for c in df.columns if c not in mapping]
    by_ai = {}
    if use_ai and unknown:
        samples = {c: df[c].dropna().astype(str).head(3).tolist() for c in unknown}
        for column, standard in _ask_ai_for_mapping(unknown, samples).items():
            if standard not in used:
                mapping[column] = standard
                by_ai[column] = standard
                used.add(standard)

    unmapped = [c for c in df.columns if c not in mapping]
    renamed = df.rename(columns=mapping)

    return renamed, {"mapping": mapping, "by_ai": by_ai, "unmapped": unmapped}