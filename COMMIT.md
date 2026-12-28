# COMMIT.md

## Langue et format

- Tous les messages de commit doivent être rédigés en anglais.
- Utiliser le format Conventional Commits :

  `type(scope): description`

- Garder une description courte, claire et représentative du changement.
- Ne jamais mentionner Claude, un agent, une IA ou l'outil ayant réalisé la modification.
- Éviter les descriptions vagues comme `update code` ou `fix issue`.

### Types autorisés

- `feat` : nouvelle fonctionnalité.
- `fix` : correction d'un bug.
- `refactor` : restructuration du code sans changement fonctionnel attendu.
- `style` : formatage ou style sans impact fonctionnel.
- `docs` : documentation.
- `test` : ajout ou modification de tests.
- `chore` : maintenance, configuration ou tâches diverses.
- `perf` : amélioration des performances.

### Exemples

- `feat(auth): add refresh token endpoint`
- `fix(users): handle missing user records`
- `refactor(chat): extract message service`
- `test(auth): cover invalid credentials`
- `docs(api): update endpoint documentation`
- `chore(config): update environment settings`

## Regroupement des commits

- Regrouper dans un même commit les fichiers qui participent à une même modification fonctionnelle ou technique.
- Ne pas créer un commit séparé pour chaque fichier modifié.
- Séparer les changements indépendants en commits cohérents par fonctionnalité ou sujet.
- Examiner `git status`, `git diff` et, si nécessaire, `git diff --cached` avant chaque commit.
- Ajouter uniquement les fichiers liés au changement concerné.
- Ne pas inclure de fichiers temporaires, caches Python, fichiers générés, secrets ou modifications sans rapport avec la tâche.
- Ne pas utiliser automatiquement `git add .` si cela risque d'ajouter des changements non liés.

## Processus obligatoire avant le push

Respecter l'ordre suivant. Ne sauter aucune étape.

### 1. Vérifier l'état du dépôt

- Vérifier la branche actuelle avec `git branch --show-current`.
- Examiner les fichiers modifiés avec `git status` et le contenu avec `git diff`.
- Vérifier que les changements sont terminés et cohérents.
- Formater les fichiers modifiés avec l'outil configuré dans le projet avant le commit.
- Exécuter les tests et les vérifications pertinentes disponibles.

### 2. Créer une nouvelle branche

- Toujours créer une nouvelle branche avant de faire un commit.
- Ne jamais committer directement sur `main`, `develop` ou une branche de référence.
- Utiliser un nom de branche en anglais, en minuscules, avec des mots séparés par des tirets.
- Choisir un préfixe adapté : `feat/`, `fix/`, `refactor/`, `docs/`, `chore/` ou `test/`.
- Créer la branche depuis la branche de travail appropriée après avoir vérifié l'état du dépôt.
- Ne pas écraser ni supprimer une branche existante.

Exemples :

- `feat/user-authentication`
- `fix/database-session`
- `refactor/chat-service`
- `test/user-endpoints`
- `chore/update-dependencies`

### 3. Créer le commit

- Ajouter uniquement les fichiers appartenant à la modification concernée.
- Regrouper les fichiers par changement cohérent, et non fichier par fichier.
- Vérifier le contenu staged avec `git diff --cached`.
- Créer le commit avec le format `type(scope): description`.
- Vérifier le résultat avec `git status` et `git log -1 --oneline`.

### 4. Récupérer et intégrer les dernières modifications de main

Après le commit, récupérer les dernières modifications distantes de `main` et les intégrer dans la branche de travail.

- Exécuter `git fetch origin`.
- Intégrer `origin/main` dans la branche courante avec la stratégie adaptée au dépôt (merge ou rebase).
- Ne jamais déposer les changements de la tâche directement sur `main`.
- En cas de conflit, les résoudre soigneusement et vérifier les fichiers concernés.
- Ne pas abandonner silencieusement des changements de l'utilisateur.
- Si l'intégration nécessite un nouveau commit, respecter le format de commit défini dans ce document.

### 5. Exécuter les vérifications backend

- Exécuter les tests du projet, généralement avec `pytest`, selon la configuration existante.
- Exécuter le lint et le format check si ces commandes sont configurées (par exemple Ruff).
- Vérifier les imports et la compilation Python si cela est pertinent.
- Vérifier les migrations si le schéma de base de données a été modifié.
- Ne pas poursuivre vers le push si une vérification obligatoire échoue.
- Corriger les problèmes liés aux changements, reformater si nécessaire et relancer les vérifications.
- Ne jamais prétendre qu'un test ou un contrôle a réussi s'il n'a pas été exécuté.

### 6. Pousser la branche

- Pousser uniquement la branche de travail, jamais directement `main`.
- Pour une nouvelle branche distante, utiliser :

  `git push -u origin <branch-name>`

- Vérifier le résultat du push et communiquer le nom de la branche ainsi que le commit créé.

## Précautions

- Ne jamais utiliser `git push --force` ou `git reset --hard` sans demande explicite.
- Ne jamais supprimer ou écraser le travail non committé de l'utilisateur.
- Ne pas contourner un hook Git ou une vérification qui échoue.
- Ne pas committer de secrets, de fichiers `.env`, de clés privées ou de données sensibles.
- Ne pas committer les dossiers de cache ou artefacts générés, par exemple `__pycache__/`, `.pytest_cache/` ou `.venv/`.
- Si une étape est bloquée (conflit, tests en échec, accès distant indisponible, etc.), s'arrêter avant le push et expliquer précisément le problème.
- Demander confirmation avant toute opération destructive ou toute action dont les conséquences ne sont pas claires.
- Ne jamais effectuer le push sans avoir terminé avec succès l'intégration de `main` et les vérifications backend.