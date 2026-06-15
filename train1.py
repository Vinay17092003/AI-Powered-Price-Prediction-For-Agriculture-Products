import os
import numpy as np
import pandas as pd
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense
from sklearn.preprocessing import MinMaxScaler
from model_utils import load_commodity_csv, add_exogenous_features, save_scaler, save_tf_model

DATA_PATH = "static"
MODELS_DIR = "models/dnn"

for file in os.listdir(DATA_PATH):
    if not file.endswith(".csv"):
        continue
    name = file.replace(".csv", "")
    df = load_commodity_csv(os.path.join(DATA_PATH, file))
    df = add_exogenous_features(df)

    X = df[['month', 'rainfall']].values
    y = df['price'].values.reshape(-1, 1)

    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)
    y_scaled = scaler.fit_transform(y)
    save_scaler(scaler, f"{MODELS_DIR}/{name}_scaler.pkl")

    model = Sequential([
        Dense(64, activation='relu', input_dim=X_scaled.shape[1]),
        Dense(32, activation='relu'),
        Dense(1)
    ])
    model.compile(optimizer='adam', loss='mse')
    model.fit(X_scaled, y_scaled, epochs=100, verbose=0)

    save_tf_model(model, f"{MODELS_DIR}/{name}")
    print(f"✅ DNN model trained for {name}")
