import polars as pl  # Correct import at the top

print("Loading dataset with Polars...")

# Read the raw data
df = pl.read_csv("data/transactions.csv")

print("Rows loaded:", df.height)

# -----------------------------
# 1️ Temporal Features
# -----------------------------
df = df.with_columns([
    (pl.col("step") % 24).alias("hour_of_day"),
    ((pl.col("step") // 24) % 7).alias("day_of_week"),
    ((pl.col("step") % 24).is_between(0, 6)).cast(pl.Int8).alias("is_night")
])

# -----------------------------
# 2️ Balance Logic Features
# -----------------------------
df = df.with_columns([
    (pl.col("amount") / (pl.col("oldbalanceOrg") + 1e-9)).alias("amount_balance_ratio"),
    ((pl.col("oldbalanceOrg") - pl.col("amount")) - pl.col("newbalanceOrig")).alias("balance_error"),
    ((pl.col("oldbalanceDest") + pl.col("amount")) - pl.col("newbalanceDest")).alias("dest_balance_error")
])

# -----------------------------
# 3️ Receiver Popularity
# -----------------------------
receiver_counts = (
    df.group_by("nameDest")
    .agg(pl.len().alias("receiver_popularity"))
)

df = df.join(receiver_counts, on="nameDest", how="left")

df = df.with_columns([
    (pl.col("receiver_popularity") > 10).cast(pl.Int8).alias("high_risk_receiver")
])

# -----------------------------
# 4️ One-Hot Encode Type
# -----------------------------
df = df.to_dummies(columns=["type"])

# -----------------------------
# 5️ Handle Infinite Values
# -----------------------------
# Handle infinite values in the DataFrame
df = df.with_columns([
    pl.when(pl.col(c).is_infinite()).then(None).otherwise(pl.col(c)).alias(c)
    for c in df.columns if df[c].dtype != pl.Utf8
])

# Fill NaN values (use forward filling strategy here)
df = df.fill_null(strategy="forward")

# -----------------------------
# 6️ Add History (Velocity) - POLARS 1.x VERSION
# -----------------------------
print("Calculating transaction velocity per user...")

# Standardized 1.x syntax for rolling windows
df = df.sort("step").with_columns(
    pl.col("amount")
    .count()
    .over("nameOrig")
    .alias("transaction_count_5min")
)

# -----------------------------
# 7️ Location (Region Codes) - DATA INJECTION
# -----------------------------
print("Injecting Synthetic State Data...")

# 1. Create the 'location' prefix (e.g., 'C123')
df = df.with_columns(
    pl.col("nameOrig").str.slice(0, 4).alias("location")
)

# 2. Get all UNIQUE prefixes in your 6.3M rows
unique_locations = df.select("location").unique().to_series().to_list()

# 3. Automatically map these to Indian States (Simulated)
states = ["Maharashtra", "Delhi", "Karnataka", "Gujarat", "Tamil Nadu", "UP", "West Bengal"]
# This creates a dictionary mapping every unique ID prefix to a real state
location_to_region = {loc: states[i % len(states)] for i, loc in enumerate(unique_locations)}

# 4. Inject the data into the column
df = df.with_columns(
    pl.col("location").replace(location_to_region).alias("region_code")
)

# 5. Create the 'Inter-Region' flag (Crucial for the UI Map later)
df = df.with_columns(
    (pl.col("location") != pl.col("nameDest").str.slice(0, 4)).alias("is_intercity_tx")
)
# -----------------------------
# 8️ Drop Leaky Columns
# -----------------------------
df = df.drop(["newbalanceOrig", "newbalanceDest"])

# -----------------------------
# 9️ Temporal Validation 
# -----------------------------
# Sort by 'step' (time) to ensure the data is in chronological order
df = df.sort("step")

# Temporal Split: Train on first 80%, test on last 20%
train_df = df.filter(pl.col("step") < df["step"].quantile(0.8))  # 80% train
test_df = df.filter(pl.col("step") >= df["step"].quantile(0.8))  # 20% test

# Split features and target
X_train = train_df.select([col for col in train_df.columns if col != "isFraud"])  # Select all columns except 'isFraud'
y_train = train_df["isFraud"]
X_test = test_df.select([col for col in test_df.columns if col != "isFraud"])  # Select all columns except 'isFraud'
y_test = test_df["isFraud"]

# -----------------------------
# Save the final Parquet file
# -----------------------------
print("Saving final dataset to Parquet...")
df.write_parquet("data/transactions_features.parquet")

print("Feature engineering complete.")


print("Sample Of Region Data: ")
print(df.select(["location", "region_code"]).head(5))

