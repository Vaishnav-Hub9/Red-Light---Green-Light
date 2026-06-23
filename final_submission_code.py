"""
17_the_final_boss.py

This is it. The absolute peak. 
We are taking the proven 5-Fold Ensemble backbone and combining it with the 
two mathematically pure, leakage-free features we discovered from the Grandmaster:
1. Cyclical Sine/Cosine Time Encoding
2. Spatial Temperature Imputation (Neighborhood Medians)

We are NOT using the geohash x time-slot target encoding because we proved it causes target leakage on our short 1-day dataset.
"""

import pandas as pd
import numpy as np
import pygeohash as pgh
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from sklearn.model_selection import KFold

def run_final_boss():
    print("--- PHASE 1: PRISTINE FEATURE ENGINEERING ---")
    train_df = pd.read_csv("train_preprocessed.csv")
    test_df = pd.read_csv("test_preprocessed.csv")
    
    # 1. Cyclical Time Features
    for df in [train_df, test_df]:
        df['hour'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.hour
        df['minute'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.minute
        df['day_of_week'] = df['day'] % 7
        df['is_weekend'] = df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)
        
        # Minutes from midnight
        df['time_in_minutes'] = df['hour'] * 60 + df['minute']
        
        # Cyclical Sin/Cos
        df['time_sin'] = np.sin(2 * np.pi * df['time_in_minutes'] / 1440)
        df['time_cos'] = np.cos(2 * np.pi * df['time_in_minutes'] / 1440)
        
    train_df.drop(columns=['timestamp'], inplace=True)
    test_df.drop(columns=['timestamp'], inplace=True)
    
    # 2. Spatial Temperature Imputation
    for df in [train_df, test_df]:
        df['geo_prefix'] = df['geohash'].str[:5]
        
    temp_medians = train_df.groupby(['geo_prefix', 'day'])['Temperature'].median().reset_index()
    temp_medians.rename(columns={'Temperature': 'median_temp'}, inplace=True)
    
    train_df = pd.merge(train_df, temp_medians, on=['geo_prefix', 'day'], how='left')
    test_df = pd.merge(test_df, temp_medians, on=['geo_prefix', 'day'], how='left')
    
    train_df['Temperature'] = train_df['Temperature'].fillna(train_df['median_temp'])
    test_df['Temperature'] = test_df['Temperature'].fillna(test_df['median_temp'])
    
    global_temp = train_df['Temperature'].mean()
    train_df['Temperature'] = train_df['Temperature'].fillna(global_temp)
    test_df['Temperature'] = test_df['Temperature'].fillna(global_temp)
    
    train_df.drop(columns=['median_temp', 'geo_prefix'], inplace=True)
    test_df.drop(columns=['median_temp', 'geo_prefix'], inplace=True)
    
    # 3. Spatial Decoding (Lat/Lon)
    for df in [train_df, test_df]:
        coords = df['geohash'].apply(pgh.decode)
        df['latitude'] = [c[0] for c in coords]
        df['longitude'] = [c[1] for c in coords]
        
    # 4. Target Encoding (Averages)
    hourly_demand = train_df.groupby('hour')['demand'].mean().reset_index()
    hourly_demand.rename(columns={'demand': 'avg_demand_per_hour'}, inplace=True)
    
    location_demand = train_df.groupby(['latitude', 'longitude'])['demand'].mean().reset_index()
    location_demand.rename(columns={'demand': 'avg_demand_per_location'}, inplace=True)
    
    road_demand = train_df.groupby('RoadType')['demand'].mean().reset_index()
    road_demand.rename(columns={'demand': 'avg_demand_per_road'}, inplace=True)
    
    train_df = pd.merge(train_df, hourly_demand, on='hour', how='left')
    test_df = pd.merge(test_df, hourly_demand, on='hour', how='left')
    
    train_df = pd.merge(train_df, location_demand, on=['latitude', 'longitude'], how='left')
    test_df = pd.merge(test_df, location_demand, on=['latitude', 'longitude'], how='left')
    
    train_df = pd.merge(train_df, road_demand, on='RoadType', how='left')
    test_df = pd.merge(test_df, road_demand, on='RoadType', how='left')
    
    overall_avg = train_df['demand'].mean()
    test_df['avg_demand_per_location'] = test_df['avg_demand_per_location'].fillna(overall_avg)
    test_df['avg_demand_per_hour'] = test_df['avg_demand_per_hour'].fillna(overall_avg)
    test_df['avg_demand_per_road'] = test_df['avg_demand_per_road'].fillna(overall_avg)
    
    train_df.drop(columns=['geohash'], inplace=True)
    test_df.drop(columns=['geohash'], inplace=True)
    
    print("--- PHASE 2: 5-FOLD ENSEMBLE TRAINING ---")
    X = train_df.drop(columns=['Index', 'demand']).values
    y = train_df['demand'].values
    X_test = test_df.drop(columns=['Index']).values
    
    xgb_test_preds = np.zeros(len(test_df))
    lgb_test_preds = np.zeros(len(test_df))
    
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    
    for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
        print(f"--- Training FOLD {fold + 1} / 5 ---")
        X_tr, y_tr = X[train_idx], y[train_idx]
        
        xgb_model = XGBRegressor(
            n_estimators=350, learning_rate=0.067, max_depth=9, 
            subsample=0.94, colsample_bytree=0.88, random_state=42, n_jobs=-1
        )
        xgb_model.fit(X_tr, y_tr)
        xgb_test_preds += xgb_model.predict(X_test) / 5.0
        
        lgb_model = LGBMRegressor(
            n_estimators=400, learning_rate=0.05, max_depth=10, 
            subsample=0.9, colsample_bytree=0.9, random_state=42, verbosity=-1, n_jobs=-1
        )
        lgb_model.fit(X_tr, y_tr)
        lgb_test_preds += lgb_model.predict(X_test) / 5.0
        
    print("\nBlending the 5-Fold titans...")
    final_preds = (xgb_test_preds * 0.5) + (lgb_test_preds * 0.5)
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("final_boss_submission.csv", index=False)
    print("Successfully created 'final_boss_submission.csv'!")

if __name__ == "__main__":
    run_final_boss()
