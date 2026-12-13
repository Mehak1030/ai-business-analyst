# AI Business Analyst

**A multi-agent AI system that turns a business's sales data into verified insights and clear actions.**

Upload a CSV or Excel file, a whole folder of files, or even photos of a handwritten *khata*. A team of eight AI agents cleans the data, analyses sales and profit, recommends what to do, and double-checks every number before you see it.

Built for small shops, established companies and new founders, in English and Roman Urdu.

---

## Why this project

Most small businesses have the data but no analyst. General AI chatbots can describe data, but they may estimate numbers, give different answers each time, and need good prompts.

This project is different:

- **Numbers are calculated by code, not guessed by AI.** The agents compute every figure with pandas. The AI only plans the steps and explains the results.
- **Everything is verified.** A separate Reviewer Agent recalculates the key numbers (15 checks), and a grounding check flags any number in an AI answer that does not come from the data.
- **Same data, same answer.** Results are reproducible.
- **Built for real, messy data.** It handles duplicates, "Rs 1,200" stored as text, mixed date formats, outliers, and unusual column names.
- **Made for Pakistan.** It reads khata photos, converts *pao, seer, darjan* and Urdu digits, and answers in Roman Urdu.

---

## Features

| Area | What it does |
|---|---|
| **Data input** | One or many CSV / Excel files, a whole folder, or a large folder of company data read straight from disk (no upload, no size limit; tested with 2 million rows) |
| **Khata photos** | Reads handwritten register pages, converts local units, checks the page total, and lets the owner fix every row before analysis |
| **Data quality** | Cleans and scores the data (0 to 100) and says which analyses are possible with the available columns |
| **Sales analysis** | Totals, top and bottom products, the 80/20 split, sales by category, region, segment and city, monthly trend, seasonality and growth |
| **Profit and stock** | Profit and margin by category, region and sub-category; loss-making products; the effect of discount levels; low stock and overstock |
| **Recommendations** | Prioritised actions, each with evidence from the data, expected impact and how to measure it |
| **Reviewer** | Recalculates key numbers independently, rejects vague advice, and gives a trust score |
| **Ask AI** | Ask questions in English or Roman Urdu. The Supervisor plans which agents to use and answers only from verified facts |
| **Startup planner** | For a new business idea: break-even, payback time, worst / expected / best case, a 12-month cash projection, risks and a Go / Rethink verdict |
| **Reports** | Download a PDF report or an Excel workbook, both with charts |
| **Interface** | Light and dark mode, 3D charts, and an animated dashboard |
| **Demo mode** | Plants a wrong number and a generic recommendation on purpose, so you can watch the Reviewer catch them |

---

## The eight agents

| Agent | Role |
|---|---|
| **Supervisor** | Understands the question, plans which tools to use, writes the answer, and checks that every number is grounded |
| **Data Extraction** | Reads khata photos into a table (vision AI) |
| **Data Quality** | Cleans the data, fixes formats, flags outliers, and scores quality |
| **Sales Performance** | Sales totals, products, breakdowns and trends |
| **Inventory & Profit** | Profit, margins, discount impact and stock levels |
| **Recommendation** | Turns findings into prioritised, measurable actions |
| **Reviewer** | Independently recalculates numbers and approves or rejects recommendations |
| **Financial Planning** | Checks whether a new business idea makes money, and when |

### How they work together

```
Data (CSV / Excel / folder / khata photos)
        |
        v
Column Mapper  ->  Data Quality Agent  ->  clean data + quality score
                                              |
                       +----------------------+----------------------+
                       v                                             v
             Sales Performance Agent                      Inventory & Profit Agent
                       |                                             |
                       +------------------> Recommendation Agent <---+
                                                     |
                                                     v
                                     Reviewer Agent (independent checks)
                                                     |
                                                     v
                         Dashboard  ·  PDF / Excel reports  ·  Ask AI (Supervisor)
```

---

## Tech stack

- **Python 3.11+**
- **Streamlit** for the web dashboard
- **pandas / NumPy** for all calculations
- **Plotly** for the interactive and 3D charts
- **DeepSeek API** (through the OpenAI SDK) for planning, explanations and reading photos
- **ReportLab** and **matplotlib** for the PDF report and its charts
- **openpyxl** for the Excel workbook

