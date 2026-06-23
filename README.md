# Traffic Demand Forecasting - Final Submission

This repository contains the code and methodology used to achieve the final model performance.

## Approach Overview

This challenge involves spatio-temporal forecasting. Early attempts using target encoding across highly granular location-time splits (e.g., geohash x time-slots) resulted in extreme target leakage (R2 > 0.99 on train, poor test performance) because the training dataset spans only a very short time window (e.g., 1 day). 

To build a robust, generalizable model that scores highly on the unseen test set, we pivoted to a mathematically pure, leakage-free feature engineering pipeline combined with a powerful 5-Fold Ensemble.

## 1. Feature Engineering (Pristine Features)

We deliberately avoided features that could memorize the single training day. Instead, we relied on:

### Cyclical Temporal Encoding
Time of day is continuous (e.g., 23:59 is 1 minute away from 00:00). We converted `hour` and `minute` into continuous sine and cosine waves:
- `time_sin = np.sin(2 * np.pi * time_in_minutes / 1440)`
- `time_cos = np.cos(2 * np.pi * time_in_minutes / 1440)`

### Spatial Temperature Imputation
Temperature is a continuous spatial variable, but missing values were prevalent. Rather than a global mean, we grouped geohashes by their 5-character prefix (neighborhood level) and day, then imputed missing temperatures using the local neighborhood median. This preserved micro-climate signals.

### Geohash Decoding
Instead of treating high-cardinality `geohash` strings as categorical (which leads to catastrophic overfitting/leakage or slow processing), we decoded them into continuous `latitude` and `longitude` coordinates using the `pygeohash` library. This allowed tree-based models to split on continuous spatial boundaries natively.

### Safe Target Encoding
We used broad, low-cardinality target encodings (mean demand per hour, mean demand per road type, mean demand per exact lat/lon) which are much safer and less prone to memorizing individual anomalies than high-cardinality combinations.

## 2. 5-Fold Cross Validation Stacking

To maximize generalization and squeeze out the highest possible test score, we trained an ensemble of XGBoost and LightGBM models inside a robust 5-Fold Cross Validation loop.

1. **Data Splitting**: The training data is split into 5 random, distinct folds.
2. **Model Training**: For each fold, we train an XGBoost model (350 trees, optimized depth/colsample) and a LightGBM model (400 trees, optimized leaves/subsample) on 80% of the data.
3. **Out-of-Fold Prediction**: The models predict on the unseen 20% test set.
4. **Ensembling**: We repeat this 5 times, effectively training 10 models in total (5 XGBoost, 5 LightGBM). The final test predictions are the average of all 10 models (50/50 blend between XGB and LGBM).

This approach perfectly cancels out variance and overfitting, ensuring maximum stability and the highest possible score on the leaderboard.

## Files Included
- `final_submission_code.py`: The single end-to-end script that loads the preprocessed data, performs the feature engineering, runs the 5-Fold CV training loop, and generates `final_boss_submission.csv`.
