# Transactional Fraud & Anomaly Detection Pipeline

## Overview
An automated risk monitoring pipeline built with **PostgreSQL (SQL Window Functions)** and **Python (Pandas)** to detect high-velocity transaction bursts, abnormal spend spikes, and generate daily **Key Risk Indicator (KRI)** executive reports.

## Repository Structure
- `fraud_detection_rules.sql` — PostgreSQL detection rules using sliding time-window functions and account baseline joins.
- `kri_report_generator.py` — Automated Python risk scoring and daily KRI summary generator.
- `output/daily_kri_summary.csv` — Sample daily leadership risk report showing alert rates, catch rates, and blocked fraud volume.

## Detection Rules Implemented
1. **High-Velocity Burst Rule:** Flags accounts executing **3 or more transactions within a 10-minute rolling window**.
2. **Spend Spike Anomaly Rule:** Flags transactions exceeding **3.5x the account's historical baseline spend**.
3. **Daily KRI Reporting:** Aggregates daily transaction volume, alert rate (%), fraud catch rate (recall), and prevented financial loss ($).
