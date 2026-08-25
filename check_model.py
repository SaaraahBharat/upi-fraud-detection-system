import xgboost as xgb
import os

# Load your specific model
model_path = os.path.join("models", "fraud_detector_v1_clean.json")
model = xgb.XGBClassifier()
model.load_model(model_path)

# Print the "DNA" of your model
print("\n🛡️ YOUR MODEL IS TRAINED TO LOOK FOR THESE EXACT COLUMNS:")
print("-" * 50)
print(model.get_booster().feature_names)
print("-" * 50)