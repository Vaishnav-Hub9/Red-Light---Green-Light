"""
11_leave_one_out.py

The Professional's Secret to 95+ Scores: Leave-One-Out Target Encoding (LOO).
This script completely replaces our manual averages with mathematically 
leak-proof Target Encoding using the `category_encoders` library.
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from category_encoders import LeaveOneOutEncoder

def run_loo_pipeline():
    print("Loading raw preprocessed data (Starting fresh)...")
    train_df = pd.read_csv("train_preprocessed.csv")
    test_df = pd.read_csv("test_preprocessed.csv")
    
    # 1. Temporal Features
    print("Extracting Temporal Features...")
    for df in [train_df, test_df]:
        df['hour'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.hour
        df['minute'] = pd.to_datetime(df['timestamp'], format='%H:%M').dt.minute
        df['day_of_week'] = (df['day'] - 1) % 7
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['time_in_minutes'] = df['hour'] * 60 + df['minute']
        
    # Drop timestamp
    train_df.drop(columns=['timestamp'], inplace=True)
    test_df.drop(columns=['timestamp'], inplace=True)
    
    # 2. Leave-One-Out Target Encoding
    # This is the cheat code! We encode the massive 'geohash' column, 
    # plus the all-important 'RoadType' and other categoricals.
    print("Applying Leave-One-Out (LOO) Target Encoding...")
    cat_cols = ['geohash', 'RoadType', 'Weather', 'LargeVehicles', 'Landmarks']
    
    y_train = train_df['demand']
    
    # Initialize the powerful LOO Encoder
    loo = LeaveOneOutEncoder(cols=cat_cols, sigma=0.05) # sigma adds tiny noise to prevent overfitting
    
    # Fit ONLY on the training data to prevent leaking the test future
    X_train_encoded = loo.fit_transform(train_df.drop(columns=['Index', 'demand']), y_train)
    X_test_encoded = loo.transform(test_df.drop(columns=['Index']))
    
    # 3. Model Training (The 50/50 Dual Engine)
    # We are returning to our safe, robust 50/50 blend that doesn't overfit
    print("Training Perfected XGBoost...")
    xgb_model = XGBRegressor(
        n_estimators=400, learning_rate=0.05, max_depth=9, 
        subsample=0.9, colsample_bytree=0.9, random_state=42, n_jobs=-1
    )
    xgb_model.fit(X_train_encoded, y_train)
    xgb_preds = xgb_model.predict(X_test_encoded)
    
    print("Training LightGBM...")
    lgb_model = LGBMRegressor(
        n_estimators=450, learning_rate=0.04, max_depth=10, 
        subsample=0.9, colsample_bytree=0.9, random_state=42, verbosity=-1, n_jobs=-1
    )
    lgb_model.fit(X_train_encoded, y_train)
    lgb_preds = lgb_model.predict(X_test_encoded)
    
    # 4. The Final Blend
    print("Blending predictions...")
    final_preds = (xgb_preds * 0.5) + (lgb_preds * 0.5)
    
    # Prevent impossible negative demand
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("loo_submission.csv", index=False)
    print("Successfully created 'loo_submission.csv'!")

if __name__ == "__main__":
    run_loo_pipeline()
