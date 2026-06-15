from flask import Flask, render_template, request, jsonify, redirect, url_for
import os
import pandas as pd
import numpy as np
import joblib
from tensorflow.keras.models import load_model
from pymongo import MongoClient
from datetime import datetime
import traceback
from sklearn.preprocessing import MinMaxScaler

app = Flask(__name__)

# ---------------- MongoDB Setup ----------------
client = MongoClient("mongodb://localhost:27017/")
db = client["agribot"]
feedback_col = db["feedback"]
users_col = db["users"]

STATIC_DIR = "static"
MODELS_DIR = "models/lstm"
SCALERS_DIR = "models/scalers"

# ---------------- Admin Login ----------------
ADMIN_USER = "admin"
ADMIN_PASS = "1234"

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USER and password == ADMIN_PASS:
            return redirect(url_for("admin_dashboard"))
        else:
            return render_template("admin_login.html", error="Invalid credentials")

    return render_template("admin_login.html")


@app.route("/admin-dashboard")
def admin_dashboard():
    return render_template("admin_dashboard.html")


# ---------------- Upload Dataset ----------------
@app.route("/upload-dataset", methods=["POST"])
def upload_dataset():
    file = request.files["dataset"]
    os.makedirs(STATIC_DIR, exist_ok=True)
    file.save(os.path.join(STATIC_DIR, file.filename))
    return redirect(url_for("admin_dashboard"))


# ---------------- Save Feedback ----------------
@app.route("/submit-feedback", methods=["POST"])
def submit_feedback():
    name = request.form["name"]
    email = request.form["email"]
    message = request.form["message"]

    feedback_col.insert_one({
        "name": name,
        "email": email,
        "message": message,
        "date": datetime.now().strftime("%d-%m-%Y %H:%M")
    })

    return jsonify({"status": "success"})


# ---------------- Load Feedback ----------------
@app.route("/get-feedback")
def get_feedback():
    fb = list(feedback_col.find({}, {"_id": 0}))
    return jsonify(fb)


# ---------------- User Count ----------------
@app.route("/admin-users-count")
def admin_users_count():
    count = users_col.count_documents({})
    return jsonify({"count": count})


# ---------------- HOME (MAIN DASHBOARD) ----------------
@app.route("/")
def home():
    return render_template("index.html")


# ---------------- User Login ----------------
@app.route("/user-login", methods=["GET", "POST"])
def user_login():
    if request.method == "POST":
        return redirect(url_for("prediction_page"))
    return render_template("user_login.html")


# ---------------- Contact Page ----------------
@app.route("/contact")
def contact():
    return render_template("contact.html")


# ---------------- Prediction Page ----------------
@app.route("/prediction")
def prediction_page():
    # Sends list of CSV crop basenames for UI dropdown
    csv_files = sorted([f[:-4] for f in os.listdir(STATIC_DIR) if f.endswith('.csv')])
    return render_template("prediction.html", crops=csv_files)


# ---------------- Prediction Engine (merged) ----------------

def find_model_file(crop_name):
    """Return path to keras model file for a given crop (models/lstm/<crop>.keras)."""
    file1 = os.path.join(MODELS_DIR, f"{crop_name}.keras")
    if os.path.exists(file1):
        return file1
    # try other common extensions
    for ext in (".h5", ".hdf5", ".keras"):
        p = os.path.join(MODELS_DIR, f"{crop_name}{ext}")
        if os.path.exists(p):
            return p
    # try subfolder named after crop
    folder = os.path.join(MODELS_DIR, crop_name)
    if os.path.isdir(folder):
        # find a keras/h5 file inside
        for f in os.listdir(folder):
            if f.endswith((".keras", ".h5", ".hdf5")):
                return os.path.join(folder, f)
    return None

def load_scalers_if_present(crop_name):
    """Try to load X and y scalers. Return (scaler_X, scaler_y) or (None, None) if not found."""
    x_path = os.path.join(SCALERS_DIR, f"{crop_name}_X.pkl")
    y_path = os.path.join(SCALERS_DIR, f"{crop_name}_y.pkl")
    if os.path.exists(x_path) and os.path.exists(y_path):
        try:
            scaler_X = joblib.load(x_path)
            scaler_y = joblib.load(y_path)
            return scaler_X, scaler_y
        except Exception:
            return None, None
    return None, None

