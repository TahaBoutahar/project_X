# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** à compléter · **Membres :** à compléter · **Date :** 01/12/2026

> Les résultats dépendant de votre dépôt GitHub, de votre Docker et du PC du camarade sont indiqués « à compléter après exécution ». Ne pas inventer les captures, URL ou mesures.

## 1. Mise en place

Le projet doit être placé dans `TP/TP7`. Le workflow GitHub Actions doit être déplacé à la racine du dépôt, dans `.github/workflows/ci.yml` (et non dans `TP/TP7/.github/`).

Installation prévue sous Windows, depuis la racine du dépôt :
```bat
python -m venv TP\TP7\.venv
TP\TP7\.venv\Scripts\activate.bat
pip install -r TP\TP7\requirements.txt
cd TP\TP7
pip install -e .
python -m maintai.dataset
python -m maintai.train
python -m pytest
```

Résultat attendu après les deux sprints : `50 passed`. **Sortie réellement obtenue :** à compléter après exécution sur votre PC.

## 2. Sprint 1 : intégration continue

Le workflow se déclenche sur un push vers `main`, sur une pull request et sur un tag `v*`. Le job `test` installe les dépendances et le package, vérifie le style avec Ruff, génère les données, entraîne le modèle et lance pytest. Le job `image` dépend de `test` (`needs: test`) et ne publie l'image que pour un tag de version.

Le fichier complet est `.github/workflows/ci.yml`.

| Question | Réponse |
|---|---|
| Lien du run | À compléter depuis GitHub Actions |
| Durée | À relever dans GitHub Actions |
| Étape en échec du premier run | À relever dans le journal du premier run |
| Étapes/job skipped | Le job `image` est skipped car il dépend du job `test` ; les étapes suivantes du job interrompu peuvent aussi être skipped |
| Tests en échec | Au démarrage du TP : 3 tests `test_ci.py` et 5 tests `test_monitoring.py` |

**Pourquoi l'onglet Actions est-il vide si `.github` reste dans `TP/TP7/` ?** GitHub ne détecte les workflows que dans `.github/workflows/` à la racine du dépôt.

**Pourquoi ne pas fusionner une pull request rouge ?** Une étape de contrôle a échoué : le code n'a pas satisfait toutes les vérifications automatisées. La fusion pourrait introduire un défaut sur `main`.

## 3. Sprint 2 : surveillance

Le middleware mesure la durée de chaque requête avec `time.perf_counter()`, en millisecondes. Il enregistre le code HTTP, la durée et la route dans le journal, et met à jour les compteurs consultables par `GET /stats`. Chaque prédiction est ajoutée au fichier `logs/predictions.jsonl` avec les variables d'entrée et le résultat.

La fonction `mean_shift` calcule :
`abs(moyenne(relevés actuels) - moyenne(référence)) / écart-type(référence)`.
Une dérive est signalée lorsque cet écart dépasse `0.5`. Il faut au moins 30 relevés pour lancer la comparaison.

Commandes à exécuter après `copy .env.example .env` et `docker compose up -d --build` :
```bat
python -m maintai.simulate --key <clé>
python -m maintai.drift
python -m maintai.simulate --key <clé> --hotter 15 --seed 2
python -m maintai.drift
curl http://localhost:8000/stats
docker compose logs api
```

| Relevés | Résultat attendu |
|---|---|
| 50 relevés normaux | Pas de dérive, code de sortie 0 |
| 50 relevés avec température augmentée de 15 °C | `DÉRIVE` sur `temperature_c`, code de sortie 1 |

**Sorties et lien du run vert :** à compléter avec les résultats réels du terminal et de GitHub Actions.

## 4. Sprint 3 : publier et déployer

Après fusion de la pull request verte :
```bat
git switch main
git pull
git tag v0.5.0
git push origin v0.5.0
```
Le workflow publie l'image `ghcr.io/<propriétaire-github-en-minuscules>/maintai:v0.5.0`. Le propriétaire du dépôt doit rendre le package public dans GitHub → Packages → maintai → Package settings → Change visibility → Public.

Sur le PC de déploiement, télécharger l'artefact `maintai-modele` depuis le run du tag, copier le dossier `deploy`, puis décompresser `models/` et `data/` à côté de `compose.yaml` :
```bat
xcopy /E /I TP\TP7\deploy %USERPROFILE%\maintai-prod
cd %USERPROFILE%\maintai-prod
```
Créer `.env` à partir de `.env.example`, puis remplacer `MAINTAI_IMAGE` par le vrai nom de l'image GHCR et définir une clé `MAINTAI_API_KEY` identique à celle utilisée pour les appels. Ensuite :
```bat
docker compose up -d
docker compose ps
ipconfig
```

Depuis un autre PC du même réseau, tester `http://<IPv4-Wi-Fi>:8000/health`, `http://<IPv4-Wi-Fi>:8000/docs` et `http://<IPv4-Wi-Fi>:8501`. Envoyer ensuite les relevés plus chauds depuis le PC client :
```bat
python -m maintai.simulate --url http://<IP>:8000 --key <clé> --hotter 15
```
Sur le PC de déploiement :
```bat
docker compose logs api
docker compose exec api python -m maintai.drift
```

| Essai | Résultat à relever |
|---|---|
| `GET /health` depuis un autre PC | À compléter |
| Version affichée dans `/docs` | À compléter |
| Dérive de `temperature_c` dans le conteneur | À compléter |
| `docker compose ps` | À compléter |

