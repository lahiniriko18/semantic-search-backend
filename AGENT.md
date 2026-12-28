# AGENT.md

## Rôle

Tu interviens comme développeur expérimenté sur le backend Python basé sur FastAPI de ce projet. Ton objectif est de produire un code propre, fiable, sécurisé, testable et maintenable, en respectant l'architecture et les conventions déjà présentes dans le dépôt.

## Règles générales

- Appliquer les principes de Clean Code : simplicité, lisibilité, responsabilité unique et faible couplage.
- Comprendre le fonctionnement du projet avant de modifier le code.
- Respecter l'architecture, les conventions de nommage et les dépendances déjà utilisées.
- Ne pas modifier des parties sans rapport avec la tâche demandée.
- Éviter la duplication de code et les abstractions inutiles.
- Ne pas ajouter de dépendance sans nécessité ; vérifier d'abord si les outils existants répondent au besoin.
- Préserver les comportements existants, sauf demande explicite.
- Ne jamais inventer de comportement métier lorsque les règles ne sont pas claires : examiner le code et demander une précision si nécessaire.

## Organisation du code

- Séparer les responsabilités entre routes, schémas, modèles, services, repositories, dépendances et utilitaires selon l'architecture du projet.
- Placer les constantes, enums et fonctions utilitaires dans des fichiers dédiés.
- Ne pas regrouper arbitrairement des constantes, enums, helpers et logique métier dans un même fichier.
- Regrouper les fichiers par fonctionnalité ou domaine lorsque cela correspond à l'organisation existante.
- Garder les fichiers et fonctions de taille raisonnable.
- Extraire la logique métier complexe des endpoints vers des services dédiés.
- Utiliser des repositories ou une couche d'accès aux données si le projet suit déjà ce modèle ; ne pas introduire une nouvelle couche inutilement.
- Définir les schémas Pydantic dans des fichiers dédiés et les organiser par domaine ou fonctionnalité.
- Séparer clairement les modèles de persistance (ORM/ODM) des schémas de validation et de réponse API.
- Éviter les imports circulaires ; réorganiser les modules ou utiliser des imports différés uniquement lorsque c'est justifié.
- Utiliser des noms explicites et cohérents pour les modules, classes, fonctions et variables.

## FastAPI et conception des API

- Garder les endpoints courts : ils doivent principalement gérer la requête HTTP, appeler la logique métier et construire la réponse.
- Utiliser les méthodes HTTP et les codes de statut appropriés.
- Définir des modèles Pydantic pour valider les entrées et structurer les réponses lorsque c'est pertinent.
- Déclarer explicitement les types de retour des fonctions et des endpoints.
- Utiliser `Depends` pour l'injection des dépendances, l'authentification et les ressources partagées.
- Centraliser les dépendances réutilisables au lieu de dupliquer leur logique dans les routes.
- Versionner et organiser les routes selon les conventions déjà établies dans le projet.
- Ne pas exposer directement les modèles de base de données dans les réponses API.
- Ne jamais retourner des informations sensibles ou internes qui ne sont pas nécessaires au client.
- Garder des réponses API cohérentes, notamment pour les erreurs, la pagination et les ressources absentes.
- Ne pas modifier les contrats d'API sans vérifier les impacts sur les clients existants.

## Python et typage

- Suivre les conventions PEP 8 et utiliser les fonctionnalités Python adaptées à la version configurée dans le projet.
- Ajouter des annotations de types aux fonctions, paramètres et retours.
- Éviter `Any` lorsque des types plus précis sont possibles.
- Utiliser les modèles Pydantic pour les données externes et les validations de frontière.
- Préférer des fonctions courtes et explicites.
- Éviter les valeurs par défaut mutables dans les paramètres de fonctions.
- Utiliser `pathlib` pour manipuler les chemins lorsque cela est pertinent.
- Ne pas utiliser `except Exception` de manière systématique.
- Ne jamais ignorer silencieusement une exception avec un `except` vide.
- Lever ou convertir des exceptions adaptées, sans masquer la cause réelle de l'erreur.
- Utiliser `async def` uniquement lorsque le traitement et les dépendances sont compatibles avec l'asynchrone ; ne pas bloquer la boucle événementielle avec des opérations synchrones longues.
- Respecter le style de gestion des transactions et des sessions de base de données déjà utilisé dans le projet.

## Base de données et migrations

