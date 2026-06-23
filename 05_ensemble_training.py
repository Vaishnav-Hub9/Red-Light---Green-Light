"""
05_ensemble_training.py

Trains multiple elite AI algorithms (XGBoost + LightGBM) and blends
their predictions together for the "Wisdom of Crowds" effect.
"""
import pandas as pd
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor

def train_ensemble(train_path: str, test_path: str) -> None:
    print("Loading feature engineered data...")
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    
    X_train = train_df.drop(columns=['Index', 'demand'])
    y_train = train_df['demand']
    X_test = test_df.drop(columns=['Index'])
    
    # 1. Train XGBoost (Using our Optuna tuned settings!)
    print("Training XGBoost...")
    xgb_model = XGBRegressor(
        n_estimators=350, 
        learning_rate=0.067, 
        max_depth=9, 
        subsample=0.94, 
        colsample_bytree=0.88,
        random_state=42
    )
    xgb_model.fit(X_train, y_train)
    xgb_preds = xgb_model.predict(X_test)
    
    # 2. Train LightGBM (A completely different AI brain)
    print("Training LightGBM...")
    lgb_model = LGBMRegressor(
        n_estimators=400,
        learning_rate=0.05,
        max_depth=10,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=42,
        verbosity=-1
    )
    lgb_model.fit(X_train, y_train)
    lgb_preds = lgb_model.predict(X_test)
    
    # 3. Blend them! (50% XGBoost, 50% LightGBM)
    print("Blending predictions...")
    final_preds = (xgb_preds * 0.5) + (lgb_preds * 0.5)
    
    # Ensure no negative predictions (demand can't be negative)
    final_preds = [max(0, p) for p in final_preds]
    
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': final_preds
    })
    
    submission.to_csv("ensemble_submission.csv", index=False)
    print("Successfully created 'ensemble_submission.csv'!")

if __name__ == "__main__":
    train_ensemble("train_features_final.csv", "test_features_final.csv")
