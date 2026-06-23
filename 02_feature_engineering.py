"""
02_feature_engineering.py

This script derives new features from the preprocessed data to improve model predictive power.
Includes temporal extraction, spatial decoding (pygeohash), and target encoding based on historical averages.
"""

import pandas as pd
import pygeohash as pgh

def engineer_features(train_path: str, test_path: str) -> None:
    print("Loading preprocessed data...")
    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    
    # 1. Temporal Features
    print("Extracting temporal features...")
    def extract_time(df):
        time_split = df['timestamp'].str.split(':', expand=True)
        df['hour'] = time_split[0].astype(int)
        df['minute'] = time_split[1].astype(int)
        df = df.drop(columns=['timestamp'])
        return df

    train_df = extract_time(train_df)
    test_df = extract_time(test_df)
    
    train_df['day_of_week'] = train_df['day'] % 7
    test_df['day_of_week'] = test_df['day'] % 7
    
    train_df['is_weekend'] = train_df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)
    test_df['is_weekend'] = test_df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)
    
    # 2. Spatial Features (Geohash Decoding)
    print("Decoding geohash to latitude and longitude...")
    def decode_geohash(df):
        coords = df['geohash'].apply(pgh.decode)
        df['latitude'] = [c[0] for c in coords]
        df['longitude'] = [c[1] for c in coords]
        df = df.drop(columns=['geohash'])
        return df
        
    train_df = decode_geohash(train_df)
    test_df = decode_geohash(test_df)
    
    # 3. Target Encoding (Historical Averages)
    print("Applying target encoding (historical demand averages)...")
    hourly_demand = train_df.groupby('hour')['demand'].mean().reset_index()
    hourly_demand.rename(columns={'demand': 'avg_demand_per_hour'}, inplace=True)
    
    location_demand = train_df.groupby(['latitude', 'longitude'])['demand'].mean().reset_index()
    location_demand.rename(columns={'demand': 'avg_demand_per_location'}, inplace=True)
    
    # NEW: RoadType is 94% of the importance! Let's give the AI the exact historical demand per road type!
    road_demand = train_df.groupby('RoadType')['demand'].mean().reset_index()
    road_demand.rename(columns={'demand': 'avg_demand_per_road'}, inplace=True)
    
    train_df = pd.merge(train_df, hourly_demand, on='hour', how='left')
    test_df = pd.merge(test_df, hourly_demand, on='hour', how='left')
    
    train_df = pd.merge(train_df, location_demand, on=['latitude', 'longitude'], how='left')
    test_df = pd.merge(test_df, location_demand, on=['latitude', 'longitude'], how='left')
    
    train_df = pd.merge(train_df, road_demand, on='RoadType', how='left')
    test_df = pd.merge(test_df, road_demand, on='RoadType', how='left')
    
    # Impute missing target encoded values for unseen test data
    overall_avg = train_df['demand'].mean()
    test_df['avg_demand_per_location'] = test_df['avg_demand_per_location'].fillna(overall_avg)
    test_df['avg_demand_per_hour'] = test_df['avg_demand_per_hour'].fillna(overall_avg)
    test_df['avg_demand_per_road'] = test_df['avg_demand_per_road'].fillna(overall_avg)
    
    # 4. Feature Interactions (The Cross Product!)
    print("Creating feature interactions (cross products)...")
    # Does traffic change at 5 PM on a weekend vs 5 PM on a weekday?
    # We multiply by 100 to combine them into a unique ID (e.g., Weekend=1, Hour=17 -> 117)
    train_df['weekend_x_hour'] = train_df['is_weekend'] * 100 + train_df['hour']
    test_df['weekend_x_hour'] = test_df['is_weekend'] * 100 + test_df['hour']
    
    # Does traffic change at 5 PM when it's raining?
    train_df['weather_x_hour'] = train_df['Weather'] * 100 + train_df['hour']
    test_df['weather_x_hour'] = test_df['Weather'] * 100 + test_df['hour']
    
    # 5. Spatial Clustering (Neighborhoods)
    print("Clustering locations into neighborhoods...")
    from sklearn.cluster import KMeans
    # We fit KMeans on the training data coordinates
    coords_train = train_df[['latitude', 'longitude']]
    coords_test = test_df[['latitude', 'longitude']]
    
    # Let's create 20 distinct neighborhoods across the city
    kmeans = KMeans(n_clusters=20, random_state=42, n_init=10)
    train_df['neighborhood'] = kmeans.fit_predict(coords_train)
    test_df['neighborhood'] = kmeans.predict(coords_test)
    
    # Save the feature engineered datasets
    train_df.to_csv("train_features_final.csv", index=False)
    test_df.to_csv("test_features_final.csv", index=False)
    print("Feature engineering complete. Saved as 'train_features_final.csv' and 'test_features_final.csv'.")

if __name__ == "__main__":
    engineer_features("train_preprocessed.csv", "test_preprocessed.csv")
