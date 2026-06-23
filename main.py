from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pandas as pd
import numpy as np
import joblib
import math
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Astram Event Traffic Impact API")

# Allow CORS for React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load Models
print("Loading ML models and encoders...")
try:
    xgb_model = joblib.load('xgb_model.joblib')
    encoders = joblib.load('encoders.joblib')
    print("Models loaded successfully!")
except Exception as e:
    print(f"Warning: Could not load models. Run train_api_model.py first. Error: {e}")

class EventPayload(BaseModel):
    event_lat: float
    event_lon: float
    time: str # HH:MM format
    day: int
    event_cause: str # 'unplanned', 'planned', 'breakdown', 'accident'
    requires_road_closure: bool
    scale: str = "medium" # 'small', 'medium', 'large'

def generate_grid(center_lat, center_lon, radius_km, step_km=0.5):
    """Generates a grid of lat/lon points around the epicenter."""
    lat_step = step_km / 111.0 # 1 degree lat is ~111km
    lon_step = step_km / (111.0 * math.cos(math.radians(center_lat)))
    
    points = []
    # Grid steps
    steps = int(radius_km / step_km)
    for i in range(-steps, steps + 1):
        for j in range(-steps, steps + 1):
            lat = center_lat + i * lat_step
            lon = center_lon + j * lon_step
            # Calculate actual distance to ensure it's within radius
            dist = math.sqrt((i*step_km)**2 + (j*step_km)**2)
            if dist <= radius_km:
                points.append({"latitude": lat, "longitude": lon, "distance_km": dist})
    return pd.DataFrame(points)

def calculate_event_multiplier(event_cause, requires_road_closure, scale):
    """Derives impact multiplier based on Astram event semantics"""
    base = 1.0
    if requires_road_closure:
        base += 1.0
    
    if event_cause.lower() in ['accident', 'breakdown']:
        base += 0.8
    elif event_cause.lower() == 'unplanned':
        base += 0.5
    
    scale_mult = {'small': 1.0, 'medium': 1.5, 'large': 2.5}
    return base * scale_mult.get(scale.lower(), 1.0)

@app.post("/predict_event_impact")
async def predict_event_impact(payload: EventPayload):
    try:
        # 1. Generate spatial grid around event (3km radius)
        grid_df = generate_grid(payload.event_lat, payload.event_lon, radius_km=3.0, step_km=0.3)
        
        # 2. Time processing
        hour = int(payload.time.split(':')[0])
        minute = int(payload.time.split(':')[1])
        day_of_week = payload.day % 7
        is_weekend = 1 if day_of_week >= 5 else 0
        time_in_minutes = hour * 60 + minute
        time_sin = np.sin(2 * np.pi * time_in_minutes / 1440)
        time_cos = np.cos(2 * np.pi * time_in_minutes / 1440)
        
        # 3. Add features to grid
        grid_df['day'] = payload.day
        grid_df['Temperature'] = encoders['global_temp'] # Fallback
        grid_df['is_weekend'] = is_weekend
        grid_df['time_sin'] = time_sin
        grid_df['time_cos'] = time_cos
        
        grid_df['avg_demand_per_hour'] = encoders['hourly_demand'].get(hour, encoders['global_mean_demand'])
        
        # Map nearest road type / location demand (Simulated fallback for API)
        grid_df['avg_demand_per_road'] = encoders['global_mean_demand'] 
        grid_df['avg_demand_per_location'] = grid_df.apply(
            lambda r: encoders['location_demand'].get((round(r['latitude'],3), round(r['longitude'],3)), encoders['global_mean_demand']), 
            axis=1
        )
        
        # Prepare features for XGBoost
        features = [
            'day', 'Temperature', 'is_weekend', 'time_sin', 'time_cos', 
            'latitude', 'longitude', 'avg_demand_per_hour', 
            'avg_demand_per_location', 'avg_demand_per_road'
        ]
        
        # 4. Predict Base Demand
        X = grid_df[features].values
        base_predictions = xgb_model.predict(X)
        
        # 5. Apply Event Spatial Impact Decay
        max_multiplier = calculate_event_multiplier(payload.event_cause, payload.requires_road_closure, payload.scale)
        
        # Exponential decay: impact halves every 1 km
        grid_df['event_multiplier'] = grid_df['distance_km'].apply(lambda d: 1.0 + (max_multiplier - 1.0) * math.exp(-d * 0.7))
        grid_df['predicted_demand'] = base_predictions * grid_df['event_multiplier']
        
        # Format for React/Deck.gl (Return list of dicts)
        response_data = []
        for _, row in grid_df.iterrows():
            response_data.append({
                "position": [row['longitude'], row['latitude']], # Deck.gl uses [lon, lat]
                "weight": float(row['predicted_demand']),
                "base_demand": float(base_predictions[int(_)]),
                "event_multiplier": float(row['event_multiplier']),
                "distance_km": float(row['distance_km'])
            })
            
        return {"event_epicenter": [payload.event_lon, payload.event_lat], "heatmap_data": response_data}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
