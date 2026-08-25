import pandas as pd
import numpy as np
import time

# Load the dataset
start = time.time()
df = pd.read_parquet("data/transactions_features_cleaned.parquet")
print(f"Dataset loaded in {time.time() - start:.2f} seconds.")

# --- 1. Temporal (Time-Based) Features ---
df['hour_of_day'] = df['step'] % 24  # Extract hour of the day
df['day_of_week'] = (df['step'] // 24) % 7  # Extract day of the week
df['is_night'] = (df['hour_of_day'] <= 6).astype(int)  # Identify night-time transactions

# --- 2. Transactional & Balance Logic ---
df['amount_to_balance_ratio'] = df['amount'] / (df['oldbalanceOrg'] + 1e-9)  # Ratio of amount to old balance
df['balance_error'] = (df['oldbalanceOrg'] - df['amount']) - df['newbalanceOrig']  # Balance error for sender
df['dest_balance_error'] = (df['oldbalanceDest'] + df['amount']) - df['newbalanceDest']  # Balance error for receiver

# --- 3. Behavioral & Network Signals ---
df['receiver_popularity'] = df.groupby('nameDest')['nameDest'].transform('count')  # Frequency of receiving transactions
df['high_risk_dest'] = (df['receiver_popularity'] > 10).astype(int)  # Flag if receiver has high popularity

# --- 4. Categorical Encoding (One-Hot Encoding for 'type' Column) ---
if 'type' in df.columns:
    df = pd.get_dummies(df, columns=['type'], drop_first=True)
else:
    print("Warning: 'type' column is missing. Skipping one-hot encoding for 'type'.")

# --- 5. Handle Missing 'region_code' Column ---
if 'region_code' in df.columns:
    df['region_code'] = df['region_code'].astype('category')  # Convert 'region_code' to category type
else:
    print("Warning: 'region_code' column is missing. Skipping conversion to category for 'region_code'.")
    # Optionally, add a default region for missing data
    df['region_code'] = 'DefaultRegion'  # Fallback or create a placeholder value

# --- 6. Optimize Categorical Features for Memory ---
df['nameOrig'] = df['nameOrig'].astype('category')  # Convert 'nameOrig' to category type
df['nameDest'] = df['nameDest'].astype('category')  # Convert 'nameDest' to category type

# --- Save Feature-Engineered Data to Parquet ---
df.to_parquet("data/transactions_features.parquet", index=False)
print("Feature-engineered dataset saved as transactions_features.parquet")

# --- Verify the first 5 rows with new features ---
print("\nFirst 5 rows with new features:")
print(df.head())