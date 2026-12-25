import pandas as pd


def main():
    raw = pd.read_csv("orders_raw.csv")
    stores = pd.read_csv("dark_stores.csv")

    raw_rows = len(raw)

    # 1. Remove exact duplicate rows
    df = raw.drop_duplicates()
    duplicates_removed = raw_rows - len(df)

    # 2. Remove test records (customer_id = 'test_01')
    before_tests = len(df)
    df = df[df["customer_id"] != "test_01"]
    test_records_removed = before_tests - len(df)

    # 3. Replace city with canonical city from dark_stores.csv and bring in cluster
    df = df.drop(columns=["city"]).merge(stores[["store_id", "city", "cluster"]], on="store_id", how="left")

    # Save cleaned dataset
    df.to_csv("orders_clean.csv", index=False)

    clean_rows = len(df)
    cancelled = int((df["status"] == "cancelled").sum())
    delivered = int((df["status"] == "delivered").sum())

    print("=== Reconciliation Table ===")
    print(f"Raw rows              : {raw_rows:,}")
    print(f"Duplicates removed    : {duplicates_removed:,}")
    print(f"Test records removed  : {test_records_removed:,}")
    print(f"Clean rows            : {clean_rows:,}")
    print(f"Cancelled             : {cancelled:,}")
    print(f"Delivered             : {delivered:,}")
    print(f"Distinct cities after : {sorted(df['city'].unique().tolist())}")


if __name__ == "__main__":
    main()
