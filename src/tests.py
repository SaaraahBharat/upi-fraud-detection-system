import xgboost as xgb
model = xgb.Booster()
model.load_model(r"C:\Users\Lenovo\OneDrive\Desktop\Saaraah\College\upi_fraud_project\models\fraud_detector_v1_clean.json")
print(model.feature_names)