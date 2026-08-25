# model.py (The Helper)
import xgboost as xgb
import pandas as pd
import numpy as np

def get_model():
    model = xgb.Booster()
    model.load_model(r"C:\...\fraud_detector_v1_clean.json")
    return model

def run_prediction(model, input_json):
    df_input = pd.DataFrame([input_json])
    # ... (add your preprocessing logic here) ...
    dmatrix = xgb.DMatrix(df_input, enable_categorical=True)
    return model.predict(dmatrix)[0]