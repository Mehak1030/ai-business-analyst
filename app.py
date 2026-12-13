"""
AI Business Analyst: Dashboard

Run:  streamlit run app.py
"""

import io
import json
import os

import pandas as pd

import plotly.express as px
import streamlit as st

from agents.data_extraction import SAMPLE_KHATA, DataExtractionAgent, to_sales_table
from agents.data_quality import DataQualityAgent
from agents.inventory_profit import InventoryProfitAgent
from agents.recommendation import RecommendationAgent
from agents.reviewer import ReviewerAgent
from agents.sales_performance import SalesPerformanceAgent
from agents.supervisor import SupervisorAgent
from core import startup_page, ui
from core.column_mapper import map_columns
from core.data_loader import list_data_files, load_many
from core.report import build_excel_report, build_pdf_report

st.set_page_config(page_title="AI Business Analyst", page_icon=":material/insights:", layout="wide")
ui.apply_theme()
from core.fonts import apply_fonts  # noqa: E402
apply_fonts()

AGENTS = [("compass", "Supervisor"), ("camera", "Data Extraction"), ("wand", "Data Quality"),
          ("trending", "Sales Performance"), ("coins", "Inventory & Profit"), ("sparkles", "Recommendation"),
          ("shield", "Reviewer"), ("rocket", "Financial Planning")]
# Shared mode (when the app is shared through a public link): hides options that read THIS computer's folders.
# Start it with:   $env:SHARED_MODE="1"; streamlit run app.py
SHARED_MODE = os.getenv("SHARED_MODE", "0") == "1"
MODES = [":material/upload_file: Analyse a CSV / Excel file", ":material/photo_camera: Analyse khata photos",
         ":material/rocket_launch: Plan a new business"]


def money(value):
    """12345678 -> '12.35M', 45678 -> '45.68K'"""
    for limit, suffix in [(1e9, "B"), (1e6, "M"), (1e3, "K")]:
        if abs(value) >= limit:
            return f"{value / limit:,.2f}{suffix}"
    return f"{value:,.0f}"


def pick_folder():
    """Opens the normal Windows 'choose a folder' window (works because the app runs on this computer)."""
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.wm_attributes("-topmost", 1)  # show the window in front of the browser
        folder = filedialog.askdirectory(master=root, title="Choose the folder with your sales files")
        root.destroy()
        return folder or None
    except Exception:
        return None


def _named_file(name, data):
    file = io.BytesIO(data)
    file.name = name
    return file


# cache_resource keeps one shared copy in memory (no copying of big tables on every click)
@st.cache_resource(show_spinner=False, max_entries=4)
def run_analysis(source, demo_mistake=False):
    """
    Runs all agents once per data source (cached so the page stays fast).

    source: ("files", ((name, bytes), ...))          uploaded files or the confirmed khata
            ("folder", folder_path, signature)        every CSV / Excel file in a folder on this computer
    """
    if source[0] == "folder":
        raw, load_notes = load_many(list_data_files(source[1]))
    else:
        raw, load_notes = load_many(_named_file(name, data) for name, data in source[1])
    rows_loaded = len(raw)
    mapped, mapping_info = map_columns(raw)
    del raw  # free memory: big files are not kept twice

    quality_agent = DataQualityAgent()
    clean, quality = quality_agent.run(mapped)

    sales_agent = SalesPerformanceAgent()
    sales = sales_agent.run(clean)

    profit_agent = InventoryProfitAgent()
    profit = profit_agent.run(clean)

    recommendation_agent = RecommendationAgent()
    recommendations = recommendation_agent.run(quality, sales, profit)

    if demo_mistake:
        # Demo mode: deliberately add a wrong number and a generic recommendation,
        # so the audience can watch the Reviewer catch them.
        sales["totals"]["total_sales"] = round(sales["totals"]["total_sales"] * 1.05, 2)
        recommendations.append({
            "title": "Run more social media ads", "action": "Post more ads online.",
            "evidence": [], "expected_impact": "", "impact_value": None,
            "how_to_measure": "", "priority": "Low", "area": "Marketing"})

    reviewer = ReviewerAgent()
    review = reviewer.run(clean, quality, sales, profit, recommendations)

    activity = (quality_agent.activity_log + sales_agent.activity_log + profit_agent.activity_log
                + recommendation_agent.activity_log + reviewer.activity_log)
    return rows_loaded, load_notes, clean, mapping_info, quality, sales, profit, review, activity


