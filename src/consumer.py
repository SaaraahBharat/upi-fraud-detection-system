import os
import json
import requests
import sys
import psycopg2
from kafka import KafkaConsumer
from datetime import datetime

# ------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------
DLQ_FILE = "failed_tx_log.json"

DB_CONFIG = {
    "dbname": "fraud_db",
    "user": "postgres",
    "password": os.getenv("FRAUD_DB_PASSWORD"),
    "host": "localhost",
    "port": "5432"
}

API_URL = "http://127.0.0.1:8001/predict"


# ------------------------------------------------------------
# SAFETY / RECOVERY
# ------------------------------------------------------------
def save_to_dead_letter_queue(data, error_type):
    data = dict(data)
    data["failure_reason"] = error_type
    data["failed_at"] = datetime.now().isoformat()

    with open(DLQ_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(data) + "\n")

    print(f"📁 [RECOVERY] Saved to {DLQ_FILE} due to {error_type}")


def safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def safe_int(value, default=0):
    try:
        if value is None:
            return default
        return int(value)
    except Exception:
        return default


def as_text_list(values):
    if not values:
        return ""

    if isinstance(values, list):
        return " | ".join(str(v) for v in values)

    return str(values)


# ------------------------------------------------------------
# FRAUD TYPE CLASSIFICATION
# ------------------------------------------------------------
def classify_fraud_type(prob, amount, drain_ratio, chain_depth, receiver_id):
    receiver_id = str(receiver_id)

    if drain_ratio >= 0.85 and amount >= 50000:
        return "Balance Drain"

    if chain_depth >= 4 and prob >= 0.75:
        return "Multi-Hop Laundering"

    if "MULE" in receiver_id.upper() and prob >= 0.60:
        return "Mule Collection"

    if prob >= 0.50:
        return "Suspicious Velocity"

    return "Normal UPI Flow"


