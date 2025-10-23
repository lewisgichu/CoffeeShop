# app.py
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from PIL import Image
import os

st.set_page_config(page_title="Maven Roasters — Sales Dashboard",
                   page_icon="☕",
                   layout="wide")

# ---------- Utility functions ----------
@st.cache_data
def load_data(path="data/maven_sales.xlsx"):
    df = pd.read_excel(path, parse_dates=["transaction_date"])
    # Ensure transaction_time is parsed to time/hour
    try:
        df["transaction_time"] = pd.to_datetime(df["transaction_time"], format="%H:%M:%S").dt.time
        df["transaction_hour"] = pd.to_datetime(df["transaction_time"].astype(str)).dt.hour
    except Exception:
        # fallback if times are already datetime-like
        df["transaction_hour"] = pd.to_datetime(df["transaction_time"]).dt.hour
    # compute total sale amount
    df["total_sales"] = df["unit_price"] * df["transaction_qty"]
    # ensure categorical columns
    df["store_location"] = df["store_location"].astype(str)
    df["product_category"] = df["product_category"].astype(str)
    return df

def add_bean_decor(fig, bean_path, x=0.98, y=0.98, sizex=0.12, sizey=0.12):
    # Add an image decoration (bean) to Plotly figure (top-right by default)
    if os.path.exists(bean_path):
        fig.update_layout(
            images=[
                dict(
                    source="data:image/png;base64," + bean_base64(bean_path),
                    xref="paper", yref="paper",
                    x=x, y=y, sizex=sizex, sizey=sizey,
                    xanchor="right", yanchor="top",
                    opacity=0.15,
                    layer="above"
                )
            ]
        )
    return fig

def bean_base64(path):
    # returns base64 of image to embed in plotly
    import base64
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()
    return encoded

# ---------- Load data ----------
DATA_PATH = "data/maven_sales.csv"
ASSETS = "assets"
COFFEE_MUG = os.path.join(ASSETS, "coffee_mug.png")
COFFEE_BEAN = os.path.join(ASSETS, "coffee_bean.png")

df = load_data(DATA_PATH)

# ---------- Sidebar (slide-navigation + filters) ----------
with st.sidebar:
    # top-left place mug in sidebar
    if os.path.exists(COFFEE_MUG):
        st.image(COFFEE_MUG, width=160)
    st.title("Maven Roasters")
    page = st.radio("Navigate", ["Overview", "Stores", "Products", "Transactions"], index=0)
    st.markdown("---")
    # Date range filter
    min_date = df["transaction_date"].min().date()
    max_date = df["transaction_date"].max().date()
    date_range = st.date_input("Date range", [min_date, max_date])
    # Stores multiselect
    stores = st.multiselect("Stores", options=sorted(df["store_location"].unique()), default=sorted(df["store_location"].unique()))
    # Product categories
    cats = st.multiselect("Product category", options=sorted(df["product_category"].unique()), default=sorted(df["product_category"].unique()))
    st.markdown("---")
    st.caption("Interactive filters update the charts in real time.")

# Apply filters
start_date, end_date = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
dff = df[(df["transaction_date"] >= start_date) & (df["transaction_date"] <= end_date)]
if stores:
    dff = dff[dff["store_location"].isin(stores)]
if cats:
    dff = dff[dff["product_category"].isin(cats)]

# ---------- Header ----------
col1, col2 = st.columns([1, 5])
with col1:
    if os.path.exists(COFFEE_MUG):
        st.image(COFFEE_MUG, width=120)
with col2:
    st.markdown("<h1 style='margin-bottom: 0.1rem;'>Maven Roasters — Sales Dashboard</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #6c6c6c; margin-top: 0;'>NYC — Lower Manhattan, Midtown & Uptown</p>", unsafe_allow_html=True)
st.markdown("---")

