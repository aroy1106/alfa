import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / '.env')

STORAGE_DIR = BASE_DIR / 'backend' / 'storage'
RAW_STORAGE_DIR = STORAGE_DIR / 'raw'
METDATA_DIR = STORAGE_DIR / 'metadata'

MAX_FILE_SIZE = 50 * 1024 * 1024

DB_CONFIG = {
    "host" : os.getenv("DB_HOST", "localhost"),
    "port" : int(os.getenv("DB_PORT", '3306')),
    "user" : os.getenv("DB_USER"),
    "password" : os.getenv("DB_PASSWORD"),
    "database" : os.getenv("DB_NAME", "financial_research_copilot")
}

RAW_STORAGE_DIR.mkdir(parents = True, exist_ok = True)
METDATA_DIR.mkdir(parents = True, exist_ok = True)