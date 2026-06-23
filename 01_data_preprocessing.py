"""
01_data_preprocessing.py

This script handles the initial loading and cleaning of the dataset.
It performs imputation on missing values and applies Label Encoding to categorical features.
"""

import pandas as pd
from sklearn.preprocessing import LabelEncoder

def preprocess_data(train_path: str, test_path: str) -> None:
    print(f"Loading data from {train_path} and {test_path}...")
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    
    # 1. Impute Missing Values
    print("Imputing missing values...")
    # Numerical: Median imputation
    temp_median = train_df['Temperature'].median()
    train_df['Temperature'] = train_df['Temperature'].fillna(temp_median)
    test_df['Temperature'] = test_df['Temperature'].fillna(temp_median)
    
    # Categorical: Mode imputation
    weather_mode = train_df['Weather'].mode()[0]
    train_df['Weather'] = train_df['Weather'].fillna(weather_mode)
    test_df['Weather'] = test_df['Weather'].fillna(weather_mode)
    
    road_mode = train_df['RoadType'].mode()[0]
    train_df['RoadType'] = train_df['RoadType'].fillna(road_mode)
    test_df['RoadType'] = test_df['RoadType'].fillna(road_mode)
    
    # 2. Encode Categorical Variables
    print("Applying Label Encoding to categorical features...")
    text_columns = ['RoadType', 'LargeVehicles', 'Landmarks', 'Weather']
    
    for col in text_columns:
        le = LabelEncoder()
        combined_text = pd.concat([train_df[col], test_df[col]], axis=0)
        le.fit(combined_text)
        
        train_df[col] = le.transform(train_df[col])
        test_df[col] = le.transform(test_df[col])
        
    # Save the preprocessed datasets
    train_df.to_csv("train_preprocessed.csv", index=False)
    test_df.to_csv("test_preprocessed.csv", index=False)
    print("Preprocessing complete. Saved as 'train_preprocessed.csv' and 'test_preprocessed.csv'.")

if __name__ == "__main__":
    preprocess_data("train.csv", "test.csv")
