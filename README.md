# InsightIQ – GenAI Business Analytics Assistant

**Ask. Analyze. Understand. Decide.**

InsightIQ is an AI-powered Business Analytics Assistant that combines Generative AI, SQL, Python, and interactive visualizations to help users explore business data using natural-language questions.

Instead of manually writing SQL queries, users can ask business questions in plain English. The application uses a Large Language Model (LLM) to generate SQL queries, executes them against a PostgreSQL database, and presents the results with relevant visualizations and AI-generated business insights.

## Key Features

- **Interactive Business Dashboard:** Displays key business performance indicators (KPIs).
- **AI-Powered Text-to-SQL:** Converts natural-language questions into SQL queries using Groq LLM.
- **Automated Query Execution:** Executes validated, read-only SQL queries on PostgreSQL.
- **Data Visualization:** Generates interactive charts using Plotly.
- **Business Insights:** Provides AI-generated explanations and data-driven recommendations.
- **Category Translation:** Displays product category names in English.
- **Data Exploration:** Allows users to explore business data through an interactive interface.

## Dashboard Overview

The dashboard includes:

- Total Revenue
- Total Orders
- Unique Customers
- Total Products
- Average Order Value (AOV)
- Average Review Score

### Business Performance Visualizations

- Monthly Revenue Trend
- Top 10 Product Categories by Revenue
- Order Status Distribution
- Payment Method Analysis

## GenAI Workflow

1. User enters a business question in natural language.
2. Groq LLM interprets the question and generates an SQL query.
3. The application validates the generated SQL.
4. The validated query executes against the PostgreSQL database.
5. Query results are retrieved using Python.
6. Plotly visualizes the results where applicable.
7. The LLM generates business insights based on the retrieved results.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development and data processing |
| SQL | Business data analysis |
| PostgreSQL | Relational database |
| SQLAlchemy | Database connectivity |
| Groq API | LLM integration |
| Streamlit | Interactive web application |
| Plotly | Interactive data visualizations |
| Pandas | Data manipulation |

## Dataset

**Olist Brazilian E-Commerce Public Dataset**

The project uses the Olist e-commerce dataset, containing information about customers, orders, products, payments, reviews, and order items.

The data is stored in a dedicated PostgreSQL schema named `insightiq`.

**Note:** Revenue values are represented in Brazilian Real (BRL). The dataset does not contain actual product cost data, so profit and profit-margin calculations are not included.

## Project Architecture

User Question → Streamlit Interface → Groq LLM → SQL Validation → PostgreSQL → Python → Plotly Visualization → AI Business Insights

## Application Configuration

The application uses Streamlit Secrets for secure credential management.

Configure the following secrets in Streamlit Community Cloud:

- `DATABASE_URL`
- `GROQ_API_KEY`

Never commit API keys, database passwords, or other credentials to GitHub.

## Live Application

[Open InsightIQ – Live Streamlit App](https://insightiq-sbgrgnpkifmjs2x3owznm5.streamlit.app)

## GitHub Repository

[View Source Code](https://github.com/Kunal12032004/InsightIQ)

## Project Objective

The objective of InsightIQ is to demonstrate how Generative AI can simplify business analytics by connecting natural-language interaction with SQL-based data retrieval, interactive dashboards, and AI-generated business insights.

**Built with Python, SQL, PostgreSQL, Groq, Plotly, and Streamlit.**
