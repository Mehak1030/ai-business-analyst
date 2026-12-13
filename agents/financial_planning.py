"""
Agent 7: Financial Planning Agent (startup mode)

Job: answer "Is this new business worth starting?" from the founder's own numbers.
  1. Monthly revenue, costs and profit
  2. Break-even point (customers per day needed)
  3. Payback time for the setup money
  4. Best / expected / worst case, plus a 12-month cash projection with a slow start
  5. Risk checks (budget, margin, safety buffer) and a verdict: Go / Go with changes / Rethink

Every number comes from the inputs the user typed. The example templates are only
starting points that the user must replace with real local quotes.
"""

from agents.base import BaseAgent

SCENARIOS = {"Worst case": 0.6, "Expected": 1.0, "Best case": 1.3}  # share of expected customers
RAMP_UP = [0.5, 0.7, 0.85]  # first 3 months: customers build up slowly

# Example starting points only (PKR). The user should replace them with real quotes.
TEMPLATES = {
    "Bakery": dict(setup_cost=2_000_000, monthly_fixed=300_000, price=600, cost=330, customers=55),
    "Café": dict(setup_cost=3_000_000, monthly_fixed=550_000, price=900, cost=380, customers=60),
    "Kiryana / grocery store": dict(setup_cost=1_500_000, monthly_fixed=150_000, price=700, cost=610, customers=80),
    "Clothing boutique": dict(setup_cost=2_500_000, monthly_fixed=280_000, price=3_500, cost=2_100, customers=10),
    "Mobile accessories shop": dict(setup_cost=800_000, monthly_fixed=120_000, price=1_200, cost=850, customers=25),
    "Custom": dict(setup_cost=1_000_000, monthly_fixed=150_000, price=1_000, cost=600, customers=30),
}


class FinancialPlanningAgent(BaseAgent):
    name = "Financial Planning Agent"
    role = "Checks whether a new business idea makes financial sense"

    def run(self, budget, setup_cost, monthly_fixed, price, cost, customers, open_days=26):
        self.activity_log = []
        report = {"inputs": dict(budget=budget, setup_cost=setup_cost, monthly_fixed=monthly_fixed,
                                 price=price, cost=cost, customers=customers, open_days=open_days),
                  "risks": [], "strengths": []}
        margin_per_sale = price - cost
        report["margin_per_sale"] = margin_per_sale
        report["margin_%"] = round(margin_per_sale / price * 100, 1) if price else 0
        self.log(f"Each sale earns {margin_per_sale:,.0f} after product costs ({report['margin_%']}%)")

        # Scenarios at full speed
        scenarios = []
        for label, factor in SCENARIOS.items():
            daily = customers * factor
            revenue = price * daily * open_days
            profit = margin_per_sale * daily * open_days - monthly_fixed
            payback = round(setup_cost / profit, 1) if profit > 0 else None
            scenarios.append({"scenario": label, "customers_per_day": round(daily, 1),
                              "monthly_revenue": round(revenue), "monthly_profit": round(profit),
                              "payback_months": payback})
        report["scenarios"] = scenarios
        expected = scenarios[1]

        # Break-even
        if margin_per_sale > 0:
            break_even = monthly_fixed / (margin_per_sale * open_days)
            report["break_even_customers_per_day"] = round(break_even, 1)
            report["safety_margin_%"] = round((customers - break_even) / customers * 100, 1) if customers else 0
            self.log(f"Break-even at {break_even:.1f} customers/day (planning for {customers})")
        else:
            report["break_even_customers_per_day"] = None
            report["safety_margin_%"] = None
            report["risks"].append("Each sale loses money: the selling price is not above the product cost.")

        # 12-month cash projection with a slow start
        cash_left = budget - setup_cost
        report["cash_after_setup"] = cash_left
        projection = []
        for label, factor in SCENARIOS.items():
            cash = cash_left
            for month in range(1, 13):
                ramp = RAMP_UP[month - 1] if month <= len(RAMP_UP) else 1.0
                cash += margin_per_sale * customers * factor * ramp * open_days - monthly_fixed
                projection.append({"month": month, "scenario": label, "cash": round(cash)})
        report["cash_projection"] = projection
        lowest = {label: min(p["cash"] for p in projection if p["scenario"] == label) for label in SCENARIOS}
        report["lowest_cash"] = lowest

        self._risk_checks(report, budget, setup_cost, monthly_fixed, expected, lowest)
        report["verdict"], report["verdict_reason"] = self._verdict(report, expected, lowest)
        self.log(f"Verdict: {report['verdict']} ({report['verdict_reason']})")
        return report

    def _risk_checks(self, report, budget, setup_cost, monthly_fixed, expected, lowest):
        if budget < setup_cost:
            report["risks"].append(f"Budget ({budget:,.0f}) does not cover the setup cost ({setup_cost:,.0f}).")
        buffer_months = (budget - setup_cost) / monthly_fixed if monthly_fixed else 0
        report["buffer_months"] = round(buffer_months, 1)
        if buffer_months < 3:
            report["risks"].append(f"Only {buffer_months:.1f} months of running costs left after setup; "
                                   "aim for at least 3 months as a safety buffer.")
        else:
            report["strengths"].append(f"{buffer_months:.1f} months of running costs kept aside after setup.")
        safety = report.get("safety_margin_%")
        if safety is not None:
            if safety < 20:
                report["risks"].append(f"Expected customers are only {safety}% above break-even; "
                                       "a small drop in sales means a loss.")
            else:
                report["strengths"].append(f"Expected customers are {safety}% above break-even.")
        if report["margin_%"] < 15:
            report["risks"].append(f"Thin margin per sale ({report['margin_%']}%): rising supplier prices "
                                   "could wipe out profit.")
        if lowest["Worst case"] < 0:
            report["risks"].append(f"In the worst case, cash runs out in year one "
                                   f"(lowest point {lowest['Worst case']:,.0f}).")
        if expected["payback_months"] and expected["payback_months"] <= 18:
            report["strengths"].append(f"Setup money paid back in about {expected['payback_months']} months "
                                       "in the expected case.")
        elif expected["payback_months"]:
            report["risks"].append(f"Payback takes about {expected['payback_months']} months; "
                                   "more than 18 months is slow for a small business.")

    @staticmethod
    def _verdict(report, expected, lowest):
        if expected["monthly_profit"] <= 0 or report["margin_per_sale"] <= 0:
            return "Rethink", "the expected case does not make a profit"
        if report["inputs"]["budget"] < report["inputs"]["setup_cost"]:
            return "Rethink", "the budget does not cover the setup cost"
        if lowest["Expected"] < 0:
            return "Go with changes", "profitable later, but cash runs out during the slow first months"
        if lowest["Worst case"] < 0 or (expected["payback_months"] or 99) > 18 or len(report["risks"]) >= 2:
            return "Go with changes", "profitable in the expected case, but the risks below need fixing first"
        return "Go", "profitable with a healthy safety buffer"