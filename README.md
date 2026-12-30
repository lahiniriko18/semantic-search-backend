# Moteur de recherche sémantique : Backend

API **FastAPI** d'un moteur de recherche sémantique en français, réalisé pour un projet scolaire sur les **embeddings**.

L'utilisateur envoie une recherche en langage naturel (ex. « automobile propre ») et l'API renvoie les documents dont le **sens** est le plus proche, même s'ils ne contiennent pas les mêmes mots (ex. « La voiture électrique permet de rouler sans polluer... »).

> Le frontend (Next.js) est dans un dépôt séparé : _(lien du dépôt frontend)_

## Comment ça marche

```
documents.csv ──▶ modèle d'embedding ──▶ vecteurs ──▶ index FAISS
                                                          │
requête ──▶ modèle d'embedding ──▶ vecteur ──▶ recherche ─┘──▶ top k documents
```

1. Les documents sont transformés en vecteurs par le modèle `paraphrase-multilingual-MiniLM-L12-v2`.
2. Les vecteurs sont stockés dans un index **FAISS** (calculé une seule fois).
3. À chaque recherche, la requête est transformée en vecteur avec le même modèle.
4. FAISS renvoie les documents les plus proches (similarité cosinus).
5. Un modèle **scikit-learn** réordonne les résultats. Il apprend à partir des avis 👍 / 👎 des utilisateurs (voir « Apprentissage »).

## Structure du projet

```
.
├── data/
│   ├── documents.csv       # corpus de départ (colonnes : id, texte)
│   ├── training_queries.csv # requêtes de départ pour l'apprentissage
│   ├── clean.csv           # généré par build_index.py
│   └── index.faiss         # généré par build_index.py
├── build_index.py          # crée les embeddings et l'index
├── config.py               # chemins, modèle, limites, origines CORS
├── search_engine.py        # chargement de l'index et recherche
├── keyword_engine.py       # recherche par mots-clés (BM25), pour comparaison
├── rate_limiter.py         # limite de requêtes par adresse IP
├── schemas.py              # schémas de réponse de l'API
├── hybrid_engine.py        # classement appris (sens + mots-clés)
├── feedback_store.py       # enregistrement des avis
├── ranker_training.py      # entraînement et contrôle du classement
├── evaluation.py           # requêtes de test et mesures
├── train.py                # réentraînement manuel
├── experiment_tracking.py  # envoi des entraînements à MLflow
├── search_log.py           # mesures des recherches, sans leur texte
├── build_monitoring_data.py # mesures de référence et de démonstration
├── monitor.py              # rapport Evidently
├── build_report_site.py    # page web des rapports, publiée par GitHub
├── dvc_trigger.py          # demande une version DVC après un réentraînement
├── version_data.sh         # crée une version DVC en ligne
├── model_versions.py       # historique des versions, pour le tableau de bord
├── dvc.yaml                # étapes reproductibles : index, entraînement, référence
├── metrics.json            # derniers scores, écrits par train.py
├── main.py                 # API FastAPI
├── evaluate.py             # comparaison des trois méthodes
├── tests/                  # tests de l'API
├── Dockerfile              # image de l'API, modèle et index inclus
├── requirements.txt
└── README.md
```

## Prérequis

- Python 3.12 ou plus récent
- Une connexion internet **au premier lancement** (téléchargement du modèle, environ 470 Mo)

## Installation

### 1. Créer l'environnement virtuel

Créez-le de préférence sur votre disque principal (les disques externes NTFS/exFAT ne gèrent pas bien les venv) :

```bash
python3 -m venv ~/venvs/semantic-search
source ~/venvs/semantic-search/bin/activate      # Windows : venv\Scripts\activate
```

Vérifiez que `python` et `pip` pointent bien vers le venv :

```bash
which python
which pip
```

