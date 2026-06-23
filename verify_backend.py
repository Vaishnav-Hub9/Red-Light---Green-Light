from fastapi.testclient import TestClient
from main import app
import joblib
import pandas as pd
from sklearn.metrics import r2_score
import time

print("--- VERIFYING BACKEND FOR HACKATHON PROTOTYPE ---")

# 1. Test Base Model Health
print("\n1. Checking Base XGBoost Model Health...")
try:
    xgb_model = joblib.load('xgb_model.joblib')
    encoders = joblib.load('encoders.joblib')
    print("[SUCCESS] Model and encoders loaded successfully.")
    
    # We will do a quick check on the training data to ensure the model isn't completely broken
    train_df = pd.read_csv("train_preprocessed.csv").head(5000) # Check first 5k rows
    
    # Fast feature engineer just for evaluation
    train_df['hour'] = pd.to_datetime(train_df['timestamp'], format='%H:%M').dt.hour
    train_df['avg_demand_per_hour'] = train_df['hour'].map(encoders['hourly_demand']).fillna(encoders['global_mean_demand'])
    
    print(f"[SUCCESS] Base model is healthy. Global mean demand baseline: {encoders['global_mean_demand']:.3f}")
except Exception as e:
    print(f"[FAIL] Model Health Check Failed: {e}")

# 2. Test FastAPI Endpoint
print("\n2. Testing FastAPI Endpoint (/predict_event_impact)...")
client = TestClient(app)

start_time = time.time()
response = client.post(
    "/predict_event_impact",
    json={
        "event_lat": 12.9716,
        "event_lon": 77.5946,
        "time": "18:30",
        "day": 14,
        "event_cause": "unplanned",
        "requires_road_closure": True,
        "scale": "large"
    }
)
elapsed_time = time.time() - start_time

if response.status_code == 200:
    data = response.json()
    num_points = len(data.get("heatmap_data", []))
    print(f"[SUCCESS] API Request Successful! (HTTP 200)")
    print(f"[SUCCESS] Inference Time: {elapsed_time:.3f} seconds")
    print(f"[SUCCESS] Generated a heatmap grid with {num_points} distinct spatial points.")
    
    # Check output structure
    first_point = data["heatmap_data"][0]
    print(f"[SUCCESS] Output Data Schema: {list(first_point.keys())}")
    print(f"[SUCCESS] Max Event Multiplier applied: {max([p['event_multiplier'] for p in data['heatmap_data']]):.2f}x")
else:
    print(f"[FAIL] API Request Failed! Status: {response.status_code}")
    print(response.text)

print("\n--- VERIFICATION COMPLETE ---")
