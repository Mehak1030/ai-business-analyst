"""
Report charts: the same graphs as the dashboard, drawn as PNG images with matplotlib
so they can go inside the PDF report and the Excel workbook.

Needs:  pip install matplotlib
"""

import io

import matplotlib

matplotlib.use("Agg")  # draw to images, no window
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

RED, RED_DARK, INK, MUTED, SAND, LINE = "#C0392B", "#922B21", "#0A0A0A", "#6B6B6B", "#C9A27E", "#DDD8CF"
PALETTE = [RED, INK, SAND, RED_DARK, "#8A8A8A", "#5A5A5A"]


def _short(value, _=None):
    for limit, suffix in [(1e9, "B"), (1e6, "M"), (1e3, "K")]:
        if abs(value) >= limit:
            return f"{value / limit:.1f}{suffix}"
    return f"{value:.0f}"


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=10)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(LINE)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="both", color=LINE, linewidth=0.6, alpha=0.6)
    ax.set_axisbelow(True)


def _png(fig):
    buffer = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buffer, format="png", dpi=150, facecolor="white")
    plt.close(fig)
    return buffer.getvalue()


def make_charts(sales, profit):
    """Returns a list of (title, png_bytes) for every chart the data allows."""
    tables, ptables = sales.get("tables", {}), profit.get("tables", {})
    charts = []

    monthly = tables.get("monthly_sales")
    if monthly is not None and len(monthly) >= 3:
        fig, ax = plt.subplots(figsize=(7, 3.2))
        dates = pd.to_datetime(monthly["order_date"])
        ax.fill_between(dates, monthly["sales"], color=RED, alpha=0.15)
        ax.plot(dates, monthly["sales"], color=RED, linewidth=2)
        ax.yaxis.set_major_formatter(FuncFormatter(_short))
        _style(ax, "Monthly sales")
        charts.append(("Monthly sales", _png(fig)))

    if "top_products" in tables and len(tables["top_products"]):
        top = tables["top_products"].sort_values("sales")
        fig, ax = plt.subplots(figsize=(7, 3.6))
        ax.barh(top["product"].astype(str).str.slice(0, 38), top["sales"], color=RED)
        ax.xaxis.set_major_formatter(FuncFormatter(_short))
        _style(ax, "Top 10 products")
        ax.grid(axis="y", visible=False)
        charts.append(("Top 10 products", _png(fig)))

    if "sales_by_category" in tables and len(tables["sales_by_category"]):
        data = tables["sales_by_category"]
        fig, ax = plt.subplots(figsize=(4.2, 3.4))
        ax.pie(data["sales"], labels=data["category"], autopct="%1.0f%%", startangle=90,
               colors=PALETTE[:len(data)], wedgeprops=dict(width=0.42, edgecolor="white"),
               textprops=dict(color=INK, fontsize=8), pctdistance=0.78)
        ax.set_title("Sales by category", loc="left", fontsize=12, fontweight="bold", color=INK)
        charts.append(("Sales by category", _png(fig)))

    if "sales_by_region" in tables and len(tables["sales_by_region"]):
        data = tables["sales_by_region"]
        fig, ax = plt.subplots(figsize=(4.2, 3.4))
        ax.bar(data["region"].astype(str), data["sales"], color=PALETTE[:len(data)])
        ax.yaxis.set_major_formatter(FuncFormatter(_short))
        _style(ax, "Sales by region")
        ax.grid(axis="x", visible=False)
        charts.append(("Sales by region", _png(fig)))

    if "profit_by_sub_category" in ptables and len(ptables["profit_by_sub_category"]):
        data = ptables["profit_by_sub_category"].sort_values("profit")
        fig, ax = plt.subplots(figsize=(7, 4.2))
        ax.barh(data["sub_category"].astype(str), data["profit"],
                color=[INK if p >= 0 else RED for p in data["profit"]])
        ax.axvline(0, color=MUTED, linewidth=0.8)
        ax.xaxis.set_major_formatter(FuncFormatter(_short))
        _style(ax, "Profit by sub-category (red = loss)")
        ax.grid(axis="y", visible=False)
        charts.append(("Profit by sub-category", _png(fig)))

    if "discount_impact" in ptables and len(ptables["discount_impact"]):
        data = ptables["discount_impact"]
        fig, ax = plt.subplots(figsize=(4.2, 3.4))
        bars = ax.bar(data["discount_band"].astype(str), data["margin_%"],
                      color=[INK if m >= 0 else RED for m in data["margin_%"]])
        ax.bar_label(bars, labels=[f"{m:.1f}%" for m in data["margin_%"]], fontsize=7, color=INK, padding=2)
        ax.axhline(0, color=MUTED, linewidth=0.8)
        _style(ax, "Profit margin by discount")
        ax.grid(axis="x", visible=False)
        ax.tick_params(axis="x", rotation=30)
        charts.append(("Profit margin by discount", _png(fig)))

    if "profit_by_region" in ptables and len(ptables["profit_by_region"]):
        data = ptables["profit_by_region"]
        fig, ax = plt.subplots(figsize=(4.2, 3.4))
        ax.bar(data["region"].astype(str), data["profit"],
               color=[INK if p >= 0 else RED for p in data["profit"]])
        ax.yaxis.set_major_formatter(FuncFormatter(_short))
        _style(ax, "Profit by region")
        ax.grid(axis="x", visible=False)
        charts.append(("Profit by region", _png(fig)))

    return charts