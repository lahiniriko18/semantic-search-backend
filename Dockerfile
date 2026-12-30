FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    HF_HOME=/opt/huggingface

WORKDIR /app

# La version CPU évite plusieurs Go de bibliothèques CUDA.
RUN pip install --no-cache-dir torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
# Étape à part, avant le code : changer un texte ou un réglage ne retélécharge pas
# les 470 Mo du modèle. Après une coupure, chaque essai reprend où il s'est arrêté.
RUN pip install --no-cache-dir huggingface_hub==1.33.0 \
    && for attempt in 1 2 3 4 5; do \
        hf download sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 \
            --include "*.json" --include "*.model" --include "model.safetensors" \
        && exit 0; \
        sleep 5; \
    done; exit 1
ENV HF_HUB_OFFLINE=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# L'index est inclus dans l'image, comme le modèle : le conteneur démarre sans internet.
COPY config.py build_index.py ./
COPY data/documents.csv data/
RUN python build_index.py

COPY . .

# Avec plusieurs threads de calcul, le démarrage se bloquait sur l'hébergeur (Altare).
ENV OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    TOKENIZERS_PARALLELISM=false

# Seul le dossier d'état (avis et modèle appris) est modifiable par l'API.
RUN useradd --system --no-create-home app \
    && chmod -R go-w /app \
    && mkdir state && chown app state
USER app

# À la fin : cette valeur change à chaque commit et ne doit pas invalider le cache.
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
