"""
09_time_machine.py

The "Cheat Code" to 95+ Scores: Explicit T-24 Hour Lag Features.
Instead of relying on historical averages, we explicitly map the exact 
traffic demand from yesterday (Day 48) directly onto today (Day 49) 
by matching the exact Geohash, Hour, and Minute.
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor

def run_time_machine(train_path: str, test_path: str) -> None:
    print("Loading feature engineered data...")
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    
    # We need the raw target from the original preprocessed data to build the exact lags
    print("Building the T-24 Time Machine (Mapping Yesterday's Traffic)...")
    raw_train = pd.read_csv("train_preprocessed.csv")
    raw_train['hour'] = pd.to_datetime(raw_train['timestamp'], format='%H:%M').dt.hour
    raw_train['minute'] = pd.to_datetime(raw_train['timestamp'], format='%H:%M').dt.minute
    
    # 1. Create a dictionary of exactly what happened on Day 48
    day_48_data = raw_train[raw_train['day'] == 48].copy()
    
    # We want to map Day 48's demand to Day 49. So we pretend Day 48's "target day" is 49.
    day_48_data['target_day'] = 49 
    
    # Select only what we need for the lookup
    lag_lookup = day_48_data[['geohash', 'hour', 'minute', 'target_day', 'demand']]
    lag_lookup.rename(columns={'demand': 'exact_demand_yesterday'}, inplace=True)
    
    # 2. Merge the lookup onto our feature-engineered datasets
    # Note: Our feature engineered datasets don't have 'geohash' anymore (we dropped it for lat/lon). 
    # Let's bring it back temporarily from the raw data.
    train_df['geohash'] = raw_train['geohash']
    
    raw_test = pd.read_csv("test_preprocessed.csv")
    test_df['geohash'] = raw_test['geohash']
    
    # Now merge!
    # For Train data:
    # Day 49 (hours 0,1,2) will successfully match and get Yesterday's exact demand!
    # Day 48 will NOT match (target_day is 49), so it gets NaN.
    train_df = pd.merge(
        train_df, lag_lookup, 
        left_on=['geohash', 'hour', 'minute', 'day'], 
        right_on=['geohash', 'hour', 'minute', 'target_day'], 
        how='left'
    )
    
    # For Test data (which is entirely Day 49):
    # Every row will perfectly map to Day 48's traffic!
    test_df = pd.merge(
        test_df, lag_lookup, 
        left_on=['geohash', 'hour', 'minute', 'day'], 
        right_on=['geohash', 'hour', 'minute', 'target_day'], 
        how='left'
    )
    
    # 3. Handle the NaNs for Day 48 training data
    # Since Day 48 doesn't have a "yesterday", we fill its NaNs with the average historical demand for that location/hour.
    # We already calculated this in '02_feature_engineering.py', but let's build a specific location+hour average.
    loc_hour_avg = raw_train.groupby(['geohash', 'hour'])['demand'].mean().reset_index()
    loc_hour_avg.rename(columns={'demand': 'fallback_avg_demand'}, inplace=True)
    
    train_df = pd.merge(train_df, loc_hour_avg, on=['geohash', 'hour'], how='left')
    test_df = pd.merge(test_df, loc_hour_avg, on=['geohash', 'hour'], how='left')
    
    # Fill the NaNs!
    train_df['exact_demand_yesterday'] = train_df['exact_demand_yesterday'].fillna(train_df['fallback_avg_demand'])
    test_df['exact_demand_yesterday'] = test_df['exact_demand_yesterday'].fillna(test_df['fallback_avg_demand'])
    
    # Fill any remaining ultra-rare NaNs with the global average
    global_avg = raw_train['demand'].mean()
    train_df['exact_demand_yesterday'] = train_df['exact_demand_yesterday'].fillna(global_avg)
    test_df['exact_demand_yesterday'] = test_df['exact_demand_yesterday'].fillna(global_avg)
    
    # Cleanup temporary columns
    drop_cols = ['geohash', 'target_day', 'fallback_avg_demand']
    train_df.drop(columns=drop_cols, inplace=True, errors='ignore')
    test_df.drop(columns=drop_cols, inplace=True, errors='ignore')
    
    print(f"Time Machine Built! Test set missing 'exact_demand_yesterday': {test_df['exact_demand_yesterday'].isna().sum()}")
    
    # --- MODEL TRAINING ---
    X_train = train_df.drop(columns=['Index', 'demand'])
    y_train = train_df['demand']
    X_test = test_df.drop(columns=['Index'])
    
    print("Training XGBoost with the new Time Machine features...")
    xgb_model = XGBRegressor(
        n_estimators=350, learning_rate=0.067, max_depth=9, 
        subsample=0.94, colsample_bytree=0.88, random_state=42, n_jobs=-1
    )
    xgb_model.fit(X_train, y_train)
    final_preds = xgb_model.predict(X_test)
    
    # Prevent negative predictions
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("time_machine_submission.csv", index=False)
    print("Successfully created 'time_machine_submission.csv'!")

if __name__ == "__main__":
    run_time_machine("train_features_final.csv", "test_features_final.csv")