@st.cache_data(show_spinner=False, max_entries=4)
def make_reports(source, file_name, demo_mistake=False):
    """Builds the PDF and Excel reports once per data source."""
    _, _, clean, _, quality, sales, profit, review, _ = run_analysis(source, demo_mistake)
    try:
        pdf = build_pdf_report(file_name, quality, sales, profit, review)
    except ImportError:
        pdf = None
    excel = build_excel_report(file_name, quality, sales, profit, review, clean)
    return pdf, excel


# ---------- sidebar ----------

with st.sidebar:
    ui.brand()
    st.write("")
    source = st.radio("What would you like to do?", MODES)
    mode = MODES.index(source)
    uploaded, photos = None, []
    if mode == 0:
        add_options = ["Files", "Folder"] if SHARED_MODE else ["Files", "Folder", "Big data"]
        how = st.segmented_control("How would you like to add your data?", add_options,
                                   default="Files", key="add_how")
        if SHARED_MODE:
            st.caption("Your files are analysed privately in this session and are not saved.")
        if how == "Folder":
            uploaded = st.file_uploader("Choose a folder: every CSV / Excel file inside is added",
                                        type=["csv", "xlsx", "xls"], accept_multiple_files="directory")
        elif how == "Big data":
            st.caption("For very large data (GBs): the files are read straight from this computer, "
                       "nothing is uploaded and there is no size limit.")
            if st.button("Choose folder on this computer", icon=":material/folder_open:", width="stretch"):
                picked = pick_folder()
                if picked:
                    st.session_state["folder_text"] = picked
                else:
                    st.toast("No folder chosen. You can also paste the folder path below.")
            st.text_input("Folder path", placeholder=r"e.g. C:\Sales\2024", key="folder_text",
                          help="Filled in automatically when you choose a folder. You can also paste a path.")
            if st.session_state.get("folder_text", "").strip():
                try:
                    found = list_data_files(st.session_state["folder_text"])
                    st.success(f"Found {len(found)} file(s): " + ", ".join(f.name for f in found[:5])
                               + (" ..." if len(found) > 5 else ""), icon=":material/folder_open:")
                except Exception as error:
                    st.error(str(error), icon=":material/folder_off:")
        else:
            uploaded = st.file_uploader("Upload your sales data (one or many files)", type=["csv", "xlsx", "xls"],
                                        accept_multiple_files=True)
    elif mode == 1:
        photos = st.file_uploader("Upload photos of your register pages", type=["jpg", "jpeg", "png", "webp"],
                                  accept_multiple_files=True)
        if st.button("Start over with new photos", icon=":material/restart_alt:", width="stretch"):
            for key in ("khata_rows", "khata_report", "khata_confirmed"):
                st.session_state.pop(key, None)
            st.rerun()
    st.markdown("---")
    ui.agents_panel(AGENTS)
    st.markdown("---")
    demo_mistake = st.toggle(":material/science: Demo mode: inject a mistake",
                             help="Adds a wrong number and a generic recommendation to show the Reviewer catching them.")


# ---------- Khata photos: read -> check -> confirm ----------

