"""
08_the_final_push.py

The ultimate script to break the 91 ceiling.
Adds advanced Spatial (Distance to Hotspots) and Temporal (Total Minutes) features,
and uses CatBoost's native Categorical Engine blended with our perfectly tuned XGBoost.
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from catboost import CatBoostRegressor

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculates the great circle distance between two points on the earth."""
    # Convert decimal degrees to radians 
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a)) 
    r = 6371 # Radius of earth in kilometers
    return c * r

def run_final_push(train_path: str, test_path: str) -> None:
    print("Loading feature engineered data...")
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    
    # --- 1. ADVANCED FEATURE ENGINEERING ---
    print("Adding advanced Spatial and Temporal features...")
    
    # Feature A: Total minutes into the day (captures the exact flow of time better than raw hour/minute)
    train_df['time_in_minutes'] = train_df['hour'] * 60 + train_df['minute']
    test_df['time_in_minutes'] = test_df['hour'] * 60 + test_df['minute']
    
    # Feature B: Distance to the Absolute Busiest Hotspot ("Downtown Factor")
    # Find the coordinate with the highest historical demand
    hottest_location = train_df.groupby(['latitude', 'longitude'])['demand'].mean().idxmax()
    hot_lat, hot_lon = hottest_location
    
    train_df['distance_to_hotspot'] = haversine_distance(train_df['latitude'], train_df['longitude'], hot_lat, hot_lon)
    test_df['distance_to_hotspot'] = haversine_distance(test_df['latitude'], test_df['longitude'], hot_lat, hot_lon)
    
    # Prepare datasets for training
    X_train = train_df.drop(columns=['Index', 'demand'])
    y_train = train_df['demand']
    X_test = test_df.drop(columns=['Index'])
    
    # --- 2. THE DUAL AI ENGINE ---
    
    # Engine 1: Our Perfectly Tuned XGBoost
    print("Training perfectly tuned XGBoost...")
    xgb_model = XGBRegressor(
        n_estimators=350, learning_rate=0.067, max_depth=9, 
        subsample=0.94, colsample_bytree=0.88, random_state=42, n_jobs=-1
    )
    xgb_model.fit(X_train, y_train)
    xgb_preds = xgb_model.predict(X_test)
    
    # Engine 2: CatBoost's Native Categorical Engine
    # CatBoost works mathematically different than XGBoost. If we tell it which columns are categorical,
    # it uses a proprietary internal algorithm to process them perfectly without causing overfitting.
    print("Training CatBoost Native Categorical Engine...")
    cat_features = ['RoadType', 'Weather', 'LargeVehicles', 'Landmarks', 'neighborhood', 'day_of_week']
    
    cat_model = CatBoostRegressor(
        iterations=500,
        learning_rate=0.05,
        depth=8,
        cat_features=cat_features,
        random_seed=42,
        verbose=0,
        thread_count=-1
    )
    cat_model.fit(X_train, y_train)
    cat_preds = cat_model.predict(X_test)
    
    # --- 3. THE SAFE ENSEMBLE ---
    # As we learned, a simple 50/50 blend beats complex Stacking because it doesn't overfit!
    print("Blending predictions (50/50)...")
    final_preds = (xgb_preds * 0.5) + (cat_preds * 0.5)
    
    # Prevent negative predictions
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("final_push_submission.csv", index=False)
    print("Successfully created 'final_push_submission.csv'! The ultimate model.")

if __name__ == "__main__":
    run_final_push("train_features_final.csv", "test_features_final.csv")
