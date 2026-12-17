-- ============================================================================
-- TRANSACTIONAL FRAUD & ANOMALY DETECTION RULES (PostgreSQL)
-- ============================================================================

-- 1. Schema Definition
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id VARCHAR(36) PRIMARY KEY,
    account_id VARCHAR(20) NOT NULL,
    tx_timestamp TIMESTAMP NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,
    merchant_category VARCHAR(40),
    country_code VARCHAR(5),
    is_actual_fraud INT DEFAULT 0
);

-- 2. Rule 1: High-Velocity Burst Detection (>= 3 transactions within 10 minutes)
WITH velocity_metrics AS (
    SELECT 
        transaction_id,
        account_id,
        tx_timestamp,
        amount,
        COUNT(*) OVER (
            PARTITION BY account_id 
            ORDER BY tx_timestamp 
            RANGE BETWEEN INTERVAL '10 minutes' PRECEDING AND CURRENT ROW
        ) AS tx_count_10m
    FROM transactions
)
SELECT *
FROM velocity_metrics
WHERE tx_count_10m >= 3
ORDER BY tx_timestamp DESC;

-- 3. Rule 2: Amount Anomaly Spike (> 3.5x Account Historical Average)
WITH account_baselines AS (
    SELECT 
        account_id,
        AVG(amount) AS avg_amount,
        COUNT(*) AS total_tx
    FROM transactions
    GROUP BY account_id
    HAVING COUNT(*) >= 3
)
SELECT 
    t.transaction_id,
    t.account_id,
    t.tx_timestamp,
    t.amount,
    ROUND(b.avg_amount, 2) AS historical_avg,
    ROUND(t.amount / NULLIF(b.avg_amount, 0), 2) AS spike_ratio
FROM transactions t
JOIN account_baselines b ON t.account_id = b.account_id
WHERE t.amount > b.avg_amount * 3.5;

-- 4. Daily Key Risk Indicator (KRI) Summary Report
SELECT 
    DATE(tx_timestamp) AS report_date,
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount), 2) AS gross_volume_usd,
    SUM(is_actual_fraud) AS confirmed_fraud_count,
    ROUND(AVG(is_actual_fraud) * 100, 3) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_actual_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_loss_usd
FROM transactions
GROUP BY DATE(tx_timestamp)
ORDER BY report_date DESC;
