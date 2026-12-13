"""
Agent 2: Data Quality Agent

Job: make sure the data is trustworthy BEFORE any analysis.
  1. Removes exact duplicate rows
  2. Fixes data types (dates, numbers like "Rs 1,200")
  3. Reports missing values
  4. Flags invalid values (negative prices, ratings outside 1-5, ...)
  5. Fills in columns it can safely calculate (e.g. sales = quantity x price)
  6. Flags unusual values (outliers) without deleting them
  7. Checks which analyses are possible with the available columns
  8. Gives the dataset a quality score out of 100

Rule: the agent never silently changes data. Every change is logged and reported.
"""

import pandas as pd

from agents.base import BaseAgent

NUMERIC_COLUMNS = ["quantity", "unit_price", "sales", "unit_cost", "total_cost",
                   "profit", "discount", "stock", "rating"]

# Which columns each analysis needs. A list inside the list means "any one of these".
ANALYSIS_REQUIREMENTS = {
    "Sales performance":   ["product", ["sales", "quantity"]],
    "Profit analysis":     [["profit", "unit_cost", "total_cost"], "sales"],
    "Inventory analysis":  ["product", "stock"],
    "Trends over time":    ["order_date", "sales"],
    "Customer analysis":   [["customer_id", "customer_name"], "sales"],
    "Regional analysis":   [["region", "city", "state"], "sales"],
    "Category analysis":   ["category", "sales"],
    "Discount analysis":   ["discount", "sales"],
    "Reviews and ratings": [["rating", "review"]],
}


