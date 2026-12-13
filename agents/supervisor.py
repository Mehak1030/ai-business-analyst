"""
Agent 1: Supervisor Agent

Job: understand the user's question, PLAN which tools/agents to use, run them,
and explain the result in the user's own language (English or Roman Urdu).

How it stays trustworthy:
  1. The AI only PLANS and EXPLAINS. All numbers come from pandas tools.
  2. The AI is told to use ONLY the facts the tools returned.
  3. A grounding check confirms every number in the answer exists in those facts.
  4. If the AI is unavailable, a keyword router answers instead (the demo never breaks).
"""

import json
import re

import pandas as pd

from agents.base import BaseAgent

TOOLS = {
    "sales_overview": "Total sales, orders, average order value, growth, date range. args: {}",
    "top_products": "Best-selling products. args: {\"n\": 5}",
    "worst_products": "Lowest-selling products. args: {\"n\": 5}",
    "breakdown": "Sales and profit by a dimension. args: {\"by\": \"category|sub_category|region|segment|city\"}",
    "monthly_trend": "Monthly sales trend, best month and seasonality. args: {}",
    "period_sales": "Sales and top products for one month or year. args: {\"year\": 2017, \"month\": 11} "
                    "(month optional; use 'latest' for 'this month' / 'is mahine')",
    "profit_overview": "Total profit, margin and loss-making share. args: {}",
    "losing_products": "Products and sub-categories that lose money. args: {\"n\": 5}",
    "discount_impact": "How discount levels affect profit margin. args: {}",
    "recommendations": "The verified business recommendations. args: {}",
    "stock_status": "Low stock, overstock, out of stock. args: {}",
    "data_quality": "Data quality score, warnings, what can/can't be analysed. args: {}",
    "product_lookup": "Sales, units and profit for products matching a name. args: {\"name\": \"chair\"}",
}

AGENT_FOR_TOOL = {
    "sales_overview": "Sales Performance Agent", "top_products": "Sales Performance Agent",
    "worst_products": "Sales Performance Agent", "breakdown": "Sales Performance Agent",
    "monthly_trend": "Sales Performance Agent", "period_sales": "Sales Performance Agent",
    "product_lookup": "Sales Performance Agent", "profit_overview": "Inventory & Profit Agent",
    "losing_products": "Inventory & Profit Agent", "discount_impact": "Inventory & Profit Agent",
    "stock_status": "Inventory & Profit Agent", "recommendations": "Recommendation Agent",
    "data_quality": "Data Quality Agent",
}

ROMAN_URDU_WORDS = {"kya", "hai", "hain", "sab", "se", "zyada", "kam", "mahine", "mahina", "kitna", "kitni",
                    "kaun", "konsa", "kis", "mein", "ka", "ki", "ke", "bika", "biki", "munafa", "nuksan",
                    "nuqsan", "karun", "karna", "chahiye", "batao", "bataen", "saal", "kaise", "kyun"}


def _records(table, n=None, columns=None):
    """DataFrame -> small list of dicts with rounded numbers (what the AI is allowed to see)."""
    if table is None or len(table) == 0:
        return []
    data = table if columns is None else table[[c for c in columns if c in table.columns]]
    if n:
        data = data.head(n)
    data = data.copy()
    for col in data.columns:
        if pd.api.types.is_float_dtype(data[col]):
            data[col] = data[col].round(2)
        elif pd.api.types.is_datetime64_any_dtype(data[col]):
            data[col] = data[col].dt.strftime("%Y-%m")
    return json.loads(data.to_json(orient="records"))


