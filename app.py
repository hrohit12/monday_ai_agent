import streamlit as st
import os
import pandas as pd
from dotenv import load_dotenv

from monday_api import fetch_board_items
from data_cleaning import json_to_dataframe, normalize_dataframe
from analysis import calculate_pipeline_summary, sector_performance, revenue_summary
from agent import interpret_query

# Load environment variables
load_dotenv()

DEALS_BOARD_ID = os.getenv("DEALS_BOARD_ID")
WORK_ORDERS_BOARD_ID = os.getenv("WORK_ORDERS_BOARD_ID")

st.set_page_config(page_title="Monday.com BI Agent", layout="wide")

st.title("📊 Monday.com BI Agent")
st.markdown("Ask natural language questions about your Monday.com boards! Every query fetches **live data**.")

query = st.text_input("What would you like to know?", placeholder="e.g., What is our pipeline summary for Q1?")

if st.button("Analyze") and query:
    st.subheader("Execution Trace")
    trace_box = st.empty()
    logs = []
    
    def add_log(msg):
        logs.append(f"- {msg}")
        trace_box.markdown("\n".join(logs))

    add_log("Interpreting founder query...")
    with st.spinner("Interpreting founder query..."):
        interpretation = interpret_query(query)
        
    if "clarification_needed" in interpretation and interpretation.get("clarification_needed"):
        st.warning("I couldn't quite understand that. Could you please clarify your request? (Try asking about pipeline, revenue, or sector performance)")
        st.stop()
    elif "error" in interpretation:
        st.error(f"Error interpreting query: {interpretation['error']}")
        st.stop()
        
    intents = interpretation.get("intents", [])
    if isinstance(intents, str):
        intents = [intents]
        
    sector = interpretation.get("sector")
    time_period = interpretation.get("time_period")
    
    with st.expander("🤖 AI Interpretation", expanded=False):
        st.write(f"**Intents:** `{', '.join(intents)}`")
        if sector: st.write(f"**Sector:** `{sector}`")
        if time_period: st.write(f"**Time Period:** `{time_period}`")

    df_deals = None
    df_work_orders = None

    try:
        if not DEALS_BOARD_ID or not WORK_ORDERS_BOARD_ID:
            st.error("Missing Board IDs from .env")
            st.stop()
            
        needs_deals = "pipeline" in intents or "sector_performance" in intents
        needs_work_orders = "revenue" in intents
        
        if needs_deals:
            add_log("Calling Deals board API...")
            with st.spinner("Calling Deals board API..."):
                raw_data = fetch_board_items(DEALS_BOARD_ID)
                
            add_log("Normalizing Deals data...")
            with st.spinner("Normalizing Deals data..."):
                df_deals = normalize_dataframe(json_to_dataframe(raw_data))
                
        if needs_work_orders:
            add_log("Calling Work Orders board API...")
            with st.spinner("Calling Work Orders board API..."):
                raw_wo = fetch_board_items(WORK_ORDERS_BOARD_ID)
                
            add_log("Normalizing Work Orders data...")
            with st.spinner("Normalizing Work Orders data..."):
                df_work_orders = normalize_dataframe(json_to_dataframe(raw_wo))
            
        add_log("Running business analysis...")
        
    except Exception as e:
        st.warning(f"We encountered an issue fetching or processing the data: {e}")
        st.stop()

    st.subheader("📈 Results")
            
    if "pipeline" in intents and df_deals is not None:
        st.markdown("### Pipeline Summary")
        summary = calculate_pipeline_summary(df_deals)
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Deals", summary.get("total_deals", 0))
        col2.metric("Total Value", f"${summary.get('total_value', 0):,.2f}")
        col3.metric("Weighted Pipeline", f"${summary.get('weighted_pipeline', 0):,.2f}")
        
        if summary.get("data_quality_notes"):
            for note in summary["data_quality_notes"]: st.warning(note)
        st.write("---")
        
    if "revenue" in intents and df_work_orders is not None:
        st.markdown("### Revenue Summary")
        summary = revenue_summary(df_work_orders)
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Amount", f"${summary.get('total_amount', 0):,.2f}")
        col2.metric("Total Billed", f"${summary.get('total_billed', 0):,.2f}")
        col3.metric("Outstanding", f"${summary.get('outstanding', 0):,.2f}")
        st.metric("Total Collected", f"${summary.get('total_collected', 0):,.2f}")
        
        if summary.get("data_quality_notes"):
            for note in summary["data_quality_notes"]: st.warning(note)
        st.write("---")
        
    if "sector_performance" in intents and df_deals is not None:
        st.markdown("### Sector Performance")
        if not sector:
            st.warning("No specific sector was mentioned in your query. Please provide one.")
        else:
            summary = sector_performance(df_deals, sector)
            if "error" in summary:
                st.warning(summary["error"])
            else:
                col1, col2 = st.columns(2)
                col1.metric(f"Total Deals ({summary.get('sector', sector)})", summary.get("total_deals", 0))
                col2.metric("Total Value", f"${summary.get('total_value', 0):,.2f}")
                
            if summary.get("data_quality_notes"):
                for note in summary["data_quality_notes"]: st.warning(note)
        st.write("---")
        
    with st.expander("Preview Cleaned Raw Data (Deals)"):
        if df_deals is not None:
            st.dataframe(df_deals)
        else:
            st.write("Deals data not fetched for this query.")
            
    with st.expander("Preview Cleaned Raw Data (Work Orders)"):
        if df_work_orders is not None:
            st.dataframe(df_work_orders)
        else:
            st.write("Work Orders data not fetched for this query.")