def khata_screen(photos):
    """Shows the photo-reading step. Returns CSV bytes once the user confirms the table."""
    if "khata_confirmed" in st.session_state:
        return st.session_state["khata_confirmed"]

    ui.hero("Read your khata", "Upload photos of your register. The AI reads them, you check, then we analyse.",
            ["English, Urdu & Roman Urdu", "pao, seer, darjan converted", "You approve every row"],
            eyebrow="Data Extraction Agent")
    left, right = st.columns(2)
    if left.button("Read my photos with AI", icon=":material/document_scanner:", type="primary",
                   width="stretch", disabled=not photos):
        with st.spinner(f"Data Extraction Agent is reading {len(photos)} page(s)..."):
            try:
                agent = DataExtractionAgent()
                rows, report = agent.read_photos([(p.getvalue(), p.type, p.name) for p in photos])
                st.session_state["khata_rows"], st.session_state["khata_report"] = rows, report
            except Exception as error:
                st.error(f"The AI couldn't read the photos ({type(error).__name__}). "
                         "Check your internet/API key, or try the sample khata.", icon=":material/error:")
    if right.button("Use a sample khata (works offline)", icon=":material/science:", width="stretch"):
        sample = DataExtractionAgent()._clean(pd.DataFrame(SAMPLE_KHATA))
        st.session_state["khata_rows"] = sample
        st.session_state["khata_report"] = {"pages": [{"page": 1, "file": "sample", "rows": len(sample),
                                                       "notes": "Sample register for the demo.",
                                                       "total_check": None}],
                                            "rows": len(sample), "duplicate_photos_skipped": 0,
                                            "low_confidence_rows": int((sample["confidence"] == "low").sum())}
    if not photos and "khata_rows" not in st.session_state:
        st.info("Upload one or more photos of your register in the sidebar, or try the sample khata.",
                icon=":material/photo_camera:")
        return None

    if photos and "khata_rows" not in st.session_state:
        cols = st.columns(min(len(photos), 4))
        for column, photo in zip(cols, photos):
            column.image(photo, caption=photo.name, width="stretch")
        return None

    rows, report = st.session_state["khata_rows"], st.session_state["khata_report"]
    c1, c2, c3 = st.columns(3)
    ui.kpi(c1, "file", "Rows read", f"{report['rows']}", f"from {len(report['pages'])} page(s)", "lavender")
    ui.kpi(c2, "alert", "Please check", f"{report['low_confidence_rows']}", "rows the AI wasn't sure about", "pink")
    ui.kpi(c3, "layers", "Duplicate photos", f"{report.get('duplicate_photos_skipped', 0)}", "skipped", "sky")
    for page in report["pages"]:
        check = page.get("total_check") or {}
        if check.get("match") is False:
            st.warning(f"Page {page['page']}: the total written on the page is {check['written']:,.0f}, "
                       f"but the rows add up to {check['calculated']:,.0f}. Please check the rows.",
                       icon=":material/warning:")
        elif check.get("match"):
            st.success(f"Page {page['page']}: written total {check['written']:,.0f} matches the rows.",
                       icon=":material/check_circle:")
        if page.get("notes"):
            st.caption(f"Page {page['page']} note from the AI: {page['notes']}")

    ui.section("Check and fix the table (click any cell to edit)", "list")
    st.caption("CHECK = the AI wasn't sure or the numbers don't add up · look = worth a quick look")
    view = rows[["check", "date", "product_original", "product", "quantity", "unit", "unit_price", "amount"]].copy()
    view["check"] = view["check"].replace({"⚠️": "CHECK", "👀": "look"})
    edited = st.data_editor(
        view, num_rows="dynamic", width="stretch", hide_index=True,
        column_config={
            "check": st.column_config.TextColumn("", disabled=True, width="small"),
            "date": "Date", "product_original": st.column_config.TextColumn("Written as", disabled=True),
            "product": "Product", "quantity": st.column_config.NumberColumn("Qty"),
            "unit": "Unit", "unit_price": st.column_config.NumberColumn("Rate"),
            "amount": st.column_config.NumberColumn("Amount"),
        })
    if st.button("Looks right, analyse my khata", icon=":material/check_circle:", type="primary"):
        st.session_state["khata_confirmed"] = to_sales_table(edited).to_csv(index=False).encode()
        st.rerun()
    return None


if mode == 2:
    startup_page.render()
    st.stop()

if mode == 1:
    khata_bytes = khata_screen(photos)
    if khata_bytes is None:
        st.stop()
    source, file_name = ("files", (("khata.csv", khata_bytes),)), "khata.csv"
elif mode == 0 and not SHARED_MODE and st.session_state.get("add_how") == "Big data" and st.session_state.get("folder_text", "").strip():
    folder = st.session_state["folder_text"]
    try:
        folder_files = list_data_files(folder)
    except Exception as error:
        st.error(f"Couldn't open that folder: {error}", icon=":material/folder_off:")
        st.stop()
    signature = tuple((str(f), f.stat().st_size, f.stat().st_mtime) for f in folder_files)
    source = ("folder", folder, signature)
    file_name = f"{len(folder_files)} files from {folder_files[0].parent.name or 'folder'}"
