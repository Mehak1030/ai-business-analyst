"""
Agent 0: Data Extraction Agent (khata / register photos)

Job: turn photos of handwritten shop registers into a clean table.
  1. A vision AI reads each photo (English, Urdu or Roman Urdu).
  2. Product names are standardised ("cheeni" -> "Sugar") and the original is kept.
  3. Local units are converted (pao = 0.25 kg, darjan = 12 pieces).
  4. Every row gets a confidence level; unsure rows are flagged for the user to check.
  5. If the page has a written total, it is recalculated and any mismatch is reported.

The user reviews and edits the table BEFORE any analysis (human in the loop).
"""

import base64
import hashlib
import json
import re

import pandas as pd

from agents.base import BaseAgent

URDU_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# Local units -> (standard unit, multiplier)
UNIT_CONVERSIONS = {
    "pao": ("kg", 0.25), "paao": ("kg", 0.25), "pav": ("kg", 0.25),
    "adha kg": ("kg", 0.5), "aadha kg": ("kg", 0.5), "half kg": ("kg", 0.5),
    "seer": ("kg", 0.933), "ser": ("kg", 0.933),
    "maund": ("kg", 37.32), "mann": ("kg", 37.32),
    "darjan": ("pcs", 12), "dozen": ("pcs", 12), "dz": ("pcs", 12),
    "gram": ("kg", 0.001), "g": ("kg", 0.001), "gm": ("kg", 0.001),
    "kg": ("kg", 1), "kilo": ("kg", 1), "litre": ("litre", 1), "liter": ("litre", 1), "l": ("litre", 1),
    "pcs": ("pcs", 1), "pc": ("pcs", 1), "piece": ("pcs", 1), "adad": ("pcs", 1), "packet": ("packet", 1),
}

PROMPT = """You are reading a photo of a handwritten shop sales register (khata) from Pakistan.
It may be written in English, Urdu or Roman Urdu, and may use Urdu digits.

Return ONLY JSON in exactly this shape:
{"rows": [{"date": "YYYY-MM-DD or null", "product_original": "as written",
           "product": "standard English name, e.g. cheeni -> Sugar, chawal -> Rice, doodh -> Milk",
           "quantity": number or null, "unit": "kg / pao / darjan / pcs / litre / packet / null",
           "unit_price": number or null, "amount": number or null,
           "confidence": "high" | "medium" | "low"}],
 "page_total": number or null,
 "notes": "anything unclear"}

Rules:
- One object per sale line. Skip headings and blank lines.
- Convert Urdu digits to normal digits.
- If a value is unreadable, use null and set confidence to "low". Never guess a number.
- If only the day/month is written, use the year shown on the page, otherwise null.
- page_total is the total written on the page (if any), not one you calculate."""


class DataExtractionAgent(BaseAgent):
    name = "Data Extraction Agent"
    role = "Reads handwritten register photos into a table"

    def read_photos(self, images):
        """
        images: list of (file_bytes, mime_type, file_name)
        Returns: (DataFrame of rows, report dict)
        """
        from core.llm import ask_llm_with_image

        frames, pages, seen, skipped = [], [], set(), 0
        for page_number, (data, mime, file_name) in enumerate(images, start=1):
            fingerprint = hashlib.md5(data).hexdigest()
            if fingerprint in seen:  # the same photo uploaded twice
                skipped += 1
                self.log(f"Skipped page {page_number} ({file_name}): same photo uploaded twice")
                continue
            seen.add(fingerprint)
            self.log(f"Reading page {page_number}: {file_name}")
            reply = ask_llm_with_image(PROMPT, base64.b64encode(data).decode(), mime)
            parsed = self._parse(reply)
            rows = pd.DataFrame(parsed.get("rows", []))
            if rows.empty:
                self.log(f"Page {page_number}: no rows found")
                pages.append({"page": page_number, "file": file_name, "rows": 0,
                              "notes": parsed.get("notes"), "total_check": None})
                continue
            rows.insert(0, "page", page_number)
            rows = self._clean(rows)
            total_check = self._check_total(rows, parsed.get("page_total"))
            pages.append({"page": page_number, "file": file_name, "rows": len(rows),
                          "notes": parsed.get("notes"), "total_check": total_check})
            frames.append(rows)
            self.log(f"Page {page_number}: read {len(rows)} rows")

        table = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        report = {
            "pages": pages,
            "rows": len(table),
            "duplicate_photos_skipped": skipped,
            "low_confidence_rows": int((table.get("confidence") == "low").sum()) if not table.empty else 0,
        }
        self.log(f"Done. {len(table)} rows from {len(images)} page(s), "
                 f"{report['low_confidence_rows']} need checking")
        return table, report

    # ---------- helpers ----------

    @staticmethod
    def _parse(reply):
        text = reply.translate(URDU_DIGITS)
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            return {"rows": [], "notes": "The AI could not read this page."}
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return {"rows": [], "notes": "The AI's answer was not valid JSON."}

    def _clean(self, rows):
        for column in ["date", "product_original", "product", "quantity", "unit", "unit_price",
                       "amount", "confidence"]:
            if column not in rows.columns:
                rows[column] = None
        for column in ["quantity", "unit_price", "amount"]:
            rows[column] = pd.to_numeric(rows[column], errors="coerce")

        # Convert local units, e.g. 2 pao -> 0.5 kg
        def convert(row):
            unit = "" if pd.isna(row["unit"]) else str(row["unit"]).strip().lower()
            if unit in UNIT_CONVERSIONS and pd.notna(row["quantity"]):
                standard, factor = UNIT_CONVERSIONS[unit]
                return pd.Series([round(row["quantity"] * factor, 3), standard])
            return pd.Series([row["quantity"], unit or None])
        rows[["quantity", "unit"]] = rows.apply(convert, axis=1)

        # Fill amount or price when the other two values are known
        missing_amount = rows["amount"].isna() & rows["quantity"].notna() & rows["unit_price"].notna()
        rows.loc[missing_amount, "amount"] = rows["quantity"] * rows["unit_price"]
        missing_price = rows["unit_price"].isna() & rows["quantity"].gt(0) & rows["amount"].notna()
        rows.loc[missing_price, "unit_price"] = (rows["amount"] / rows["quantity"]).round(2)

        # Flag rows where quantity x price doesn't match the written amount
        calc = rows["quantity"] * rows["unit_price"]
        mismatch = calc.notna() & rows["amount"].notna() & ((calc - rows["amount"]).abs() > 1)
        rows.loc[mismatch, "confidence"] = "low"

        rows["confidence"] = rows["confidence"].fillna("low").str.lower()
        rows["check"] = rows["confidence"].map({"high": "", "medium": "👀", "low": "⚠️"}).fillna("⚠️")
        rows["product"] = rows["product"].fillna(rows["product_original"]).astype(str).str.strip().str.title()
        return rows

    def _check_total(self, rows, written_total):
        calculated = float(rows["amount"].sum())
        if written_total in (None, ""):
            return {"written": None, "calculated": round(calculated, 2), "match": None}
        try:
            written = float(str(written_total).translate(URDU_DIGITS).replace(",", ""))
        except ValueError:
            return {"written": written_total, "calculated": round(calculated, 2), "match": None}
        match = abs(written - calculated) <= 1
        self.log(f"Page total: written {written:,.0f}, calculated {calculated:,.0f} -> "
                 f"{'match' if match else 'MISMATCH'}")
        return {"written": written, "calculated": round(calculated, 2), "match": match}


