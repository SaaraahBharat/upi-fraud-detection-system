# Real-Time UPI Fraud Detection & Intelligence System

A real-time fraud detection and investigation platform for simulating, detecting, explaining, and visualizing suspicious UPI-style financial transactions.

The system combines machine learning, Kafka event streaming, FastAPI inference, rule-based fraud intelligence, PostgreSQL persistence, network/mule analysis, and a Streamlit investigation dashboard into a single end-to-end fraud monitoring pipeline.

---

## Overview

Most fraud-detection projects stop at training a classification model on a static dataset. This project extends that idea into a full real-time monitoring architecture.

A historical transaction dataset is used for feature engineering and model development, while a live transaction producer generates UPI-like events that are streamed through Kafka in real time.

Each transaction is evaluated using:

- XGBoost fraud prediction
- SHAP-based explainability
- Transaction velocity analysis
- Balance-drain behavior detection
- Mule-account indicators
- Device behavior signals
- Transaction-network analysis
- Rule-based fraud detection
- Composite fraud-risk scoring

Detected events are persisted in PostgreSQL and surfaced through a real-time Streamlit fraud investigation dashboard.

---

## System Architecture

```mermaid
flowchart LR

    A[Historical Transaction Dataset] --> B[Feature Engineering]
    B --> C[XGBoost Fraud Model]

    D[Live Transaction Simulator] --> E[Kafka Producer]
    E --> F[Kafka Topic: transactions]

    F --> G[Fraud Consumer]

    G --> H[FastAPI ML Service]
    C --> H

    H --> I[XGBoost Prediction]
    I --> J[SHAP Explainability]

    J --> G

    G --> K[Velocity & Fraud Rules]
    K --> L[Fraud Intelligence Engine]
    L --> M[Fusion Risk Score]

    M --> N[(PostgreSQL)]
    N --> O[Streamlit War Room]

    O --> P[Fraud Analysts]
```

---

## Key Features

### Machine Learning Fraud Detection

A trained XGBoost model calculates the probability that a given transaction is fraudulent. The prediction API automatically maps incoming transaction attributes to the feature set expected by the model.

Example response:

```json
{
  "verdict": "BLOCK TRANSACTION",
  "fraud_probability": 0.9421,
  "top_reasons": [
    "amount_balance_ratio (High Risk)",
    "transaction_count_5min (High Risk)",
    "high_risk_receiver (High Risk)"
  ]
}
```

### SHAP Explainability

Predictions are explained using SHAP's TreeExplainer. Rather than returning a bare probability, the service identifies the features that most influenced each decision, giving analysts insight into *why* a transaction was flagged.

### Real-Time Kafka Streaming

Transactions are continuously published to the Kafka topic `transactions`. Kafka decouples transaction generation from fraud detection, allowing the system to operate as an event-driven financial monitoring platform.

Current development configuration:

```text
Kafka Broker: localhost:9092
Topic: transactions
```

### Hybrid Fraud Intelligence

ML predictions are combined with behavioral and transactional rules. The consumer evaluates:

| Signal | Description |
|---|---|
| Receiver Velocity | Multiple payments arriving at the same receiver within a short window |
| Device Velocity | A single device generating many transactions in a short interval |
| Device-to-Receiver Spread | One device interacting with several receiver accounts |
| Sender Burst Detection | Abnormal transaction frequency from the same sender |
| Balance Drain Detection | Transactions attempting to move a large share of the sender's balance |
| Mule Account Detection | Receivers matching known mule-account patterns receive elevated risk weighting |

---

## Fraud Pattern Classification

| Fraud Pattern | Description |
|---|---|
| Balance Drain | A large transaction removes most of the sender's balance |
| Multi-Hop Laundering | Suspicious movement across several connected accounts |
| Mule Collection | Transactions involving suspected mule receiver accounts |
| Suspicious Velocity | Abnormally high transaction frequency |
| Normal UPI Flow | No significant fraud indicators detected |

---

## Fusion Risk Score

