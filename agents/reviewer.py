"""
Agent 6: Reviewer Agent (independent checker)

Job: never trust the other agents blindly.
  1. Recalculates key numbers directly from the clean data and compares them
     with what the other agents reported.
  2. Rejects any recommendation that is missing evidence, impact or a way to measure it.
  3. Flags weak data (too few rows, too short a time period, low quality score).
  4. Gives an overall trust score.

The Reviewer uses its OWN calculations, so a mistake in another agent gets caught.
"""

from agents.base import BaseAgent

TOLERANCE = 0.001  # 0.1% difference allowed (rounding)


class ReviewerAgent(BaseAgent):
    name = "Reviewer Agent"
    role = "Independently verifies numbers and recommendations"

    def run(self, df, quality, sales, profit, recommendations):
        self.checks = []
        self._verify_sales(df, sales)
        self._verify_profit(df, profit)
        self._verify_shares(sales)
        self._check_data_strength(df, quality, sales)
        approved, rejected = self._review_recommendations(recommendations, df)

        passed = sum(c["status"] == "pass" for c in self.checks)
        failed = sum(c["status"] == "fail" for c in self.checks)
        total = len(self.checks)
        trust = round(passed / total * 100) if total else 0
        self.log(f"Done. {passed}/{total} checks passed, {failed} failed, "
                 f"{len(rejected)} recommendation(s) rejected")
        return {
            "checks": self.checks,
            "passed": passed,
            "failed": failed,
            "warnings": sum(c["status"] == "warn" for c in self.checks),
            "total": total,
            "trust_score": trust,
            "approved_recommendations": approved,
            "rejected_recommendations": rejected,
        }

    # ---------- helpers ----------

    def _check(self, name, status, detail):
        self.checks.append({"check": name, "status": status, "detail": detail})
        icon = {"pass": "PASS", "fail": "FAIL", "warn": "WARN"}[status]
        self.log(f"{icon}: {name} ({detail})")

    def _compare(self, name, reported, recalculated):
        if reported is None:
            return
        difference = abs(reported - recalculated)
        allowed = max(abs(recalculated) * TOLERANCE, 1)
        if difference <= allowed:
            self._check(name, "pass", f"reported {reported:,.2f} = recalculated {recalculated:,.2f}")
        else:
            self._check(name, "fail", f"reported {reported:,.2f} but recalculated {recalculated:,.2f}")

    # ---------- number checks ----------

    def _verify_sales(self, df, sales):
        totals = sales.get("totals")
        if not totals or "sales" not in df.columns:
            return
        data = df[df["sales"].notna()]
        self._compare("Total sales", totals.get("total_sales"), float(data["sales"].sum()))
        orders = data["order_id"].nunique() if "order_id" in data.columns else len(data)
        self._compare("Number of orders", totals.get("orders"), float(orders))
        if "units_sold" in totals and "quantity" in data.columns:
            self._compare("Units sold", totals["units_sold"], float(data["quantity"].sum()))

    def _verify_profit(self, df, profit):
        pt = profit.get("profit_totals")
        if not pt or not {"profit", "sales"} <= set(df.columns):
            return
        data = df[df["profit"].notna() & df["sales"].notna()]
        recalculated_profit = float(data["profit"].sum())
        self._compare("Total profit", pt["total_profit"], recalculated_profit)
        margin = recalculated_profit / float(data["sales"].sum()) * 100
        if abs(margin - pt["profit_margin_%"]) <= 0.1:
            self._check("Profit margin", "pass", f"{pt['profit_margin_%']}% confirmed")
        else:
            self._check("Profit margin", "fail", f"reported {pt['profit_margin_%']}%, recalculated {margin:.1f}%")

        discount_table = profit["tables"].get("discount_impact")
        if discount_table is not None and "discount" in df.columns:
            self._compare("Orders in discount analysis",
                          float(discount_table["orders"].sum()),
                          float(data["discount"].notna().sum()))

    def _verify_shares(self, sales):
        for name, table in sales["tables"].items():
            if name.startswith("sales_by_") and "share_%" in table.columns:
                total_share = float(table["share_%"].sum())
                label = name.replace("sales_by_", "").replace("_", " ")
                if abs(total_share - 100) <= 0.5:
                    self._check(f"Shares by {label} add up to 100%", "pass", f"{total_share:.1f}%")
                else:
                    self._check(f"Shares by {label} add up to 100%", "fail", f"they add up to {total_share:.1f}%")

    # ---------- data strength ----------

    def _check_data_strength(self, df, quality, sales):
        rows = len(df)
        if rows < 100:
            self._check("Enough data rows", "warn", f"only {rows} rows; treat findings as early signals")
        else:
            self._check("Enough data rows", "pass", f"{rows:,} rows")

        months = sales.get("date_range", {}).get("months")
        if months is not None:
            if months < 6:
                self._check("Long enough time period", "warn", f"only {months} month(s); trends may not hold")
            else:
                self._check("Long enough time period", "pass", f"{months} months of data")

        score = quality.get("quality_score", 0)
        if score < 60:
            self._check("Data quality score", "warn", f"{score}/100; fix data issues for more reliable results")
        else:
            self._check("Data quality score", "pass", f"{score}/100")

    # ---------- recommendation review ----------

    def _review_recommendations(self, recommendations, df):
        approved, rejected = [], []
        total_sales = float(df["sales"].sum()) if "sales" in df.columns else None
        for rec in recommendations:
            problems = []
            if not rec.get("evidence"):
                problems.append("no evidence from the data")
            if not rec.get("expected_impact"):
                problems.append("no expected impact")
            if not rec.get("how_to_measure"):
                problems.append("no way to measure success")
            value = rec.get("impact_value")
            if value is not None and value < 0:
                problems.append("negative impact estimate")
            if value is not None and total_sales and value > total_sales:
                problems.append("impact is larger than total sales (impossible)")

            if problems:
                rejected.append({**rec, "rejection_reasons": problems})
                self.log(f"REJECTED '{rec['title']}': {', '.join(problems)}")
            else:
                approved.append({**rec, "verified": True})

        if rejected:
            self._check("Recommendations backed by evidence", "fail",
                        f"{len(rejected)} of {len(recommendations)} rejected")
        else:
            self._check("Recommendations backed by evidence", "pass",
                        f"all {len(recommendations)} have evidence, impact and a measure")
        return approved, rejected