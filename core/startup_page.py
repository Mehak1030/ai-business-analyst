"""
Startup Planner page: "I want to start a business. Is it worth it?"
Uses the Financial Planning Agent for every number, and the AI only to explain.
"""

import json

import pandas as pd
import plotly.express as px
import streamlit as st

from agents.financial_planning import TEMPLATES, FinancialPlanningAgent
from agents.supervisor import SupervisorAgent
from core import ui

VERDICT_STYLE = {
    "Go": (":material/check_circle:", "success"),
    "Go with changes": (":material/error:", "warning"),
    "Rethink": (":material/cancel:", "error"),
}


def _pkr(value):
    return f"Rs {value:,.0f}"


def render():
    ui.hero("Plan a new business",
            "Enter your idea and costs. The Financial Planning Agent checks if it makes money and when.",
            ["Break-even", "Payback time", "Worst / expected / best case"],
            eyebrow="Financial Planning Agent")

    # ---------- inputs ----------
    ui.section("1. Your business idea", "bulb")
    c1, c2, c3 = st.columns(3)
    kind = c1.selectbox("Type of business", list(TEMPLATES.keys()))
    name = c2.text_input("Business name", value=f"My {kind}" if kind != "Custom" else "My business")
    city = c3.text_input("City", value="Lahore")
    t = TEMPLATES[kind]
    st.caption("These are example numbers to get you started. Replace them with real quotes "
               "for rent, salaries and supplier prices in your area.")

    ui.section("2. Your numbers (Rs)", "coins")
    c1, c2, c3, c4 = st.columns(4)
    budget = c1.number_input("Total budget you have", 0, value=int(round(t["setup_cost"] * 1.4, -4)), step=50_000,
                             key=f"budget_{kind}")
    setup_cost = c2.number_input("One-time setup cost", 0, value=t["setup_cost"], step=50_000,
                                 key=f"setup_{kind}", help="Shop setup, equipment, first stock, advance rent")
    monthly_fixed = c3.number_input("Monthly running costs", 0, value=t["monthly_fixed"], step=10_000,
                                    key=f"fixed_{kind}", help="Rent + salaries + electricity + other bills")
    open_days = c4.number_input("Days open per month", 1, 31, value=26, key=f"days_{kind}")
    c1, c2, c3 = st.columns(3)
    price = c1.number_input("Average sale per customer", 1, value=t["price"], step=50, key=f"price_{kind}")
    cost = c2.number_input("Product cost of that sale", 0, value=t["cost"], step=50, key=f"cost_{kind}",
                           help="What the items in an average sale cost you to buy or make")
    customers = c3.slider("Expected customers per day", 1, 300, value=t["customers"], key=f"cust_{kind}")

    agent = FinancialPlanningAgent()
    report = agent.run(budget, setup_cost, monthly_fixed, price, cost, customers, open_days)

    # ---------- verdict ----------
    ui.section("3. The verdict", "scale")
    icon, style = VERDICT_STYLE[report["verdict"]]
    getattr(st, style)(f"**{report['verdict']}**: {report['verdict_reason']}.", icon=icon)

    expected = report["scenarios"][1]
    c1, c2, c3, c4 = st.columns(4)
    ui.kpi(c1, "wallet", "Monthly profit", _pkr(expected["monthly_profit"]), "expected case, once settled",
           "mint" if expected["monthly_profit"] > 0 else "pink")
    be = report["break_even_customers_per_day"]
    ui.kpi(c2, "scale", "Break-even", f"{be} / day" if be else "never", f"you plan for {customers}", "lavender")
    ui.kpi(c3, "calendar", "Payback", f"{expected['payback_months']} months" if expected["payback_months"] else "never",
           "to recover setup cost", "sky")
    ui.kpi(c4, "lifebuoy", "Cash buffer", f"{report['buffer_months']} months", "of running costs after setup", "butter")

    st.write("")
    left, right = st.columns([3, 2])
    with left:
        projection = pd.DataFrame(report["cash_projection"])
        fig = px.line(projection, x="month", y="cash", color="scenario", markers=True,
                      title="Cash in hand over the first 12 months (slow start included)",
                      color_discrete_map={"Worst case": ui.COLORS["pink"], "Expected": ui.COLORS["lavender"],
                                          "Best case": ui.COLORS["mint"]})
        fig.add_hline(y=0, line_dash="dot", line_color="#F472B6", annotation_text="cash runs out")
        fig.update_layout(xaxis_title="Month", yaxis_title="Rs", height=420, legend_title="")
        st.plotly_chart(fig, width="stretch")
    with right:
        ui.section("Risks", "alert")
        for risk in report["risks"] or ["No major risks found with these numbers"]:
            ui.finding(risk, "pink", "alert")
        if report["strengths"]:
            ui.section("Strengths", "check")
            for strength in report["strengths"]:
                ui.finding(strength, "mint", "check")

    ui.section("Three scenarios", "layers")
    table = pd.DataFrame(report["scenarios"]).rename(columns={
        "scenario": "Scenario", "customers_per_day": "Customers / day", "monthly_revenue": "Monthly revenue (Rs)",
        "monthly_profit": "Monthly profit (Rs)", "payback_months": "Payback (months)"})
    st.dataframe(table, width="stretch", hide_index=True)
    st.caption("Worst case = 60% of your expected customers, best case = 130%. "
               "Months 1-3 assume 50%, 70% and 85% of customers while people discover the business.")

    # ---------- AI advisor ----------
    ui.section("Ask the AI advisor", "compass")
    language = st.radio("Answer in", ["English", "Roman Urdu"], horizontal=True, key="startup_lang")
    if st.button("Explain this plan and suggest fixes", icon=":material/auto_awesome:", type="primary"):
        facts = {k: v for k, v in report.items() if k != "cash_projection"}
        facts.update(business=name, type=kind, city=city)
        with st.spinner("Thinking about your plan..."):
            try:
                from core.llm import ask_llm
                prompt = (
                    f"A founder wants to open a {kind} called '{name}' in {city}.\n"
                    f"FACTS (calculated from their numbers):\n{json.dumps(facts, default=str)}\n\n"
                    f"In {language}, explain the verdict in 2-3 simple sentences, then give 3 specific, "
                    "practical fixes that would improve the plan (e.g. lower setup cost, raise price, "
                    "reduce rent). Use ONLY numbers that appear in FACTS. Do not invent market data."
                )
                answer = ask_llm(prompt, system="You are a careful small-business advisor in Pakistan.")
                checker = SupervisorAgent.__new__(SupervisorAgent)
                unverified = checker._grounding_check(answer, facts)
                st.session_state["startup_advice"] = (answer, unverified)
            except Exception as error:
                st.session_state["startup_advice"] = (
                    f"The AI advisor is offline right now ({type(error).__name__}). "
                    "The verdict, risks and scenarios above are still fully calculated.", [])
    if "startup_advice" in st.session_state:
        answer, unverified = st.session_state["startup_advice"]
        with st.chat_message("assistant", avatar=":material/smart_toy:"):
            st.markdown(answer)
            if unverified:
                st.warning("Grounding check: these numbers are not in your plan, so don't rely on them: "
                           + ", ".join(f"{n:,.0f}" for n in unverified), icon=":material/gpp_maybe:")
            else:
                st.caption(":material/verified_user: Grounding check passed: every number comes from your plan.")

    with st.expander("What the Financial Planning Agent did", icon=":material/smart_toy:"):
        for entry in agent.activity_log:
            ui.note(entry, "bot")