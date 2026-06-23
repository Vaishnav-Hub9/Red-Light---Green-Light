"""
16_5_fold_ensemble.py

The absolute final Kaggle-style technique: 5-Fold Ensemble Predictions.
Instead of training 1 model on 100% of the data, we train 5 models on 80% 
chunks, and average their 5 test set predictions. This massively reduces 
variance and adds immense robustness.
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from sklearn.model_selection import KFold

def run_5_fold_ensemble():
    print("Loading the proven 91.33 baseline features...")
    train_df = pd.read_csv("train_features_final.csv")
    test_df = pd.read_csv("test_features_final.csv")
    
    X = train_df.drop(columns=['Index', 'demand']).values
    y = train_df['demand'].values
    X_test = test_df.drop(columns=['Index']).values
    
    # We will store the 5 predictions from XGB and 5 from LGBM
    xgb_test_preds = np.zeros(len(test_df))
    lgb_test_preds = np.zeros(len(test_df))
    
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    
    print("Starting 5-Fold Training...")
    
    for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
        print(f"--- FOLD {fold + 1} / 5 ---")
        X_tr, y_tr = X[train_idx], y[train_idx]
        
        # 1. Train Fold XGBoost
        xgb_model = XGBRegressor(
            n_estimators=350, learning_rate=0.067, max_depth=9, 
            subsample=0.94, colsample_bytree=0.88, random_state=42, n_jobs=-1
        )
        xgb_model.fit(X_tr, y_tr)
        
        # Add 1/5th of the predictions to the final array
        xgb_test_preds += xgb_model.predict(X_test) / 5.0
        
        # 2. Train Fold LightGBM (Using our generic parameters that generalized better)
        lgb_model = LGBMRegressor(
            n_estimators=400, learning_rate=0.05, max_depth=10, 
            subsample=0.9, colsample_bytree=0.9, random_state=42, verbosity=-1, n_jobs=-1
        )
        lgb_model.fit(X_tr, y_tr)
        
        # Add 1/5th of the predictions to the final array
        lgb_test_preds += lgb_model.predict(X_test) / 5.0
        
    print("\nBlending the 5-Fold predictions (50/50)...")
    final_preds = (xgb_test_preds * 0.5) + (lgb_test_preds * 0.5)
    
    # Ensure no negatives
    final_preds = np.maximum(0, final_preds)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("5_fold_submission.csv", index=False)
    print("Successfully created '5_fold_submission.csv'!")

if __name__ == "__main__":
    run_5_fold_ensemble()
