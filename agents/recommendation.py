"""
Agent 5: Recommendation Agent

Job: turn the other agents' findings into concrete business actions.

Every recommendation MUST have:
  - an action (what to do)
  - evidence (numbers from the business's own data)
  - an expected impact (with the assumption stated)
  - a way to measure success
No evidence -> no recommendation. This is what makes it different from generic AI advice.
"""

from agents.base import BaseAgent

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def _money(value):
    return f"{value:,.0f}"


class RecommendationAgent(BaseAgent):
    name = "Recommendation Agent"
    role = "Turns findings into evidence-backed business actions"

    def run(self, quality, sales, profit):
        self.recommendations = []
        self._discounts(profit)
        self._losing_sub_categories(profit)
        self._losing_products(profit)
        self._top_products(sales)
        self._seasonality(sales)
        self._weak_regions(sales, profit)
        self._low_margin_categories(profit)
        self._inventory(profit)
        self._missing_data(quality)

        self.recommendations.sort(key=lambda r: PRIORITY_ORDER[r["priority"]])
        self.log(f"Prepared {len(self.recommendations)} recommendations")
        return self.recommendations

    def _add(self, title, action, evidence, impact, measure, priority, area, impact_value=None):
        self.recommendations.append({
            "title": title,
            "action": action,
            "evidence": evidence,
            "expected_impact": impact,
            "impact_value": impact_value,
            "how_to_measure": measure,
            "priority": priority,
            "area": area,
        })
        self.log(f"Recommendation: {title}")

    # ---------- rules ----------

    def _discounts(self, profit):
        table = profit["tables"].get("discount_impact")
        if table is None or not profit.get("discount_break_even"):
            return
        losing = table[table["margin_%"] < 0]
        safe = table[table["margin_%"] >= 0]
        if losing.empty or safe.empty:
            return
        loss = float(-losing["profit"].sum())
        safe_band = str(safe["discount_band"].iloc[-1])           # e.g. "11-20%"
        safe_limit = "0% (no discounts)" if safe_band == "No discount" else safe_band.split("-")[-1]
        evidence = [f"{row.discount_band}: {row['margin_%']}% margin on {int(row.orders):,} orders"
                    for _, row in table.iterrows()]
        self._add(
            title=f"Cap discounts at {safe_limit}",
            action=(f"Stop offering discounts above {safe_limit}. Replace deep discounts with "
                    "bundles or free delivery, which don't cut the price of every item."),
            evidence=evidence,
            impact=(f"Up to {_money(loss)} of losses avoided, assuming those orders still sell "
                    "at a break-even price instead of a loss (some may not sell at all)."),
            measure="Monthly profit margin on discounted orders should stay above 0%.",
            priority="High", area="Pricing", impact_value=loss)

    def _losing_sub_categories(self, profit):
        table = profit["tables"].get("losing_sub_categories")
        if table is None or table.empty:
            return
        for _, row in table.head(3).iterrows():
            loss = float(-row["profit"])
            self._add(
                title=f"Fix pricing or costs for '{row['sub_category']}'",
                action=(f"Review supplier costs, shipping and discounts for {row['sub_category']}. "
                        "If margins can't be made positive, reduce the range to the best sellers only."),
                evidence=[f"Sales: {_money(row['sales'])}", f"Profit: {_money(row['profit'])}",
                          f"Margin: {row['margin_%']}%"],
                impact=f"Bringing it to break-even adds {_money(loss)} to total profit.",
                measure=f"{row['sub_category']} margin turns positive within 2 quarters.",
                priority="High" if loss > 10000 else "Medium", area="Products", impact_value=loss)

    def _losing_products(self, profit):
        table = profit["tables"].get("losing_products")
        count = profit.get("losing_products_count", 0)
        if table is None or table.empty:
            return
        worst = table.head(5)
        loss = float(-worst["profit"].sum())
        self._add(
            title=f"Reprice or drop the {len(worst)} biggest loss-making products",
            action=("Check each product's cost and discount history. Raise prices where competitors allow, "
                    "stop discounting them, or remove them from the range."),
            evidence=[f"{str(r['product'])[:60]}: {_money(r['profit'])} profit ({r['margin_%']}% margin)"
                      for _, r in worst.iterrows()] + [f"{count} products lose money in total"],
            impact=f"Removing these 5 losses alone adds {_money(loss)} to profit.",
            measure="Number of loss-making products goes down each quarter.",
            priority="High" if loss > 5000 else "Medium", area="Products", impact_value=loss)

    def _top_products(self, sales):
        concentration = sales.get("product_concentration")
        top = sales["tables"].get("top_products")
        if not concentration or top is None or concentration["their_sales_share_%"] < 50:
            return
        self._add(
            title="Protect and promote your best sellers",
            action=("Never let the top products run out of stock, feature them in ads and on the homepage, "
                    "and use them in bundles to sell slower items."),
            evidence=[f"Top {concentration['top_20_percent_products']} of {concentration['products']} products "
                      f"bring {concentration['their_sales_share_%']}% of sales",
                      f"#1 product: {str(top['product'].iloc[0])[:60]}"],
            impact="Keeps the main source of revenue safe; a stock-out here hurts the most.",
            measure="Zero stock-outs on top-20% products; their sales share stays stable or grows.",
            priority="Medium", area="Marketing")

    def _seasonality(self, sales):
        season = sales.get("seasonality")
        if not season:
            return
        self._add(
            title=f"Prepare early for {season['peak_month']}",
            action=(f"Increase stock and start campaigns 4-6 weeks before {season['peak_month']}. "
                    f"In {season['low_month']}, use small, safe promotions to lift quiet sales."),
            evidence=[f"{season['peak_month']} is usually the strongest month",
                      f"{season['low_month']} is usually the weakest month"],
            impact="Captures more of the peak demand and smooths the quiet months.",
            measure=f"{season['peak_month']} sales vs. the same month last year.",
            priority="Medium", area="Planning")

    def _weak_regions(self, sales, profit):
        region_sales = sales["tables"].get("sales_by_region")
        region_profit = profit["tables"].get("profit_by_region")
        if region_sales is None or len(region_sales) < 2:
            return
        weakest, top = region_sales.iloc[-1], region_sales.iloc[0]
        if weakest["share_%"] > top["share_%"] * 0.75:
            return  # regions are fairly balanced; nothing worth acting on
        half_gap = float(top["sales"] - weakest["sales"]) / 2
        evidence = [f"{weakest['region']}: {weakest['share_%']}% of sales "
                    f"(top region {region_sales.iloc[0]['region']}: {region_sales.iloc[0]['share_%']}%)"]
        if region_profit is not None:
            row = region_profit[region_profit["region"] == weakest["region"]]
            if len(row):
                evidence.append(f"{weakest['region']} profit margin: {row['margin_%'].iloc[0]}%")
        self._add(
            title=f"Grow sales in the {weakest['region']} region",
            action=(f"Run targeted ads in {weakest['region']} for the categories that sell best elsewhere, "
                    "and check whether delivery times or prices are higher there."),
            evidence=evidence,
            impact=f"Closing half the gap to {top['region']} would add about {_money(half_gap)} in sales.",
            measure=f"{weakest['region']} share of sales rises each quarter.",
            priority="Medium" if weakest["share_%"] < top["share_%"] / 2 else "Low",
            area="Marketing", impact_value=half_gap)

    def _low_margin_categories(self, profit):
        table = profit["tables"].get("profit_by_category")
        if table is None or len(table) < 2:
            return
        worst = table.sort_values("margin_%").iloc[0]
        best = table.sort_values("margin_%").iloc[-1]
        if worst["margin_%"] >= best["margin_%"] / 2:
            return
        self._add(
            title=f"Raise margins in {worst['category']}",
            action=(f"{worst['category']} sells well but earns little. Negotiate supplier prices, "
                    "cut discounts, and push higher-margin items within the category."),
            evidence=[f"{worst['category']} margin: {worst['margin_%']}%",
                      f"{best['category']} margin: {best['margin_%']}%",
                      f"{worst['category']} sales: {_money(worst['sales'])}"],
            impact=(f"Each 1% margin gain in {worst['category']} adds about "
                    f"{_money(worst['sales'] * 0.01)} in profit."),
            measure=f"{worst['category']} margin, tracked monthly.",
            priority="Medium", area="Pricing", impact_value=float(worst["sales"] * 0.01))

    def _inventory(self, profit):
        low = profit["tables"].get("low_stock")
        high = profit["tables"].get("overstock")
        if low is not None and len(low):
            self._add(
                title=f"Reorder {len(low)} product(s) that may run out soon",
                action="Place orders now for products with less than 2 weeks of stock left.",
                evidence=[f"{r['product']}: about {r['days_of_stock']:.0f} days of stock left"
                          for _, r in low.head(5).iterrows()],
                impact="Avoids lost sales from empty shelves.",
                measure="No stock-outs on these products next month.",
                priority="High", area="Inventory")
        if high is not None and len(high):
            self._add(
                title=f"Clear slow-moving stock ({len(high)} product(s))",
                action="Sell down products with over 6 months of stock using bundles or small, safe discounts.",
                evidence=[f"{r['product']}: about {r['days_of_stock']:.0f} days of stock"
                          for _, r in high.head(5).iterrows()],
                impact="Frees up cash and storage space.",
                measure="Days of stock below 90 for these products.",
                priority="Low", area="Inventory")

    def _missing_data(self, quality):
        missing = quality.get("not_possible_analyses", {})
        if not missing:
            return
        self._add(
            title="Collect a little more data to unlock more insights",
            action="Start recording the missing information listed below with each sale.",
            evidence=[f"{analysis} needs: {', '.join(cols)}" for analysis, cols in missing.items()],
            impact="Unlocks analyses the system currently can't do.",
            measure="These analyses become available in the next upload.",
            priority="Low", area="Data")