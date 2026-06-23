"""
04_optuna_tuning.py

Uses the Optuna framework to automatically find the mathematically best 
hyperparameters for our XGBoost model using K-Fold Cross Validation.
"""

import pandas as pd
import optuna
from xgboost import XGBRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import r2_score
import logging
optuna.logging.set_verbosity(optuna.logging.INFO) # Show progress!

def objective(trial):
    """
    Optuna suggests settings, and we test them across 3 different folds of data
    to ensure it doesn't just get lucky on one specific split.
    """
    param = {
        'n_estimators': trial.suggest_int('n_estimators', 100, 600, step=50),
        'max_depth': trial.suggest_int('max_depth', 4, 10),
        'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.2),
        'subsample': trial.suggest_float('subsample', 0.5, 1.0),
        'colsample_bytree': trial.suggest_float('colsample_bytree', 0.5, 1.0),
        'random_state': 42 # Keep this fixed
    }
    
    # 3-Fold Cross Validation (Cuts data into 3 pieces, tests on each one)
    kf = KFold(n_splits=3, shuffle=True, random_state=42)
    scores = []
    
    for train_index, val_index in kf.split(X):
        X_tr, X_va = X.iloc[train_index], X.iloc[val_index]
        y_tr, y_va = y.iloc[train_index], y.iloc[val_index]
        
        model = XGBRegressor(**param)
        model.fit(X_tr, y_tr)
        
        preds = model.predict(X_va)
        scores.append(r2_score(y_va, preds))
        
    # Return the AVERAGE score across all 3 tests
    return sum(scores) / len(scores)

if __name__ == "__main__":
    # Load the fully engineered data
    print("Loading feature engineered data...")
    train_df = pd.read_csv("train_features_final.csv")
    
    global X, y
    X = train_df.drop(columns=['Index', 'demand'])
    y = train_df['demand']

    print("\n--- Starting K-Fold Optuna AI Tuner ---")
    print("Running 30 robust simulations... (Should take ~2-3 minutes!)")
    
    study = optuna.create_study(direction='maximize')
    study.optimize(objective, n_trials=30)
    
    print("\n--- OPTUNA FINISHED ---")
    print(f"Best Robust R2 Score achieved: {study.best_value:.4f}")
    print("\nThe Mathematically Perfect Settings are:")
    
    for key, value in study.best_params.items():
        print(f"  {key}={value},")
        
    print("\nNext Step: You can copy these settings into '03_model_training.py' and run it again!")