---

## Setup (Windows)

1. **Install Python** from [python.org](https://www.python.org/downloads/) and tick **"Add Python to PATH"** during installation.

2. **Open the project folder** in VS Code and open a terminal (PowerShell).

3. **Create and activate a virtual environment:**
   ```
   python -m venv venv
   venv\Scripts\activate
   ```

4. **Install the packages:**
   ```
   pip install -r requirements.txt
   ```

5. **Add your API key.** Create a file named `.env` in the project folder containing:
   ```
   DEEPSEEK_API_KEY=your_key_here
   LLM_MODEL=deepseek-flash
   ```
   Never share this file or upload it anywhere. It is already listed in `.gitignore`.

6. **Run the app:**
   ```
   streamlit run app.py
   ```
   The dashboard opens in your browser at `http://localhost:8501`.

---

## How to use

1. In the sidebar, choose what you want to do:
   - **Analyse a CSV / Excel file**, then pick **Files**, **Folder** or **Big data**
   - **Analyse khata photos**: upload photos, check the table, then confirm
   - **Plan a new business**: enter your costs and expected customers
2. Explore the tabs: **Overview, Ask AI, Actions, Sales, Profit, Data, Checks**.
3. Download the **PDF** or **Excel** report from the **Actions** tab.
4. Use the **LIGHT / DARK** switch under the logo to change the theme.

**Works without internet too:** the analysis, reports, startup planner and sample khata all run offline. Only Ask AI, the startup advisor and reading real photos need the AI.

---

## Project structure

```
business-analyst/
├── app.py                    Main dashboard
├── requirements.txt          Python packages
├── .env                      API key (private, not shared)
├── .streamlit/config.toml    Theme colours and upload limit
├── make_test_data.py         Creates the messy test file
├── test_phase1.py            Tests the Data Quality Agent
├── test_phase2.py            Tests the Sales Performance Agent
├── agents/
│   ├── base.py               Shared agent base (activity log)
│   ├── supervisor.py         Plans, answers and grounds AI replies
│   ├── data_extraction.py    Reads khata photos
│   ├── data_quality.py       Cleans and scores data
│   ├── sales_performance.py  Sales analysis
│   ├── inventory_profit.py   Profit, discounts and stock
│   ├── recommendation.py     Prioritised actions
│   ├── reviewer.py           Independent verification
│   └── financial_planning.py Startup planner
├── core/
│   ├── llm.py                Connection to the AI model
│   ├── data_loader.py        Files, folders and large data
│   ├── column_mapper.py      Understands different column names
│   ├── report.py             PDF and Excel reports
│   ├── charts.py             Charts for the reports
│   ├── startup_page.py       Startup planner page
│   ├── ui.py                 Shared interface building blocks
│   └── fonts.py              Brand style, light/dark mode, 3D globe
└── data/                     Sample datasets
```

---

## Testing

- `superstore.csv` (Kaggle Superstore, 9,994 order lines, 2014 to 2017): all 15 Reviewer checks pass. Total sales are 2,297,200.86, which anyone can confirm with `=SUM()` on the Sales column in Excel.
- `messy_test_data.csv`: a file with planted problems (duplicates, text numbers, mixed dates, outliers) to show the Data Quality Agent at work.
- Large data: 2 million rows (335 MB) across several files, read from a folder and analysed with all checks passing.

---

## Limitations

- Expected impacts are estimates based on stated assumptions, not guaranteed results.
- Reading khata photos depends on photo quality, so the owner reviews every row before analysis.
- Very large data is limited by the computer's memory (RAM).
- Ask AI and photo reading need an internet connection and an API key.

---

## Future work

- **Anonymous benchmark network:** businesses compare their performance with similar businesses, without sharing private data.
- **Market research for startups:** local demand and competitor data to support the startup planner.
- Direct connections to point-of-sale and accounting software.
- A mobile app for shop owners.

---

## Team

- **Mehak Ali**
- **Abiha Naveed**
- **Ansa Bint E Zia**

**Supervisor:** Sir Talha Mehmood

BS Artificial Intelligence