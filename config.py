# Database Configuration
DATABASE_PATH = 'real_estate.db'

# Scraping Configuration
SCRAPING_CITIES = ["new-york", "los-angeles", "chicago", "miami"]
SCRAPING_INTERVAL = 86400  # 24 hours in seconds
SCRAPING_TIME = "02:00"   # Run at 2:00 AM daily

# Model Configuration
MODEL_SAVE_PATH = 'models/latest_model.joblib'
MODEL_VERSIONS_PATH = 'models/model_versions/'
RETRAIN_INTERVAL = 604800  # 7 days in seconds
RETRAIN_TIME = "03:00"    # Run at 3:00 AM weekly

# API Configuration
FLASK_HOST = '0.0.0.0'
FLASK_PORT = 5000
FLASK_DEBUG = True

# Paths
DATA_RAW_PATH = 'data/raw/'
DATA_PROCESSED_PATH = 'data/processed/'
DATA_HISTORICAL_PATH = 'data/historical/'
LOG_PATH = 'logs/scraping.log'

# Feature flags
USE_MOCK_DATA = True  # Set to False for real scraping