class DataQualityAgent(BaseAgent):
    name = "Data Quality Agent"
    role = "Checks and cleans the dataset before analysis"

    def run(self, df):
        """
        df: DataFrame with standard column names (output of map_columns).
        Returns: (clean_df, report)
        """
        self.log(f"Received {len(df):,} rows and {len(df.columns)} columns")
        df = df.copy()
        report = {"rows_received": len(df), "changes": [], "warnings": []}

        df = self._remove_duplicates(df, report)
        df = self._fix_numbers(df, report)
        df = self._fix_dates(df, report)
        self._check_missing(df, report)
        self._check_invalid_values(df, report)
        df = self._derive_columns(df, report)
        self._flag_outliers(df, report)
        self._check_capabilities(df, report)
        self._score(report)

        report["rows_after_cleaning"] = len(df)
        self.log(f"Done. Quality score: {report['quality_score']}/100")
        return df, report

    # ---------- individual checks ----------

    def _remove_duplicates(self, df, report):
        duplicates = int(df.duplicated().sum())
        report["duplicates_removed"] = duplicates
        if duplicates:
            df = df.drop_duplicates().reset_index(drop=True)
            report["changes"].append(f"Removed {duplicates} exact duplicate rows")
            self.log(f"Removed {duplicates} duplicate rows")
        return df

    def _fix_numbers(self, df, report):
        report["invalid_numbers"] = {}
        for column in NUMERIC_COLUMNS:
            if column not in df.columns or pd.api.types.is_numeric_dtype(df[column]):
                continue
            original = df[column]
            # "Rs 1,200" -> "1200", "15%" -> "15"
            cleaned = original.astype(str).str.replace(r"[^0-9.\-]", "", regex=True)
            converted = pd.to_numeric(cleaned, errors="coerce")
            failed = int((converted.isna() & original.notna()).sum())
            df[column] = converted
            report["changes"].append(f"Converted '{column}' to numbers")
            if failed:
                report["invalid_numbers"][column] = failed
                report["warnings"].append(f"{failed} values in '{column}' were not valid numbers")
            self.log(f"Converted '{column}' to numbers ({failed} invalid)")
        return df

    def _fix_dates(self, df, report):
        if "order_date" not in df.columns or pd.api.types.is_datetime64_any_dtype(df["order_date"]):
            return df
        original = df["order_date"]
        day_first, style = self._detect_date_style(original)
        if style.startswith("unclear"):
            report["warnings"].append(
                "Date format is ambiguous (e.g. 03/04 could be 3 April or March 4); assumed day/month/year")
        parsed = pd.to_datetime(original, errors="coerce", format="mixed", dayfirst=day_first)
        failed = int((parsed.isna() & original.notna()).sum())
        df["order_date"] = parsed
        report["date_format_used"] = style
        report["changes"].append(f"Converted 'order_date' to dates ({style})")
        if failed:
            report["warnings"].append(f"{failed} dates could not be read")
        self.log(f"Converted dates using {style} ({failed} unreadable)")
        return df

    @staticmethod
    def _detect_date_style(values):
        """
        Look at dates like 22/07/2026: if the FIRST number is ever above 12,
        it must be the day. If the SECOND number is ever above 12, the month comes first.
        Returns (dayfirst: bool, description).
        """
        parts = values.dropna().astype(str).str.extract(r"^\s*(\d{1,2})[/\-.](\d{1,2})[/\-.]\d{2,4}")
        parts = parts.dropna().astype(int)
        if parts.empty:
            return False, "year-first or text dates"
        if (parts[0] > 12).any():
            return True, "day/month/year"
        if (parts[1] > 12).any():
            return False, "month/day/year"
        return True, "unclear, assumed day/month/year"

    def _check_missing(self, df, report):
        missing = df.isna().sum()
        missing = missing[missing > 0]
        report["missing_values"] = {
            col: {"count": int(n), "percent": round(n / len(df) * 100, 1)}
            for col, n in missing.items()
        }
        for col, info in report["missing_values"].items():
            if info["percent"] >= 20:
                report["warnings"].append(f"'{col}' is {info['percent']}% empty, so results using it may be unreliable")
        self.log(f"Found missing values in {len(missing)} columns")

    def _check_invalid_values(self, df, report):
        invalid = {}
        for col in ["unit_price", "unit_cost", "total_cost", "stock", "sales"]:
            if col in df.columns:
                n = int((df[col] < 0).sum())
                if n:
                    invalid[f"negative {col}"] = n
        if "quantity" in df.columns:
            n = int((df["quantity"] < 0).sum())
            if n:
                invalid["negative quantity (possible returns)"] = n
        if "rating" in df.columns:
            n = int(((df["rating"] < 1) | (df["rating"] > 5)).sum())
            if n:
                invalid["rating outside 1-5"] = n
        if "discount" in df.columns:
            n = int(((df["discount"] < 0) | (df["discount"] > 100)).sum())
            if n:
                invalid["discount outside 0-100"] = n
        report["invalid_values"] = invalid
        for problem, n in invalid.items():
            report["warnings"].append(f"{n} rows with {problem}")
        self.log(f"Found {len(invalid)} types of invalid values")

    def _derive_columns(self, df, report):
        """Calculate missing columns only when the formula is certain."""
        derived = []
        if "sales" not in df.columns and {"quantity", "unit_price"} <= set(df.columns):
            df["sales"] = df["quantity"] * df["unit_price"]
            derived.append("sales = quantity x unit_price")
        if "total_cost" not in df.columns and {"quantity", "unit_cost"} <= set(df.columns):
            df["total_cost"] = df["quantity"] * df["unit_cost"]
            derived.append("total_cost = quantity x unit_cost")
        if "profit" not in df.columns and {"sales", "total_cost"} <= set(df.columns):
            df["profit"] = df["sales"] - df["total_cost"]
            derived.append("profit = sales - total_cost")
        report["derived_columns"] = derived
        for formula in derived:
            report["changes"].append(f"Calculated {formula}")
            self.log(f"Calculated {formula}")
        return df

    def _flag_outliers(self, df, report):
        """
        Flag unusual quantities and prices using the IQR rule. Nothing is deleted.
        Each value is compared with OTHER SALES OF THE SAME PRODUCT, because a TV
        costing more than a notebook is normal, not an outlier.
        """
        report["outliers"] = {}
        for col in ["quantity", "unit_price", "sales"]:
            if col not in df.columns or df[col].dropna().empty:
                continue
            if "product" in df.columns:
                group = df.groupby("product")[col]
                q1, q3 = group.transform(lambda s: s.quantile(0.25)), group.transform(lambda s: s.quantile(0.75))
                enough_rows = group.transform("count") >= 5
            else:
                q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
                enough_rows = True
            iqr = q3 - q1
            # small minimum spread so products with identical prices don't flag everything
            spread = (iqr * 3).clip(lower=1) if hasattr(iqr, "clip") else max(iqr * 3, 1)
            is_outlier = ((df[col] < q1 - spread) | (df[col] > q3 + spread)) & enough_rows
            n = int(is_outlier.sum())
            if n:
                report["outliers"][col] = n
        if report["outliers"]:
            report["warnings"].append(f"Unusual values flagged for review (not removed): {report['outliers']}")
        self.log(f"Flagged outliers: {report['outliers'] or 'none'}")

    def _check_capabilities(self, df, report):
        columns = set(df.columns)

        def has(requirement):
            if isinstance(requirement, list):
                return any(r in columns for r in requirement)
            return requirement in columns

        possible, not_possible = [], {}
        for analysis, needs in ANALYSIS_REQUIREMENTS.items():
            missing = [n if isinstance(n, str) else " or ".join(n) for n in needs if not has(n)]
            if missing:
                not_possible[analysis] = missing
            else:
                possible.append(analysis)
        report["possible_analyses"] = possible
        report["not_possible_analyses"] = not_possible
        self.log(f"{len(possible)} analyses possible, {len(not_possible)} not possible")

    def _score(self, report):
        """Simple, explainable score out of 100."""
        rows = max(report["rows_received"], 1)
        score = 100.0
        score -= min(20, report["duplicates_removed"] / rows * 100)
        if report["missing_values"]:
            avg_missing = sum(v["percent"] for v in report["missing_values"].values()) / len(report["missing_values"])
            score -= min(30, avg_missing)
        score -= min(20, sum(report["invalid_values"].values()) / rows * 100)
        score -= min(10, sum(report["invalid_numbers"].values()) / rows * 100)
        score -= min(20, len(report["not_possible_analyses"]) * 2)
        report["quality_score"] = max(0, round(score))