def to_sales_table(rows):
    """Edited khata rows -> the column names the other agents understand."""
    table = pd.DataFrame({
        "Date": rows.get("date"),
        "Product": rows.get("product"),
        "Quantity": rows.get("quantity"),
        "Unit": rows.get("unit"),
        "Rate": rows.get("unit_price"),
        "Amount": rows.get("amount"),
    })
    return table.dropna(subset=["Product", "Amount"], how="all")


SAMPLE_KHATA = [
    {"page": 1, "date": "2026-12-01", "product_original": "cheeni", "product": "Sugar", "quantity": 5, "unit": "kg", "unit_price": 160, "amount": 800, "confidence": "high"},
    {"page": 1, "date": "2026-12-01", "product_original": "doodh", "product": "Milk", "quantity": 4, "unit": "litre", "unit_price": 220, "amount": 880, "confidence": "high"},
    {"page": 1, "date": "2026-12-01", "product_original": "anday 1 darjan", "product": "Eggs", "quantity": 12, "unit": "pcs", "unit_price": 30, "amount": 360, "confidence": "medium"},
    {"page": 1, "date": "2026-12-02", "product_original": "chawal", "product": "Rice", "quantity": 10, "unit": "kg", "unit_price": 350, "amount": 3500, "confidence": "high"},
    {"page": 1, "date": "2026-12-02", "product_original": "ghee", "product": "Ghee", "quantity": 2.5, "unit": "kg", "unit_price": 560, "amount": 1400, "confidence": "high"},
    {"page": 1, "date": "2026-12-02", "product_original": "cheeni 2 pao", "product": "Sugar", "quantity": 0.5, "unit": "kg", "unit_price": 160, "amount": 80, "confidence": "medium"},
    {"page": 1, "date": "2026-12-03", "product_original": "daal masoor", "product": "Lentils (Masoor)", "quantity": 3, "unit": "kg", "unit_price": 300, "amount": 900, "confidence": "high"},
    {"page": 1, "date": "2026-12-03", "product_original": "chai patti", "product": "Tea Leaves", "quantity": 1, "unit": "kg", "unit_price": 1600, "amount": 1700, "confidence": "low"},
    {"page": 1, "date": "2026-12-03", "product_original": "doodh", "product": "Milk", "quantity": 6, "unit": "litre", "unit_price": 220, "amount": 1320, "confidence": "high"},
    {"page": 1, "date": "2026-12-04", "product_original": "aata", "product": "Flour", "quantity": 20, "unit": "kg", "unit_price": 120, "amount": 2400, "confidence": "high"},
    {"page": 1, "date": "2026-12-04", "product_original": "cheeni", "product": "Sugar", "quantity": 3, "unit": "kg", "unit_price": 160, "amount": 480, "confidence": "high"},
    {"page": 1, "date": "2026-12-05", "product_original": "biskut", "product": "Biscuits", "quantity": 10, "unit": "packet", "unit_price": 50, "amount": 500, "confidence": "medium"},
]