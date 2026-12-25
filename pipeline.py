import pandas as pd

RAW_FILE = "orders_raw.csv"
STORES_FILE = "dark_stores.csv"
CLEAN_FILE = "orders_clean.csv"


def clean(raw: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    """Remove exact duplicates, drop test records, standardize city, and add cluster."""
    df = raw.drop_duplicates()
    df = df[df["customer_id"] != "test_01"]
    df = df.drop(columns=["city"]).merge(
        stores[["store_id", "city", "cluster"]], on="store_id", how="left"
    )
    return df


def check(raw: pd.DataFrame, cleaned: pd.DataFrame) -> None:
    """Print reconciliation table comparing raw and cleaned orders."""
    raw_rows = len(raw)
    after_dups = len(raw.drop_duplicates())
    duplicates_removed = raw_rows - after_dups
    test_records_removed = after_dups - len(cleaned)
    clean_rows = len(cleaned)
    cancelled = int((cleaned["status"] == "cancelled").sum())
    delivered = int((cleaned["status"] == "delivered").sum())

    print("=== Reconciliation Table ===")
    print(f"Raw rows              : {raw_rows:,}")
    print(f"Duplicates removed    : {duplicates_removed:,}")
    print(f"Test records removed  : {test_records_removed:,}")
    print(f"Clean rows            : {clean_rows:,}")
    print(f"Cancelled             : {cancelled:,}")
    print(f"Delivered             : {delivered:,}")


def summarize(cleaned: pd.DataFrame) -> None:
    """Print overall compliance, compliance by city, and the worst cluster."""
    delivered = cleaned[cleaned["status"] == "delivered"].copy()
    delivered["on_time"] = delivered["delivery_minutes"] <= 10

    overall_pct = 100.0 * delivered["on_time"].mean()
    print("\n=== Summary Metrics ===")
    print(f"Overall compliance    : {overall_pct:.2f}% ({int(delivered['on_time'].sum()):,} / {len(delivered):,})")

    print("\nCompliance by city:")
    by_city = (
        delivered.groupby("city", as_index=False)
        .agg(delivered_orders=("order_id", "count"), on_time_orders=("on_time", "sum"))
        .sort_values("city")
    )
    by_city["late_orders"] = by_city["delivered_orders"] - by_city["on_time_orders"]
    by_city["compliance_pct"] = (
        100.0 * by_city["on_time_orders"] / by_city["delivered_orders"]
    ).round(2)
    print(by_city.to_string(index=False))

    by_cluster = (
        delivered.groupby(["city", "cluster"], as_index=False)
        .agg(delivered_orders=("order_id", "count"), on_time_orders=("on_time", "sum"))
    )
    by_cluster["late_orders"] = by_cluster["delivered_orders"] - by_cluster["on_time_orders"]
    by_cluster["compliance_pct"] = (
        100.0 * by_cluster["on_time_orders"] / by_cluster["delivered_orders"]
    ).round(2)
    worst = by_cluster.sort_values("compliance_pct").iloc[0]
    print(
        f"\nWorst cluster         : {worst['cluster']} ({worst['city']}) — "
        f"{worst['compliance_pct']:.2f}% ({int(worst['late_orders']):,} late / {int(worst['delivered_orders']):,} delivered)"
    )


def main() -> None:
    raw = pd.read_csv(RAW_FILE)
    stores = pd.read_csv(STORES_FILE)
    cleaned = clean(raw, stores)
    cleaned.to_csv(CLEAN_FILE, index=False)
    check(raw, cleaned)
    summarize(cleaned)


if __name__ == "__main__":
    main()