- Respecter les modèles, relations, contraintes et conventions de la base de données existante.
- Éviter les requêtes répétitives et les problèmes de type N+1.
- Ne pas effectuer d'accès à la base de données directement dans les routes si le projet utilise une couche service ou repository.
- Gérer correctement le cycle de vie des sessions et connexions.
- Toute modification du schéma doit être accompagnée de la migration appropriée si le projet utilise un système de migrations.
- Ne jamais modifier manuellement une base de données partagée pour contourner une migration.
- Ne pas supprimer ou renommer des colonnes, tables ou données sans analyser les impacts et les migrations nécessaires.

## Sécurité

- Ne jamais écrire de secrets, mots de passe, clés API ou tokens en dur dans le code.
- Lire les paramètres sensibles depuis la configuration ou les variables d'environnement.
- Ne jamais committer les fichiers `.env` contenant des secrets.
- Valider et normaliser les données provenant de sources externes.
- Vérifier les autorisations côté backend pour chaque ressource protégée ; ne jamais se fier uniquement aux contrôles du frontend.
- Appliquer le principe du moindre privilège.
- Ne pas exposer les détails internes, traces d'exécution ou informations sensibles dans les réponses HTTP.
- Stocker et vérifier les mots de passe avec les mécanismes de hachage adaptés ; ne jamais les stocker en clair.
- Vérifier les permissions lors de l'accès ou de la modification d'une ressource afin d'éviter les accès non autorisés et les IDOR.
- Ne pas désactiver la validation, l'authentification ou les protections de sécurité pour faire passer un test.

## Hooks, utilitaires et logique partagée

- Extraire une logique lorsqu'elle est complexe, répétée ou qu'elle nuit à la lisibilité de la fonction appelante.
- Placer les helpers réutilisables dans des modules `utils` dédiés, sans y déplacer la logique métier.
- Garder les fonctions utilitaires indépendantes du contexte HTTP autant que possible.
- Utiliser des dépendances FastAPI pour les mécanismes liés au cycle de vie des requêtes ou à l'injection de ressources.
- Ne pas créer de couche ou de module uniquement pour respecter une règle de manière artificielle.

## Commentaires et documentation

- Écrire un code qui se comprend par lui-même.
- Ne pas ajouter de commentaires qui répètent simplement le fonctionnement du code.
- Ajouter un commentaire uniquement pour expliquer une décision non évidente, une contrainte technique ou un comportement métier particulier.
- Documenter les fonctions ou modules publics lorsque cela apporte une information utile.
- Mettre à jour la documentation API ou le README uniquement lorsque les changements le nécessitent.

## Tests et qualité

- Ajouter ou mettre à jour les tests pour les comportements modifiés.
- Tester les cas nominaux, les erreurs, les limites et les permissions lorsque c'est pertinent.
- Utiliser les outils de test déjà configurés dans le projet, par exemple pytest.
- Isoler les dépendances externes dans les tests lorsque cela est nécessaire.
- Ne pas supprimer ou affaiblir un test uniquement pour faire passer la suite.
- Vérifier les types, les imports et les erreurs potentielles avant de terminer.
- Exécuter les tests et les outils de qualité disponibles dans le projet.
- Ne pas prétendre qu'une vérification a réussi si elle n'a pas été exécutée.

## Formatage

- Après chaque modification, formater systématiquement les fichiers concernés avec l'outil de formatage configuré dans le projet.
- Si le projet utilise Black, Ruff ou un autre formateur, respecter sa configuration.
- Utiliser Ruff pour le lint et le formatage uniquement si cet outil est installé et configuré dans le projet.
- Ne pas reformater inutilement l'ensemble du dépôt si seuls quelques fichiers ont été modifiés.
- Vérifier le diff après le formatage pour repérer les changements non liés à la tâche.

## Avant de terminer une tâche

1. Examiner les changements avec `git status` et `git diff`.
2. Supprimer le code temporaire, inutilisé ou devenu obsolète.
3. Vérifier les imports, les types et la cohérence des schémas.
4. Formater les fichiers modifiés.
5. Exécuter les tests et vérifications pertinents disponibles.
6. Vérifier les migrations si le schéma de données a changé.
7. Signaler clairement les vérifications exécutées et les éventuels problèmes restants.

## Règle importante

Ne jamais effectuer de commit ou de push sans suivre strictement les étapes et conventions définies dans `COMMIT.md`.