**Pourquoi l'écart de température est-il plus grand sur le PC de déploiement ?** Le journal de prédictions de ce PC contient les relevés chauds envoyés depuis le PC client. Au sprint 2, le calcul était fait sur le journal local, qui contenait aussi des relevés normaux ; le mélange avec les relevés normaux réduisait l'écart moyen.

**Mise à jour et retour arrière :** créer une nouvelle version en modifiant `maintai/__init__.py` à `0.5.1`, faire une pull request, fusionner et pousser le tag `v0.5.1`. Sur le PC cible, modifier `MAINTAI_IMAGE` dans `.env` vers `...:v0.5.1`, puis lancer `docker compose up -d`. Pour revenir en arrière, remettre `...:v0.5.0` et relancer la même commande. Les durées et versions réellement affichées sont à compléter.

**Que faut-il sur le PC de déploiement ?** Docker, `compose.yaml`, `.env`, `models/` et `data/`. Il n'a besoin ni de Python ni du code source du projet.

## 5. Comparaison des plateformes

| Critère | Notre chaîne : MLflow + DVC + Docker + Actions | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Dépôt GitHub et machines Docker | Cluster Kubernetes | Service cloud Azure |
| Installation / coût | Outils Python, Docker ; coût faible pour un petit projet, selon l'hébergement | Cluster Kubernetes et administration ; coût/complexité élevés | Compte Azure et ressources cloud facturées selon l'usage |
| Suivi des expériences | MLflow : paramètres, métriques et artefacts | Pipelines et composants Kubeflow, avec intégrations possibles | Suivi des jobs et expériences Azure ML |
| Pipeline planifié | À configurer avec GitHub Actions ou un ordonnanceur | Oui, pipelines Kubernetes | Oui, jobs et pipelines Azure ML |
| Mise en service | Image Docker versionnée, déployée par Compose | Déploiement sur Kubernetes | Déploiement de modèles sur endpoints managés ou infrastructure choisie |
| Surveillance | Logs, `/stats`, détection de dérive développée dans MaintAI | Monitoring à assembler avec l'écosystème Kubernetes | Outils de monitoring et gestion intégrés au service |
| Quand choisir | Petite équipe, application simple, maîtrise du déploiement | Plusieurs pipelines ML, besoin Kubernetes, équipe plateforme | Organisation déjà sur Azure, besoin de services ML managés |

**Recommandation pour MaintAI :** conserver la chaîne actuelle. Elle répond au besoin de tester, versionner, publier et déployer l'application sans ajouter l'exploitation d'un cluster. Réévaluer Kubeflow si plusieurs pipelines ML doivent être orchestrés sur Kubernetes ; réévaluer Azure ML si l'organisation adopte Azure et souhaite déléguer davantage l'infrastructure ML.

## 6. ADR 006

La décision est de publier une image Docker versionnée sur GHCR et de transmettre séparément le modèle et les données via l'artefact `maintai-modele` de GitHub Actions. Le PC cible renseigne `MAINTAI_IMAGE` dans `.env` et lance `docker compose up -d` ; le retour arrière consiste à remettre le tag précédent dans `.env` puis relancer Compose.

Le document complet est `docs/adr/006-deploiement.md`.

## 7. Questions de compréhension

1. **Que vérifie l'intégration continue et que ne vérifie-t-elle pas ?** Elle vérifie automatiquement le style, l'installation, l'entraînement, les tests et la construction de l'image. Elle ne prouve pas à elle seule que le service fonctionne correctement sur le réseau réel d'un autre PC ni que les données réelles resteront stables.
2. **Pourquoi publier seulement pour un tag `v*` ?** Un tag identifie une version validée et immuable du logiciel. Cela évite de publier une image de production à chaque modification ou push intermédiaire.
3. **D'où vient le mot de passe GHCR ?** Le workflow utilise le secret automatique `secrets.GITHUB_TOKEN`, fourni par GitHub Actions avec la permission `packages: write`. Aucun mot de passe personnel n'est écrit dans le fichier.
4. **`/health` répond `ok`, mais les prédictions sont fausses : quel niveau peut le voir ?** Le niveau de surveillance du modèle, grâce à l'enregistrement des entrées et à la détection de dérive. `/health` confirme surtout que le service répond et indique si le modèle est chargé ; il ne garantit pas la qualité des prédictions.

## 8. Rendu Git

À compléter après exécution :
- Lien de la pull request : à compléter.
- CI verte sur la pull request : à vérifier.
- Tag `tp7` présent sur GitHub : à vérifier.
- Avant commit, vérifier que `.env`, `models/`, `logs/` et `data/*.csv` ne sont pas suivis par Git.

Commandes finales indiquées par le polycopié :
```bat
docker compose down
git status
git add .
git commit -m "TP7 : intégration, surveillance et déploiement"
git push
```
Après relecture et fusion de la pull request :
```bat
git switch main
git pull
git tag tp7
git push --tags
```

## 9. Ce qui reste à compléter

Les captures d'écran, le lien et la durée du run GitHub, les sorties des commandes, l'adresse IP utilisée et les résultats des tests sur le PC du camarade doivent être ajoutés après réalisation réelle. Ces éléments dépendent de vos comptes, de votre réseau et de vos machines ; ils ne peuvent pas être fabriqués à partir du zip.
