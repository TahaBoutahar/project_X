# EnergyForecast

Le tableau de bord prévoit la consommation horaire d’un logement au Maroc. Choisir sa ville puis **Mon logement** pour importer les relevés de son propre compteur (CSV, colonnes timestamp et kwh). Les grandes villes sont proposées et toute autre ville peut être saisie. Une forêt aléatoire apprend les habitudes du compteur importé à partir des heures précédentes. Avec moins de 48 observations utilisables pour l’entraînement, la dernière heure mesurée sert de référence.

Trois logements témoins MORED permettent une démonstration immédiate après la préparation des données : une maison jumelée à Salé (WP 6) et deux appartements à Rabat et Tétouan (WPILGT 5 et 6, tableau 3 de l’étude). Les résultats d’évaluation ci-dessous concernent la maison de Salé. Les vingt autres villes proposées disposent chacune d’un CSV synthétique de 28 jours dans data/demo. Choisir une ville ouvre son exemple simulé et permet de télécharger le CSV. Toute ville saisie librement reçoit aussi un exemple synthétique. Ces profils fictifs servent uniquement à la démonstration.

## Premier lancement depuis GitHub

Depuis le dossier Projet, préparer les modèles et les données résidentielles localement avant le démarrage de Docker.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p raw
curl -fL 'https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip' -o raw/uci.zip
curl -fL 'https://zenodo.org/records/25136506/files/MORED-v2.0-core.zip' -o raw/MORED-v2.0-core.zip
python prepare.py raw/uci.zip
python prepare_building.py raw/MORED-v2.0-core.zip
python train.py
python train.py --building
python -m pytest -q
docker compose up --build
```

## Bâtiment et évaluation

La série WP / Premises 6 / APT6 de MORED v2.0 contient la puissance active du compteur général. La préparation retient les échantillons de qualité 0, écarte les horodatages dupliqués et conserve les heures dont les 720 intervalles de cinq secondes sont renseignés. Les 1 504 heures complètes vont du 5 mai au 26 juillet 2020. Source sous CC BY 4.0 : Ahajjam et al., TICLab, Université Internationale de Rabat, [MORED v2.0](https://doi.org/10.5281/zenodo.25136506) et [article, tableau 4](https://doi.org/10.3390/en13246737).

La forêt aléatoire utilise le calendrier et les consommations observées 1, 2, 24 et 168 heures avant la cible. Les heures admissibles sont réparties chronologiquement en entraînement, validation et test (70/15/15 %). Sur les 63 dernières heures admissibles, MAE de 0,047 kWh et RMSE de 0,088 kWh. La référence de la veille obtient 0,067 et 0,130 kWh. Cette évaluation couvre une période courte et une seule maison. La généralisation aux autres saisons reste à évaluer.

Après téléchargement du fichier MORED-v2.0-core.zip depuis Zenodo, exécuter `python prepare_building.py chemin/vers/MORED-v2.0-core.zip`, puis `python train.py --building --mlflow`. Le modèle et le rapport se trouvent dans artifacts/building. Pour utiliser l’API avec cette maison, ajouter le paramètre site=building aux routes /hours et /predict. POST /building/next-hour accepte les quatre nouveaux relevés et la date cible. Les sections sur le foyer UCI et la demande nationale décrivent les vues complémentaires.

## Démarrer avec Docker

Depuis le dossier contenant compose.yaml, exécuter `docker compose up --build`. Ouvrir [l’interface](http://localhost:8501) ou [la documentation interactive FastAPI](http://localhost:8000/docs). Pour activer le contrôle d’accès, définir la variable API_KEY avant le lancement. Les deux services utilisent la même valeur. Arrêter avec `docker compose down`.

## Exécution locale

Avec Python 3.13, lancer les commandes suivantes depuis ce dossier.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn api:app
```