elif uploaded:
    source = ("files", tuple((f.name, f.getvalue()) for f in uploaded))
    file_name = uploaded[0].name if len(uploaded) == 1 else f"{len(uploaded)} files"
else:
    ui.welcome()
    st.stop()

with st.spinner("Your agents are analysing the data... (big data can take a minute)"):
    try:
        rows_loaded, load_notes, clean, mapping_info, quality, sales, profit, review, activity = run_analysis(
            source, demo_mistake)
    except Exception as error:
        st.error(f"Couldn't analyse this data ({type(error).__name__}): {error}", icon=":material/error:")
        st.stop()
recommendations = review["approved_recommendations"]

totals = sales.get("totals", {})
date_range = sales.get("date_range")
chips = [file_name, f"{rows_loaded:,} rows"]
if date_range:
    chips.append(f"{date_range['from']} to {date_range['to']}")
ui.hero("Business Overview", "Here's what your team of agents found in your data.", chips)
ui.ticker([name + " Agent" for _, name in AGENTS] + ["Verified numbers", "Grounded AI answers"])

tab_overview, tab_chat, tab_recs, tab_sales, tab_profit, tab_quality, tab_agents = st.tabs(
    [":material/space_dashboard: Overview", ":material/forum: Ask AI", ":material/auto_awesome: Actions",
     ":material/shopping_cart: Sales", ":material/payments: Profit", ":material/cleaning_services: Data",
     ":material/verified_user: Checks"])


# ---------- Overview ----------

with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    ui.kpi(c1, "wallet", "Total Sales", money(totals.get("total_sales", 0)), "all orders", "lavender")
    ui.kpi(c2, "receipt", "Orders", f"{totals.get('orders', 0):,}", f"{totals.get('units_sold', 0):,} units sold", "pink")
    ui.kpi(c3, "cart", "Avg Order Value", money(totals.get("average_order_value", 0)), "per order", "sky")
    growth = sales.get("yearly_growth_%")
    ui.kpi(c4, "trending", "Growth", f"{growth:+.1f}%" if growth is not None else "n/a",
           "first to last full year", "mint")

    st.write("")
    left, right = st.columns([3, 2])
    with left:
        monthly = sales["tables"].get("monthly_sales")
        if monthly is not None and len(monthly) >= 3:
            fig = px.area(monthly, x="order_date", y="sales", title="Monthly Sales")
            fig.update_traces(line=dict(width=3, shape="spline", color=ui.COLORS["lavender"]),
                              fillcolor="rgba(224,71,58,0.15)")
            fig.update_layout(xaxis_title="", yaxis_title="", height=380)
            st.plotly_chart(fig, width="stretch")
        elif monthly is not None and "order_date" in clean.columns:
            # short period (e.g. a few khata pages): show day by day instead
            daily = (clean.dropna(subset=["order_date"])
                     .groupby(clean["order_date"].dt.date)["sales"].sum().reset_index())
            daily.columns = ["day", "sales"]
            fig = px.bar(daily, x="day", y="sales", title="Daily Sales")
            fig.update_traces(marker_color=ui.COLORS["lavender"], marker_cornerradius=10)
            fig.update_layout(xaxis_title="", yaxis_title="", height=380)
            st.plotly_chart(fig, width="stretch")
    with right:
        ui.section("Key findings", "bulb")
        colors = ["lavender", "pink", "sky", "mint", "peach", "butter"]
        top_findings = sales["findings"][:3] + profit["findings"][:3]
        for number, text in enumerate(top_findings):
            ui.finding(text, colors[number % len(colors)])


# ---------- Ask AI (Supervisor) ----------

