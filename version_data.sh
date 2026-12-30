#!/usr/bin/env bash
# Crée une version DVC : avis en ligne, index, modèle. Lancé par GitHub Actions.
# Usage : version_data.sh <dépôt Git privé qui stocke les fichiers>
# Variables : FEEDBACK_URL, EXPORT_TOKEN
set -euo pipefail

storage=$(realpath "$1")
branch=dvc-data
fingerprints=(dvc.lock metrics.json state/feedback.csv.dvc)
: "${FEEDBACK_URL:?}" "${EXPORT_TOKEN:?}"

dvc remote add --quiet --force --local --default storage "$storage/dvc"

# Repart de la dernière version : le nouveau modèle est comparé au précédent.
parent=
if git fetch --quiet origin "$branch"; then
  parent=$(git rev-parse FETCH_HEAD)
  git restore --source "$parent" -- "${fingerprints[@]}"
  dvc pull train index
fi

# Le jeton passe par l'entrée standard : il n'apparaît pas dans la liste des processus.
mkdir -p state
printf 'Authorization: Bearer %s' "$EXPORT_TOKEN" |
  curl --fail --silent --show-error --max-time 60 --retry 3 \
    --header @- "$FEEDBACK_URL" --output state/feedback.new
if [ "$(head -n 1 state/feedback.new | tr -d '\r')" != "date,requete,id,utile" ]; then
  echo "::error::La réponse de l'API n'est pas un fichier d'avis."
  exit 1
fi
mv state/feedback.new state/feedback.csv

dvc add --quiet state/feedback.csv
dvc repro train
# Cibles explicites : sans elles, DVC ignore state/feedback.csv.dvc, car state/ est
# exclu par Git.
dvc push index train state/feedback.csv.dvc

# DVC n'affiche qu'un avertissement si un fichier manque : à vérifier soi-même.
for file in data/clean.csv data/index.faiss state/ranker.pkl state/feedback.csv; do
  hash=$(md5sum "$file" | cut -d ' ' -f 1)
  if [ ! -f "$storage/dvc/files/md5/${hash:0:2}/${hash:2}" ]; then
    echo "::error::$file n'est pas dans le stockage DVC."
    exit 1
  fi
done

# Les fichiers d'abord : une empreinte publiée doit toujours être récupérable.
git -C "$storage" add dvc
if ! git -C "$storage" diff --cached --quiet; then
  git -C "$storage" commit --quiet -m "Add data version"
  git -C "$storage" push --quiet origin HEAD
fi

# La branche garde le code et les empreintes de chaque version, sans les workflows :
# le jeton de GitHub Actions n'a pas le droit de les modifier.
git add "${fingerprints[@]}"
git rm -r --quiet --cached --ignore-unmatch .github
tree=$(git write-tree)
if [ -n "$parent" ] && [ "$tree" = "$(git rev-parse "$parent^{tree}")" ]; then
  echo "Rien de nouveau depuis la dernière version."
  exit 0
fi
commit=$(git commit-tree "$tree" ${parent:+-p "$parent"} \
  -m "chore(data): add version from $(git rev-parse --short HEAD)")
git push --quiet origin "$commit:refs/heads/$branch"
echo "Nouvelle version : $commit"
