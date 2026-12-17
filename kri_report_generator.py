import pandas as pd
import numpy as np
import os

# 1. Generate Realistic Fintech Transaction Dataset (with injected fraud patterns)
np.random.seed(42)
n_normal = 4850
accounts = [f"ACC_{i:04d}" for i in range(1, 301)]
base_time = pd.Timestamp("2026-11-01 00:00:00")

normal_df = pd.DataFrame({
    "transaction_id": [f"TX_{i:06d}" for i in range(1, n_normal + 1)],
    "account_id": np.random.choice(accounts, n_normal),
    "tx_timestamp": base_time + pd.to_timedelta(np.random.randint(0, 14 * 86400, n_normal), unit="s"),
    "amount": np.round(np.random.lognormal(mean=3.8, sigma=0.7, size=n_normal), 2),
    "merchant_category": np.random.choice(["Groceries", "E-Commerce", "Travel", "Dining", "Utilities"], n_normal),
    "country_code": np.random.choice(["MA", "FR", "ES", "TR", "GB"], n_normal, p=[0.4, 0.25, 0.15, 0.1, 0.1]),
    "is_actual_fraud": 0
})

# Inject 150 fraudulent velocity & high-amount burst transactions
fraud_rows = []
tx_counter = n_normal + 1
for idx in range(30):
    acc = f"ACC_{idx + 1:04d}"
    burst_start = base_time + pd.to_timedelta(np.random.randint(1, 13 * 86400), unit="s")
    for burst_step in range(5):
        fraud_rows.append({
            "transaction_id": f"TX_{tx_counter:06d}",
            "account_id": acc,
            "tx_timestamp": burst_start + pd.Timedelta(minutes=burst_step * 2),
            "amount": np.round(np.random.uniform(450, 1200), 2),
            "merchant_category": "Electronics",
            "country_code": "US",
            "is_actual_fraud": 1
        })
        tx_counter += 1

df = pd.concat([normal_df, pd.DataFrame(fraud_rows)], ignore_index=True)
df = df.sort_values(["account_id", "tx_timestamp"]).reset_index(drop=True)

# 2. Apply Automated Risk Detection Rules
# Rule A: Velocity Check (>= 3 transactions within 10 minutes per account)
df["time_diff_2_prev"] = df.groupby("account_id")["tx_timestamp"].diff(2)
df["flag_high_velocity"] = (df["time_diff_2_prev"] <= pd.Timedelta(minutes=10)).fillna(False)

# Rule B: Amount Spike (> 3.5x account median spend)
account_medians = df.groupby("account_id")["amount"].transform("median")
df["flag_amount_spike"] = df["amount"] > (account_medians * 3.5)

# Combined Risk Decision
df["flagged_high_risk"] = df["flag_high_velocity"] | df["flag_amount_spike"]

# 3. Generate Daily KRI Report for Leadership
df["report_date"] = df["tx_timestamp"].dt.date
daily_kri = df.groupby("report_date").agg(
    total_tx=("transaction_id", "count"),
    gross_volume_usd=("amount", "sum"),
    flagged_tx=("flagged_high_risk", "sum"),
    confirmed_fraud=("is_actual_fraud", "sum"),
    fraud_caught=("flagged_high_risk", lambda s: ((s) & (df.loc[s.index, "is_actual_fraud"] == 1)).sum()),
    blocked_fraud_usd=("amount", lambda s: s[(df.loc[s.index, "flagged_high_risk"]) & (df.loc[s.index, "is_actual_fraud"] == 1)].sum())
).reset_index()

daily_kri["gross_volume_usd"] = daily_kri["gross_volume_usd"].round(2)
daily_kri["blocked_fraud_usd"] = daily_kri["blocked_fraud_usd"].round(2)
daily_kri["alert_rate_pct"] = ((daily_kri["flagged_tx"] / daily_kri["total_tx"]) * 100).round(2)

os.makedirs("output", exist_ok=True)
daily_kri.to_csv("output/daily_kri_summary.csv", index=False)

# Print Overall Pipeline Performance
recall = (df[df["is_actual_fraud"] == 1]["flagged_high_risk"].mean()) * 100
precision = (df[df["flagged_high_risk"]]["is_actual_fraud"].mean()) * 100
print("=== FRAUD DETECTION PIPELINE SUMMARY ===")
print(f"Total Transactions Processed: {len(df):,}")
print(f"Fraud Detection Recall (Catch Rate): {recall:.2f}%")
print(f"Alert Precision: {precision:.2f}%")
print("Daily KRI summary saved to output/daily_kri_summary.csv")
