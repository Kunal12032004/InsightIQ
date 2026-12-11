
import re
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
from groq import Groq

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="InsightIQ | Business Analytics",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}
[data-testid="stMetric"] {
    background: #172554;
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("📊 InsightIQ")
st.caption("GenAI Business Analytics Assistant")
st.markdown("**Ask. Analyze. Understand. Decide.**")

# --------------------------------------------------
# 2. SECURE CONNECTION
# --------------------------------------------------

try:
    DATABASE_URL = st.secrets["DATABASE_URL"]
    GROQ_API_KEY = st.secrets["GROQ_API_KEY"]

    db_url = DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg2://",
        1
    )

    engine = create_engine(db_url, pool_pre_ping=True)
    client = Groq(api_key=GROQ_API_KEY)

except Exception:
    st.error(
        "Credentials missing. Add DATABASE_URL and "
        "GROQ_API_KEY in Streamlit Cloud → Manage app → Settings → Secrets."
    )
    st.stop()


# --------------------------------------------------
# 3. SAFE DATABASE QUERY FUNCTION
# --------------------------------------------------

def run_readonly_query(sql_query):

    sql_query = sql_query.strip().rstrip(";")

    if not re.match(r"^(SELECT|WITH)\b", sql_query, re.I):
        raise ValueError("Only SELECT queries are allowed.")

    if ";" in sql_query:
        raise ValueError("Multiple SQL statements are not allowed.")

    forbidden = re.compile(
        r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|"
        r"CREATE|GRANT|REVOKE|COPY|CALL|DO|"
        r"EXECUTE|SET|RESET)\b",
        re.I
    )

    if forbidden.search(sql_query):
        raise ValueError("Unsafe SQL operation detected.")

    if not re.search(r"\binsightiq\.", sql_query, re.I):
        raise ValueError("Query must use insightiq schema tables.")

    with engine.connect() as connection:
        with connection.begin():
            connection.execute(text("SET TRANSACTION READ ONLY"))
            connection.execute(
                text("SET LOCAL statement_timeout = '10s'")
            )
            result = pd.read_sql_query(
                text(sql_query),
                connection
            )

    return result


# --------------------------------------------------
# 4. LOAD DASHBOARD DATA
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_dashboard_data():

    kpi_query = """
    SELECT
        (SELECT COUNT(DISTINCT order_id)
         FROM insightiq.orders) AS total_orders,

        (SELECT COUNT(DISTINCT customer_unique_id)
         FROM insightiq.customers) AS total_customers,

        (SELECT COUNT(DISTINCT product_id)
         FROM insightiq.products) AS total_products,

        (SELECT ROUND(SUM(price)::numeric, 2)
         FROM insightiq.order_items) AS total_revenue,

        (SELECT ROUND(
            SUM(order_revenue)::numeric /
            NULLIF(COUNT(*), 0), 2
         )
         FROM (
            SELECT order_id, SUM(price) AS order_revenue
            FROM insightiq.order_items
            GROUP BY order_id
         ) AS order_totals) AS average_order_value,

        (SELECT ROUND(AVG(review_score)::numeric, 2)
         FROM insightiq.reviews) AS average_review_score
    """

    monthly_query = """
    SELECT
        DATE_TRUNC('month', o.order_purchase_timestamp) AS month,
        ROUND(SUM(i.price)::numeric, 2) AS revenue
    FROM insightiq.orders o
    JOIN insightiq.order_items i
        ON o.order_id = i.order_id
    GROUP BY 1
    ORDER BY 1
    """

    category_query = """
    SELECT
        p.product_category_name AS category,
        ROUND(SUM(i.price)::numeric, 2) AS revenue
    FROM insightiq.order_items i
    JOIN insightiq.products p
        ON i.product_id = p.product_id
    WHERE p.product_category_name IS NOT NULL
    GROUP BY 1
    ORDER BY revenue DESC
    LIMIT 10
    """

    status_query = """
    SELECT
        order_status,
        COUNT(*) AS total_orders
    FROM insightiq.orders
    GROUP BY 1
    ORDER BY 2 DESC
    """

    payment_query = """
    SELECT
        payment_type,
        ROUND(SUM(payment_value)::numeric, 2) AS payment_value
    FROM insightiq.payments
    GROUP BY 1
    ORDER BY 2 DESC
    """

    with engine.connect() as connection:
        kpis = pd.read_sql_query(text(kpi_query), connection)
        monthly = pd.read_sql_query(text(monthly_query), connection)
        categories = pd.read_sql_query(text(category_query), connection)
        statuses = pd.read_sql_query(text(status_query), connection)
        payments = pd.read_sql_query(text(payment_query), connection)

    return kpis, monthly, categories, statuses, payments


try:
    kpis, monthly, categories, statuses, payments = load_dashboard_data()
except Exception as e:
    st.error(f"Dashboard data could not be loaded: {e}")
    st.stop()


# --------------------------------------------------
# 5. CATEGORY ENGLISH TRANSLATIONS
# --------------------------------------------------

translation_file = "product_category_name_translation.csv"

try:
    translations = pd.read_csv(translation_file)
    translations.columns = translations.columns.str.strip()

    translation_map = dict(zip(
        translations["product_category_name"],
        translations["product_category_name_english"]
    ))

    categories["category"] = (
        categories["category"]
        .map(translation_map)
        .fillna(categories["category"])
        .str.replace("_", " ")
        .str.title()
    )

except Exception:
    categories["category"] = (
        categories["category"]
        .str.replace("_", " ")
        .str.title()
    )

    st.info(
        "For fully translated product categories, upload "
        "product_category_name_translation.csv alongside app.py."
    )


# --------------------------------------------------
# 6. KPI CARDS
# --------------------------------------------------

