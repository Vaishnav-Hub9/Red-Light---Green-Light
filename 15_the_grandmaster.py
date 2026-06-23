"""
15_the_grandmaster.py

Implementing the exact Grandmaster recipe found by the user:
1. Geohash x Time-Slot Target Encoding
2. Cyclical Sin/Cos Encoding for Time
3. Spatial Temperature Imputation
4. 2000-Tree LightGBM with Regularization
"""

import pandas as pd
import numpy as np
from lightgbm import LGBMRegressor

def run_grandmaster_recipe():
    print("Loading raw preprocessed data...")
    train_df = pd.read_csv("train_preprocessed.csv")
    test_df = pd.read_csv("test_preprocessed.csv")
    
    # --- 1. TIME FEATURES & CYCLICAL ENCODING ---
    print("Applying Cyclical Time Encoding...")
    for df in [train_df, test_df]:
        df['hour'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.hour
        df['minute'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.minute
        
        # Minutes from midnight
        df['time_in_minutes'] = df['hour'] * 60 + df['minute']
        
        # Sin/Cos Encoding (1440 minutes in a day)
        # This makes 23:45 mathematically close to 00:00
        df['time_sin'] = np.sin(2 * np.pi * df['time_in_minutes'] / 1440)
        df['time_cos'] = np.cos(2 * np.pi * df['time_in_minutes'] / 1440)
        
    train_df.drop(columns=['timestamp'], inplace=True)
    test_df.drop(columns=['timestamp'], inplace=True)
    
    # --- 2. TEMPERATURE IMPUTATION ---
    print("Imputing Temperature via Spatial Medians...")
    # Add geohash prefix (neighborhood)
    for df in [train_df, test_df]:
        df['geo_prefix'] = df['geohash'].str[:5]
        
    # Calculate medians on train
    temp_medians = train_df.groupby(['geo_prefix', 'day'])['Temperature'].median().reset_index()
    temp_medians.rename(columns={'Temperature': 'median_temp'}, inplace=True)
    
    # Merge and fill
    for df in [train_df, test_df]:
        pass # placeholder
        
    train_df = pd.merge(train_df, temp_medians, on=['geo_prefix', 'day'], how='left')
    test_df = pd.merge(test_df, temp_medians, on=['geo_prefix', 'day'], how='left')
    
    train_df['Temperature'] = train_df['Temperature'].fillna(train_df['median_temp'])
    test_df['Temperature'] = test_df['Temperature'].fillna(test_df['median_temp'])
    
    # Global fallback for any remaining NaNs
    global_temp = train_df['Temperature'].mean()
    train_df['Temperature'] = train_df['Temperature'].fillna(global_temp)
    test_df['Temperature'] = test_df['Temperature'].fillna(global_temp)
    
    train_df.drop(columns=['median_temp'], inplace=True)
    test_df.drop(columns=['median_temp'], inplace=True)
    
    # --- 3. GEOHASH x TIME-SLOT TARGET ENCODING (THE BIG UNLOCK) ---
    print("Building Geohash x Time-Slot Target Encoding...")
    # Exact 15-minute window matching
    geo_time_demand = train_df.groupby(['geohash', 'hour', 'minute'])['demand'].mean().reset_index()
    geo_time_demand.rename(columns={'demand': 'demand_geo_time'}, inplace=True)
    
    # Hour-only fallback matching
    geo_hour_demand = train_df.groupby(['geohash', 'hour'])['demand'].mean().reset_index()
    geo_hour_demand.rename(columns={'demand': 'demand_geo_hour'}, inplace=True)
    
    # Geohash-only fallback matching
    geo_demand = train_df.groupby('geohash')['demand'].mean().reset_index()
    geo_demand.rename(columns={'demand': 'demand_geo'}, inplace=True)
    
    # Merge Encodings
    train_df = pd.merge(train_df, geo_time_demand, on=['geohash', 'hour', 'minute'], how='left')
    test_df = pd.merge(test_df, geo_time_demand, on=['geohash', 'hour', 'minute'], how='left')
    
    train_df = pd.merge(train_df, geo_hour_demand, on=['geohash', 'hour'], how='left')
    test_df = pd.merge(test_df, geo_hour_demand, on=['geohash', 'hour'], how='left')
    
    train_df = pd.merge(train_df, geo_demand, on='geohash', how='left')
    test_df = pd.merge(test_df, geo_demand, on='geohash', how='left')
    
    # Fill Cascading Fallbacks
    for df in [train_df, test_df]:
        df['demand_geo_time'] = df['demand_geo_time'].fillna(df['demand_geo_hour'])
        df['demand_geo_time'] = df['demand_geo_time'].fillna(df['demand_geo'])
        df['demand_geo_time'] = df['demand_geo_time'].fillna(train_df['demand'].mean())
        
        # We drop the fallbacks to avoid multicollinearity
        df.drop(columns=['demand_geo_hour', 'demand_geo'], inplace=True)
        
    # Final cleanup before model
    train_df.drop(columns=['geohash', 'geo_prefix'], inplace=True)
    test_df.drop(columns=['geohash', 'geo_prefix'], inplace=True)
    
    # --- 4. GRANDMASTER LIGHTGBM ---
    print("Training 2000-Tree LightGBM with L1/L2 Regularization...")
    X_train = train_df.drop(columns=['Index', 'demand'])
    y_train = train_df['demand']
    X_test = test_df.drop(columns=['Index'])
    
    # The exact Grandmaster parameters
    lgb_model = LGBMRegressor(
        n_estimators=2000,
        learning_rate=0.03, # Lower LR for more trees
        num_leaves=63,      # Standard for leaf-wise
        reg_alpha=0.1,      # Light L1 (Lasso)
        reg_lambda=0.1,     # Light L2 (Ridge)
        random_state=42,
        n_jobs=-1
    )
    
    lgb_model.fit(X_train, y_train)
    final_preds = lgb_model.predict(X_test)
    
    # Prevent negative predictions
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("grandmaster_submission.csv", index=False)
    print("Successfully created 'grandmaster_submission.csv'!")

if __name__ == "__main__":
    run_grandmaster_recipe()