# ------------------------------------------------------------
# MAIN INTELLIGENCE ENGINE
# ------------------------------------------------------------
def calculate_intelligence(tx, prob, verdict, reasons, burst_10s):
    amount = safe_float(tx.get("amount"))

    oldbalance_org = safe_float(tx.get("oldbalanceOrg"))
    newbalance_org = safe_float(tx.get("newbalanceOrg"))

    oldbalance_dest = safe_float(tx.get("oldbalanceDest"))
    newbalance_dest = safe_float(tx.get("newbalanceDest"))

    sender_id = tx.get("sender_id") or tx.get("nameOrig") or "UNKNOWN_SENDER"
    receiver_id = tx.get("receiver_id") or tx.get("nameDest") or "UNKNOWN_RECEIVER"

    transaction_id = tx.get("transaction_id") or f"TXN_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    timestamp = tx.get("timestamp") or datetime.now().isoformat()

    is_mule_receiver = "MULE" in str(receiver_id).upper()

    # ------------------------------------------------------------
    # BALANCE DRAIN SIGNAL
    # ------------------------------------------------------------
    drain_ratio = amount / (oldbalance_org + 1e-9)
    drain_ratio = max(0.0, min(1.0, drain_ratio))

    # ------------------------------------------------------------
    # CHAIN DEPTH ESTIMATION
    # This is estimated for now.
    # Later, real hop tracking can replace this.
    # ------------------------------------------------------------
    chain_depth = 1

    if prob >= 0.55:
        chain_depth = 2

    if prob >= 0.70 or is_mule_receiver:
        chain_depth = 3

    if prob >= 0.85:
        chain_depth = 4

    if prob >= 0.93 and drain_ratio >= 0.80:
        chain_depth = 5

    # ------------------------------------------------------------
    # FUSION SCORE
    # ML + amount + drain + velocity + network/mule behavior
    # ------------------------------------------------------------
    amount_signal = min(amount / 100000.0, 1.0)
    velocity_signal = min(float(burst_10s) / 5.0, 1.0)
    network_signal = min(chain_depth / 5.0, 1.0)
    mule_signal = 1.0 if is_mule_receiver else 0.0

    fusion_score = (
        0.50 * prob
        + 0.16 * amount_signal
        + 0.14 * drain_ratio
        + 0.10 * velocity_signal
        + 0.07 * network_signal
        + 0.03 * mule_signal
    )

    fusion_score = max(0.0, min(1.0, fusion_score))

    # ------------------------------------------------------------
    # MULE SCORE
    # ------------------------------------------------------------
    mule_score = max(prob, fusion_score) * 100

    # ------------------------------------------------------------
    # DEVICE TRUST SCORE
    # Lower score = risky device
    # ------------------------------------------------------------
    device_trust = int(
        max(
            1,
            min(
                100,
                100
                - (prob * 55)
                - (drain_ratio * 20)
                - (velocity_signal * 15)
                - (mule_signal * 10)
            )
        )
    )

    # ------------------------------------------------------------
    # FRAUD TYPE
    # ------------------------------------------------------------
    fraud_type = classify_fraud_type(
        prob=prob,
        amount=amount,
        drain_ratio=drain_ratio,
        chain_depth=chain_depth,
        receiver_id=receiver_id
    )

    # ------------------------------------------------------------
    # PATTERN BADGES
    # ------------------------------------------------------------
    pattern_badges = []

    if is_mule_receiver:
        pattern_badges.append("MULE-HUB")

    if drain_ratio >= 0.75:
        pattern_badges.append("BALANCE-DRAIN")

    if chain_depth >= 3:
        pattern_badges.append("MULTI-HOP")

    if amount >= 80000:
        pattern_badges.append("HIGH-AMOUNT")

    if burst_10s >= 3:
        pattern_badges.append("VELOCITY-BURST")

    if prob >= 0.85:
        pattern_badges.append("CRITICAL-ML")

    if not pattern_badges:
        pattern_badges.append("LOW-NOISE")

    # ------------------------------------------------------------
    # FINAL ACTION DECISION
    # Creates realistic mix:
    # Allow / Monitor / Escalate / Freeze
    # ------------------------------------------------------------
    is_ultra_critical = (
        fusion_score >= 0.80
        or (
            is_mule_receiver
            and amount >= 90000
            and drain_ratio >= 0.85
        )
        or (
            is_mule_receiver
            and chain_depth >= 4
            and amount >= 85000
        )
    )

    if is_ultra_critical:
        recommended_action = "Freeze + Trace Chain"
        case_status = "Freeze Recommended"
        assigned_team = "Cyber Cell"

    elif fusion_score >= 0.55:
        recommended_action = "Escalate + Watchlist"
        case_status = "Investigating"
        assigned_team = "Fraud Analyst"

    elif fusion_score >= 0.35:
        recommended_action = "Monitor"
        case_status = "Watchlist"
        assigned_team = "Bank Ops"

    else:
        recommended_action = "Allow"
        case_status = "Closed"
        assigned_team = "Auto Clear"

    # ------------------------------------------------------------
    # CHAIN + CASE IDs
    # ------------------------------------------------------------
    chain_id = tx.get("chain_id")

    if not chain_id:
        if is_mule_receiver:
            chain_id = f"CHAIN_{receiver_id}"
        else:
            chain_id = f"CHAIN_{transaction_id}"

    case_id = tx.get("case_id") or f"CASE_{transaction_id}"

    return {
        "transaction_id": transaction_id,
        "timestamp": timestamp,

        "sender_id": sender_id,
        "receiver_id": receiver_id,

        "device_id": tx.get("device_id", "UNKNOWN_DEVICE"),
        "ip_address": tx.get("ip_address", "UNKNOWN_IP"),

        "region_name": tx.get("region_name", "Unknown"),
        "latitude": safe_float(tx.get("latitude")),
        "longitude": safe_float(tx.get("longitude")),

        "amount": amount,

        "oldbalanceOrg": oldbalance_org,
        "newbalanceOrg": newbalance_org,
        "oldbalanceDest": oldbalance_dest,
        "newbalanceDest": newbalance_dest,

        "fraud_probability": float(prob),
        "fusion_score": float(fusion_score),
        "verdict": verdict,
        "fraud_type": fraud_type,

        "chain_id": chain_id,
        "hop_number": safe_int(tx.get("hop_number"), 1),
        "parent_transaction_id": tx.get("parent_transaction_id"),
        "chain_depth": int(chain_depth),

        "mule_score": float(mule_score),
        "drain_ratio": float(drain_ratio),
        "device_trust": int(device_trust),

        "top_reasons": as_text_list(reasons),
        "pattern_badges": as_text_list(pattern_badges),

        "case_id": case_id,
        "case_status": case_status,
        "assigned_team": assigned_team,
        "recommended_action": recommended_action,
    }


