import os
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DOCUMENTS_PATH = DATA_DIR / "documents.csv"
CLEAN_PATH = DATA_DIR / "clean.csv"
INDEX_PATH = DATA_DIR / "index.faiss"

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

MIN_QUERY_LENGTH = 2
MAX_QUERY_LENGTH = 500
DEFAULT_RESULT_COUNT = 5
MAX_RESULT_COUNT = 50

DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]