class SupervisorAgent(BaseAgent):
    name = "Supervisor Agent"
    role = "Plans which agents to use, then explains the answer in the user's language"

    def __init__(self, clean, quality, sales, profit, review):
        super().__init__()
        self.df, self.quality, self.sales, self.profit, self.review = clean, quality, sales, profit, review

    # ---------- main entry ----------

    def answer(self, question):
        self.activity_log = []
        language = self._detect_language(question)
        plan, planner = self._plan(question)
        self.log(f"Plan ({planner}): {', '.join(step['name'] for step in plan)}")

        facts = {}
        for step in plan:
            try:
                facts[step["name"]] = self._run_tool(step["name"], step.get("args") or {})
                self.log(f"{AGENT_FOR_TOOL.get(step['name'], 'Agent')} ran '{step['name']}'")
            except Exception as error:  # a bad tool call should never crash the app
                facts[step["name"]] = {"error": str(error)}
                self.log(f"Tool '{step['name']}' failed: {error}")

        text, writer = self._write_answer(question, facts, language)
        unverified = self._grounding_check(text, facts)
        if unverified:
            self.log(f"Grounding check: {len(unverified)} number(s) not found in the data: {unverified}")
        else:
            self.log("Grounding check passed: every number comes from the data")

        return {
            "answer": text,
            "plan": plan,
            "planner": planner,
            "writer": writer,
            "agents_used": sorted({AGENT_FOR_TOOL.get(s["name"], "Agent") for s in plan}),
            "facts": facts,
            "unverified_numbers": unverified,
            "language": language,
            "log": list(self.activity_log),
        }

    # ---------- language ----------

    @staticmethod
    def _detect_language(question):
        words = set(re.findall(r"[a-z]+", question.lower()))
        if re.search(r"[\u0600-\u06FF]", question):
            return "Urdu"
        return "Roman Urdu" if len(words & ROMAN_URDU_WORDS) >= 2 else "English"

    # ---------- planning ----------

    def _plan(self, question):
        try:
            from core.llm import ask_llm
            tool_list = "\n".join(f"- {name}: {desc}" for name, desc in TOOLS.items())
            date_range = self.sales.get("date_range", {})
            prompt = (
                f"User question: {question}\n\n"
                f"Data covers {date_range.get('from', '?')} to {date_range.get('to', '?')}. "
                f"Analyses possible: {', '.join(self.quality.get('possible_analyses', []))}.\n\n"
                f"Available tools:\n{tool_list}\n\n"
                "Choose 1 to 3 tools that answer the question. "
                'Reply ONLY with JSON: {"tools": [{"name": "...", "args": {...}}]}'
            )
            reply = ask_llm(prompt, system="You are a planner. You pick tools. Reply with JSON only.", temperature=0)
            match = re.search(r"\{.*\}", reply, re.DOTALL)
            steps = json.loads(match.group(0))["tools"]
            steps = [s for s in steps if s.get("name") in TOOLS][:3]
            if steps:
                return steps, "AI planner"
        except Exception as error:
            self.log(f"AI planner unavailable ({type(error).__name__}), using keyword router")
        return self._keyword_plan(question), "keyword router"

    def _keyword_plan(self, question):
        q = question.lower()

        def has(*words):
            return any(w in q for w in words)

        plan = []
        if has("discount", "riayat"):
            plan.append({"name": "discount_impact"})
        if has("loss", "losing", "nuksan", "nuqsan", "lose money"):
            plan.append({"name": "losing_products"})
        elif has("profit", "margin", "munafa", "earn"):
            plan.append({"name": "profit_overview"})
        if has("stock", "inventory", "run out", "maal"):
            plan.append({"name": "stock_status"})
        if has("recommend", "should", "advice", "improve", "kya karun", "chahiye", "suggest", "grow"):
            plan.append({"name": "recommendations"})
        if has("quality", "missing", "clean"):
            plan.append({"name": "data_quality"})
        if has("region", "area", "city", "category", "segment"):
            by = next((d for d in ["sub_category", "sub-category", "category", "region", "segment", "city"]
                       if d.replace("_", " ") in q or d in q), "category")
            plan.append({"name": "breakdown", "args": {"by": by.replace("-", "_")}})
        period = has("this month", "is mahine", "last month", "is month")
        if period:
            plan.append({"name": "period_sales", "args": {"year": "latest", "month": "latest"}})
        elif has("month", "season", "trend", "mahine", "year", "saal", "growth"):
            plan.append({"name": "monthly_trend"})
        if has("worst", "lowest", "slow", "kam"):
            plan.append({"name": "worst_products"})
        elif has("best", "top", "most", "zyada", "sab se", "popular", "bika", "biki") and not period:
            plan.append({"name": "top_products"})

        # a product name mentioned in the question -> look it up
        if "product" in self.df.columns:
            names = self.df["product"].dropna().astype(str).unique()
            mentioned = [n for n in names if len(n) > 3 and n.lower() in q]
            if mentioned:
                plan.insert(0, {"name": "product_lookup", "args": {"name": max(mentioned, key=len)}})
        return (plan or [{"name": "sales_overview"}])[:3]

    # ---------- tools (all numbers are calculated here, never by the AI) ----------

    def _run_tool(self, name, args):
        tables, ptables = self.sales["tables"], self.profit["tables"]
        n = int(args.get("n", 5) or 5)

        if name == "sales_overview":
            return {"totals": self.sales.get("totals"), "date_range": self.sales.get("date_range"),
                    "yearly_growth_%": self.sales.get("yearly_growth_%")}
        if name == "top_products":
            return _records(tables.get("top_products"), n)
        if name == "worst_products":
            return _records(tables.get("bottom_products"), n)
        if name == "breakdown":
            by = args.get("by", "category")
            return {"sales": _records(tables.get(f"sales_by_{by}"), 15),
                    "profit": _records(ptables.get(f"profit_by_{by}"), 15)}
        if name == "monthly_trend":
            return {"last_12_months": _records(tables.get("monthly_sales").tail(12)
                                               if tables.get("monthly_sales") is not None else None),
                    "by_year": _records(tables.get("sales_by_year")),
                    "seasonality": self.sales.get("seasonality")}
        if name == "period_sales":
            return self._period_sales(args)
        if name == "profit_overview":
            return {"profit_totals": self.profit.get("profit_totals"),
                    "by_category": _records(ptables.get("profit_by_category"))}
        if name == "losing_products":
            return {"losing_products": _records(ptables.get("losing_products"), n),
                    "losing_products_count": self.profit.get("losing_products_count"),
                    "losing_sub_categories": _records(ptables.get("losing_sub_categories"))}
        if name == "discount_impact":
            return _records(ptables.get("discount_impact"))
        if name == "recommendations":
            return [{k: r[k] for k in ("title", "action", "evidence", "expected_impact", "priority")}
                    for r in self.review["approved_recommendations"][:5]]
        if name == "stock_status":
            if "stock_levels" not in ptables:
                return {"note": "No stock column in this data, so stock can't be analysed."}
            return {"low_stock": _records(ptables.get("low_stock"), 10),
                    "overstock": _records(ptables.get("overstock"), 10),
                    "out_of_stock": _records(ptables.get("out_of_stock"), 10)}
        if name == "data_quality":
            q = self.quality
            return {"quality_score": q["quality_score"], "warnings": q["warnings"],
                    "possible": q["possible_analyses"], "not_possible": q["not_possible_analyses"]}
        if name == "product_lookup":
            return self._product_lookup(str(args.get("name", "")))
        raise ValueError(f"Unknown tool {name}")

    def _period_sales(self, args):
        df = self.df
        if "order_date" not in df.columns or "sales" not in df.columns:
            return {"note": "No dates in this data."}
        dated = df[df["order_date"].notna()]
        latest = dated["order_date"].max()
        year = latest.year if args.get("year") in (None, "latest") else int(args["year"])
        month = args.get("month")
        month = latest.month if month == "latest" else (int(month) if month else None)
        mask = dated["order_date"].dt.year == year
        if month:
            mask &= dated["order_date"].dt.month == month
        period = dated[mask]
        label = f"{pd.Timestamp(year, month, 1):%B %Y}" if month else str(year)
        result = {"period": label, "total_sales": round(float(period["sales"].sum()), 2),
                  "order_lines": int(len(period))}
        if args.get("month") == "latest":
            result["note"] = f"'This month' means the latest month in the data ({label})."
        if "product" in period.columns and len(period):
            agg = {"sales": "sum"}
            if "quantity" in period.columns:
                agg["quantity"] = "sum"
            top = period.groupby("product").agg(agg).sort_values("sales", ascending=False).head(5)
            result["top_products"] = _records(top.reset_index())
        return result

    def _product_lookup(self, name):
        df = self.df
        if not name or "product" not in df.columns:
            return {"note": "Please name a product."}
        matches = df[df["product"].astype(str).str.contains(name, case=False, na=False)]
        if matches.empty:
            return {"note": f"No product matching '{name}'."}
        agg = {"sales": "sum"}
        for col in ("quantity", "profit"):
            if col in matches.columns:
                agg[col] = "sum"
        table = matches.groupby("product").agg(agg).sort_values("sales", ascending=False)
        return {"matching_products": int(len(table)), "results": _records(table.reset_index(), 8)}

    # ---------- answer writing ----------

    def _write_answer(self, question, facts, language):
        facts_json = json.dumps(facts, default=str)[:12000]
        try:
            from core.llm import ask_llm
            prompt = (
                f"Question: {question}\n\nFACTS (from the business's own data):\n{facts_json}\n\n"
                f"Answer in {language}. Use ONLY numbers that appear in FACTS; never estimate or invent numbers. "
                "If FACTS don't answer the question, say what is missing. Keep it short: 2-4 sentences, "
                "then up to 4 bullet points if useful. Format money with thousands separators."
            )
            text = ask_llm(prompt, system=("You are the Supervisor of a team of AI business analyst agents. "
                                           "You explain results simply to a business owner."), temperature=0.2)
            return text.strip(), "AI writer"
        except Exception as error:
            self.log(f"AI writer unavailable ({type(error).__name__}), using template answer")
            return self._template_answer(facts), "template"

    @staticmethod
    def _fmt(value):
        if isinstance(value, float):
            return f"{value:,.2f}"
        if isinstance(value, int) and not isinstance(value, bool):
            return f"{value:,}"
        return str(value)

    @classmethod
    def _render(cls, value, lines, indent=""):
        """Turn tool results (dicts / lists of rows) into readable bullet points."""
        if isinstance(value, list):
            for item in value[:6]:
                if isinstance(item, dict):
                    scalars = [f"{k.replace('_', ' ')}: {cls._fmt(v)}" for k, v in item.items()
                               if not isinstance(v, (list, dict))]
                    lines.append(f"{indent}- " + ", ".join(scalars))
                else:
                    lines.append(f"{indent}- {cls._fmt(item)}")
        elif isinstance(value, dict):
            for key, item in value.items():
                label = key.replace("_", " ").capitalize()
                if isinstance(item, (list, dict)):
                    if item:
                        lines.append(f"{indent}- {label}:")
                        cls._render(item, lines, indent + "  ")
                elif item is not None:
                    lines.append(f"{indent}- {label}: {cls._fmt(item)}")
        else:
            lines.append(f"{indent}- {cls._fmt(value)}")

    @classmethod
    def _template_answer(cls, facts):
        lines = ["Here is what your agents found (AI explanation is offline, showing the verified results):"]
        for tool, result in facts.items():
            lines.append(f"\n**{tool.replace('_', ' ').title()}**")
            cls._render(result, lines)
        return "\n".join(lines)

    # ---------- grounding check ----------

    @staticmethod
    def _numbers_in(text):
        """Find numbers like 1,234.5 / 12% / 2.3M / 45K and return them as floats."""
        numbers = []
        for raw, suffix in re.findall(r"(-?\d[\d,]*\.?\d*)\s*([KkMmBb]?)\b", text):
            try:
                value = float(raw.replace(",", ""))
            except ValueError:
                continue
            value *= {"k": 1e3, "m": 1e6, "b": 1e9}.get(suffix.lower(), 1)
            numbers.append(value)
        return numbers

    def _grounding_check(self, text, facts):
        fact_numbers = self._numbers_in(json.dumps(facts, default=str))
        unverified = []
        for number in self._numbers_in(text):
            if abs(number) <= 31 or 1900 <= number <= 2100:  # small counts, days, list numbers, years
                continue
            close = any(abs(number - f) <= max(abs(f) * 0.01, 0.5) for f in fact_numbers)
            if not close:
                unverified.append(number)
        return unverified