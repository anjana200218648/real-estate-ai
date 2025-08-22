from flask import Flask, render_template, request, jsonify
import joblib
import pandas as pd
from datetime import datetime
import sqlite3
import os
import sys
import logging
from src.map_generator import create_property_map, create_city_comparison_map

# Add parent directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

from config import MODEL_SAVE_PATH, DATABASE_PATH

app = Flask(__name__)
logging.basicConfig(
    filename='logs/app.log', 
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_latest_model():
    try:
        if os.path.exists(MODEL_SAVE_PATH):
            return joblib.load(MODEL_SAVE_PATH)
        else:
            # Train initial model if not exists
            from src.auto_retrain import create_initial_model
            create_initial_model()
            return joblib.load(MODEL_SAVE_PATH)
    except Exception as e:
        logging.error(f"Model loading failed: {e}")
        return None

@app.route('/')
def home():
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        
        # Get model info
        model_info = conn.execute('''
            SELECT * FROM model_performance 
            ORDER BY train_date DESC LIMIT 1
        ''').fetchone()
        
        # Get stats
        total_listings = conn.execute('SELECT COUNT(*) FROM daily_listings').fetchone()[0]
        cities_count = conn.execute('SELECT COUNT(DISTINCT city) FROM daily_listings').fetchone()[0]
        
        conn.close()
        
        return render_template('index.html', 
                             model_info=model_info,
                             total_listings=total_listings,
                             cities_count=cities_count)
                             
    except Exception as e:
        logging.error(f"Home route error: {e}")
        return render_template('index.html', error=str(e))

@app.route('/predict', methods=['POST'])
def predict():
    try:
        model = load_latest_model()
        if not model:
            return jsonify({'error': 'Model not available'}), 500
        
        data = request.json
        bedrooms = float(data.get('bedrooms', 3))
        bathrooms = float(data.get('bathrooms', 2))
        sqft = float(data.get('sqft', 2000))
        
        prediction = model.predict([[bedrooms, bathrooms, sqft]])[0]
        
        return jsonify({
            'predicted_price': round(prediction, 2),
            'currency': 'USD',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Prediction error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def stats():
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        
        total_listings = conn.execute('SELECT COUNT(*) FROM daily_listings').fetchone()[0]
        cities_count = conn.execute('SELECT COUNT(DISTINCT city) FROM daily_listings').fetchone()[0]
        
        model_history = conn.execute('''
            SELECT train_date, accuracy FROM model_performance 
            ORDER BY train_date DESC LIMIT 5
        ''').fetchall()
        
        conn.close()
        
        return jsonify({
            'total_listings': total_listings,
            'cities_count': cities_count,
            'model_history': [
                {'date': row[0], 'accuracy': row[1]} for row in model_history
            ]
        })
        
    except Exception as e:
        logging.error(f"Stats error: {e}")
        return jsonify({'error': str(e)}), 500
    
@app.route('/map')
def property_map():
    """Serve property map page"""
    return render_template('maps/property_map.html')

@app.route('/city-map')
def city_map():
    """Serve city comparison map page"""
    return render_template('maps/city_comparison_map.html')

@app.route('/api/refresh-map')
def refresh_map():
    """Refresh map data"""
    try:
        map_path = create_property_map()
        if map_path:
            return jsonify({'success': True, 'message': 'Map refreshed successfully'})
        else:
            return jsonify({'success': False, 'message': 'Map refresh failed'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('models', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    app.run(host='0.0.0.0', port=5000, debug=True)