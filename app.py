
import os
import re
import json
import glob
import pandas as pd
import streamlit as st
import plotly.express as px

from sqlalchemy import create_engine, text
from groq import Groq


# -------------------------------
# 1. APPLICATION CONFIGURATION
# -------------------------------

st.set_page_config(
    page_title="InsightIQ | Business Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("📊 InsightIQ")
st.caption("GenAI Business Analytics Assistant")
st.markdown("Ask. Analyze. Understand. Decide.")


# -------------------------------
# 2. DATABASE AND GROQ CONNECTION
# -------------------------------

DATABASE_URL = os.environ.get("DATABASE_URL")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

if not DATABASE_URL or not GROQ_API_KEY:
    st.error("Database or Groq credentials are missing.")
    st.stop()

db_url = DATABASE_URL.replace(
    "postgresql://",
    "postgresql+psycopg2://",
    1
)

engine = create_engine(db_url, pool_pre_ping=True)
client = Groq(api_key=GROQ_API_KEY)


# -------------------------------
# 3. LOAD DATABASE SCHEMA
# -------------------------------

schema_query = """
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'insightiq'
ORDER BY table_name, ordinal_position;
"""

with engine.connect() as connection:
    schema_df = pd.read_sql_query(
        text(schema_query), connection
    )

schema_context = schema_df.to_string(index=False)


# -------------------------------
# 4. LOAD ENGLISH TRANSLATIONS
# -------------------------------

translation_files = glob.glob(
    "/content/**/product_category_name_translation.csv",
    recursive=True
)

category_translation = {}

if translation_files:
    translation_df = pd.read_csv(translation_files[0])

    category_translation = dict(
        zip(
            translation_df["product_category_name"],
            translation_df["product_category_name_english"]
        )
    )


def format_category(category):
    if pd.isna(category):
        return category

    english = category_translation.get(category, category)
    clean = english.replace("_", " ").title()

    special_labels = {
        "Health Beauty": "Health & Beauty",
        "Watches Gifts": "Watches & Gifts",
        "Bed Bath Table": "Bed, Bath & Table"
    }

    return special_labels.get(clean, clean)


# -------------------------------
# 5. TEXT-TO-SQL
# -------------------------------

def insightiq_ask(question):

    system_prompt = f"""
You are InsightIQ, a PostgreSQL Text-to-SQL assistant.

DATABASE SCHEMA:
{schema_context}

RULES:
1. Generate exactly one SELECT query.
2. Use fully qualified table names with insightiq schema.
3. Use only the columns in the schema.
4. Revenue means SUM(insightiq.order_items.price).
5. Revenue currency is BRL.
6. Never generate data-modifying queries.
7. Return SQL only, without markdown.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ],
        temperature=0,
        max_completion_tokens=500
    )

    sql_query = response.choices[0].message.content.strip()
    sql_query = re.sub(r"```(?:sql)?", "", sql_query).strip()

    if not re.match(r"(?is)^SELECT\b", sql_query):
        raise ValueError("Only SELECT queries are allowed.")

    if ";" in sql_query.rstrip(";"):
        raise ValueError("Multiple SQL statements are not allowed.")

    if re.search(
        r"(?i)\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|GRANT|REVOKE)\b",
        sql_query
    ):
        raise ValueError("Unsafe SQL operation detected.")

    with engine.connect() as connection:
        with connection.begin():
            connection.execute(text("SET TRANSACTION READ ONLY"))
            connection.execute(
                text("SET LOCAL statement_timeout = '10000ms'")
            )

            result_df = pd.read_sql_query(
                text(sql_query), connection
            )

    return sql_query, result_df


# -------------------------------
# 6. AI BUSINESS INSIGHTS
# -------------------------------

def generate_business_insights(question, sql_query, result_df):

    result_data = result_df.to_dict(orient="records")

    prompt = f"""
You are InsightIQ, a professional Business Analytics Assistant.

QUESTION:
{question}

SQL:
{sql_query}

ACTUAL DATABASE RESULT:
{json.dumps(result_data, default=str)}

RULES:
1. Respond in professional English.
2. Explain the result clearly.
3. Give two practical recommendations.
4. Use only the supplied result.
5. Never invent statistics.
6. Revenue currency is BRL.
7. Never claim profitability or margins without cost data.
8. Mention data limitations.

FORMAT:
- Business Answer
- Key Insight
- Recommendations
- Data Limitations
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "You are an evidence-based business analyst."
            },
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,
        max_completion_tokens=500
    )

    return response.choices[0].message.content


# -------------------------------
# 7. CHAT INTERFACE
# -------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.text_input(
    "Ask a business question about your data..."
)

run_analysis = st.button("Analyze")

if run_analysis and question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        try:
            with st.spinner("Analyzing your business data..."):

                sql_query, result_df = insightiq_ask(question)

                display_df = result_df.copy()

                if "product_category_name" in display_df.columns:
                    display_df["product_category_name"] = (
                        display_df["product_category_name"]
                        .apply(format_category)
                    )

                insights = generate_business_insights(
                    question,
                    sql_query,
                    display_df
                )

            st.subheader("Generated SQL")

            with st.expander("View SQL Query"):
                st.code(sql_query, language="sql")

            st.subheader("Database Results")
            st.dataframe(display_df, use_container_width=True)

            st.subheader("AI Business Insights")
            st.markdown(insights)

            # Automatic chart for suitable results
            numeric_columns = display_df.select_dtypes(
                include="number"
            ).columns.tolist()

            if len(display_df) > 1 and numeric_columns:
                category_columns = display_df.select_dtypes(
                    include=["object", "category"]
                ).columns.tolist()

                if category_columns:
                    st.subheader("Data Visualization")

                    fig = px.bar(
                        display_df,
                        x=category_columns[0],
                        y=numeric_columns[0],
                        title="Business Data Analysis"
                    )

                    st.plotly_chart(
                        fig, use_container_width=True
                    )

            st.session_state.messages.append({
                "role": "assistant",
                "content": insights
            })

        except Exception as e:
            st.error(f"Analysis failed: {str(e)}")

st.divider()
st.caption(
    "InsightIQ | GenAI-powered Business Analytics | "
    "PostgreSQL • Groq • Python • Streamlit"
)
