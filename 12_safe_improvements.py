"""
12_safe_improvements.py

Reverting back to the proven "Safe" pipeline that scored 91.33, but adding 
two low-risk, highly logical features:
1. Rush Hour Flags (8-10 AM and 5-8 PM)
2. Geohash Neighbor Demand (Target encoding the parent Geohash region)
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor

def run_safe_improvements():
    print("Loading raw preprocessed data...")
    train_df = pd.read_csv("train_preprocessed.csv")
    test_df = pd.read_csv("test_preprocessed.csv")
    
    # 1. TEMPORAL FEATURES (Including Rush Hour Flag)
    print("Extracting Temporal Features & Rush Hour Flags...")
    for df in [train_df, test_df]:
        df['hour'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.hour
        df['minute'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.minute
        df['day_of_week'] = (df['day'] - 1) % 7
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        
        # Rush Hour Flags: Morning (8-10) and Evening (17-20)
        df['is_morning_rush'] = df['hour'].isin([8, 9, 10]).astype(int)
        df['is_evening_rush'] = df['hour'].isin([17, 18, 19, 20]).astype(int)
        
    train_df.drop(columns=['timestamp'], inplace=True)
    test_df.drop(columns=['timestamp'], inplace=True)
    
    # 2. GEOHASH TARGET ENCODING (Direct and Neighbors)
    print("Applying Safe Target Encoding to Geohash and Neighbors...")
    
    # Exact Geohash Target Encoding
    geo_demand = train_df.groupby('geohash')['demand'].mean().reset_index()
    geo_demand.rename(columns={'demand': 'avg_demand_per_geohash'}, inplace=True)
    
    # Geohash Neighbor Target Encoding (Using Length 5 Prefix to capture the broader neighborhood)
    train_df['geo_neighbor'] = train_df['geohash'].str[:5]
    test_df['geo_neighbor'] = test_df['geohash'].str[:5]
    
    neighbor_demand = train_df.groupby('geo_neighbor')['demand'].mean().reset_index()
    neighbor_demand.rename(columns={'demand': 'avg_demand_per_neighbor'}, inplace=True)
    
    # RoadType Target Encoding (Our proven MVP)
    road_demand = train_df.groupby('RoadType')['demand'].mean().reset_index()
    road_demand.rename(columns={'demand': 'avg_demand_per_road'}, inplace=True)
    
    # Merge them all
    for df in [train_df, test_df]:
        # We can't assign back to 'df' directly in a loop, need to merge individually
        pass
        
    train_df = pd.merge(train_df, geo_demand, on='geohash', how='left')
    test_df = pd.merge(test_df, geo_demand, on='geohash', how='left')
    
    train_df = pd.merge(train_df, neighbor_demand, on='geo_neighbor', how='left')
    test_df = pd.merge(test_df, neighbor_demand, on='geo_neighbor', how='left')
    
    train_df = pd.merge(train_df, road_demand, on='RoadType', how='left')
    test_df = pd.merge(test_df, road_demand, on='RoadType', how='left')
    
    # Fill any NaNs for test data
    overall_avg = train_df['demand'].mean()
    test_df['avg_demand_per_geohash'] = test_df['avg_demand_per_geohash'].fillna(overall_avg)
    test_df['avg_demand_per_neighbor'] = test_df['avg_demand_per_neighbor'].fillna(overall_avg)
    test_df['avg_demand_per_road'] = test_df['avg_demand_per_road'].fillna(overall_avg)
    
    # Drop string columns before training
    train_df.drop(columns=['geohash', 'geo_neighbor'], inplace=True)
    test_df.drop(columns=['geohash', 'geo_neighbor'], inplace=True)
    
    # 3. TRAINING THE SAFE 50/50 ENSEMBLE
    y_train = train_df['demand']
    X_train = train_df.drop(columns=['Index', 'demand'])
    X_test = test_df.drop(columns=['Index'])
    
    print("Training Perfected XGBoost...")
    xgb_model = XGBRegressor(
        n_estimators=350, learning_rate=0.067, max_depth=9, 
        subsample=0.94, colsample_bytree=0.88, random_state=42, n_jobs=-1
    )
    xgb_model.fit(X_train, y_train)
    xgb_preds = xgb_model.predict(X_test)
    
    print("Training LightGBM...")
    lgb_model = LGBMRegressor(
        n_estimators=400, learning_rate=0.05, max_depth=10, 
        subsample=0.9, colsample_bytree=0.9, random_state=42, verbosity=-1, n_jobs=-1
    )
    lgb_model.fit(X_train, y_train)
    lgb_preds = lgb_model.predict(X_test)
    
    # 4. FINAL BLEND
    print("Blending predictions (Safe 50/50)...")
    final_preds = (xgb_preds * 0.5) + (lgb_preds * 0.5)
    
    # Ensure no negatives
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("safe_improvements_submission.csv", index=False)
    print("Successfully created 'safe_improvements_submission.csv'!")

if __name__ == "__main__":
    run_safe_improvements()
