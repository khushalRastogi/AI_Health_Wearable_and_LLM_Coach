# AI_Health_Wearable_and_LLM_Coach

# Overview
Build a wearable device that reads your heart rate and blood oxygen from a pulse sensor. A TinyML model on the microcontroller detects anomalies locally — no data leaves the device. -> (Currently using Smart Watch Data via Google Fit)

Deploying a TinyML model detects anomalies. When something is unusual, it syncs to a server where an LLM acts as a conversational health coach with your full biosignal history.

## Why This Is Exciting Right Now

Healthcare AI is exploding. Wearables + AI is the consumer edge of IoT. This project combines hardware electronics, signal processing, TinyML, and LLM reasoning in one system. A working health wearable demo is remarkable in a portfolio.

## How It Works — Data Flow

1. Sensor
(MAX30102 reads heart rate + blood oxygen (SpO2) every second)
→ Currently Using Smart Watch's Vitals Directly

2. TinyML on device → (Seperate from Vital Recording System)
Tiny anomaly detection model flags irregular patterns locally.

3. BLE/WiFi sync → No Seperate Sensor Data Sync as of now.
Flagged data syncs to a FastAPI server

4. RAG + history
LLM retrieves your last 30 days of health data

5. Conversation
"Your resting HR has been elevated 3 days — are you sleeping poorly?"

### Who to Follow for This Project
• Pete Warden (TinyML pioneer) — petewarden.com
• Vijay Janapa Reddi (Harvard TinyML) — @vj_reddi
• Edge Impulse YouTube channel

# Stack

## Wearable Hardware (Not Needed right now)
ESP32 microcontroller (~$8)
MAX30102 pulse oximeter sensor (~$5)
OLED display (optional, ~$4)

## TinyML (On-Device AI)
Edge Impulse (model training + deployment)
TFLite Micro (model runtime on ESP32)
Anomaly detection: Isolation Forest or autoencoder

## Backend / Server
FastAPI (REST API)
InfluxDB (time-series health data)
ChromaDB (vector store for health history)

## LLM Health Coach
LLM (Claude API / Ollama Mistral)
RAG over personal health history
Streamlit chat interface

# Roadmap

Step-by-step path from zero to working project. Each phase builds on the last.

1. Wire the Sensor (Week 1–2) - NOT DOING AS OF NOW
Connect MAX30102 to ESP32. Use an Arduino library to read heart rate and SpO2 values. Display them on Serial monitor. Electronics experience not needed — tutorials abound.

2. Collect Biosignal Data (Week 3)
Log 30 minutes of sensor readings to CSV. Include normal resting, after walking, after coffee. This is your training data for the TinyML model.

3. Train TinyML Model (Week 4)
Upload your CSV to Edge Impulse. Use their visual pipeline to train an anomaly detection model. Download a .tflite file and flash it to your ESP32. Now the device thinks.

4. Build the Backend (Week 5–6)
FastAPI server receives data from ESP32 via WiFi (HTTP POST). Store in InfluxDB. Visualize in Grafana. Build a simple REST endpoint: /health/data.

5. Add the LLM Coach (Week 7–8)
Index your InfluxDB health data into ChromaDB. Build a RAG chain. Connect to an LLM. Now you can ask: 'How has my resting HR trended this week?' and get accurate answers.

# Resources

Curated resources. Start from the top — each one unlocks a phase of the roadmap.

## Platform
Edge Impulse ↗
Industry-leading TinyML platform, free tier, great tutorials

## Hardware
ESP32 + MAX30102 (AliExpress/Amazon) ↗
Total hardware cost: ~$20

## Dataset
PhysioNet Biosignal Datasets ↗
Free, high-quality ECG/PPG datasets if you don't want to self-collect

## Course
TinyML EdX Course (Harvard) ↗
Pete Warden & Vijay Janapa Reddi — free audit

## Library
TFLite Micro for ESP32 ↗
Run ML models on microcontrollers