### 2. Installer les dépendances

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
```

L'installation de PyTorch en version CPU évite de télécharger plusieurs Go de bibliothèques CUDA inutiles sans carte graphique NVIDIA.

`requirements.txt` ne liste que les dépendances directes (versions figées) ; `httpx` sert aux tests.

### 3. Préparer les données

Le fichier `data/documents.csv` doit contenir les colonnes `id` et `texte` (une ligne par document). Un corpus d'exemple de 50 documents est fourni.

### 4. Construire l'index (une seule fois)

```bash
python build_index.py
```

Le premier lancement télécharge le modèle d'embedding (internet nécessaire). Il est ensuite gardé en cache dans `~/.cache/huggingface/`. Le script génère `data/index.faiss` et `data/clean.csv`.

À relancer chaque fois que `documents.csv` change.

## Lancer l'API

```bash
uvicorn main:app --reload
```

- API : http://127.0.0.1:8000
- Documentation interactive (Swagger) : http://127.0.0.1:8000/docs

## Lancer avec Docker

```bash
docker build -t semantic-search-api .
docker run --rm -p 127.0.0.1:8000:8000 semantic-search-api
```

L'image contient le modèle et l'index : internet n'est nécessaire que pour la construire. Reconstruisez-la après chaque modification de `documents.csv`.

Ajoutez `-v semantic-state:/app/state` à `docker run` pour conserver les avis et le classement appris quand le conteneur est supprimé.

Pour autoriser un frontend déployé ailleurs, ajoutez `-e CORS_ORIGINS=https://mon-frontend.example` à `docker run`.

## Déployer sur Altare

À chaque push sur `develop` (donc à chaque pull request fusionnée), GitHub Actions lance les tests, construit l'image, vérifie qu'elle répond à une recherche, puis la publie sur `ghcr.io/lahiniriko18/semantic-search-backend:latest`. Le job `deploy` demande ensuite à Altare d'installer la nouvelle image, puis attend que `/health` affiche la version de ce commit, pendant 30 minutes au maximum.

Dans Altare, choisissez **New app → Docker image** :

| Champ                | Valeur                                                |
| -------------------- | ----------------------------------------------------- |
| Image                | `ghcr.io/lahiniriko18/semantic-search-backend:latest` |
| Port                 | `8000`                                                |
| Data folder          | `/app/state` (avis et classement appris)              |
| Start command        | vide : la commande est dans le `Dockerfile`           |
| Variables            | `EXPORT_TOKEN`, `DVC_TRIGGER_TOKEN` (voir « Versions en ligne ») |
| Update automatically | **activé** : Altare cherche une nouvelle image toutes les 15 minutes |

Pour que GitHub puisse redéployer l'application :

1. Dans Altare, **Team → Settings → API tokens**, créez un jeton limité à cette application, avec les droits `servers:view` et `servers:settings`.
2. Dans GitHub, **Settings → Secrets and variables → Actions**, ajoutez-le sous le nom `ALTARE_TOKEN`.

Le nom de l'application dans Altare doit rester celui de `ALTARE_APP` (`.github/workflows/ci.yml`).

Si Altare refuse la demande, le job affiche un avertissement et continue d'attendre : cliquez sur **Redeploy** dans Altare (**Settings → Image**).

Pour revenir à une version précédente, remplacez `latest` par l'identifiant complet du commit voulu.

## Documentation de l'API

### `GET /search`

| Paramètre | Description                                 | Défaut      |
| --------- | ------------------------------------------- | ----------- |
| `q`       | Requête de recherche (2 à 500 caractères)   | obligatoire |
| `k`       | Nombre de résultats à renvoyer (1 à 50)     | 5           |

Exemple :

```bash
curl "http://127.0.0.1:8000/search?q=automobile%20propre&k=3"
```

Réponse :

```json
[
  {
    "id": 0,
    "texte": "La voiture électrique permet de rouler sans émettre de gaz polluants...",
    "score": 0.956
  },
  {
    "id": 26,
    "texte": "Le recyclage des déchets permet de réutiliser le papier...",
    "score": 0.351
  }
]
```

Le score est la probabilité de pertinence estimée par le classement appris : plus il est proche de 1, plus le document est pertinent. Si aucun modèle n'a été retenu, c'est la similarité cosinus.

