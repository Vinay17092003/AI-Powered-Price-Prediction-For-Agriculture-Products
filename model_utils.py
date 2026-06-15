# model_utils.py
import os
import numpy as np
import pandas as pd
from keras.models import load_model, Sequential
from sklearn.preprocessing import MinMaxScaler
import joblib
from tensorflow.keras.models import load_model

ANNUAL_RAINFALL = [29, 21, 37.5, 30.7, 52.6, 150, 299, 251.7, 179.2, 70.5, 39.8, 10.9]


def load_commodity_csv(path):
    df = pd.read_csv(path)
    cols = [c.lower().strip() for c in df.columns]
    df.columns = cols
    expected = {'year', 'month', 'rainfall', 'wpi'}
    if not expected.issubset(set(cols)):
        raise ValueError(f"{path} must have columns: year, month, rainfall, wpi")
    df['date'] = pd.to_datetime(df[['year', 'month']].assign(day=1))
    df = df[['date', 'rainfall', 'wpi']].rename(columns={'wpi': 'price'})
    df = df.sort_values('date').reset_index(drop=True)
    return df


def add_exogenous_features(df):
    df = df.copy()
    df['month'] = df['date'].dt.month
    if 'rainfall' not in df.columns or df['rainfall'].isna().all():
        df['rainfall'] = df['month'].apply(lambda m: ANNUAL_RAINFALL[m - 1])
    return df


def create_sequences(values, seq_len):
    X, y = [], []
    for i in range(len(values) - seq_len):
        X.append(values[i:i + seq_len, :])
        y.append(values[i + seq_len, 0])
    return np.array(X), np.array(y)


def save_scaler(scaler, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    joblib.dump(scaler, path)


def load_scaler(path):
    return joblib.load(path)


def save_sklearn_model(model, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    joblib.dump(model, path)


def load_sklearn_model(path):
    return joblib.load(path)


def save_tf_model(model, path):
    # Ensure directory exists
    os.makedirs(os.path.dirname(path), exist_ok=True)

    # Force .keras extension (TensorFlow 2.15+ requirement)
    if not path.endswith(".keras"):
        path = path.rstrip("/\\") + ".keras"

    model.save(path)
    print(f"✅ Model saved successfully: {path}")

def load_tf_model(path):
    """
    Loads a TensorFlow/Keras model (supports .keras, .h5, and SavedModel dirs)
    """
    base = path.rstrip("/\\")
    keras_path = base + ".keras"
    h5_path = base + ".h5"

    if os.path.exists(keras_path):
        print(f"✅ Loading Keras 3 model: {keras_path}")
        return load_model(keras_path)
    elif os.path.exists(h5_path):
        print(f"✅ Loading H5 model: {h5_path}")
        return load_model(h5_path)
    elif os.path.isdir(base):
        # Fallback for older SavedModel format
        try:
            from keras.layers import TFSMLayer
            print(f"⚠️ Loading legacy SavedModel: {base}")
            return Sequential([TFSMLayer(base, call_endpoint="serving_default")])
        except Exception as e:
            raise ValueError(f"Cannot load model at {base}. Supported: .keras, .h5") from e
    else:
        raise FileNotFoundError(f"❌ Model file not found: {keras_path} or {h5_path}")


def inverse_transform_price(scaler, price_scaled):
    arr = np.array(price_scaled).reshape(-1, 1)
    n_features = scaler.n_features_in_ if hasattr(scaler, 'n_features_in_') else scaler.scale_.shape[0]
    if n_features > 1:
        zeros = np.zeros((arr.shape[0], n_features - 1))
        full = np.concatenate([arr, zeros], axis=1)
    else:
        full = arr
    inv = scaler.inverse_transform(full)
    return inv[:, 0]
