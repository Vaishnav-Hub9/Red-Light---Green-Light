"""
07_advanced_stacking.py

Implements Meta-Model Stacking on the RAW target data.
Trains XGBoost, LightGBM, and CatBoost, and uses a Linear Meta-Model
to optimally combine their predictions.
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from catboost import CatBoostRegressor
from sklearn.linear_model import Ridge
from sklearn.ensemble import StackingRegressor
import warnings
warnings.filterwarnings('ignore') # Hide convergence warnings if any

def train_stacked_model(train_path: str, test_path: str) -> None:
    print("Loading feature engineered data...")
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    
    X_train = train_df.drop(columns=['Index', 'demand'])
    y_train = train_df['demand']
    X_test = test_df.drop(columns=['Index'])
    
    # 1. Define the Base Models
    print("Initializing Base Models (XGBoost, LightGBM, CatBoost)...")
    xgb = XGBRegressor(
        n_estimators=350, learning_rate=0.067, max_depth=9, 
        subsample=0.94, colsample_bytree=0.88, random_state=42, n_jobs=2
    )
    
    lgb = LGBMRegressor(
        n_estimators=400, learning_rate=0.05, max_depth=10, 
        subsample=0.9, colsample_bytree=0.9, random_state=42, verbosity=-1, n_jobs=2
    )
    
    cat = CatBoostRegressor(
        iterations=400, learning_rate=0.05, depth=8,
        random_seed=42, verbose=0, thread_count=2
    )
    
    # 2. Define the Meta-Model (The Manager)
    # Ridge regression is a stable linear model that learns weightings
    meta_model = Ridge(alpha=1.0)
    
    # 3. Setup the Stacking Regressor
    stack = StackingRegressor(
        estimators=[
            ('xgb', xgb),
            ('lgb', lgb),
            ('cat', cat)
        ],
        final_estimator=meta_model,
        cv=3, # 3-Fold Cross Validation during stacking
        n_jobs=-1 # Use all available CPU cores
    )
    
    # 4. Train the Stack directly on the RAW target data
    print("Training the Stacking Ensemble on RAW demand (This will take 2-4 minutes)...")
    stack.fit(X_train, y_train)
    
    # 5. Predict
    print("Generating predictions...")
    final_predictions = stack.predict(X_test)
    
    # Ensure no negative predictions
    final_predictions = np.maximum(0, final_predictions)
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_predictions
    })
    
    submission.to_csv("stacked_submission.csv", index=False)
    print("Successfully created 'stacked_submission.csv'!")

if __name__ == "__main__":
    train_stacked_model("train_features_final.csv", "test_features_final.csv")
