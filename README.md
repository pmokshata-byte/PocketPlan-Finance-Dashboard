# PocketPlan

A personal finance dashboard built with Python and Streamlit. Track income and expenses, explore spending patterns, set monthly budgets, and monitor savings goals in one place.

## Features

- Add, edit, search, and delete transactions
- Filter by month and category
- View income, expenses, balance, and savings rates
- Explore category breakdowns and monthly trends with interactive charts
- Set monthly category budgets with progress bars and overspending warnings
- Create savings goals and update saved amounts
- Download filtered transactions as a CSV
- Choose a display currency and use Streamlit's light or dark theme

## Dashboard preview

Add a screenshot of the dashboard here after capturing it with fictional data. Save it as `docs/dashboard.png`, then replace this paragraph with:

```markdown
![PocketPlan dashboard](docs/dashboard.png)
```

## Run locally

Use Python 3.10 or newer. Open a terminal in this folder and run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

Open the local address printed in the terminal. Press Control+C to stop the app.

## How it works

Streamlit provides the interface, pandas aggregates transactions, Plotly draws the charts, and SQLite stores transactions, budgets, goals, and preferences locally.

The app starts with fictional sample transactions. Savings rate is calculated as (income minus expenses) divided by income. It is unavailable when income is zero.

Currency selection changes the displayed unit. It does not convert amounts using exchange rates.

## Project files

- `app.py` — dashboard and data storage
- `requirements.txt` — Python dependencies
- `.gitignore` — excludes local environments and the database from Git

## Privacy

The app creates `finance.db` locally. This file may contain personal data and is excluded from Git. Use fictional data for screenshots and public demos. The app has no login or encryption and is intended for local use.
