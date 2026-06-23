import pandas as pd
import numpy as np

train = pd.read_csv("train.csv")
test = pd.read_csv("test.csv")

print("--- Train vs Test Geohashes ---")
train_geo = set(train['geohash'].unique())
test_geo = set(test['geohash'].unique())
print(f"Train geohashes: {len(train_geo)}")
print(f"Test geohashes: {len(test_geo)}")
print(f"Overlap: {len(train_geo.intersection(test_geo))}")

print("\n--- Correlation with Demand ---")
# Convert categorical to codes just for correlation
for col in train.select_dtypes(include=['object']).columns:
    train[col] = train[col].astype('category').cat.codes

corr = train.corr()['demand'].sort_values(ascending=False)
print(corr)

print("\n--- Perfect Formula Check ---")
# Is demand perfectly predictable by a simple linear combination?
from sklearn.linear_model import LinearRegression
X = train.drop(columns=['demand', 'geohash', 'timestamp'])
y = train['demand']
# fillna
X = X.fillna(X.mean())

lr = LinearRegression()
lr.fit(X, y)
print(f"Linear Regression R2: {lr.score(X, y)}")

from sklearn.ensemble import RandomForestRegressor
rf = RandomForestRegressor(n_estimators=50, max_depth=15, random_state=42)
rf.fit(X, y)
print(f"Random Forest R2: {rf.score(X, y)}")

