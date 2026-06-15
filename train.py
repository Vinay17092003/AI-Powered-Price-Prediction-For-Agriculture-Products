import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler
from model_utils import load_commodity_csv, add_exogenous_features, save_scaler, save_sklearn_model

DATA_PATH = "static"
MODELS_DIR = "models/randomforest"

for file in os.listdir(DATA_PATH):
    if not file.endswith(".csv"):
        continue
    name = file.replace(".csv", "")
    df = load_commodity_csv(os.path.join(DATA_PATH, file))
    df = add_exogenous_features(df)

    X = df[['month', 'rainfall']].values
    y = df['price'].values

    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)
    save_scaler(scaler, f"{MODELS_DIR}/{name}_scaler.pkl")

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_scaled, y)
    save_sklearn_model(model, f"{MODELS_DIR}/{name}_model.pkl")
    print(f"✅ RandomForest model trained for {name}")
