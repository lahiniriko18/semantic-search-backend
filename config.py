import os
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DOCUMENTS_PATH = DATA_DIR / "documents.csv"
CLEAN_PATH = DATA_DIR / "clean.csv"
INDEX_PATH = DATA_DIR / "index.faiss"
TRAINING_QUERIES_PATH = DATA_DIR / "training_queries.csv"
OFF_TOPIC_QUERIES_PATH = DATA_DIR / "off_topic_queries.csv"
MONITORING_DIR = DATA_DIR / "monitoring"
REFERENCE_PATH = MONITORING_DIR / "reference.csv"

# Données produites pendant l'utilisation : à conserver entre deux déploiements.
STATE_DIR = Path(os.getenv("STATE_DIR", Path(__file__).resolve().parent / "state"))
FEEDBACK_PATH = STATE_DIR / "feedback.csv"
RANKER_PATH = STATE_DIR / "ranker.pkl"
SEARCH_LOG_PATH = STATE_DIR / "searches.csv"
REPORT_PATH = STATE_DIR / "rapport.html"
METRICS_PATH = Path(__file__).resolve().parent / "metrics.json"

# Nombre de nouveaux avis qui déclenche un réentraînement.
RETRAIN_EVERY = int(os.getenv("RETRAIN_EVERY", "10"))

# Protège l'export des avis, qui contiennent le texte des requêtes. Vide : désactivé.
EXPORT_TOKEN = os.getenv("EXPORT_TOKEN", "")

# Lance une version DVC sur GitHub après chaque réentraînement. Vide : désactivé.
DVC_TRIGGER_TOKEN = os.getenv("DVC_TRIGGER_TOKEN", "").strip()
DVC_WORKFLOW_URL = (
    "https://api.github.com/repos/lahiniriko18/semantic-search-backend"
    "/actions/workflows/dvc.yml/dispatches"
)

# Nombre de mesures publiées pour la surveillance.
MONITORED_SEARCHES = 1000

# Requêtes acceptées par minute et par adresse IP. Une classe entière partage souvent
# la même adresse : à augmenter pour une démonstration en groupe.
SEARCH_RATE_LIMIT = int(os.getenv("SEARCH_RATE_LIMIT", "60"))
FEEDBACK_RATE_LIMIT = int(os.getenv("FEEDBACK_RATE_LIMIT", "20"))

# Commit à l'origine de l'image, pour savoir quelle version est en ligne.
APP_VERSION = os.getenv("APP_VERSION", "dev")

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

# Adresses du frontend sur Vercel. La fin varie : Vercel ajoute un suffixe si le nom
# est déjà pris, et pour chaque version de test.
CORS_ORIGIN_REGEX = os.getenv(
    "CORS_ORIGIN_REGEX", r"https://semantic-search-frontend[a-z0-9-]*\.vercel\.app"
)
