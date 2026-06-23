"""
13_optuna_lgbm.py

We need to hit 92! We perfectly tuned XGBoost earlier, but we just 
guessed the settings for LightGBM. This script uses Optuna to find 
the mathematically perfect settings for LightGBM.
"""

import pandas as pd
import numpy as np
import optuna
from lightgbm import LGBMRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import mean_squared_error

def objective(trial):
    train_df = pd.read_csv("train_features_final.csv")
    
    # We only use a subset of data for tuning to make it fast
    # but we use 3-Fold CV to ensure it doesn't overfit
    X = train_df.drop(columns=['Index', 'demand']).values
    y = train_df['demand'].values
    
    params = {
        'n_estimators': trial.suggest_int('n_estimators', 200, 800),
        'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.1, log=True),
        'max_depth': trial.suggest_int('max_depth', 5, 15),
        'num_leaves': trial.suggest_int('num_leaves', 20, 100),
        'subsample': trial.suggest_float('subsample', 0.7, 1.0),
        'colsample_bytree': trial.suggest_float('colsample_bytree', 0.7, 1.0),
        'random_state': 42,
        'verbosity': -1,
        'n_jobs': 2
    }
    
    kf = KFold(n_splits=3, shuffle=True, random_state=42)
    rmse_scores = []
    
    for train_idx, val_idx in kf.split(X):
        X_tr, X_val = X[train_idx], X[val_idx]
        y_tr, y_val = y[train_idx], y[val_idx]
        
        model = LGBMRegressor(**params)
        model.fit(X_tr, y_tr)
        
        preds = model.predict(X_val)
        rmse = np.sqrt(mean_squared_error(y_val, preds))
        rmse_scores.append(rmse)
        
    return np.mean(rmse_scores)

if __name__ == "__main__":
    print("Starting Optuna Tuning for LightGBM...")
    study = optuna.create_study(direction='minimize')
    # Run 15 trials to find a great balance quickly
    study.optimize(objective, n_trials=15)
    
    print("\n==================================")
    print("  LIGHTGBM PERFECT SETTINGS FOUND ")
    print("==================================")
    print(f"Best RMSE: {study.best_value}")
    print("Best Parameters:")
    for key, value in study.best_params.items():
        print(f"    {key}: {value}")