with tab_chat:
    supervisor = SupervisorAgent(clean, quality, sales, profit, review)
    chat_key = f"chat_{file_name}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = []
    history = st.session_state[chat_key]

    ui.section("Ask your data anything, in English or Roman Urdu", "bot")
    examples = ["Which products are losing money?", "Is mahine sab se zyada kya bika?",
                "How do discounts affect profit?", "What should I do to increase profit?"]
    clicked = None
    for column, example in zip(st.columns(len(examples)), examples):
        if column.button(example, width="stretch"):
            clicked = example

    question = st.chat_input("e.g. Which region makes the most profit?")
    question = question or clicked
    if question:
        with st.spinner("Supervisor is planning and asking the agents..."):
            history.append({"question": question, "result": supervisor.answer(question)})

    for turn in reversed(history):
        with st.chat_message("user", avatar=":material/person:"):
            st.write(turn["question"])
        result = turn["result"]
        with st.chat_message("assistant", avatar=":material/smart_toy:"):
            st.markdown(result["answer"])
            plan = " → ".join(step["name"].replace("_", " ") for step in result["plan"])
            st.caption(f"Plan ({result['planner']}): {plan} · Agents: {', '.join(result['agents_used'])}"
                       f" · Language: {result['language']}")
            if result["unverified_numbers"]:
                numbers = ", ".join(f"{n:,.0f}" for n in result["unverified_numbers"])
                st.warning(f"Grounding check: these numbers are not in your data, so don't rely on them: {numbers}",
                           icon=":material/gpp_maybe:")
            else:
                st.caption(":material/verified_user: Grounding check passed: every number in this answer "
                           "comes from your data.")
            with st.expander("See the exact facts the AI was given", icon=":material/data_object:"):
                st.code(json.dumps(result["facts"], indent=2, default=str)[:6000], language="json")


# ---------- Recommendations ----------

with tab_recs:
    high = sum(r["priority"] == "High" for r in recommendations)
    c1, c2, c3 = st.columns(3)
    ui.kpi(c1, "sparkles", "Recommendations", f"{len(recommendations)}", "each backed by your data", "lavender")
    ui.kpi(c2, "flame", "High Priority", f"{high}", "do these first", "pink")
    total_impact = sum(r["impact_value"] or 0 for r in recommendations if r["area"] in ("Pricing", "Products"))
    ui.kpi(c3, "coins", "Profit at Stake", money(total_impact), "from pricing & product fixes", "mint")
    st.write("")

    pdf_bytes, excel_bytes = make_reports(source, file_name, demo_mistake)
    base_name = file_name.rsplit(".", 1)[0].replace(" ", "_")
    d1, d2, _ = st.columns([1, 1, 2])
    if pdf_bytes:
        d1.download_button("Download PDF report", pdf_bytes, file_name=f"business_report_{base_name}.pdf",
                           mime="application/pdf", icon=":material/picture_as_pdf:", width="stretch")
    else:
        d1.info("For the PDF report run: pip install reportlab", icon=":material/info:")
    d2.download_button("Download Excel", excel_bytes, file_name=f"business_report_{base_name}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       icon=":material/table_view:", width="stretch")

    if review["failed"]:
        st.error(f"Reviewer Agent: {review['failed']} check(s) failed. See the 'Checks' tab.", icon=":material/gpp_bad:")
    else:
        st.success(f"Verified by the Reviewer Agent: {review['passed']} of {review['total']} checks passed, "
                   f"every number recalculated from your data.", icon=":material/verified_user:")
    if not recommendations:
        st.info("No recommendations yet: the data didn't show anything that clearly needs action.")
    for rec in recommendations:
        ui.recommendation(rec)
    for rec in review["rejected_recommendations"]:
        st.warning(f"Rejected by the Reviewer: '{rec['title']}' ({'; '.join(rec['rejection_reasons'])})",
                   icon=":material/block:")


# ---------- Sales ----------

with tab_sales:
    tables = sales["tables"]

    if {"region", "category", "sales"}.issubset(clean.columns):
        cube = clean.groupby(["region", "category"], as_index=False)["sales"].sum()
        st.plotly_chart(ui.bar3d(cube, "region", "category", "sales",
                                 "3D view: sales by region and category (drag to rotate)"), width="stretch")

    left, right = st.columns(2)
    if "top_products" in tables:
        top = tables["top_products"].sort_values("sales")
        top["label"] = top["product"].str.slice(0, 35)  # long names make charts messy
        fig = px.bar(top, x="sales", y="label", orientation="h", title="Top 10 Products",
                     hover_data={"product": True, "label": False})
        fig.update_traces(marker_color=ui.COLORS["lavender"], marker_cornerradius=8)
        fig.update_layout(yaxis_title="", xaxis_title="", height=440)
        left.plotly_chart(fig, width="stretch")

    if "sales_by_category" in tables:
        fig = px.pie(tables["sales_by_category"], names="category", values="sales",
                     title="Sales by Category", hole=0.6)
        fig.update_traces(textinfo="percent+label", marker=dict(line=dict(color="#07070F", width=3)))
        fig.update_layout(height=440, showlegend=False)
        right.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)
    if "sales_by_region" in tables:
        fig = px.bar(tables["sales_by_region"], x="region", y="sales", title="Sales by Region",
                     color="region")
        fig.update_traces(marker_cornerradius=10)
        fig.update_layout(xaxis_title="", yaxis_title="", showlegend=False, height=400)
        left.plotly_chart(fig, width="stretch")

    if "sales_by_sub_category" in tables:
        sub = tables["sales_by_sub_category"].sort_values("sales")
        fig = px.bar(sub, x="sales", y="sub_category", orientation="h", title="Sales by Sub-Category")
        fig.update_traces(marker_color=ui.COLORS["sky"], marker_cornerradius=8)
        fig.update_layout(yaxis_title="", xaxis_title="", height=400)
        right.plotly_chart(fig, width="stretch")

    if "bottom_products" in tables:
        ui.section("Lowest-selling products", "trending_down")
        st.dataframe(tables["bottom_products"], width="stretch", hide_index=True)

    if sales["skipped"]:
        st.info("Not possible with this data: " + "; ".join(sales["skipped"]), icon=":material/info:")