def prepare_dataframe(csv_path):
    """Load CSV and normalize column names. Expect columns: year, month, rainfall, wpi (target)."""
    df = pd.read_csv(csv_path)
    df.columns = [c.strip().lower() for c in df.columns]
    # ensure required columns exist
    if 'year' not in df.columns or 'month' not in df.columns:
        raise ValueError("CSV must contain 'year' and 'month' columns.")
    # target column is 'wpi' (as you said)
    if 'wpi' not in df.columns:
        raise ValueError("CSV must contain 'wpi' column as target.")
    # fill missing rainfall if absent
    if 'rainfall' not in df.columns:
        df['rainfall'] = 0.0
    # convert numeric types
    df['year'] = df['year'].astype(int)
    df['month'] = df['month'].astype(int)
    df['rainfall'] = pd.to_numeric(df['rainfall'], errors='coerce').fillna(0.0)
    df['wpi'] = pd.to_numeric(df['wpi'], errors='coerce')
    df = df.dropna().reset_index(drop=True)
    return df

def build_features_and_target(df):
    """Return X (np.array) and y (np.array) for features: [month, year, rainfall] and target wpi."""
    features = ['month', 'year', 'rainfall']
    X = df[features].astype(float).values
    y = df[['wpi']].astype(float).values
    return X, y

def ensure_sequence_length(X_scaled, seq_len):
    """If not enough rows, pad by repeating last row to reach seq_len."""
    if X_scaled.shape[0] >= seq_len:
        return X_scaled
    pad_count = seq_len - X_scaled.shape[0]
    last = X_scaled[-1:].repeat(pad_count, axis=0)
    return np.vstack([last, X_scaled])

@app.route("/predict", methods=["POST"])
def predict():
    try:
        crop = request.form.get("commodity")
        months_ahead = int(request.form.get("months_ahead", 6))

        if not crop:
            return jsonify({"error": "Commodity is required"}), 400

        csv_path = os.path.join(STATIC_DIR, f"{crop}.csv")
        if not os.path.exists(csv_path):
            return jsonify({"error": f"CSV not found for {crop}"}), 400

        model_file = find_model_file(crop)
        if not model_file:
            return jsonify({"error": f"Model not found for {crop}"}), 400

        model = load_model(model_file)

        df = prepare_dataframe(csv_path)
        X, y = build_features_and_target(df)

        scaler_X, scaler_y = load_scalers_if_present(crop)
        if scaler_X is None or scaler_y is None:
            scaler_X = MinMaxScaler()
            scaler_y = MinMaxScaler()
            scaler_X.fit(X)
            scaler_y.fit(y)

        X_scaled = scaler_X.transform(X)

        seq_len = 3
        try:
            seq_len = model.input_shape[1]
        except:
            pass

        X_scaled = ensure_sequence_length(X_scaled, seq_len)
        cur_seq = X_scaled[-seq_len:].reshape((1, seq_len, X_scaled.shape[1]))

        predictions = []
        last_year = int(df["year"].iloc[-1])
        last_month = int(df["month"].iloc[-1])

        for step in range(months_ahead):
            raw = model.predict(cur_seq, verbose=0)
            raw = np.array(raw).reshape(-1,1)
            pred = scaler_y.inverse_transform(raw)[0][0]

            predictions.append({
                "month": f"{last_year}-{last_month:02d}",
                "predicted_price": float(pred)
            })

            last_month += 1
            if last_month > 12:
                last_month = 1
                last_year += 1

            next_rain = float(df["rainfall"].iloc[-1])
            next_features = np.array([[last_month, last_year, next_rain]])
            next_scaled = scaler_X.transform(next_features)

            cur_seq = np.concatenate([cur_seq[:,1:,:], next_scaled.reshape(1,1,-1)], axis=1)

        return jsonify({
            "commodity": crop,
            "predictions": predictions
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------- USER HISTORY PAGE ----------------
@app.route("/history")
def history():
    return render_template("history.html")


@app.route("/get-history")
def get_history():
    data = list(feedback_col.find({}, {"_id": 0}))
    return jsonify(data)


# ---------------- Run App ----------------
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
