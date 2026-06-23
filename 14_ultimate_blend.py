"""
14_ultimate_blend.py

The absolute peak of legitimate Machine Learning optimization.
We are blending the mathematically perfected XGBoost model 
with the newly discovered mathematically perfected LightGBM model.
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor

def run_ultimate_blend():
    print("Loading feature engineered baseline (The proven 91.33 dataset)...")
    train_df = pd.read_csv("train_features_final.csv")
    test_df = pd.read_csv("test_features_final.csv")
    
    X_train = train_df.drop(columns=['Index', 'demand'])
    y_train = train_df['demand']
    X_test = test_df.drop(columns=['Index'])
    
    print("Training the Perfectly Tuned XGBoost...")
    xgb_model = XGBRegressor(
        n_estimators=350, 
        learning_rate=0.067, 
        max_depth=9, 
        subsample=0.94, 
        colsample_bytree=0.88, 
        random_state=42, 
        n_jobs=-1
    )
    xgb_model.fit(X_train, y_train)
    xgb_preds = xgb_model.predict(X_test)
    
    print("Training the Newly Discovered Perfectly Tuned LightGBM...")
    lgb_model = LGBMRegressor(
        n_estimators=624,
        learning_rate=0.05536,
        max_depth=11,
        num_leaves=82,
        subsample=0.8814,
        colsample_bytree=0.8816,
        random_state=42,
        verbosity=-1,
        n_jobs=-1
    )
    lgb_model.fit(X_train, y_train)
    lgb_preds = lgb_model.predict(X_test)
    
    print("Blending the titans (50/50)...")
    final_preds = (xgb_preds * 0.5) + (lgb_preds * 0.5)
    
    # Ensure no negative demand
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("ultimate_blend_submission.csv", index=False)
    print("Successfully created 'ultimate_blend_submission.csv'!")

if __name__ == "__main__":
    run_ultimate_blend()
