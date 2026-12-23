import os
from io import BytesIO
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:7860").rstrip("/")
FEATURES = [
    "Product_Weight", "Product_Sugar_Content", "Product_Allocated_Area",
    "Product_MRP", "Store_Size", "Store_Location_City_Type", "Store_Type",
    "Product_Id_char", "Store_Age_Years", "Product_Type_Category",
]


def request_prediction(endpoint, **kwargs):
    response = requests.post(f"{BACKEND_URL}{endpoint}", timeout=60, **kwargs)
    if not response.ok:
        try:
            message = response.json().get("error", "Prediction request failed.")
        except ValueError:
            message = "The prediction service could not complete the request."
        raise ValueError(message)
    return response.json()


st.set_page_config(page_title="SuperKart Sales Forecast", page_icon="🛒", layout="wide")
st.title("SuperKart Sales Forecast")
st.write("Estimate product sales revenue for a store, or predict a batch of products.")
single_tab, batch_tab = st.tabs(["Single product", "Batch predictions"])

with single_tab:
    with st.form("single_prediction"):
        product, store = st.columns(2)
        with product:
            st.subheader("Product")
            weight = st.number_input("Product weight", min_value=0.01, value=12.66, step=0.1)
            sugar = st.selectbox("Sugar content", ["Low Sugar", "Regular", "No Sugar"])
            area = st.number_input(
                "Allocated display area (ratio)", min_value=0.0, max_value=1.0,
                value=0.027, step=0.001, format="%.3f",
                help="For example, 0.027 represents 2.7% of the store's display area.",
            )
            mrp = st.number_input("Maximum retail price (MRP)", min_value=0.01, value=117.08, step=1.0)
            family = st.selectbox("Product family", ["FD", "DR", "NC"])
            category = st.selectbox("Product category", ["Perishables", "Non Perishables"])
        with store:
            st.subheader("Store")
            size = st.selectbox("Store size", ["Small", "Medium", "High"], index=1)
            city = st.selectbox("City tier", ["Tier 1", "Tier 2", "Tier 3"], index=1)
            store_type = st.selectbox(
                "Store type", ["Departmental Store", "Supermarket Type1", "Supermarket Type2", "Food Mart"],
                index=2,
            )
            age = st.number_input(
                "Store age in years (as of 2025)", min_value=0, value=16, step=1,
                help="Use 2025 minus the store's establishment year to match the trained model.",
            )
        submitted = st.form_submit_button("Predict sales", type="primary")
    if submitted:
        payload = {
            "Product_Weight": weight, "Product_Sugar_Content": sugar,
            "Product_Allocated_Area": area, "Product_MRP": mrp, "Store_Size": size,
            "Store_Location_City_Type": city, "Store_Type": store_type,
            "Product_Id_char": family, "Store_Age_Years": age,
            "Product_Type_Category": category,
        }
        try:
            with st.spinner("Estimating sales..."):
                result = request_prediction("/v1/predict", json=payload)
            st.metric("Predicted sales revenue", f"{result['prediction']:,.2f}")
            st.caption("Revenue uses the same currency and reporting period as the training data.")
        except (requests.RequestException, ValueError, KeyError) as exc:
            st.error(f"Unable to predict sales: {exc}")

with batch_tab:
    st.write("Upload a CSV with the same columns as the sample. Results include one prediction per row.")
    sample_path = Path(__file__).with_name("sample_batch.csv")
    if sample_path.exists():
        st.download_button("Download sample CSV", sample_path.read_bytes(), "sample_batch.csv", "text/csv")
    uploaded = st.file_uploader("Choose a batch CSV", type=["csv"])
    if uploaded is not None:
        try:
            content = uploaded.getvalue()
            batch_data = pd.read_csv(BytesIO(content))
            missing = [column for column in FEATURES if column not in batch_data.columns]
            if missing:
                st.error("Missing columns: " + ", ".join(missing))
            elif batch_data.empty:
                st.error("The CSV contains no product records.")
            else:
                st.dataframe(batch_data.head(10), hide_index=True)
                if st.button("Predict batch", type="primary"):
                    with st.spinner("Predicting batch sales..."):
                        predictions = request_prediction(
                            "/v1/predictbatch", files={"file": ("batch.csv", content, "text/csv")},
                        )
                    results = batch_data.copy()
                    results["Predicted_Sales"] = [predictions[str(i)] for i in range(len(results))]
                    st.session_state["batch_results"] = results
                    st.session_state["batch_source"] = content
                if st.session_state.get("batch_source") == content:
                    results = st.session_state["batch_results"]
                    st.dataframe(results, hide_index=True)
                    st.download_button(
                        "Download predictions", results.to_csv(index=False).encode("utf-8"),
                        "superkart_predictions.csv", "text/csv",
                    )
        except (requests.RequestException, ValueError, KeyError, UnicodeError, pd.errors.ParserError) as exc:
            st.error(f"Unable to process batch: {exc}")
