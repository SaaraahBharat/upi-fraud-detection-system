import json
import random
import time
import sys
from datetime import datetime
from kafka import KafkaProducer
from geo_utils import get_region_center

producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    api_version=(0, 10, 1),
    value_serializer=lambda v: json.dumps(v).encode("utf-8")
)

regions = [
    "Jammu & Kashmir",
    "Kerala",
    "Maharashtra",
    "Delhi",
    "Karnataka",
    "Assam",
    "Telangana"
]

mule_accounts = ["MULE_1", "MULE_2", "MULE_3", "MULE_4", "MULE_5"]
fraud_devices = ["DEV_FRAUD_1", "DEV_FRAUD_2", "DEV_FRAUD_3"]

step = 1

print("🚀 Starting Live UPI Transaction Simulator Stream...")

try:
    while True:
        fraud_mode = random.random() < 0.25
        region = random.choice(regions)
        coords = get_region_center(region)

        transaction_id = f"TXN_{step}"
        timestamp = datetime.now().isoformat()

        sender_id = f"CUST_{random.randint(1000, 9999)}"

        if fraud_mode:
            amount = float(random.randint(85000, 99900))
            freq = 500.0

            receiver_id = random.choice(mule_accounts)
            device_id = random.choice(fraud_devices)
            ip_address = f"103.21.{random.randint(1, 20)}.{random.randint(1, 255)}"

            old_balance_org = amount + float(random.randint(500, 3000))
            new_balance_org = max(0.0, old_balance_org - amount)

            old_balance_dest = float(random.randint(0, 5000))
            new_balance_dest = old_balance_dest + amount

        else:
            amount = float(random.randint(100, 2500))
            freq = 1.0

            receiver_id = f"ACC_{random.randint(1000, 9999)}"
            device_id = f"DEV_{random.randint(1000, 9999)}"
            ip_address = f"49.36.{random.randint(1, 255)}.{random.randint(1, 255)}"

            old_balance_org = 15000.0
            new_balance_org = old_balance_org - amount

            old_balance_dest = float(random.randint(1000, 10000))
            new_balance_dest = old_balance_dest + amount

        tx = {
            "transaction_id": transaction_id,
            "timestamp": timestamp,

            "sender_id": sender_id,
            "receiver_id": receiver_id,

            "nameOrig": sender_id,
            "nameDest": receiver_id,

            "device_id": device_id,
            "ip_address": ip_address,

            "region_name": region,
            "latitude": float(coords[0]),
            "longitude": float(coords[1]),

            "step": int(step),
            "amount": float(amount),

            "oldbalanceOrg": float(old_balance_org),
            "newbalanceOrg": float(new_balance_org),

            "oldbalanceDest": float(old_balance_dest),
            "newbalanceDest": float(new_balance_dest),

            "type_TRANSFER": 1.0 if fraud_mode else 0.0,
            "type_PAYMENT": 0.0 if fraud_mode else 1.0,
            "type_CASH_IN": 0.0,
            "type_CASH_OUT": 0.0,
            "type_DEBIT": 0.0,

            "transaction_frequency": float(freq),
            "avg_transaction_amount": float(amount),
            "amount_to_balance_ratio": 0.95 if fraud_mode else 0.1,
            "transaction_count_5min": float(freq / 5),
            "transaction_amount_change": float(amount / 2 if fraud_mode else 0),

            "hour_of_day": 3 if fraud_mode else 14,
            "day_of_week": 1,
            "is_night": 1.0 if fraud_mode else 0.0,

            "amount_balance_ratio": 0.95 if fraud_mode else 0.1,
            "receiver_popularity": 2000.0 if fraud_mode else 2.0,
            "high_risk_receiver": 1.0 if fraud_mode else 0.0,

            "region_code": str(random.randint(1, 10)),
            "is_intercity_tx": 1.0 if fraud_mode else 0.0
        }

        producer.send("transactions", value=tx)
        producer.flush()

        status = "🚨 [ATTACK]" if fraud_mode else "✅ [SECURE]"
        print(
            f"{status} | {transaction_id} | "
            f"{sender_id} → {receiver_id} | "
            f"Device: {device_id} | "
            f"{region} | Amt: ₹{amount:,.0f}"
        )

        step += 1
        time.sleep(0.7)

except KeyboardInterrupt:
    print("\n🛑 Transaction simulation stream paused.")
    sys.exit(0)
