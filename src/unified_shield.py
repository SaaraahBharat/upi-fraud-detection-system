import json
import requests
from kafka import KafkaConsumer
from intelligence import FraudGraphEngine #

# Initialize your Graph Engine
graph_engine = FraudGraphEngine() #

consumer = KafkaConsumer(
    "transactions", #
    bootstrap_servers="localhost:9092",
    auto_offset_reset="latest",
    value_deserializer=lambda x: json.loads(x.decode("utf-8"))
)

# Your FastAPI endpoint
API_URL = "http://127.0.0.1:8000/predict" #

print("🛡️ UNIFIED SHIELD ACTIVE: Monitoring Kafka & Graph Topology...")

for msg in consumer:
    tx = msg.value
    
    try:
        # 1. Get ML Prediction from FastAPI
        response = requests.post(API_URL, json=tx)
        res_data = response.json()
        is_fraud_ml = res_data["is_fraud"] #
        
        # 2. Update the Graph Engine (This handles the "Multi-Coordinated" logic)
        # Use placeholders if 'sender'/'receiver' aren't in your current Kafka dict
        sender = tx.get("nameOrig", "Unknown_Sender")
        receiver = tx.get("nameDest", "Unknown_Receiver")
        
        coordinated_targets = graph_engine.add_transaction(
            sender, receiver, tx['amount'], is_fraud_ml
        ) #

        # 3. The "Wow" Factor Console Output
        status = "🚨 ALERT" if is_fraud_ml else "✅ CLEAR"
        print(f"{status} | Amt: ₹{tx['amount']} | Region: {tx.get('region_name', 'Unknown')}")
        
        if coordinated_targets:
            print(f"   ↳ 🕸️ MULTI-COORDINATED THREAT: Flagged {len(coordinated_targets)} associated accounts!") #

    except Exception as e:
        print(f"❌ Processing Error: {e}")