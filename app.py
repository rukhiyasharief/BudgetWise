
import sqlite3
import pandas as pd
import streamlit as st
from datetime import date

# Connect to SQLite database
conn = sqlite3.connect("budgetwise.db")
cursor = conn.cursor()

# Create expenses table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        category TEXT,
        amount REAL
    )
""")

# Create monthly income table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS monthly_income (
        year INTEGER,
        month INTEGER,
        amount REAL,
        PRIMARY KEY (year, month)
    )
""")

conn.commit()

# Application title
st.title("BudgetWise")
st.write("Welcome to your personal budget tracker!")

# Select month and year
selected_month = st.selectbox(
    "Select Month",
    list(range(1, 13)),
    index=date.today().month - 1
)

selected_year = st.number_input(
    "Select Year",
    min_value=2000,
    max_value=2100,
    value=date.today().year,
    step=1
)

# Load saved monthly income
cursor.execute(
    """
    SELECT amount FROM monthly_income
    WHERE year = ? AND month = ?
    """,
    (int(selected_year), selected_month)
)

saved_income = cursor.fetchone()
default_income = float(saved_income[0]) if saved_income else 0.0

income_key = f"income_{selected_year}_{selected_month}"

# Income input
income = st.number_input(
    "Enter your monthly income ($)",
    min_value=0.0,
    step=10.0,
    value=default_income,
    key=income_key
)

# Save monthly income
if st.button("Save Monthly Income"):
    cursor.execute(
        """
        INSERT INTO monthly_income (year, month, amount)
        VALUES (?, ?, ?)
        ON CONFLICT(year, month)
        DO UPDATE SET amount = excluded.amount
        """,
        (int(selected_year), selected_month, income)
    )
    conn.commit()
    st.success("Monthly income saved successfully!")

# Expense input
st.subheader("Add an Expense")

expense = st.number_input(
    "Enter your expense ($)",
    min_value=0.0,
    step=10.0
)

# Expense category
category = st.selectbox(
    "Select an expense category",
    ["Groceries", "Rent", "Transportation",
     "Shopping", "Other"]
)

# Expense date
expense_date = st.date_input(
    "Expense date",
    value=date.today()
)

# Add expense to database
if st.button("Add Expense"):
    if expense > 0:
        cursor.execute(
            """
            INSERT INTO expenses (date, category, amount)
            VALUES (?, ?, ?)
            """,
            (expense_date.isoformat(), category, expense)
        )
        conn.commit()
        st.success("Expense added successfully!")
    else:
        st.warning("Please enter an expense greater than $0.")

# Filter expenses by month and year
month_filter = f"{selected_year}-{selected_month:02d}"

cursor.execute(
    """
    SELECT id, date, category, amount
    FROM expenses
    WHERE date LIKE ?
    ORDER BY date DESC, id DESC
    """,
    (month_filter + "%",)
)

rows = cursor.fetchall()

# Convert database records to dictionaries
expenses = [
    {
        "ID": row[0],
        "Date": row[1],
        "Category": row[2],
        "Amount": row[3]
    }
    for row in rows
]

# Calculate totals
total_expenses = sum(item["Amount"] for item in expenses)
balance = income - total_expenses

# Financial dashboard
st.subheader("Financial Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Monthly Income", f"${income:,.2f}")

with col2:
    st.metric("Total Expenses", f"${total_expenses:,.2f}")

with col3:
    st.metric("Remaining Balance", f"${balance:,.2f}")

# Budget progress
st.subheader("Budget Progress")

if income > 0:
    percentage = total_expenses / income

    st.progress(min(percentage, 1.0))

    st.write(
        f"You have used {percentage * 100:.1f}% "
        "of your monthly income."
    )
else:
    st.info("Enter your income to see your budget progress.")

# Budget status
if income == 0 and total_expenses == 0:
    st.info("Enter your income and add expenses to get started.")
elif balance > 0:
    st.success("Great! You're within your budget.")
elif balance < 0:
    st.warning("You're spending more than your income.")
else:
    st.info("You've used your entire budget.")

# Expense history
st.subheader("Expense History")

if expenses:
    st.dataframe(
        expenses,
        use_container_width=True
    )

    # Select expense to delete
    delete_id = st.selectbox(
        "Select an expense ID to delete",
        [item["ID"] for item in expenses]
    )

    # Delete expense
    if st.button("Delete Expense"):
        cursor.execute(
            "DELETE FROM expenses WHERE id = ?",
            (delete_id,)
        )
        conn.commit()
        conn.close()
        st.rerun()

else:
    st.info("No expenses recorded for this month.")

# Spending chart
st.subheader("Spending by Category")

if expenses:
    df = pd.DataFrame(expenses)

    grouped = df.groupby("Category")["Amount"].sum()

    st.bar_chart(grouped)
else:
    st.info("Add an expense to see your spending chart.")

# Close database connection
conn.close()
