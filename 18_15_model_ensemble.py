"""
18_15_model_ensemble.py

The 15-Model Titan.
5-Fold CV using:
- XGBoost (Perfectly Tuned)
- LightGBM (Perfectly Tuned, native categorical handling)
- CatBoost (Native categorical handling)
"""

import pandas as pd
import numpy as np
import pygeohash as pgh
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from catboost import CatBoostRegressor
from sklearn.model_selection import KFold
from sklearn.preprocessing import LabelEncoder

def run_15_model_ensemble():
    print("--- PHASE 1: PRISTINE FEATURE ENGINEERING ---")
    train_df = pd.read_csv("train_preprocessed.csv")
    test_df = pd.read_csv("test_preprocessed.csv")
    
    # 1. Cyclical Time Features
    for df in [train_df, test_df]:
        df['hour'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.hour
        df['minute'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.minute
        df['day_of_week'] = df['day'] % 7
        df['is_weekend'] = df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)
        
        df['time_in_minutes'] = df['hour'] * 60 + df['minute']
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
    
    train_df.drop(columns=['median_temp'], inplace=True)
    test_df.drop(columns=['median_temp'], inplace=True)
    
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
    
    # We drop geohash and geo_prefix because their high cardinality causes CatBoost to take 30+ minutes
    train_df.drop(columns=['geohash', 'geo_prefix'], inplace=True)
    test_df.drop(columns=['geohash', 'geo_prefix'], inplace=True)
    
    print("--- PHASE 2: 15-MODEL ENSEMBLE TRAINING ---")
    X = train_df.drop(columns=['Index', 'demand'])
    y = train_df['demand'].values
    X_test = test_df.drop(columns=['Index'])
    
    # Store indices of categorical columns for LightGBM and CatBoost
    cat_cols_names = ['RoadType', 'Weather']
    cat_indices = [X.columns.get_loc(c) for c in cat_cols_names]
    
    # Ensure categorical columns are int for CatBoost
    for col in cat_cols_names:
        X[col] = X[col].astype(int)
        X_test[col] = X_test[col].astype(int)
    
    xgb_test_preds = np.zeros(len(test_df))
    lgb_test_preds = np.zeros(len(test_df))
    cat_test_preds = np.zeros(len(test_df))
    
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    
    for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
        print(f"--- Training FOLD {fold + 1} / 5 ---")
        X_tr, y_tr = X.iloc[train_idx], y[train_idx]
        
        # 1. XGBoost
        xgb_model = XGBRegressor(
            n_estimators=350, learning_rate=0.067, max_depth=9, 
            subsample=0.94, colsample_bytree=0.88, random_state=42, n_jobs=-1
        )
        xgb_model.fit(X_tr, y_tr)
        xgb_test_preds += xgb_model.predict(X_test) / 5.0
        
        # 2. LightGBM (Using Perfected Optuna Parameters)
        lgb_model = LGBMRegressor(
            n_estimators=624, learning_rate=0.05536, max_depth=11, 
            num_leaves=82, subsample=0.8814, colsample_bytree=0.8816, 
            random_state=42, verbosity=-1, n_jobs=-1
        )
        lgb_model.fit(X_tr, y_tr, categorical_feature=cat_indices)
        lgb_test_preds += lgb_model.predict(X_test) / 5.0
        
        # 3. CatBoost
        cat_model = CatBoostRegressor(
            iterations=500, learning_rate=0.06, depth=8,
            random_seed=42, verbose=0, thread_count=-1
        )
        cat_model.fit(X_tr, y_tr, cat_features=cat_indices)
        cat_test_preds += cat_model.predict(X_test) / 5.0
        
    print("\nBlending the 15-Model Titan (33/33/33)...")
    final_preds = (xgb_test_preds * (1/3)) + (lgb_test_preds * (1/3)) + (cat_test_preds * (1/3))
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("15_model_submission.csv", index=False)
    print("Successfully created '15_model_submission.csv'!")

if __name__ == "__main__":
    run_15_model_ensemble()
