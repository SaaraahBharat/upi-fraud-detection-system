import uvicorn
import xgboost as xgb
import pandas as pd
import shap
import os
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Lethal UPI Fraud Hub")

# --- DYNAMIC PATH RESOLUTION ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
# Update the filename below to match your JSON model exactly
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "fraud_detector_v1.json")

try:
    model = xgb.Booster()
    model.load_model(MODEL_PATH)
    explainer = shap.TreeExplainer(model)
    EXPECTED_FEATURES = model.feature_names
    print(f"✅ MODEL LOADED | Features: {len(EXPECTED_FEATURES)}")
except Exception as e:
    print(f"❌ CRITICAL ERROR: {e}")

class Transaction(BaseModel):
    step: int; amount: float; oldbalanceOrg: float; oldbalanceDest: float
    type_TRANSFER: float; type_PAYMENT: float; type_CASH_IN: float; type_CASH_OUT: float
    type_DEBIT: float; transaction_frequency: float; avg_transaction_amount: float
    amount_to_balance_ratio: float; transaction_count_5min: float
    transaction_amount_change: float; hour_of_day: int; day_of_week: int
    is_night: float; amount_balance_ratio: float; receiver_popularity: float
    high_risk_receiver: float; region_code: str; is_intercity_tx: float
    latitude: float; longitude: float; region_name: str

@app.post("/predict")
def predict_transaction(tx: Transaction):
    data = tx.dict()
    
    # Feature Mapper: Ensures every column the model wants exists in the DataFrame
    processed_data = {}
    for feat in EXPECTED_FEATURES:
        if feat in data:
            processed_data[feat] = data[feat]
        elif feat == 'balance_error':
            processed_data[feat] = data.get('oldbalanceOrg', 0) - data.get('amount', 0)
        elif feat == 'dest_balance_error':
            processed_data[feat] = data.get('oldbalanceDest', 0) + data.get('amount', 0)
        else:
            processed_data[feat] = 0.0 # Default for missing features like Lat/Long

    df = pd.DataFrame([processed_data])[EXPECTED_FEATURES]
    df_numeric = df.apply(pd.to_numeric)
    
    # Prediction
    dmat = xgb.DMatrix(df_numeric)
    prob = float(model.predict(dmat)[0])
    verdict = "🚨 BLOCK TRANSACTION" if prob > 0.5 else "✅ AUTHORIZE"
    
    # SHAP Explainability
    shap_vals = explainer.shap_values(df_numeric)
    feature_importance = dict(zip(df_numeric.columns, shap_vals[0]))
    sorted_features = sorted(feature_importance.items(), key=lambda x: abs(x[1]), reverse=True)
    reasons = [f"{f} ({'High Risk' if v > 0 else 'Safe'})" for f, v in sorted_features[:3]]

    return {"verdict": verdict, "fraud_probability": round(prob, 4), "top_reasons": reasons}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)