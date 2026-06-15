from flask import Flask, request, jsonify, render_template
import os
import numpy as np
import pandas as pd
from datetime import datetime
from model_utils import load_commodity_csv, add_exogenous_features, load_scaler, load_model_tf, inverse_transform_price

app = Flask(__name__)
MODELS_DIR = "models"
STATIC_DIR = "static"

def find_model_for_name(name):
    path = os.path.join(MODELS_DIR, name.lower())
    if os.path.isdir(path):
        return path
    possible = [d for d in os.listdir(MODELS_DIR) if d.lower().startswith(name.lower())]
    if possible:
        return os.path.join(MODELS_DIR, possible[0])
    return None

def prepare_recent_sequence(csv_path, scaler, seq_len=12):
    df = load_commodity_csv(csv_path)
    df = add_exogenous_features(df)
    if df.shape[0] < seq_len:
        raise ValueError("Not enough data to form a sequence.")
    last_window = df[['price','month','rainfall']].values[-seq_len:].astype('float32')
    scaled = scaler.transform(last_window)
    return scaled.reshape((1, scaled.shape[0], scaled.shape[1]))

@app.route('/')
def index():
    return render_template('index1.html')  # reuse your existing UI if desired

@app.route('/api/predict', methods=['GET'])
def api_predict():
    commodity = request.args.get('commodity')
    months = int(request.args.get('months_ahead', '1'))
    if not commodity:
        return jsonify({"error": "commodity parameter required"}), 400

    model_dir = find_model_for_name(commodity)
    if not model_dir:
        return jsonify({"error": f"No model found for commodity {commodity}. Train models first."}), 404

    scaler_path = os.path.join(model_dir, "scaler.save")
    model_path = model_dir  
    if not os.path.exists(scaler_path):
        return jsonify({"error": "scaler not found for this commodity."}), 500

    scaler = load_scaler(scaler_path)
    model = load_model_tf(model_path)

    csv_candidates = [os.path.join(STATIC_DIR, f) for f in os.listdir(STATIC_DIR) if f.lower().startswith(commodity.lower()) and f.lower().endswith('.csv')]
    if not csv_candidates:
        csv_candidates = [os.path.join(STATIC_DIR, f) for f in os.listdir(STATIC_DIR)]
    csv_path = csv_candidates[0]

    try:
        seq = prepare_recent_sequence(csv_path, scaler, seq_len=12)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    preds = []
    cur_seq = seq.copy()
    for step in range(months):
        pred_scaled = model.predict(cur_seq)[0,0]  
        
        pred_price_orig = float(inverse_transform_price(scaler, np.array([pred_scaled])))
        preds.append({"month_ahead": step+1, "predicted_price": float(pred_price_orig)})
       
        df = load_commodity_csv(csv_path)
        last_date = df['date'].max()
        next_date = (last_date + pd.offsets.MonthBegin(step+1)).to_timestamp()
        next_month = next_date.month
        next_rain = model_utils.ANNUAL_RAINFALL[next_month-1] if hasattr(__import__('model_utils'), 'ANNUAL_RAINFALL') else 0
        raw_row = np.array([[pred_price_orig, next_month, next_rain]], dtype='float32')
        scaled_row = scaler.transform(raw_row)
        cur_seq = np.concatenate([cur_seq[:,1:,:], scaled_row.reshape(1,1,scaled_row.shape[1])], axis=1)

    return jsonify({"commodity": commodity, "forecasts": preds})

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)
