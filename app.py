import streamlit as st
import sqlite3
import pandas as pd
import datetime
import google.generativeai as genai
from dotenv import load_dotenv
import os

# ==========================================
# LOAD ENV VARIABLES
# ==========================================

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

# ==========================================
# DATABASE
# ==========================================

DB_NAME = "expenses.db"


def init_db():

    conn = sqlite3.connect(DB_NAME)

    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            date TEXT,

            description TEXT,

            amount REAL,

            category TEXT
        )
    """)

    conn.commit()

    conn.close()


def add_expense(date, description, amount, category):

    conn = sqlite3.connect(DB_NAME)

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO expenses
        (date, description, amount, category)

        VALUES (?, ?, ?, ?)
        """,
        (date, description, amount, category)
    )

    conn.commit()

    conn.close()


def load_data():

    conn = sqlite3.connect(DB_NAME)

    df = pd.read_sql_query(
        "SELECT * FROM expenses",
        conn
    )

    conn.close()

    return df


def delete_expense(expense_id):

    conn = sqlite3.connect(DB_NAME)

    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM expenses WHERE id=?",
        (expense_id,)
    )

    conn.commit()

    conn.close()


# ==========================================
# AUTO CATEGORY
# ==========================================

def auto_categorize(description):

    desc = description.lower()

    if any(word in desc for word in
           ['uber', 'bus', 'train', 'flight', 'petrol']):

        return "Transportation"

    elif any(word in desc for word in
             ['pizza', 'burger', 'coffee', 'food', 'restaurant']):

        return "Food & Dining"

    elif any(word in desc for word in
             ['rent', 'electricity', 'water']):

        return "Housing"

    elif any(word in desc for word in
             ['movie', 'spotify', 'netflix', 'game']):

        return "Entertainment"

    elif any(word in desc for word in
             ['amazon', 'grocery', 'walmart']):

        return "Groceries"

    else:

        return "Other"


# ==========================================
# GEMINI AI INSIGHTS
# ==========================================

def get_ai_insights(df):

    if df.empty:

        return "No expense data available."

    summary = (
        df.groupby("category")["amount"]
        .sum()
        .reset_index()
    )

    summary_text = ", ".join(
        [
            f"{row['category']}: ${row['amount']:.2f}"
            for _, row in summary.iterrows()
        ]
    )

    total_spent = df["amount"].sum()

    prompt = f"""

    You are a smart financial advisor.

    Total Spending: ${total_spent:.2f}

    Category Breakdown:
    {summary_text}

    Give:
    1. Biggest spending category
    2. Two saving tips
    3. Short motivational advice

    Keep response concise and practical.
    """

    try:

        genai.configure(api_key=API_KEY)

        model = genai.GenerativeModel(
            "gemini-1.5-flash"
        )

        response = model.generate_content(prompt)

        return response.text

    except Exception as e:

        return f"Error: {str(e)}"


# ==========================================
# MAIN APP
# ==========================================

def main():

    st.set_page_config(
        page_title="AI Expense Tracker",
        page_icon="💸",
        layout="wide"
    )

    init_db()

    st.title("💸 AI-Powered Expense Tracker")

    st.markdown(
        "Track expenses and get AI-based saving insights."
    )

    # ======================================
    # SIDEBAR
    # ======================================

    st.sidebar.header("➕ Add Expense")

    with st.sidebar.form("expense_form"):

        date = st.date_input(
            "Date",
            datetime.date.today()
        )

        description = st.text_input(
            "Description"
        )

        amount = st.number_input(
            "Amount",
            min_value=0.01,
            step=1.0
        )

        submitted = st.form_submit_button(
            "Add Expense"
        )

        if submitted:

            if description.strip() == "":

                st.warning(
                    "Please enter description."
                )

            else:

                category = auto_categorize(
                    description
                )

                add_expense(
                    str(date),
                    description,
                    amount,
                    category
                )

                st.success(
                    f"Expense added to {category}"
                )

                st.rerun()

    # ======================================
    # LOAD DATA
    # ======================================

    df = load_data()

    if not df.empty:

        total_spent = df["amount"].sum()

        top_category = (
            df.groupby("category")["amount"]
            .sum()
            .idxmax()
        )

        # ==================================
        # METRICS
        # ==================================

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Spent",
            f"${total_spent:.2f}"
        )

        col2.metric(
            "Top Category",
            top_category
        )

        col3.metric(
            "Transactions",
            len(df)
        )

        st.divider()

        # ==================================
        # CHART
        # ==================================

        st.subheader("📊 Spending by Category")

        chart_df = (
            df.groupby("category")["amount"]
            .sum()
            .reset_index()
        )

        chart_df.set_index(
            "category",
            inplace=True
        )

        st.bar_chart(chart_df)

        st.divider()

        # ==================================
        # DATAFRAME
        # ==================================

        st.subheader("📝 Expense Records")

        st.dataframe(
            df,
            use_container_width=True
        )

        st.divider()

        # ==================================
        # DELETE
        # ==================================

        st.subheader("🗑 Delete Expense")

        delete_id = st.number_input(
            "Enter Expense ID",
            min_value=1,
            step=1
        )

        if st.button("Delete Expense"):

            delete_expense(delete_id)

            st.success("Expense deleted.")

            st.rerun()

        st.divider()

        # ==================================
        # AI INSIGHTS
        # ==================================

        st.subheader("🤖 AI Financial Insights")

        if st.button(
            "Generate AI Insights",
            type="primary"
        ):

            with st.spinner(
                "Analyzing expenses..."
            ):

                insights = get_ai_insights(df)

                st.info(insights)

    else:

        st.info(
            "No expenses added yet."
        )


if __name__ == "__main__":

    main()