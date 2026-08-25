import requests
import pandas as pd
import time
import os
import random

# 1. The address where your app.py is listening
URL = "http://127.0.0.1:8000/predict"

def run_simulation(file_path):
    if not os.path.exists(file_path):
        print(f"❌ Error: Could not find the dataset at {file_path}")
        return

    print(f"📂 Loading data from {file_path}...")
    
    # Load the Parquet file
    df = pd.read_parquet(file_path).head(1000)
    
    print("\n🚀 STARTING PAN-INDIA LIVE UPI STREAM...")
    print("-" * 60)

    # PAN-INDIA SCOPE: Expanded list of states
    regions = ["Maharashtra", "Rajasthan", "Delhi", "Karnataka", "Gujarat", 
               "West Bengal", "Punjab", "Tamil Nadu", "Bihar", "Kerala"]

    for index, row in df.iterrows():
        # Cleaned Payload: Matches the 'Feature Factory' in our new app.py
        payload = {
            "nameOrig": str(row['nameOrig']),
            "nameDest": str(row['nameDest']),
            "region": random.choice(regions), 
            "features": {
                "amount": float(row['amount']),
                "oldbalanceOrg": float(row['oldbalanceOrg']),
                "oldbalanceDest": float(row['oldbalanceDest'])
            }
        }
        
        try:
            response = requests.post(URL, json=payload)
            
            if response.status_code == 200:
                result = response.json()
                
                # Check for errors returned by the server
                if "error" in result:
                    print(f"❌ Server logic error: {result['error']}")
                    continue

                status = "🚨 ALERT: FRAUD!!" if result['is_fraud'] else "✅ CLEAR"
                reg = result.get('region', 'Unknown')
                
                print(f"[{reg}] {row['nameOrig']} -> {row['nameDest']} | ₹{row['amount']:,.2f} | {status}")
                
            else:
                print(f"❌ Server Error: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Connection Error: Is your app.py running? {e}")
            break
            
        time.sleep(0.5) # Fast-paced "War Room" speed

if __name__ == "__main__":
    DATA_FILE = "data/transactions_features_cleaned.parquet" 
    run_simulation(DATA_FILE)