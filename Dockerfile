FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    HF_HOME=/opt/huggingface

WORKDIR /app

# La version CPU évite plusieurs Go de bibliothèques CUDA.
RUN pip install --no-cache-dir torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Le modèle et l'index sont inclus dans l'image : le conteneur démarre sans internet.
COPY config.py build_index.py ./
COPY data/documents.csv data/
RUN python build_index.py

COPY . .

RUN useradd --system --no-create-home app && chmod -R go-w /app
USER app

ENV HF_HUB_OFFLINE=1
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
