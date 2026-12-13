"""
Agent 4: Inventory & Profit Agent

Job: answer "Where is the money made and lost?" and "Is stock under control?"
  1. Total profit and profit margin
  2. Profit and margin by category, sub-category, region and product
  3. Loss-making products and sub-categories
  4. How discounts affect profit
  5. Inventory: low stock, overstock and slow movers (only if a stock column exists)

Rule: if the data has no cost/profit or no stock, the agent says so instead of guessing.
"""

import pandas as pd

from agents.base import BaseAgent

BREAKDOWNS = ["category", "sub_category", "region", "segment"]


class InventoryProfitAgent(BaseAgent):
    name = "Inventory & Profit Agent"
    role = "Analyses profit, margins, losses, discounts and stock levels"

    def run(self, df):
        report = {"findings": [], "skipped": [], "tables": {}}

        if {"profit", "sales"} <= set(df.columns):
            data = df[df["profit"].notna() & df["sales"].notna()]
            self.log(f"Analysing profit on {len(data):,} rows")
            self._profit_totals(data, report)
            self._profit_breakdowns(data, report)
            self._loss_makers(data, report)
            self._discount_impact(data, report)
        else:
            report["skipped"].append("Profit analysis (needs 'profit', or 'sales' plus cost columns)")
            self.log("No profit data, skipping profit analysis")

        if {"stock", "product"} <= set(df.columns):
            self._inventory(df, report)
        else:
            report["skipped"].append("Inventory analysis (needs a 'stock' column)")
            self.log("No stock column, skipping inventory analysis")

        self.log(f"Done. {len(report['findings'])} findings")
        return report

    # ---------- profit ----------

    def _profit_totals(self, df, report):
        sales, profit = float(df["sales"].sum()), float(df["profit"].sum())
        margin = profit / sales * 100 if sales else 0
        report["profit_totals"] = {
            "total_profit": round(profit, 2),
            "profit_margin_%": round(margin, 1),
            "loss_making_orders": int((df["profit"] < 0).sum()),
            "loss_making_orders_%": round((df["profit"] < 0).mean() * 100, 1),
        }
        report["findings"].append(
            f"Total profit is {profit:,.0f} on {sales:,.0f} of sales, a {margin:.1f}% profit margin.")
        report["findings"].append(
            f"{report['profit_totals']['loss_making_orders_%']}% of order lines "
            f"({report['profit_totals']['loss_making_orders']:,}) lost money.")
        self.log(f"Profit {profit:,.0f}, margin {margin:.1f}%")

    @staticmethod
    def _margin_table(df, column):
        table = df.groupby(column).agg(sales=("sales", "sum"), profit=("profit", "sum"))
        table["margin_%"] = (table["profit"] / table["sales"] * 100).round(1)
        return table.sort_values("profit", ascending=False)

    def _profit_breakdowns(self, df, report):
        for column in BREAKDOWNS:
            if column not in df.columns:
                continue
            table = self._margin_table(df, column)
            report["tables"][f"profit_by_{column}"] = table.reset_index()
            if 2 <= len(table) <= 30:
                best = table["margin_%"].idxmax()
                worst = table["margin_%"].idxmin()
                report["findings"].append(
                    f"By {column.replace('_', ' ')}: '{best}' has the best margin ({table.loc[best, 'margin_%']}%), "
                    f"'{worst}' the worst ({table.loc[worst, 'margin_%']}%).")
            self.log(f"Profit by {column}")

    def _loss_makers(self, df, report):
        if "sub_category" in df.columns:
            sub = self._margin_table(df, "sub_category")
            losing = sub[sub["profit"] < 0].sort_values("profit")
            report["tables"]["losing_sub_categories"] = losing.reset_index()
            if len(losing):
                names = ", ".join(f"'{n}' ({p:,.0f})" for n, p in losing["profit"].items())
                report["findings"].append(f"Sub-categories losing money overall: {names}.")

        if "product" in df.columns:
            products = self._margin_table(df, "product")
            losing = products[products["profit"] < 0].sort_values("profit")
            report["tables"]["top_profit_products"] = products.head(10).reset_index()
            report["tables"]["losing_products"] = losing.head(10).reset_index()
            report["losing_products_count"] = int(len(losing))
            if len(losing):
                worst = losing.index[0]
                report["findings"].append(
                    f"{len(losing)} of {len(products)} products lose money overall; the biggest loss is "
                    f"'{worst}' at {losing['profit'].iloc[0]:,.0f}.")
            self.log(f"Found {len(losing)} loss-making products")

    def _discount_impact(self, df, report):
        if "discount" not in df.columns:
            report["skipped"].append("Discount impact (no 'discount' column)")
            return
        data = df[df["discount"].notna()].copy()
        # Discounts may be stored as 0.2 or as 20; convert both to percent
        discount_pct = data["discount"] * 100 if data["discount"].max() <= 1 else data["discount"]
        bands = pd.cut(discount_pct, bins=[-0.1, 0, 10, 20, 30, 50, 100],
                       labels=["No discount", "1-10%", "11-20%", "21-30%", "31-50%", "Over 50%"])
        table = data.groupby(bands, observed=True).agg(
            orders=("sales", "size"), sales=("sales", "sum"), profit=("profit", "sum"))
        table["margin_%"] = (table["profit"] / table["sales"] * 100).round(1)
        table.index.name = "discount_band"
        report["tables"]["discount_impact"] = table.reset_index()

        losing_bands = table[table["margin_%"] < 0]
        if len(losing_bands):
            first = losing_bands.index[0]
            report["discount_break_even"] = str(first)
            report["findings"].append(
                f"Discounts of {first} and above lose money on average "
                f"(margin {losing_bands['margin_%'].iloc[0]}%), while undiscounted orders earn "
                f"{table['margin_%'].iloc[0]}%.")
        correlation = data["discount"].corr(data["profit"] / data["sales"].where(data["sales"] != 0))
        report["discount_margin_correlation"] = round(float(correlation), 2)
        self.log(f"Discount vs margin correlation: {correlation:.2f}")

    # ---------- inventory ----------

    def _inventory(self, df, report):
        agg = {"stock": "last"}
        if "quantity" in df.columns:
            agg["quantity"] = "sum"
        sort_col = "order_date" if "order_date" in df.columns else None
        data = df.sort_values(sort_col) if sort_col else df
        stock = data.groupby("product").agg(agg)

        if "quantity" in stock.columns and "order_date" in df.columns and df["order_date"].notna().any():
            days = max((df["order_date"].max() - df["order_date"].min()).days, 1)
            stock["daily_sales"] = stock["quantity"] / days
            stock["days_of_stock"] = (stock["stock"] / stock["daily_sales"].where(stock["daily_sales"] > 0)).round(0)
            low = stock[stock["days_of_stock"] < 14]
            high = stock[stock["days_of_stock"] > 180]
            report["tables"]["low_stock"] = low.sort_values("days_of_stock").reset_index()
            report["tables"]["overstock"] = high.sort_values("days_of_stock", ascending=False).reset_index()
            if len(low):
                report["findings"].append(
                    f"{len(low)} product(s) may run out within 2 weeks at the current sales rate.")
            if len(high):
                report["findings"].append(
                    f"{len(high)} product(s) have more than 6 months of stock (money tied up in slow movers).")
        else:
            out = stock[stock["stock"] <= 0]
            report["tables"]["out_of_stock"] = out.reset_index()
            if len(out):
                report["findings"].append(f"{len(out)} product(s) are out of stock.")

        report["tables"]["stock_levels"] = stock.reset_index()
        self.log(f"Checked stock for {len(stock)} products")