Une valeur hors limites (ou une requête composée uniquement d'espaces) renvoie une erreur `422`.

### `POST /feedback`

Enregistre un avis sur un résultat. Renvoie `204`, ou `404` si le document n'existe pas.

```json
{ "q": "automobile propre", "id": 0, "utile": true }
```

### `GET /feedback/export`

Renvoie tous les avis en CSV, avec le texte des requêtes. Réservé à DVC : l'en-tête `Authorization: Bearer <EXPORT_TOKEN>` est obligatoire, sinon `403`. Sans variable `EXPORT_TOKEN`, la route est fermée.

### `GET /compare`

Mêmes paramètres que `/search`. Renvoie les résultats de la recherche sémantique et ceux d'une recherche classique par mots-clés :

```json
{
  "semantique": [{ "id": 0, "texte": "...", "score": 0.533 }],
  "mots_cles": []
}
```

La recherche par mots-clés utilise BM25 : elle ne renvoie que les documents contenant au moins un mot exact de la requête (sans tenir compte des accents, des majuscules ni des mots vides comme « le » ou « de »). Elle ne rapproche pas les pluriels ni les conjugaisons. Son score n'a pas de maximum et **ne se compare pas** au score sémantique.

### `GET /health`

Renvoie `{"status": "hello world", "version": "..."}` quand l'API est prête, c'est-à-dire une fois l'index et le modèle chargés. Docker s'en sert pour surveiller le conteneur. `version` est l'identifiant du commit de l'image (`dev` en local).

## Limite de requêtes

Chaque adresse IP a droit, par minute, à 60 recherches (`/search` et `/compare` ensemble) et 20 avis (`/feedback`). Au-delà, l'API renvoie `429`, avec le nombre de secondes à attendre dans l'en-tête `Retry-After`. `/health` n'est pas limité.

Une classe entière partage souvent la même adresse IP. Pour une démonstration en groupe, augmentez les limites :

```bash
SEARCH_RATE_LIMIT=600 FEEDBACK_RATE_LIMIT=200 uvicorn main:app
```

Derrière un répartiteur de charge (AWS par exemple), l'API voit l'adresse du répartiteur au lieu de celle du visiteur : tous partageraient la même limite. Indiquez à uvicorn le réseau privé du répartiteur :

```bash
FORWARDED_ALLOW_IPS=172.31.0.0/16 uvicorn main:app    # plage à adapter à votre réseau
```

N'utilisez pas `FORWARDED_ALLOW_IPS=*` : un visiteur pourrait inventer son adresse et contourner la limite.

Cette limite freine les abus d'un visiteur, pas une attaque lancée depuis de nombreuses adresses.

## CORS

Le frontend tourne sur un autre port, donc l'API doit autoriser son origine. Par défaut : `http://localhost:3000` et `http://127.0.0.1:3000`.

Les adresses Vercel du projet sont aussi autorisées : `https://semantic-search-frontend.vercel.app` et ses variantes avec un suffixe (`semantic-search-frontend-xxxx.vercel.app`). Si le projet porte un autre nom sur Vercel, modifiez `CORS_ORIGIN_REGEX`.

Si le frontend est déployé ailleurs, définissez `CORS_ORIGINS` (origines séparées par des virgules, qui remplacent les adresses locales par défaut) :

```bash
CORS_ORIGINS=https://mon-frontend.example uvicorn main:app
```

## Tests

```bash
python -m unittest
```

Les tests utilisent un faux modèle : ni téléchargement ni index ne sont nécessaires. GitHub Actions les lance à chaque pull request, et à chaque push sur `main` ou `develop` (`.github/workflows/ci.yml`).

## Apprentissage

Le modèle d'embedding ne change pas. Ce qui s'entraîne, c'est le **classement** : une régression logistique (scikit-learn) qui combine la similarité cosinus, le score BM25 et la part des mots de la requête présents dans le texte.

1. Au premier démarrage, elle est entraînée sur `data/training_queries.csv`, des requêtes écrites à la main. Les autres candidats de chaque requête sont supposés inutiles.
2. Chaque avis reçu par `POST /feedback` est ajouté à `state/feedback.csv`.
3. Tous les 10 avis (`RETRAIN_EVERY`), un nouveau modèle est entraîné en arrière-plan. Un avis compte 5 fois plus qu'un exemple de départ.
4. Le nouveau modèle ne remplace l'ancien que s'il n'est pas moins bon sur les requêtes de `evaluation.py`, qui ne servent jamais à l'entraînement.

Le modèle retenu est enregistré dans `state/ranker.pkl` (dossier modifiable avec `STATE_DIR`). Ne remplacez jamais ce fichier par un `.pkl` d'origine inconnue : son chargement peut exécuter du code.

Pour réentraîner à la main, API arrêtée : `python train.py`.

Limites : l'API doit tourner avec un seul processus, et les avis sont anonymes, donc un même utilisateur peut voter plusieurs fois.

## Suivi avec MLflow et DVC

**MLflow** garde l'historique des entraînements : nombre d'avis, scores, modèle accepté ou refusé. **DVC** versionne les avis, l'index et le modèle : Git ne contient que leur empreinte, pas les requêtes des utilisateurs.

Ces outils s'installent à part, avec un Python 3.11 ou plus récent qui inclut SQLite (`python3 -c "import sqlite3"` ne doit pas afficher d'erreur) :

