"""
Agent 3: Sales Performance Agent

Job: answer "How are sales doing?" using only the business's own data.
  1. Overall totals (sales, orders, units, average order value)
  2. Best and worst products
  3. Sales by category, sub-category, region and segment
  4. Monthly trend, growth and seasonality
  5. Plain-language findings, each backed by a number from the data

Every analysis runs only if the needed columns exist; skipped ones are reported.
"""

import pandas as pd

from agents.base import BaseAgent

# Columns we can break sales down by (if they exist in the data)
BREAKDOWNS = ["category", "sub_category", "region", "segment", "city"]


class SalesPerformanceAgent(BaseAgent):
    name = "Sales Performance Agent"
    role = "Analyses sales, products, categories, regions and trends"

    def run(self, df, top_n=10):
        """
        df: clean DataFrame from the Data Quality Agent.
        Returns: report dict with numbers, tables (DataFrames) and findings.
        """
        report = {"findings": [], "skipped": [], "tables": {}}

        if "sales" not in df.columns:
            report["skipped"].append("All sales analysis (no 'sales' column)")
            self.log("No sales column, nothing to analyse")
            return report

        df = df[df["sales"].notna()]
        self.log(f"Analysing {len(df):,} sales rows")

        self._totals(df, report)
        self._products(df, report, top_n)
        self._breakdowns(df, report)
        self._trends(df, report)

        self.log(f"Done. {len(report['findings'])} findings")
        return report

    # ---------- analyses ----------

    def _totals(self, df, report):
        total_sales = float(df["sales"].sum())
        orders = int(df["order_id"].nunique()) if "order_id" in df.columns else len(df)
        totals = {
            "total_sales": round(total_sales, 2),
            "orders": orders,
            "average_order_value": round(total_sales / orders, 2) if orders else 0,
        }
        if "quantity" in df.columns:
            totals["units_sold"] = int(df["quantity"].sum())
        report["totals"] = totals
        self.log(f"Total sales {total_sales:,.0f} from {orders:,} orders")

    def _products(self, df, report, top_n):
        if "product" not in df.columns:
            report["skipped"].append("Product ranking (no 'product' column)")
            return

        agg = {"sales": "sum"}
        if "quantity" in df.columns:
            agg["quantity"] = "sum"
        products = df.groupby("product").agg(agg).sort_values("sales", ascending=False)
        products["share_%"] = (products["sales"] / products["sales"].sum() * 100).round(2)

        report["tables"]["top_products"] = products.head(top_n).reset_index()
        report["tables"]["bottom_products"] = products.tail(top_n).sort_values("sales").reset_index()

        best = products.index[0]
        report["findings"].append(
            f"Best-selling product is '{best}' with {products['sales'].iloc[0]:,.0f} in sales "
            f"({products['share_%'].iloc[0]}% of total).")

        # Concentration: how much do the top 20% of products bring in?
        top_20_count = max(1, round(len(products) * 0.2))
        top_20_share = products["share_%"].head(top_20_count).sum()
        report["product_concentration"] = {
            "products": len(products),
            "top_20_percent_products": top_20_count,
            "their_sales_share_%": round(float(top_20_share), 1),
        }
        report["findings"].append(
            f"The top {top_20_count} of {len(products)} products (20%) bring in {top_20_share:.1f}% of sales.")
        self.log(f"Ranked {len(products)} products")

    def _breakdowns(self, df, report):
        for column in BREAKDOWNS:
            if column not in df.columns:
                continue
            table = df.groupby(column)["sales"].sum().sort_values(ascending=False).to_frame()
            table["share_%"] = (table["sales"] / table["sales"].sum() * 100).round(2)
            report["tables"][f"sales_by_{column}"] = table.reset_index()

            if 2 <= len(table) <= 30:  # only describe readable breakdowns
                top, bottom = table.index[0], table.index[-1]
                report["findings"].append(
                    f"By {column.replace('_', ' ')}: '{top}' leads with {table['share_%'].iloc[0]}% of sales; "
                    f"'{bottom}' is lowest with {table['share_%'].iloc[-1]}%.")
            self.log(f"Broke sales down by {column}")

    def _trends(self, df, report):
        if "order_date" not in df.columns or not pd.api.types.is_datetime64_any_dtype(df["order_date"]):
            report["skipped"].append("Trends over time (no usable 'order_date' column)")
            return

        dated = df[df["order_date"].notna()]
        monthly = dated.set_index("order_date")["sales"].resample("MS").sum()
        report["tables"]["monthly_sales"] = monthly.rename("sales").reset_index()

        months = len(monthly)
        report["date_range"] = {
            "from": str(dated["order_date"].min().date()),
            "to": str(dated["order_date"].max().date()),
            "months": months,
        }
        if months < 3:
            report["findings"].append(f"Only {months} month(s) of data, too short to judge trends.")
            return

        best_month = monthly.idxmax()
        report["findings"].append(
            f"Best month was {best_month:%B %Y} with {monthly.max():,.0f} in sales.")

        # Year-over-year growth (only compares FULL years, so a half year doesn't look like a drop)
        yearly = dated.groupby(dated["order_date"].dt.year)["sales"].sum()
        counts = dated.groupby(dated["order_date"].dt.year)["order_date"].apply(lambda s: s.dt.month.nunique())
        full_years = yearly[counts == 12]
        if len(full_years) >= 2:
            first, last = full_years.index[0], full_years.index[-1]
            growth = (full_years.iloc[-1] - full_years.iloc[0]) / full_years.iloc[0] * 100
            report["yearly_growth_%"] = round(float(growth), 1)
            direction = "grew" if growth >= 0 else "fell"
            report["findings"].append(f"Sales {direction} {abs(growth):.1f}% from {first} to {last}.")
        report["tables"]["sales_by_year"] = yearly.rename("sales").reset_index()

        # Seasonality: average sales per calendar month (needs at least 2 years)
        if months >= 24:
            seasonal = monthly.groupby(monthly.index.month).mean()
            peak, low = seasonal.idxmax(), seasonal.idxmin()
            names = pd.Timestamp(2000, peak, 1).strftime("%B"), pd.Timestamp(2000, low, 1).strftime("%B")
            report["seasonality"] = {"peak_month": names[0], "low_month": names[1]}
            report["findings"].append(
                f"Seasonal pattern: {names[0]} is usually the strongest month and {names[1]} the weakest.")
        self.log(f"Analysed {months} months of trends")