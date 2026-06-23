"""
06_explain_model.py
Explains what the AI actually learned. 
Prints out the Top 10 most important factors driving traffic demand.
"""
import pandas as pd
from xgboost import XGBRegressor

def explain():
    print("Loading feature engineered data...")
    train_df = pd.read_csv("train_features_final.csv")
    
    X = train_df.drop(columns=['Index', 'demand'])
    y = train_df['demand']
    
    print("Training the XGBoost brain one last time to look inside it...")
    model = XGBRegressor(
        n_estimators=350, learning_rate=0.067, max_depth=9, 
        subsample=0.94, colsample_bytree=0.88, random_state=42
    )
    model.fit(X, y)
    
    print("\n==================================================")
    print("   WHAT DRIVES TRAFFIC DEMAND? (AI's Top Secrets)   ")
    print("==================================================\n")
    
    # Get feature importances
    importances = model.feature_importances_
    features = X.columns
    
    # Create a DataFrame for easy sorting
    importance_df = pd.DataFrame({'Feature': features, 'Importance': importances})
    importance_df = importance_df.sort_values(by='Importance', ascending=False)
    
    # Print the top 10
    top_10 = importance_df.head(10)
    for i, (index, row) in enumerate(top_10.iterrows(), 1):
        # Convert to percentage
        pct = row['Importance'] * 100
        print(f"{i}. {row['Feature']:<25} ({pct:.1f}% impact)")
        
    print("\nConclusion:")
    print("If you were presenting to a CEO, these are the exact factors")
    print("you would tell them to focus their business strategy on!")

if __name__ == "__main__":
    explain()
