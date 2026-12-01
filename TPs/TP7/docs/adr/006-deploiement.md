# ADR 006 : Déploiement de MaintAI par image Docker versionnée

Date : 01/12/2026 · Auteurs : à compléter

## Contexte
MaintAI doit être exécuté sur un autre PC sans y installer Python ni copier le code source.
La version déployée doit être testée, identifiable et facile à remplacer en cas de problème.

## Options étudiées
1. Copier le code et reconstruire l'image sur le PC cible : simple au début, mais nécessite l'environnement de développement et peut produire une image différente.
2. Publier une image Docker versionnée sur GHCR et télécharger séparément l'artefact du modèle et des données : le déploiement ne nécessite que Docker, et les versions sont reproductibles.
3. Utiliser une plateforme Kubernetes ou cloud (Kubeflow / Azure ML) : automatisation et montée en charge plus poussées, mais complexité et coût disproportionnés pour le projet actuel.

## Décision
Nous retenons l'option 2. GitHub Actions exécute le lint, l'entraînement, les tests et la construction de l'image ; sur un tag `v*`, il publie l'image `ghcr.io/<propriétaire>/maintai:<tag>` et conserve le modèle et les données comme artefact `maintai-modele`. Sur le PC cible, on télécharge l'artefact, on le décompresse à côté de `deploy/compose.yaml`, on renseigne `.env` (`MAINTAI_IMAGE` et `MAINTAI_API_KEY`), puis `docker compose up -d` télécharge et démarre l'image.

## Retour arrière
On remplace `MAINTAI_IMAGE` dans `.env` par le tag précédent (par exemple `v0.5.0`), puis on exécute `docker compose up -d`. L'image précédente doit rester disponible dans GHCR ; les modèles et données de l'artefact doivent correspondre à la version choisie.

## Conséquences
Le PC de déploiement n'a besoin que de Docker, du fichier Compose, du fichier `.env` et des dossiers `models/` et `data/` issus de l'artefact. Le code Python et l'environnement Python ne sont pas installés sur ce PC. Il faut protéger la clé API, publier le package GHCR avec une visibilité adaptée, conserver les artefacts de chaque version et vérifier la compatibilité entre l'image et le modèle.