Rather than relying solely on the ML output, the system computes a composite **Fusion Score** from multiple signals:

```text
ML Probability
      +
Transaction Amount Risk
      +
Balance Drain Ratio
      +
Velocity Behavior
      +
Network / Chain Depth
      +
Mule Account Signal
      ↓
Final Fusion Risk Score
```

This hybrid approach combines machine learning with domain-informed rules for more robust detection.

---

## Automated Fraud Response

| Risk Level | Recommended Action |
|---|---|
| Low | Allow |
| Moderate | Monitor |
| High | Escalate + Watchlist |
| Critical | Freeze + Trace Chain |

Cases can also be routed to designated teams, including Auto Clear, Bank Operations, Fraud Analyst, and Cyber Cell.

---

## Network & Mule Intelligence

A graph-based intelligence engine, built with NetworkX, models transactions as directed relationships between accounts:

```text
Sender
   │
   ▼
Intermediate Account
   │
   ▼
Mule Account
   │
   ▼
Possible Cash-Out
```

When an account is flagged as suspicious, connected accounts can be traced to uncover coordinated fraud networks and upstream feeder accounts.

---

## Geographic Fraud Intelligence

Transactions carry simulated geographic metadata across Indian regions, including Maharashtra, Delhi, Karnataka, Kerala, Telangana, Assam, and Jammu & Kashmir. This data drives the dashboard's visualizations of transaction activity and suspicious movement patterns.

---

## Real-Time Fraud War Room

The Streamlit dashboard provides an analyst-facing fraud investigation interface, including:

- **National Threat Monitoring** — geographic visualization of suspicious activity across India
- **Live Alert Feed** — a continuously updating stream of processed transactions
- **Fraud Case Queue** — transactions prioritized by risk and recommended response
- **Mule Intelligence** — investigation of suspected mule receivers and sender networks
- **Device Intelligence** — analysis of high-risk devices and behavior
- **Multi-Hop Transaction Analysis** — visualization of suspicious flows across accounts
- **Fraud Investigation Reports** — exportable case reports for further analysis

---

## Technology Stack

| Layer | Technology |
|---|---|
| Programming Language | Python |
| Machine Learning | XGBoost |
| Explainable AI | SHAP |
| Streaming | Apache Kafka |
| API | FastAPI |
| API Server | Uvicorn |
| Data Processing | Polars / Pandas |
| Database | PostgreSQL |
| Dashboard | Streamlit |
| Visualization | Plotly |
| Geographic Visualization | Folium |
| Graph Intelligence | NetworkX |
| Report Generation | ReportLab |
| Large Dataset Storage | Git LFS |

---

## Project Structure

```text
upi-fraud-detection-system/
│
├── data/
│   └── transactions.csv
│
├── models/
│   ├── fraud_detector_v1.json
│   └── fraud_detector_v1_clean.json
│
├── src/
│   ├── analysis.py
│   ├── app.py
│   ├── consumer.py
│   ├── dashboard.py
│   ├── features.py
│   ├── geo_utils.py
│   ├── intelligence.py
│   ├── load_data.py
│   ├── model.py
│   ├── producer.py
│   ├── tests.py
│   └── unified_shield.py
│
├── check_model.py
├── simulator.py
├── requirements.txt
├── .env.example
├── .gitattributes
├── .gitignore
└── README.md
```

---

## Dataset

The repository includes the original transaction dataset at `data/transactions.csv`. At approximately 690 MB, it is stored via Git LFS rather than standard Git storage.

After cloning, install and pull LFS assets:

```bash
git lfs install
git lfs pull
```

Processed datasets are intentionally excluded from version control, as they can be regenerated via the feature-engineering pipeline. Examples include:

```text
transactions_with_features.csv
transactions_features.parquet
transactions_features_cleaned.parquet
```

---

## Feature Engineering

`src/features.py` generates the additional signals used for fraud detection:

**Temporal Features**
```text
hour_of_day
day_of_week
is_night
```

