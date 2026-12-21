from datetime import date
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "finance.db"
CHART_COLORS = ["#8870c5", "#42a99e", "#e6a26e", "#c77ba5", "#648fc8", "#a29b58", "#a87dca", "#55a9c4", "#d47e78"]
INCOME_COLOR = "#269c8c"
EXPENSE_COLOR = "#c46b88"
CATEGORIES = ["Salary", "Freelance", "Food", "Transport", "Housing", "Utilities", "Shopping", "Health", "Education", "Entertainment", "Other"]
CURRENCIES = {
    "INR": ("India · Indian rupee", "₹"),
    "USD": ("United States · US dollar", "$"),
    "JPY": ("Japan · Japanese yen", "¥"),
    "KRW": ("South Korea · won", "₩"),
    "CNY": ("China · yuan", "¥"),
    "EUR": ("Euro area · euro", "€"),
    "GBP": ("United Kingdom · pound", "£"),
    "CAD": ("Canada · Canadian dollar", "CA$"),
    "AUD": ("Australia · Australian dollar", "A$"),
    "SGD": ("Singapore · Singapore dollar", "S$"),
}

st.set_page_config(page_title="PocketPlan | Finance Dashboard", page_icon="💸", layout="wide")
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        description TEXT NOT NULL,
        amount REAL NOT NULL,
        kind TEXT NOT NULL CHECK(kind IN ('Income','Expense')),
        category TEXT NOT NULL,
        transaction_date TEXT NOT NULL
    )""")
    conn.execute("CREATE TABLE IF NOT EXISTS preferences (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    conn.execute("""CREATE TABLE IF NOT EXISTS budgets (
        month TEXT NOT NULL, category TEXT NOT NULL, amount REAL NOT NULL,
        PRIMARY KEY (month, category)
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS savings_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
        target REAL NOT NULL, saved REAL NOT NULL, deadline TEXT
    )""")
    return conn


def get_currency():
    with connect() as conn:
        row = conn.execute("SELECT value FROM preferences WHERE key = 'currency'").fetchone()
    return row[0] if row and row[0] in CURRENCIES else "INR"


def save_currency(code):
    with connect() as conn:
        conn.execute("INSERT OR REPLACE INTO preferences(key,value) VALUES('currency',?)", (code,))


def load_transactions():
    with connect() as conn:
        return pd.read_sql_query("SELECT * FROM transactions ORDER BY transaction_date DESC, id DESC", conn)


def add_samples():
    with connect() as conn:
        if conn.execute("SELECT 1 FROM preferences WHERE key = 'samples_initialized'").fetchone():
            return
        count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        if count == 0:
            rows = [
                ("Monthly salary", 4200, "Income", "Salary", "2026-12-01"),
                ("Weekend tutoring", 350, "Income", "Freelance", "2026-12-05"),
                ("Rent", 1450, "Expense", "Housing", "2026-12-02"),
                ("Groceries", 185.40, "Expense", "Food", "2026-12-04"),
                ("Bus pass", 62, "Expense", "Transport", "2026-12-06"),
                ("Electricity bill", 74.20, "Expense", "Utilities", "2026-12-08"),
                ("Books", 48.50, "Expense", "Education", "2026-12-11"),
                ("Dinner with friends", 56, "Expense", "Food", "2026-12-13"),
                ("Running shoes", 89, "Expense", "Shopping", "2026-12-15"),
            ]
            conn.executemany("INSERT INTO transactions(description,amount,kind,category,transaction_date) VALUES(?,?,?,?,?)", rows)
        conn.execute("INSERT INTO preferences(key,value) VALUES('samples_initialized','yes')")

add_samples()
with st.sidebar:
    st.header("Dashboard settings")
    codes = list(CURRENCIES)
    currency = st.selectbox("Preferred currency", codes, index=codes.index(get_currency()),
                            format_func=lambda code: f"{code} — {CURRENCIES[code][0]}")
    save_currency(currency)
    st.caption("Changes the display currency. Amounts are not converted.")

st.markdown("""<style>
.block-container {padding-top:2rem;max-width:1200px}
[data-testid="stMetric"] {border:1px solid rgba(137,112,197,.4);border-top:3px solid #8870c5;padding:20px;border-radius:18px}
.hero {background:linear-gradient(115deg,#42275f 0%,#655093 52%,#237a78 100%);padding:30px 34px;border-radius:22px;margin-bottom:22px;box-shadow:0 6px 20px rgba(87,60,125,.18)}
.hero h1 {color:white !important;margin:0;font-size:2.5rem;letter-spacing:-.04em}
.hero p {color:#f0e9ff !important;margin:8px 0 0}
</style>""", unsafe_allow_html=True)

symbol = CURRENCIES[currency][1]


def money(amount):
    decimals = 0 if currency in ("JPY", "KRW") else 2
    return f"{CURRENCIES[currency][1]}{amount:,.{decimals}f}"


st.markdown('<div class="hero"><h1>💸 PocketPlan</h1><p>Your personal finance overview · Income, spending and balance in one place.</p></div>', unsafe_allow_html=True)

df = load_transactions()
if df.empty:
    st.info("Add your first transaction from the sidebar to get started.")
df["transaction_date"] = pd.to_datetime(df["transaction_date"])
df["month"] = df["transaction_date"].dt.strftime("%Y-%m")

with st.sidebar:
    st.header("Add transaction")
    with st.form("add_transaction", clear_on_submit=True):
        description = st.text_input("Description", placeholder="e.g. Groceries")
        amount = st.number_input(f"Amount ({currency})", min_value=0.01, step=1.0, format="%.2f")
        kind = st.selectbox("Type", ["Expense", "Income"])
        category = st.selectbox("Category", CATEGORIES)
        transaction_date = st.date_input("Date", value=date.today())
        submitted = st.form_submit_button("Add transaction", use_container_width=True)
    if submitted:
        if not description.strip():
            st.error("Please enter a description.")
        else:
            with connect() as conn:
                conn.execute("INSERT INTO transactions(description,amount,kind,category,transaction_date) VALUES(?,?,?,?,?)", (description.strip(), amount, kind, category, transaction_date.isoformat()))
            st.success("Transaction added")
            st.rerun()
    st.divider()
    st.caption("Demo data is included on first launch. Replace it with fictional entries for screenshots.")

months = sorted(df["month"].unique(), reverse=True)
selected_month = st.selectbox("Month", ["All months"] + months)
view = df if selected_month == "All months" else df[df["month"] == selected_month]
income = view.loc[view.kind == "Income", "amount"].sum()
expenses = view.loc[view.kind == "Expense", "amount"].sum()
balance = income - expenses

c1, c2, c3, c4 = st.columns(4)
c1.metric("Income", money(income))
c2.metric("Expenses", money(expenses))
c3.metric("Net balance", money(balance))
if income > 0:
    c4.metric("Savings rate", f"{balance / income * 100:.1f}%")
else:
    c4.metric("Savings rate", "N/A")
    c4.caption("Requires income in this period.")
st.caption("Savings rate is the share of income left after expenses for the selected period.")
st.write("")

left, right = st.columns([1, 1])
with left:
    st.subheader("Spending by category")
    spending = view[view.kind == "Expense"].groupby("category", as_index=False)["amount"].sum()
    if spending.empty:
        st.info("No expenses for this period yet.")
    else:
        fig = px.pie(spending, values="amount", names="category", hole=0.62, color_discrete_sequence=CHART_COLORS)
        fig.update_traces(hovertemplate=f"%{{label}}: {symbol}%{{value:,.2f}}<extra></extra>")
        fig.update_layout(margin=dict(t=10,b=10,l=10,r=10), legend_title="", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Income vs expenses")
    comparison = pd.DataFrame({"Type": ["Income", "Expenses"], "Amount": [income, expenses]})
    fig = px.bar(comparison, x="Type", y="Amount", color="Type", color_discrete_map={"Income": INCOME_COLOR, "Expenses": EXPENSE_COLOR})
    fig.update_layout(showlegend=False, margin=dict(t=10,b=10,l=10,r=10), paper_bgcolor="rgba(0,0,0,0)", yaxis_title=f"Amount ({currency})")
    fig.update_traces(hovertemplate=f"%{{x}}: {symbol}%{{y:,.2f}}<extra></extra>")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Transactions")
category_filter = st.multiselect("Filter categories", CATEGORIES, default=[])
search = st.text_input("Search transactions", placeholder="Search by description")
table = view.copy()
if category_filter:
    table = table[table.category.isin(category_filter)]
if search.strip():
    table = table[table.description.str.contains(search.strip(), case=False, regex=False, na=False)]
table["Date"] = table["transaction_date"].dt.strftime("%b %d, %Y")
table["Amount"] = [("+" if row.kind == "Income" else "−") + money(row.amount) for row in table.itertuples()]
st.dataframe(table[["Date", "description", "kind", "category", "Amount"]].rename(columns={"description":"Description", "kind":"Type", "category":"Category"}), hide_index=True, use_container_width=True)

export = table[["transaction_date", "description", "kind", "category", "amount"]].copy()
export["transaction_date"] = export["transaction_date"].dt.strftime("%Y-%m-%d")
export["currency"] = currency
st.download_button("Download filtered transactions (CSV)", export.to_csv(index=False).encode("utf-8-sig"),
                   file_name="pocketplan-transactions.csv", mime="text/csv")

with st.expander("Edit a transaction"):
    records = {int(row.id): row for row in df.itertuples()}
    if not records:
        st.caption("Add a transaction to edit it.")
    else:
        selected_id = st.selectbox("Transaction to edit", list(records),
            format_func=lambda i: f"{records[i].description} · {records[i].transaction_date:%Y-%m-%d} · #{i}")
        record = records[selected_id]
        with st.form(f"edit_transaction_{selected_id}"):
            edit_description = st.text_input("Description", value=record.description)
            edit_amount = st.number_input(f"Amount ({currency})", min_value=0.01, value=float(record.amount))
            kinds = ["Expense", "Income"]
            edit_kind = st.selectbox("Type", kinds, index=kinds.index(record.kind))
            edit_category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(record.category))
            edit_date = st.date_input("Date", value=record.transaction_date.date())
            if st.form_submit_button("Save changes"):
                if not edit_description.strip():
                    st.error("Enter a description.")
                else:
                    with connect() as conn:
                        conn.execute("""UPDATE transactions SET description = ?, amount = ?, kind = ?,
                            category = ?, transaction_date = ? WHERE id = ?""",
                            (edit_description.strip(), edit_amount, edit_kind, edit_category,
                             edit_date.isoformat(), selected_id))
                    st.rerun()

st.divider()
st.subheader("Spending trends")
monthly = df.groupby(["month", "kind"], as_index=False)["amount"].sum()
if monthly.empty:
    st.info("Add transactions to see monthly trends.")
else:
    trend = px.line(monthly, x="month", y="amount", color="kind", markers=True,
                    color_discrete_map={"Income": INCOME_COLOR, "Expense": EXPENSE_COLOR},
                    labels={"month": "Month", "amount": f"Amount ({currency})", "kind": "Type"})
    st.caption("Monthly totals across all transactions.")
    st.plotly_chart(trend, use_container_width=True)
    rates = monthly.pivot(index="month", columns="kind", values="amount").fillna(0)
    if "Income" in rates:
        expense_totals = rates["Expense"] if "Expense" in rates else 0
        rates["Savings rate"] = ((rates["Income"] - expense_totals) / rates["Income"].where(rates["Income"] > 0) * 100).round(1)
        st.caption("Monthly savings rate (%)")
        st.dataframe(rates[["Savings rate"]].reset_index(), hide_index=True, use_container_width=True)

st.divider()
st.subheader("Monthly budgets")
budget_date = st.date_input("Budget month", value=date.today(), key="budget_month")
budget_month = budget_date.strftime("%Y-%m")
expense_categories = [c for c in CATEGORIES if c not in ("Salary", "Freelance")]
with st.form("set_budget"):
    budget_category = st.selectbox("Budget category", expense_categories)
    budget_amount = st.number_input(f"Monthly limit ({currency})", min_value=0.01, value=100.0, step=10.0)
    if st.form_submit_button("Save budget"):
        with connect() as conn:
            conn.execute("INSERT OR REPLACE INTO budgets(month,category,amount) VALUES(?,?,?)",
                         (budget_month, budget_category, budget_amount))
        st.rerun()
with connect() as conn:
    budgets = conn.execute("SELECT category, amount FROM budgets WHERE month = ? ORDER BY category",
                           (budget_month,)).fetchall()
if not budgets:
    st.caption("No budgets set for this month.")
for category_name, limit in budgets:
    spent = float(df.loc[(df.month == budget_month) & (df.kind == "Expense") &
                         (df.category == category_name), "amount"].sum())
    ratio = spent / limit
    st.write(f"**{category_name}** · {money(spent)} of {money(limit)}")
    st.progress(min(ratio, 1.0))
    if ratio > 1:
        st.warning(f"Over budget by {money(spent - limit)}")
    elif ratio >= 0.8:
        st.caption("Approaching your limit.")
    if st.button("Remove budget", key=f"remove_budget_{category_name}"):
        with connect() as conn:
            conn.execute("DELETE FROM budgets WHERE month = ? AND category = ?", (budget_month, category_name))
        st.rerun()

st.divider()
st.subheader("Savings goals")
with st.form("new_goal", clear_on_submit=True):
    goal_name = st.text_input("Goal name", placeholder="e.g. Laptop")
    target = st.number_input(f"Target ({currency})", min_value=0.01, value=1000.0)
    saved = st.number_input(f"Already saved ({currency})", min_value=0.0, value=0.0)
    deadline = st.date_input("Target date", value=date.today())
    if st.form_submit_button("Create goal"):
        if not goal_name.strip():
            st.error("Enter a goal name.")
        else:
            with connect() as conn:
                conn.execute("INSERT INTO savings_goals(name,target,saved,deadline) VALUES(?,?,?,?)",
                             (goal_name.strip(), target, saved, deadline.isoformat()))
            st.rerun()
with connect() as conn:
    goals = conn.execute("SELECT id,name,target,saved,deadline FROM savings_goals ORDER BY id").fetchall()
for goal_id, name, target, saved, deadline in goals:
    with st.expander(f"{name} · {money(saved)} / {money(target)}"):
        st.progress(min(saved / target, 1.0))
        st.caption(f"Target date · {deadline}")
        with st.form(f"update_goal_{goal_id}"):
            updated = st.number_input(f"Total saved ({currency})", min_value=0.0, value=float(saved),
                                      key=f"saved_{goal_id}")
            if st.form_submit_button("Update savings"):
                with connect() as conn:
                    conn.execute("UPDATE savings_goals SET saved = ? WHERE id = ?", (updated, goal_id))
                st.rerun()
        if st.button("Delete goal", key=f"delete_goal_{goal_id}"):
            with connect() as conn:
                conn.execute("DELETE FROM savings_goals WHERE id = ?", (goal_id,))
            st.rerun()

with st.expander("Remove a transaction"):
    options = {f"{row.description} · {row.transaction_date:%b %d} · {money(row.amount)} · #{row.id}": int(row.id) for row in df.itertuples()}
    choice = st.selectbox("Choose transaction", list(options))
    if st.button("Delete selected transaction", type="secondary", disabled=not options) and choice:
        with connect() as conn:
            conn.execute("DELETE FROM transactions WHERE id = ?", (options[choice],))
        st.rerun()
