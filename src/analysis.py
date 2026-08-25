import polars as pl

df = pl.read_parquet("data/transactions_features.parquet")

numeric_cols = df.select(pl.all().exclude(pl.Utf8)).columns

result = df.select([
    pl.col(col).is_infinite().sum().alias(col)
    for col in numeric_cols
])

print(result)