**Balance Features**
```text
amount_balance_ratio
balance_error
dest_balance_error
```

**Receiver Behavior**
```text
receiver_popularity
high_risk_receiver
```

**Transaction Velocity**
```text
transaction_count_5min
```

**Geographic Signals**
```text
region_code
is_intercity_tx
```

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/SaaraahBharat/upi-fraud-detection-system.git
cd upi-fraud-detection-system
```

### 2. Download Git LFS files

```bash
git lfs install
git lfs pull
```

### 3. Create a Python virtual environment

**Windows**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Configuration

Database credentials are not stored in the repository. A template is provided in `.env.example`.

Required variables:

```env
FRAUD_DB_NAME=fraud_db
FRAUD_DB_USER=postgres
FRAUD_DB_PASSWORD=your_password_here
FRAUD_DB_HOST=localhost
FRAUD_DB_PORT=5432
```

Never commit real database credentials to Git.

---

## Running the System

The system is composed of several independent services. Start them in the following order.

### 1. Start PostgreSQL

Ensure PostgreSQL is running and the fraud database (`fraud_db`) is available. The fraud consumer stores transaction intelligence in the `fraud_alerts` table.

### 2. Start Kafka

Ensure Kafka is available at `localhost:9092`. The application uses the `transactions` topic.

### 3. Start the Fraud Prediction API

```bash
python src/app.py
```

The FastAPI service runs at `http://127.0.0.1:8001`, exposing the prediction endpoint `POST /predict`.

### 4. Start the Fraud Consumer

```bash
python src/consumer.py
```

The consumer:
1. Reads transactions from Kafka
2. Calculates behavioral velocity
3. Calls the ML prediction API
4. Applies fraud rules
5. Calculates the fusion risk score
6. Generates fraud intelligence
7. Stores the result in PostgreSQL

### 5. Start the Transaction Producer

```bash
python src/producer.py
```

The producer continuously generates UPI-like transactions and publishes them to Kafka, simulating both normal activity and attack behavior.

### 6. Start the Dashboard

```bash
streamlit run src/dashboard.py
```

The fraud investigation dashboard opens in your browser.

---

## Real-Time Processing Flow

```text
Transaction
     ↓
Kafka Producer
     ↓
Kafka Topic
     ↓
Fraud Consumer
     ↓
FastAPI
     ↓
XGBoost
     ↓
SHAP Explanation
     ↓
Behavioral Rules
     ↓
Fusion Risk Score
     ↓
Fraud Classification
     ↓
PostgreSQL
     ↓
Streamlit Fraud War Room
```

---

## Fault Tolerance

If the prediction API or processing pipeline fails, transactions are written to `failed_tx_log.json`. This acts as a simple dead-letter queue (DLQ), ensuring failed transactions can be investigated or replayed rather than silently lost.

---

## Security

Sensitive configuration is excluded from version control, including `.env`, `venv/`, `__pycache__/`, generated datasets, runtime logs, and IDE configuration. An `.env.example` file documents required configuration without exposing credentials.

---

## Project Scope

This project is an educational and research prototype. The geographic information, transaction simulation, fraud rules, and automated actions are intended to demonstrate fraud-detection concepts and should not be treated as production banking controls.

A production deployment would additionally require:

- Authentication and authorization
- Encrypted communication
- Model monitoring
- Schema validation
- Data governance
- Regulatory compliance
- Audit logging
- Highly available Kafka infrastructure
- Secure secret management
- Production-grade observability

---

## Future Improvements

- Replay historical transactions directly through Kafka
- Real-time model monitoring and drift detection
- Fraud-ring detection using graph algorithms
- Graph database integration
- Device fingerprinting
- IP reputation scoring
- Analyst feedback loops
- Automated model retraining
- Kafka dead-letter topics
- Dockerized deployment
- Kubernetes deployment
- Prometheus/Grafana monitoring
- Role-based fraud investigation workflows

---

## Author

**Saaraah Bharat**
GitHub: [SaaraahBharat](https://github.com/SaaraahBharat)