Dans un second terminal ouvert dans le même dossier, lancer `.venv/bin/python -m streamlit run ui.py`. Choisir une date et une heure pour actualiser la prévision. L’interface affiche l’estimation, la référence de la veille, la mesure réelle lorsqu’elle existe et les relevés précédents.

## Données et entraînement

Les mesures d’origine proviennent de *Individual Household Electric Power Consumption*, Georges Hébrail et Alice Bérard, UCI Machine Learning Repository, [DOI et fiche du jeu](https://doi.org/10.24432/C58K54), [licence CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Le fichier distribué est une transformation horaire. Chaque minute contribue sa puissance active moyenne en kW divisée par 60. Les heures incomplètes restent manquantes. Les dates suivent l’horloge locale du fichier.

Pour reproduire la préparation et l’entraînement dans l’environnement local activé, exécuter les commandes suivantes.

```sh
mkdir -p raw
curl -fL 'https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip' -o raw/uci.zip
python prepare.py raw/uci.zip
python train.py --mlflow
```

Les expériences sont consignées dans mlruns. Redémarrer l’API après un entraînement. Le pipeline optionnel dvc.yaml décrit les dépendances et les sorties pour une exécution avec DVC dans un dépôt initialisé.

## Évaluation

Les heures admissibles sont réparties chronologiquement en trois groupes de 70 %, 15 % et 15 %. La validation choisit la profondeur de la forêt puis le modèle est réentraîné sur les deux premiers groupes. Pour chaque prévision, les consommations observées 1, 2, 24 et 168 heures auparavant sont disponibles. Cette évaluation correspond à une mise à jour horaire avec les derniers relevés.

| Test sur 4 961 heures du 13 avril au 26 novembre 2010 | MAE (kWh) | RMSE (kWh) |
|---|---:|---:|
| Forêt aléatoire | 0,332 | 0,476 |
| Même heure la veille | 0,506 | 0,753 |

Le gain de MAE atteint 34,5 %. La dernière heure observée concentre environ 80 % de l’importance calculée par réduction d’impureté. Cet indicateur décrit les décisions du modèle. Les mesures proviennent d’un seul foyer. Une utilisation dans des bureaux demande des relevés représentatifs et une nouvelle évaluation.

## API

GET /hours fournit les heures sélectionnables. POST /predict attend par exemple `{"timestamp":"2010-04-13T14:00:00"}`. Ajouter l’en-tête X-API-Key si le contrôle d’accès est activé. Les heures indisponibles renvoient HTTP 422. GET /health indique que le service a chargé ses données.

## Estimer une autre date

Le mode **Autre date** utilise POST /calendar et estime l’énergie de l’heure choisie par la médiane des relevés de même mois, jour de semaine et heure dans les années antérieures. Le mode **Rejouer une heure mesurée** conserve la forêt aléatoire et la comparaison au relevé. Le score de la forêt concerne uniquement ce second mode. Les projections ultérieures à novembre 2010 reposent sur une hypothèse de stabilité des usages.

## Maroc · demande nationale

Le tableau de bord s’ouvre sur la demande électrique nationale marocaine en TWh. Les séries annuelles (2010–2025) et mensuelles (janvier 2017–juin 2026) proviennent des tableaux [World Power Monitor](https://worldpowermonitor.com/countries/morocco/) et de son [historique annuel](https://worldpowermonitor.com/countries/morocco/history/), compilés à partir des données Ember, CC BY 4.0. Les CSV conservent la précision affichée par ces tableaux. Les deux fréquences sont traitées indépendamment.

GET /morocco/demand accepte target (date ISO) et frequency (monthly ou annual). Une régression linéaire utilise jusqu’à six observations annuelles antérieures, avec un minimum de trois. Pour un mois donné, seules les observations de ce mois entrent dans le calcul. Sur les 42 mois publiés de janvier 2023 à juin 2026, les prévisions rétrospectives ont une erreur absolue moyenne de 0,184 TWh. Cette évaluation utilise la version actuelle des données. Les changements structurels et météorologiques peuvent affecter les projections.