# ---------- Profit & Stock ----------

with tab_profit:
    ptables = profit["tables"]
    pt = profit.get("profit_totals")
    if pt:
        c1, c2, c3, c4 = st.columns(4)
        ui.kpi(c1, "coins", "Total Profit", money(pt["total_profit"]), "after all costs", "mint")
        ui.kpi(c2, "percent", "Profit Margin", f"{pt['profit_margin_%']}%", "profit ÷ sales", "lavender")
        ui.kpi(c3, "trending_down", "Loss-making Lines", f"{pt['loss_making_orders_%']}%",
               f"{pt['loss_making_orders']:,} order lines", "pink")
        ui.kpi(c4, "alert", "Losing Products", f"{profit.get('losing_products_count', 0):,}",
               "lose money overall", "peach")
        st.write("")

        left, right = st.columns(2)
        if "profit_by_sub_category" in ptables:
            sub = ptables["profit_by_sub_category"].sort_values("profit")
            sub["result"] = sub["profit"].apply(lambda p: "Profit" if p >= 0 else "Loss")
            fig = px.bar(sub, x="profit", y="sub_category", orientation="h", color="result",
                         title="Profit by Sub-Category",
                         color_discrete_map={"Profit": ui.COLORS["mint"], "Loss": ui.COLORS["pink"]})
            fig.update_traces(marker_cornerradius=8)
            fig.update_layout(yaxis_title="", xaxis_title="", height=460, showlegend=False)
            left.plotly_chart(fig, width="stretch")
        elif "profit_by_category" in ptables:
            fig = px.bar(ptables["profit_by_category"], x="category", y="profit", color="category",
                         title="Profit by Category")
            fig.update_traces(marker_cornerradius=10)
            fig.update_layout(xaxis_title="", yaxis_title="", showlegend=False, height=460)
            left.plotly_chart(fig, width="stretch")

        if "discount_impact" in ptables:
            disc = ptables["discount_impact"].copy()
            disc["result"] = disc["margin_%"].apply(lambda m: "Profit" if m >= 0 else "Loss")
            fig = px.bar(disc, x="discount_band", y="margin_%", color="result", text="margin_%",
                         title="Profit Margin by Discount Level",
                         color_discrete_map={"Profit": ui.COLORS["mint"], "Loss": ui.COLORS["pink"]})
            fig.update_traces(marker_cornerradius=10, texttemplate="%{text}%", textposition="outside")
            fig.update_layout(xaxis_title="", yaxis_title="Margin %", height=460, showlegend=False)
            right.plotly_chart(fig, width="stretch")

        left, right = st.columns(2)
        if "profit_by_region" in ptables:
            fig = px.bar(ptables["profit_by_region"], x="region", y="profit", color="region",
                         title="Profit by Region", hover_data=["margin_%"])
            fig.update_traces(marker_cornerradius=10)
            fig.update_layout(xaxis_title="", yaxis_title="", showlegend=False, height=380)
            left.plotly_chart(fig, width="stretch")
        with right:
            ui.section("Profit findings", "bulb")
            colors = ["mint", "lavender", "pink", "sky", "peach", "butter"]
            for number, text in enumerate(profit["findings"][:6]):
                ui.finding(text, colors[number % len(colors)])

        if len(ptables.get("losing_products", [])):
            ui.section("Products losing the most money", "alert")
            st.dataframe(ptables["losing_products"], width="stretch", hide_index=True)

    if "stock_levels" in ptables:
        ui.section("Stock levels", "package")
        for name, title in [("low_stock", "May run out within 2 weeks"),
                            ("overstock", "More than 6 months of stock"),
                            ("out_of_stock", "Out of stock")]:
            if len(ptables.get(name, [])):
                st.caption(title)
                st.dataframe(ptables[name], width="stretch", hide_index=True)
        st.caption("All products")
        st.dataframe(ptables["stock_levels"], width="stretch", hide_index=True)

    if profit["skipped"]:
        st.info("Not possible with this data: " + "; ".join(profit["skipped"]), icon=":material/info:")