# ------------------------------------------------------------
# DATABASE CONNECTION
# ------------------------------------------------------------
try:
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    print("💾 [SYSTEM] Database Connection Verified.")

except Exception as e:
    print(f"❌ [DB ERROR] {e}. Check your password/pgAdmin.")
    sys.exit(1)


# ------------------------------------------------------------
# KAFKA CONSUMER
# ------------------------------------------------------------
consumer = KafkaConsumer(
    "transactions",
    bootstrap_servers="localhost:9092",
    auto_offset_reset="latest",
    value_deserializer=lambda x: json.loads(x.decode("utf-8"))
)

print("🛡️  RESILIENT PROTECTION ENGINE | MONITORING ACTIVE")
print("-" * 80)


# ------------------------------------------------------------
# MAIN STREAMING LOOP
# ------------------------------------------------------------
try:
    for msg in consumer:
        tx = msg.value

        reg = tx.get("region_name", "Unknown")
        amt = safe_float(tx.get("amount"))
        receiver_id = tx.get("receiver_id") or tx.get("nameDest") or "UNKNOWN_RECEIVER"
        sender_id = tx.get("sender_id") or tx.get("nameOrig") or "UNKNOWN_SENDER"
        device_id = tx.get("device_id", "UNKNOWN_DEVICE")

        try:
            # ------------------------------------------------------------
            # ENTITY-BASED RULE CHECKS
            # More realistic than only region-based burst
            # ------------------------------------------------------------

            # Same receiver receiving many transfers in last 10 seconds
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM fraud_alerts
                WHERE receiver_id = %s
                  AND timestamp >= NOW() - INTERVAL '10 seconds';
                """,
                (receiver_id,)
            )
            receiver_burst_10s = cursor.fetchone()[0]

            # Same device used many times in last 60 seconds
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM fraud_alerts
                WHERE device_id = %s
                  AND timestamp >= NOW() - INTERVAL '60 seconds';
                """,
                (device_id,)
            )
            device_burst_60s = cursor.fetchone()[0]

            # Same sender sending many payments in last 30 seconds
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM fraud_alerts
                WHERE sender_id = %s
                  AND timestamp >= NOW() - INTERVAL '30 seconds';
                """,
                (sender_id,)
            )
            sender_burst_30s = cursor.fetchone()[0]

            # Same device used for many receivers in last 60 seconds
            cursor.execute(
                """
                SELECT COUNT(DISTINCT receiver_id)
                FROM fraud_alerts
                WHERE device_id = %s
                  AND timestamp >= NOW() - INTERVAL '60 seconds';
                """,
                (device_id,)
            )
            device_receiver_spread_60s = cursor.fetchone()[0]

            # Same region count is kept only as a soft velocity signal
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM fraud_alerts
                WHERE region_name = %s
                  AND timestamp >= NOW() - INTERVAL '10 seconds';
                """,
                (reg,)
            )
            region_burst_10s = cursor.fetchone()[0]

            # This goes to model as feature
            tx["transaction_count_5min"] = float(
                max(
                    receiver_burst_10s,
                    device_burst_60s,
                    sender_burst_30s,
                    region_burst_10s
                ) + 1
            )

            # ------------------------------------------------------------
            # FASTAPI ML PREDICTION
            # ------------------------------------------------------------
            try:
                r = requests.post(API_URL, json=tx, timeout=2.0)

                if r.status_code != 200:
                    save_to_dead_letter_queue(tx, f"API_HTTP_{r.status_code}")
                    continue

                res = r.json()

                verdict = res.get("verdict", "✅ AUTHORIZE")
                prob = safe_float(res.get("fraud_probability"))
                reasons = res.get("top_reasons", [])

                # ------------------------------------------------------------
                # BETTER RULE OVERRIDES
                # These are entity-based, not only region-based
                # ------------------------------------------------------------
                rule_reasons = []

                oldbalance_org = safe_float(tx.get("oldbalanceOrg"))
                drain_ratio = amt / (oldbalance_org + 1e-9)

                is_mule_receiver = "MULE" in str(receiver_id).upper()

                if receiver_burst_10s >= 3 and is_mule_receiver:
                    prob = max(prob, 0.75)
                    rule_reasons.append("Same mule receiver got multiple payments in 10 seconds")

                if device_burst_60s >= 4 and device_receiver_spread_60s >= 3:
                    prob = max(prob, 0.78)
                    rule_reasons.append("Same device used across multiple receivers")

                if sender_burst_30s >= 4:
                    prob = max(prob, 0.65)
                    rule_reasons.append("Sender transaction burst detected")

                if drain_ratio >= 0.85 and amt >= 50000:
                    prob = max(prob, 0.72)
                    rule_reasons.append("Large balance drain detected")

                if (
                    is_mule_receiver
                    and amt >= 90000
                    and drain_ratio >= 0.85
                    and receiver_burst_10s >= 2
                ):
                    prob = max(prob, 0.92)
                    verdict = "🚨 BLOCK TRANSACTION"
                    rule_reasons.append("Critical mule balance-drain pattern")

                if rule_reasons:
                    reasons = rule_reasons + list(reasons)

                # ------------------------------------------------------------
                # ENRICH TRANSACTION
                # ------------------------------------------------------------
                enriched_tx = calculate_intelligence(
                    tx=tx,
                    prob=prob,
                    verdict=verdict,
                    reasons=reasons,
                    burst_10s=max(
                        receiver_burst_10s,
                        device_burst_60s,
                        sender_burst_30s,
                        region_burst_10s
                    )
                )

                print(
                    f"{enriched_tx['verdict']} | "
                    f"{enriched_tx['transaction_id']} | "
                    f"{enriched_tx['sender_id']} → {enriched_tx['receiver_id']} | "
                    f"Risk: {enriched_tx['fraud_probability']:.4f} | "
                    f"Fusion: {enriched_tx['fusion_score']:.4f} | "
                    f"Action: {enriched_tx['recommended_action']}"
                )

                print(f"   ↳ Reasons: {enriched_tx['top_reasons']}")
                print(f"   ↳ Badges : {enriched_tx['pattern_badges']}")

                # ------------------------------------------------------------
                # INSERT INTO POSTGRESQL
                # ------------------------------------------------------------
                cursor.execute(
                    """
                    INSERT INTO fraud_alerts (
                        transaction_id,
                        timestamp,
                        sender_id,
                        receiver_id,
                        device_id,
                        ip_address,
                        region_name,
                        latitude,
                        longitude,
                        amount,
                        oldbalanceOrg,
                        newbalanceOrg,
                        oldbalanceDest,
                        newbalanceDest,
                        fraud_probability,
                        fusion_score,
                        verdict,
                        fraud_type,
                        chain_id,
                        hop_number,
                        parent_transaction_id,
                        chain_depth,
                        mule_score,
                        drain_ratio,
                        device_trust,
                        top_reasons,
                        pattern_badges,
                        case_id,
                        case_status,
                        assigned_team,
                        recommended_action
                    )
                    VALUES (
                        %(transaction_id)s,
                        %(timestamp)s,
                        %(sender_id)s,
                        %(receiver_id)s,
                        %(device_id)s,
                        %(ip_address)s,
                        %(region_name)s,
                        %(latitude)s,
                        %(longitude)s,
                        %(amount)s,
                        %(oldbalanceOrg)s,
                        %(newbalanceOrg)s,
                        %(oldbalanceDest)s,
                        %(newbalanceDest)s,
                        %(fraud_probability)s,
                        %(fusion_score)s,
                        %(verdict)s,
                        %(fraud_type)s,
                        %(chain_id)s,
                        %(hop_number)s,
                        %(parent_transaction_id)s,
                        %(chain_depth)s,
                        %(mule_score)s,
                        %(drain_ratio)s,
                        %(device_trust)s,
                        %(top_reasons)s,
                        %(pattern_badges)s,
                        %(case_id)s,
                        %(case_status)s,
                        %(assigned_team)s,
                        %(recommended_action)s
                    );
                    """,
                    enriched_tx
                )

                conn.commit()

            except requests.exceptions.RequestException:
                save_to_dead_letter_queue(tx, "API_CONNECTION_TIMEOUT")

        except Exception as e:
            conn.rollback()
            save_to_dead_letter_queue(tx, f"INTERNAL_ERROR_{str(e)[:120]}")

except KeyboardInterrupt:
    print("\n🛑 Consumer stopped.")

    try:
        cursor.close()
        conn.close()
    except Exception:
        pass

    sys.exit(0)