st.divider()
st.subheader("Business Overview")

k = kpis.iloc[0]

c1, c2, c3 = st.columns(3)

c1.metric("Total Revenue", f"R$ {k['total_revenue']:,.2f}")
c2.metric("Total Orders", f"{int(k['total_orders']):,}")
c3.metric("Unique Customers", f"{int(k['total_customers']):,}")

c4, c5, c6 = st.columns(3)

c4.metric("Total Products", f"{int(k['total_products']):,}")
c5.metric("Average Order Value", f"R$ {k['average_order_value']:,.2f}")
c6.metric("Average Review Score", f"{k['average_review_score']:.2f}/5")


# --------------------------------------------------
# 7. DASHBOARD CHARTS
# --------------------------------------------------

st.divider()
st.subheader("Business Performance Dashboard")

left, right = st.columns(2)

with left:
    fig = px.line(
        monthly,
        x="month",
        y="revenue",
        markers=True,
        title="Monthly Revenue Trend",
        labels={
            "month": "Month",
            "revenue": "Revenue (BRL)"
        }
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        categories,
        x="revenue",
        y="category",
        orientation="h",
        title="Top 10 Product Categories",
        labels={
            "category": "Product Category",
            "revenue": "Revenue (BRL)"
        }
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)

with left:
    fig = px.pie(
        statuses,
        names="order_status",
        values="total_orders",
        title="Order Status Distribution",
        hole=0.45
    )
    fig.update_layout(
        legend_title_text="Order Status"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        payments,
        x="payment_type",
        y="payment_value",
        title="Revenue by Payment Method",
        labels={
            "payment_type": "Payment Method",
            "payment_value": "Payment Value (BRL)"
        }
    )
    st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------
# 8. DATA EXPLORER
# --------------------------------------------------

st.divider()
st.subheader("Explore Business Data")

data_option = st.selectbox(
    "Choose a dataset",
    [
        "Monthly Revenue",
        "Product Categories",
        "Order Status",
        "Payment Methods"
    ]
)

data_options = {
    "Monthly Revenue": monthly,
    "Product Categories": categories,
    "Order Status": statuses,
    "Payment Methods": payments
}

st.dataframe(
    data_options[data_option],
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# 9. TEXT-TO-SQL WITH GROQ
# --------------------------------------------------

st.divider()
st.subheader("🤖 Ask InsightIQ")
st.write("Ask a business question in natural language.")

question = st.text_input(
    "Your business question",
    placeholder="Which product category generates the highest revenue?"
)

if st.button("Analyze", type="primary"):

    if not question.strip():
        st.warning("Please enter a business question.")

    else:
        schema_query = """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'insightiq'
        ORDER BY table_name, ordinal_position
        """

        with engine.connect() as connection:
            schema_df = pd.read_sql_query(
                text(schema_query),
                connection
            )

        schema_context = schema_df.to_string(index=False)

        system_prompt = f"""
        You are InsightIQ, a PostgreSQL Text-to-SQL assistant.

        Database schema:
        {schema_context}

        Rules:
        1. Generate exactly one PostgreSQL SELECT query.
        2. Use only tables from insightiq schema.
        3. Always fully qualify tables with insightiq.
        4. Never generate INSERT, UPDATE, DELETE, DROP or DDL.
        5. Revenue means SUM(order_items.price), excluding freight.
        6. Currency is Brazilian Real (BRL), not INR.
        7. Average order value must be calculated per distinct order.
        8. Return SQL only, without Markdown.
        """

        try:
            with st.spinner("Generating SQL..."):
                response = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": question}
                    ],
                    temperature=0.1,
                    max_completion_tokens=700
                )

                sql_query = response.choices[0].message.content.strip()

                sql_query = re.sub(
                    r"^```(?:sql)?|```$",
                    "",
                    sql_query,
                    flags=re.I
                ).strip()

            st.subheader("Generated SQL")

            with st.expander("View SQL Query", expanded=True):
                st.code(sql_query, language="sql")

            with st.spinner("Executing database query..."):
                result_df = run_readonly_query(sql_query)

            st.subheader("Database Results")
            st.dataframe(
                result_df,
                use_container_width=True,
                hide_index=True
            )

            if not result_df.empty:
                st.subheader("📈 Result Visualization")

                numeric_columns = result_df.select_dtypes(
                    include="number"
                ).columns.tolist()

                if numeric_columns:
                    label_columns = [
                        c for c in result_df.columns
                        if c not in numeric_columns
                    ]

                    if label_columns:
                        fig = px.bar(
                            result_df,
                            x=label_columns[0],
                            y=numeric_columns[0],
                            title="Business Query Result"
                        )
                        st.plotly_chart(
                            fig,
                            use_container_width=True
                        )

                st.subheader("💡 AI Business Insights")

                insight_prompt = f"""
                Explain these query results for a business manager.

                User question: {question}

                SQL results:
                {result_df.head(30).to_string(index=False)}

                Rules:
                - Use only the supplied results.
                - Do not invent numbers or facts.
                - Give a short business interpretation.
                - Give practical recommendations.
                - Clearly mention BRL where relevant.
                """

                insight_response = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[
                        {
                            "role": "user",
                            "content": insight_prompt
                        }
                    ],
                    temperature=0.3,
                    max_completion_tokens=500
                )

                st.markdown(
                    insight_response.choices[0].message.content
                )

            else:
                st.info("The query returned no records.")

        except Exception as e:
            st.error(f"Analysis failed: {e}")


# --------------------------------------------------
# 10. FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "InsightIQ | GenAI-Powered Business Analytics | "
    "Python • PostgreSQL • Groq • Plotly • Streamlit"
)
