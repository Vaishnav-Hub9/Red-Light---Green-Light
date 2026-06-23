"""
03_model_training.py

Trains an XGBoost regression model on the fully engineered dataset.
Generates the final prediction submission file.
"""

import pandas as pd
from xgboost import XGBRegressor

def train_and_predict(train_path: str, test_path: str) -> None:
    print("Loading feature engineered data...")
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    
    # Prepare Data
    X_train = train_df.drop(columns=['Index', 'demand'])
    y_train = train_df['demand']
    X_test = test_df.drop(columns=['Index'])
    
    # Train the XGBoost Model on 100% of the training data
    print("Training XGBoost Regressor...")
    model = XGBRegressor(
        n_estimators=350, 
        learning_rate=0.05142156628853417, 
        max_depth=10, 
        subsample=0.9068063210881562, 
        colsample_bytree=0.8306227372356212,
        random_state=42
    )
    model.fit(X_train, y_train)
    
    # Generate Predictions
    print("Generating predictions for test set...")
    test_predictions = model.predict(X_test)
    
    # Save Submission File
    submission = pd.DataFrame({
        'Index': test_df['Index'],
        'demand': test_predictions
    })
    
    submission.to_csv("final_submission.csv", index=False)
    print("Successfully created 'final_submission.csv'. Ready for upload.")

if __name__ == "__main__":
    train_and_predict("train_features_final.csv", "test_features_final.csv")