# ---------- Page views ----------
if page == "Overview":
    # KPIs
    total_revenue = dff["total_sales"].sum()
    total_transactions = dff["transaction_id"].nunique()
    avg_ticket = dff["total_sales"].sum() / max(total_transactions, 1)
    col1, col2, col3, col4 = st.columns([2,2,2,3])
    col1.metric("Total revenue", f"${total_revenue:,.2f}")
    col2.metric("Total transactions", f"{total_transactions:,}")
    col3.metric("Avg. ticket", f"${avg_ticket:,.2f}")
    col4.metric("Unique products", dff["product_detail"].nunique())

    st.markdown("### Revenue over time")
    ts = dff.groupby("transaction_date", as_index=False)["total_sales"].sum()
    fig_ts = px.line(ts, x="transaction_date", y="total_sales", labels={"transaction_date":"Date","total_sales":"Revenue"},
                     title="Daily Revenue")
    fig_ts.update_traces(mode="lines+markers")
    fig_ts = add_bean_decor(fig_ts, COFFEE_BEAN, x=0.97, y=0.97, sizex=0.18, sizey=0.18)
    st.plotly_chart(fig_ts, use_container_width=True)

    st.markdown("### Revenue share by product category")
    rev_cat = dff.groupby("product_category", as_index=False)["total_sales"].sum().sort_values("total_sales", ascending=False)
    fig_pc = px.pie(rev_cat, names="product_category", values="total_sales", title="Revenue by Category", hole=0.4)
    fig_pc = add_bean_decor(fig_pc, COFFEE_BEAN, x=0.03, y=0.97, sizex=0.18, sizey=0.18)
    st.plotly_chart(fig_pc, use_container_width=True)

elif page == "Stores":
    st.header("Store performance")
    # Sales by store
    rev_store = dff.groupby("store_location", as_index=False)["total_sales"].sum().sort_values("total_sales", ascending=False)
    fig_store = px.bar(rev_store, x="store_location", y="total_sales", text="total_sales",
                       labels={"store_location":"Store","total_sales":"Revenue"}, title="Revenue by Store")
    fig_store.update_traces(texttemplate='$%{text:.2s}', textposition='outside')
    fig_store.update_layout(uniformtext_minsize=8, uniformtext_mode='hide')
    fig_store = add_bean_decor(fig_store, COFFEE_BEAN, x=0.98, y=0.02, sizex=0.18, sizey=0.18)
    st.plotly_chart(fig_store, use_container_width=True)

    st.markdown("### Hourly sales heatmap")
    pivot = dff.pivot_table(index="transaction_hour", columns="store_location", values="total_sales", aggfunc="sum", fill_value=0)
    # convert to long for plotly
    heat_df = pivot.reset_index().melt(id_vars="transaction_hour", var_name="store", value_name="revenue")
    fig_heat = px.density_heatmap(heat_df, x="store", y="transaction_hour", z="revenue", nbinsy=24,
                                  labels={"transaction_hour":"Hour of day","revenue":"Revenue","store":"Store"},
                                  title="Revenue by hour & store")
    fig_heat = add_bean_decor(fig_heat, COFFEE_BEAN, x=0.98, y=0.98, sizex=0.18, sizey=0.18)
    st.plotly_chart(fig_heat, use_container_width=True)

elif page == "Products":
    st.header("Top products")
    top_prods = dff.groupby(["product_detail", "product_category"], as_index=False)["total_sales"].sum().sort_values("total_sales", ascending=False).head(15)
    fig_top = px.bar(top_prods, x="total_sales", y="product_detail", orientation="h",
                     labels={"total_sales":"Revenue", "product_detail":"Product"},
                     title="Top 15 Products by Revenue")
    fig_top = add_bean_decor(fig_top, COFFEE_BEAN, x=0.97, y=0.97, sizex=0.18, sizey=0.18)
    st.plotly_chart(fig_top, use_container_width=True)

    st.markdown("### Unit price distribution (products)")
    fig_price = px.box(dff, x="product_category", y="unit_price", title="Unit price by category")
    fig_price = add_bean_decor(fig_price, COFFEE_BEAN, x=0.02, y=0.02, sizex=0.18, sizey=0.18)
    st.plotly_chart(fig_price, use_container_width=True)

elif page == "Transactions":
    st.header("Transaction level analysis")
    st.markdown("### Recent transactions (sample)")
    st.dataframe(dff.sort_values("transaction_date", ascending=False).head(200)[["transaction_date","transaction_time","store_location","product_detail","transaction_qty","unit_price","total_sales"]])

    st.markdown("### Quantity distribution")
    q = dff["transaction_qty"].value_counts().sort_index()
    fig_qty = px.bar(x=q.index, y=q.values, labels={"x":"Quantity","y":"Count"}, title="Transaction quantity counts")
    fig_qty = add_bean_decor(fig_qty, COFFEE_BEAN, x=0.98, y=0.98, sizex=0.18, sizey=0.18)
    st.plotly_chart(fig_qty, use_container_width=True)

# Footer note
st.markdown("---")
st.markdown("Built for **Maven Roasters** · Locations: Lower Manhattan, Midtown, Uptown  · Data range: "
            f"{df['transaction_date'].min().date()} to {df['transaction_date'].max().date()}")