```bash
/usr/bin/python3 -m venv ~/venvs/mlops
~/venvs/mlops/bin/pip install -r requirements-mlops.txt
```

### Voir les entraînements dans MLflow

Dans un premier terminal, démarrez le serveur, puis ouvrez http://127.0.0.1:5000 :

```bash
mkdir -p state/mlflow
MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false ~/venvs/mlops/bin/mlflow server \
    --host 127.0.0.1 --port 5000 --workers 1 \
    --backend-store-uri sqlite:///state/mlflow/mlflow.db \
    --artifacts-destination state/mlflow/artifacts
```

Dans un second terminal, avec l'environnement de l'API activé :

```bash
MLFLOW_TRACKING_URI=http://127.0.0.1:5000 uvicorn main:app
```

`--workers 1` et `MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false` limitent la mémoire utilisée à environ 550 Mo.

Chaque réentraînement apparaît dans l'expérience « classement ». Sans `MLFLOW_TRACKING_URI`, ou si le serveur est arrêté, l'API fonctionne normalement mais rien n'est enregistré dans MLflow.

### Enregistrer une version avec DVC

Arrêtez l'API et activez son environnement, puis :

```bash
~/venvs/mlops/bin/dvc add state/feedback.csv
~/venvs/mlops/bin/dvc repro
git add state/feedback.csv.dvc dvc.lock metrics.json
```

`dvc repro` ne relance que les étapes dont les données ou le code ont changé. `dvc metrics diff` compare les scores avec ceux du dernier commit.

### Versions en ligne

Après chaque réentraînement du backend (tous les 10 avis), chaque déploiement, chaque jour, ou à la demande (**Actions → DVC → Run workflow**), GitHub Actions (`.github/workflows/dvc.yml`) :

1. récupère les avis du backend avec `GET /feedback/export` ;
2. relance `dvc repro train` : le nouveau modèle n'est gardé que s'il n'est pas moins bon que celui de la version précédente ;
3. envoie les fichiers dans le dépôt **privé** `semantic-search-data` ;
4. enregistre le code et les empreintes sur la branche `dvc-data`, sans modifier `develop`.

L'onglet « Versions du modèle » du tableau de bord affiche l'historique. Le modèle en ligne ne vient pas de DVC : le backend s'entraîne lui-même avec les mêmes avis.

À régler une fois :

1. Créez le dépôt privé `semantic-search-data`, avec un README.
2. Créez une clé avec `ssh-keygen -t ed25519 -N "" -C dvc -f ~/.ssh/semantic_data`. Ajoutez `semantic_data.pub` dans **Settings → Deploy keys** de ce dépôt, avec **Allow write access**.
3. Dans le dépôt du backend, **Settings → Secrets and variables → Actions**, ajoutez `DATA_DEPLOY_KEY` (contenu de `semantic_data`) et `EXPORT_TOKEN` (résultat de `openssl rand -hex 32`).
4. Dans Altare, ajoutez la variable `EXPORT_TOKEN` avec la même valeur.
5. Pour le lancement après un réentraînement, créez un jeton GitHub **fine-grained** limité au dépôt du backend, avec la seule permission **Actions : Read and write**. Ajoutez-le dans Altare, dans la variable `DVC_TRIGGER_TOKEN`. À son expiration, l'API continue de fonctionner, et DVC se lance encore chaque jour.

Pour récupérer une version sur votre ordinateur :

```bash
git clone git@github.com:lahiniriko18/semantic-search-data.git ../semantic-search-data
~/venvs/mlops/bin/dvc remote add --local --default storage "$(realpath ../semantic-search-data)/dvc"
git fetch origin
git switch --detach origin/dvc-data    # ou l'identifiant d'une version
~/venvs/mlops/bin/dvc pull train index state/feedback.csv.dvc
```

`git switch develop` revient au code actuel.

## Mesures pour la surveillance

