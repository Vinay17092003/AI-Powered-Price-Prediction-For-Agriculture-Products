import os
import numpy as np
import pandas as pd
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.constraints import NonNeg
from sklearn.preprocessing import MinMaxScaler
import joblib
from model_utils import save_tf_model

DATA_DIR = "static"
MODELS_DIR = "models/lstm"
SCALERS_DIR = "models/scalers"
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(SCALERS_DIR, exist_ok=True)

def create_sequences(X, y, time_steps=3):
    Xs, ys = [], []
    for i in range(len(X) - time_steps):
        Xs.append(X[i:i+time_steps])
        ys.append(y[i + time_steps])
    return np.array(Xs), np.array(ys)

for filename in os.listdir(DATA_DIR):
    if not filename.endswith(".csv"):
        continue

    crop_name = os.path.splitext(filename)[0]
    path = os.path.join(DATA_DIR, filename)
    print(f"[train2.py] Training LSTM for {crop_name}")

    try:
        df = pd.read_csv(path)
        df.columns = [c.strip().lower() for c in df.columns]  # normalize column names
        df = df.dropna()

        if len(df) < 6:
            print(f"Skipping {crop_name}: Not enough data points.")
            continue

        possible_features = ['month', 'year', 'rainfall', 'temperature', 'humidity']
        features = [f for f in possible_features if f in df.columns]

        if not features:
            print(f"❌ Skipping {crop_name}: No valid feature columns found.")
            continue

        if 'wpi' in df.columns:
            target = 'wpi'
        elif 'price' in df.columns:
            target = 'price'
        else:
            print(f"❌ Skipping {crop_name}: No 'wpi' or 'price' column found.")
            continue

        X = df[features].values
        y = df[target].values.reshape(-1, 1)

        scaler_X = MinMaxScaler()
        scaler_y = MinMaxScaler()
        X_scaled = scaler_X.fit_transform(X)
        y_scaled = scaler_y.fit_transform(y)

        joblib.dump(scaler_X, f"{SCALERS_DIR}/{crop_name}_X.pkl")
        joblib.dump(scaler_y, f"{SCALERS_DIR}/{crop_name}_y.pkl")

        TIME_STEPS = 3
        X_seq, y_seq = create_sequences(X_scaled, y_scaled, TIME_STEPS)

        model = Sequential([
            LSTM(64, return_sequences=True, input_shape=(TIME_STEPS, X_seq.shape[2])),
            Dropout(0.2),
            LSTM(32),
            Dense(16, activation='relu'),
            Dense(1, activation='relu', kernel_constraint=NonNeg())
        ])

        model.compile(optimizer='adam', loss='mse')
        model.fit(X_seq, y_seq, epochs=100, batch_size=8, verbose=0)

        model_path = os.path.join(MODELS_DIR, f"{crop_name}.keras")
        save_tf_model(model, model_path)

        print(f"✅ Model trained and saved: {model_path}")

    except Exception as e:
        print(f"❌ Error training {path}: {e}")

print("✅ All LSTM models trained successfully.")
