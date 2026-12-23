from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request

superkart_api = Flask(__name__)
superkart_api.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
model = joblib.load(Path(__file__).with_name("superkart_model.joblib"))
FEATURES = model.feature_names_in_.tolist()
NUMERIC_FEATURES = [
    "Product_Weight", "Product_Allocated_Area", "Product_MRP", "Store_Age_Years",
]
CATEGORICAL_FEATURES = [column for column in FEATURES if column not in NUMERIC_FEATURES]


def prepare_features(frame):
    """Validate engineered inputs and restore the model's column order."""
    if frame.empty:
        raise ValueError("Provide at least one product record.")
    missing = [column for column in FEATURES if column not in frame.columns]
    if missing:
        raise ValueError("Missing feature columns: " + ", ".join(missing))
    frame = frame.loc[:, FEATURES].copy()
    for column in NUMERIC_FEATURES:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if not np.isfinite(frame[column].to_numpy(dtype=float)).all():
            raise ValueError(f"{column} must contain finite numeric values.")
    for column in CATEGORICAL_FEATURES:
        valid = frame[column].map(lambda value: isinstance(value, str) and bool(value.strip()))
        if not valid.all():
            raise ValueError(f"{column} must contain nonempty text values.")
        frame[column] = frame[column].str.strip()
    frame["Product_Sugar_Content"] = frame["Product_Sugar_Content"].replace({"reg": "Regular"})
    if (frame[["Product_Weight", "Product_MRP"]] <= 0).any().any():
        raise ValueError("Product_Weight and Product_MRP must be positive.")
    if not frame["Product_Allocated_Area"].between(0, 1).all():
        raise ValueError("Product_Allocated_Area must be a ratio between 0 and 1.")
    if (frame["Store_Age_Years"] < 0).any():
        raise ValueError("Store_Age_Years must be nonnegative, using reference year 2025.")
    return frame


@superkart_api.get("/")
def health():
    return jsonify(status="ok", service="SuperKart sales prediction")


@superkart_api.post("/v1/predict")
def predict():
    # Inputs already include product family, product category, and store age.
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send one product record as a JSON object."), 400
    try:
        features = prepare_features(pd.DataFrame([payload]))
        prediction = float(model.predict(features)[0])
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(prediction=prediction)


@superkart_api.post("/v1/predictbatch")
def predict_batch():
    # Match the notebook's multipart upload under the key 'file'.
    uploaded_file = request.files.get("file")
    if uploaded_file is None:
        return jsonify(error="Upload a CSV using the form field 'file'."), 400
    try:
        frame = pd.read_csv(uploaded_file.stream)
        features = prepare_features(frame)
        predictions = model.predict(features)
    except (ValueError, TypeError, UnicodeError, pd.errors.ParserError) as exc:
        return jsonify(error=str(exc)), 400
    # Keys are zero-based CSV row positions, matching the later inference cells.
    return jsonify({str(index): float(value) for index, value in enumerate(predictions)})


@superkart_api.errorhandler(413)
def file_too_large(error):
    return jsonify(error="Request exceeds the 5 MB upload limit."), 413


@superkart_api.errorhandler(500)
def server_error(error):
    return jsonify(error="Prediction failed due to an internal server error."), 500


if __name__ == "__main__":
    superkart_api.run(host="0.0.0.0", port=7860, debug=False)