`/health` indique que l'API est allumée, pas que ses réponses sont encore bonnes. L'API mesure donc chaque recherche, pour pouvoir repérer une **dérive** : par exemple, des utilisateurs qui cherchent des sujets absents du corpus.

À chaque appel de `/search`, l'API ajoute une ligne à `state/searches.csv`. **Le texte de la requête n'est pas enregistré**, seulement des mesures :

| Colonne         | Signification                                                 |
| --------------- | ------------------------------------------------------------- |
| `score_premier` | Similarité cosinus du meilleur document                       |
| `score_moyen`   | Similarité moyenne des 5 meilleurs documents                  |
| `nombre_mots`   | Nombre de mots, sans les mots vides                           |
| `mots_connus`   | Part des mots de la requête présents dans le corpus           |

`python build_monitoring_data.py` calcule les mêmes mesures sur les requêtes de `data/training_queries.csv` (la référence) et sur deux jeux de recherches **simulées**, habituelles et hors sujet. Les résultats sont dans `data/monitoring/`.

## Rapports Evidently

**Evidently** compare ces mesures à la référence et crée un rapport avec des graphiques. Il ne corrige rien : en cas de dérive, il faut ajouter des documents ou revoir le modèle.

### En ligne

https://lahiniriko18.github.io/semantic-search-backend/

La première page est un tableau de bord (`dashboard.py`, `dashboard.html`) : état, valeurs actuelles et normales, évolution, conseil. Chaque onglet mène au rapport Evidently complet.

GitHub Actions (`.github/workflows/monitoring.yml`) lit les 1000 dernières mesures sur `GET /monitoring/searches`, puis publie la page après chaque déploiement, chaque jour, ou à la demande (**Actions → Monitoring → Run workflow**). Cette adresse de l'API est publique : elle ne contient que des chiffres et des dates.

À régler une fois dans GitHub, dans cet ordre :

1. **Settings → General → Default branch** : `develop`.
2. **Settings → Pages → Source** : **GitHub Actions**.

### Sur votre ordinateur

```bash
/usr/bin/python3 -m venv ~/venvs/evidently
~/venvs/evidently/bin/pip install -r requirements-monitoring.txt
~/venvs/evidently/bin/python monitor.py data/monitoring/demo_hors_sujet.csv
```

Ouvrez ensuite `state/rapport.html`. Il faut au moins 20 recherches.

## Évaluation

```bash
python evaluate.py
```

Compare les mots-clés, la recherche sémantique et le classement appris : nombre de requêtes dont le bon document est dans le top 5, et rang réciproque moyen (1 si le bon document est toujours premier).

Exemples de requêtes à tester :

| Requête                                   | Document attendu                  |
| ----------------------------------------- | --------------------------------- |
| automobile propre                         | voiture électrique                |
| comment faire une pâte à pizza            | recette de pizza                  |
| protéger la planète                       | recyclage, énergies renouvelables |
| animal de compagnie qui miaule            | chat                              |
| apprendre à une machine                   | apprentissage automatique         |
| pays de l'océan Indien avec des lémuriens | Madagascar                        |

## Mode hors ligne

Une fois le modèle en cache, vous pouvez travailler sans internet :

```bash
HF_HUB_OFFLINE=1 uvicorn main:app --reload
```

## Problèmes fréquents

| Problème                                     | Solution                                                                                                            |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `error: externally-managed-environment`      | Vous n'êtes pas dans un venv. Créez-en un et activez-le.                                                            |
| `ModuleNotFoundError: sentence_transformers` | Le venv n'est pas activé, ou les paquets sont installés dans un autre Python. Utilisez `python -m pip install ...`. |
| `FileNotFoundError: data/index.faiss`        | Lancez d'abord `python build_index.py`.                                                                             |
| Erreur CORS dans le navigateur               | Ajoutez l'origine du frontend dans `CORS_ORIGINS`.                                                                         |
| Téléchargement du modèle très lent           | Laissez finir, ou copiez le dossier `~/.cache/huggingface/` depuis une autre machine.                               |
| Avertissement « NVIDIA driver too old »      | Sans importance, le calcul se fait sur CPU.                                                                         |

## Technologies

Python, FastAPI, sentence-transformers, FAISS, pandas, modèle `paraphrase-multilingual-MiniLM-L12-v2`.

## Auteurs

Projet réalisé par : _(noms de l'équipe)_
