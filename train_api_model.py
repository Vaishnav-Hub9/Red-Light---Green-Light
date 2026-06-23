import pandas as pd
import numpy as np
import pygeohash as pgh
import joblib
from xgboost import XGBRegressor
import warnings
warnings.filterwarnings('ignore')

def train_and_save_model():
    print("Loading preprocessed training data...")
    train_df = pd.read_csv("train_preprocessed.csv")
    
    print("Engineering leakage-free features...")
    # 1. Cyclical Time
    train_df['hour'] = pd.to_datetime(train_df['timestamp'], format='%H:%M').dt.hour
    train_df['minute'] = pd.to_datetime(train_df['timestamp'], format='%H:%M').dt.minute
    train_df['day_of_week'] = train_df['day'] % 7
    train_df['is_weekend'] = train_df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)
    train_df['time_in_minutes'] = train_df['hour'] * 60 + train_df['minute']
    train_df['time_sin'] = np.sin(2 * np.pi * train_df['time_in_minutes'] / 1440)
    train_df['time_cos'] = np.cos(2 * np.pi * train_df['time_in_minutes'] / 1440)
    
    # 2. Spatial Imputation & Decoding
    train_df['geo_prefix'] = train_df['geohash'].str[:5]
    temp_medians = train_df.groupby(['geo_prefix', 'day'])['Temperature'].median().reset_index()
    temp_medians.rename(columns={'Temperature': 'median_temp'}, inplace=True)
    train_df = pd.merge(train_df, temp_medians, on=['geo_prefix', 'day'], how='left')
    global_temp = train_df['Temperature'].mean()
    train_df['Temperature'] = train_df['Temperature'].fillna(train_df['median_temp']).fillna(global_temp)
    
    coords = train_df['geohash'].apply(pgh.decode)
    train_df['latitude'] = [c[0] for c in coords]
    train_df['longitude'] = [c[1] for c in coords]
    
    # 3. Target Encodings
    hourly_demand = train_df.groupby('hour')['demand'].mean().to_dict()
    location_demand = train_df.groupby(['latitude', 'longitude'])['demand'].mean().to_dict()
    road_demand = train_df.groupby('RoadType')['demand'].mean().to_dict()
    
    train_df['avg_demand_per_hour'] = train_df['hour'].map(hourly_demand)
    train_df['avg_demand_per_road'] = train_df['RoadType'].map(road_demand)
    
    # Fast location map
    def get_loc_demand(lat, lon):
        return location_demand.get((lat, lon), train_df['demand'].mean())
        
    train_df['avg_demand_per_location'] = train_df.apply(lambda row: get_loc_demand(row['latitude'], row['longitude']), axis=1)
    
    # Prepare features
    features = [
        'day', 'Temperature', 'is_weekend', 'time_sin', 'time_cos', 
        'latitude', 'longitude', 'avg_demand_per_hour', 
        'avg_demand_per_location', 'avg_demand_per_road'
    ]
    
    X = train_df[features].values
    y = train_df['demand'].values
    
    print("Training XGBoost Model for API...")
    model = XGBRegressor(
        n_estimators=100, # Fast training for prototype
        learning_rate=0.08, 
        max_depth=7, 
        subsample=0.9, 
        random_state=42, 
        n_jobs=-1
    )
    model.fit(X, y)
    
    print("Saving model and encoders...")
    joblib.dump(model, 'xgb_model.joblib')
    
    encoders = {
        'hourly_demand': hourly_demand,
        'location_demand': location_demand,
        'road_demand': road_demand,
        'global_mean_demand': train_df['demand'].mean(),
        'global_temp': global_temp
    }
    joblib.dump(encoders, 'encoders.joblib')
    print("Done! Artifacts saved as xgb_model.joblib and encoders.joblib")

if __name__ == "__main__":
    train_and_save_model()