# ---------- Data Quality ----------

with tab_quality:
    possible, not_possible = quality["possible_analyses"], quality["not_possible_analyses"]
    for load_note in load_notes:
        st.info(load_note, icon=":material/dataset:")
    c1, c2, c3, c4 = st.columns(4)
    ui.kpi(c1, "star", "Quality Score", f"{quality['quality_score']}/100", "higher is better", "butter")
    ui.kpi(c2, "database", "Clean Rows", f"{quality['rows_after_cleaning']:,}",
           f"{quality['duplicates_removed']} duplicates removed", "lavender")
    ui.kpi(c3, "check", "Analyses Possible", f"{len(possible)} of {len(possible) + len(not_possible)}",
           "based on your columns", "mint")
    ui.kpi(c4, "alert", "Warnings", f"{len(quality['warnings'])}", "things to double-check", "pink")

    left, right = st.columns(2)
    with left:
        ui.section("What we can analyse", "check")
        ui.pills(possible, "ok")
        if not_possible:
            ui.section("Not possible with this data", "x")
            ui.pills([f"{a} (needs {', '.join(m)})" for a, m in not_possible.items()], "no")
        ui.section("Changes made", "wand")
        for change in quality["changes"] or ["No changes needed"]:
            ui.note(change, "check")
    with right:
        ui.section("Warnings", "alert")
        for warning in quality["warnings"] or ["No warnings"]:
            ui.note(warning, "alert")
        ui.section("How we understood your columns", "layers")
        mapping_rows = [{"Your column": original, "Understood as": standard,
                         "Matched by": "AI (please check)" if original in mapping_info["by_ai"] else "Known name"}
                        for original, standard in mapping_info["mapping"].items()]
        st.dataframe(mapping_rows, width="stretch", hide_index=True)


# ---------- Agent Activity ----------

with tab_agents:
    c1, c2, c3, c4 = st.columns(4)
    ui.kpi(c1, "shield", "Trust Score", f"{review['trust_score']}%", "checks passed", "mint")
    ui.kpi(c2, "check", "Passed", f"{review['passed']}", "numbers confirmed", "lavender")
    ui.kpi(c3, "x", "Failed", f"{review['failed']}", "sent back / rejected", "pink")
    ui.kpi(c4, "alert", "Warnings", f"{review['warnings']}", "weak-data alerts", "butter")
    ui.section("What the Reviewer Agent checked", "shield")
    labels = {"pass": "PASS", "fail": "FAIL", "warn": "WARN"}
    st.dataframe([{"Result": labels[c["status"]], "Check": c["check"], "Detail": c["detail"]} for c in review["checks"]],
                 width="stretch", hide_index=True)
    ui.section("What each agent did, step by step", "bot")
    for entry in activity:
        ui.note(entry, "bot")