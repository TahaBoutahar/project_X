# ADR 008 : réponses fiables et citations vérifiables

Date : 15/12/2026 · Auteurs : Groupe TP9

## Contexte

L'assistant doit répondre à des questions techniques sans inventer de faits ni révéler les documents réservés.
Le moteur d'embedding peut trouver des textes proches, mais un simple résultat de recherche ne garantit ni la pertinence ni la fidélité de la réponse générée.

## Options étudiées

1. Envoyer au LLM les trois meilleurs morceaux sans seuil : avantages, plus de contexte; inconvénients, risque élevé de hors sujet et augmentation du coût.
2. Filtrer les résultats avec `k=3` et `SCORE_MIN=0.35`, puis exiger une réponse structurée avec sources obligatoires : avantage, meilleure limitation des hallucinations; inconvénient, rejet possible de formulations peu similaires.
3. Répondre directement avec le texte trouvé : avantage, aucune génération; inconvénient, moins naturel et sans synthèse.

## Décision

Nous retenons l'option 2. La recherche retourne au maximum trois morceaux, seuls ceux dont le cosinus atteint 0.35 sont envoyés au LLM, et la réponse doit respecter le schéma Pydantic `Reponse(reponse, sources)`.
Les citations sont vérifiées contre les morceaux réellement transmis au modèle. Toute source inventée est retirée; sans source vérifiable, l'assistant retourne exactement « Je ne trouve pas la réponse dans les documents. »

## Conséquences

Cette décision réduit les réponses hors contexte et empêche la citation de documents absents du contexte autorisé.
Elle peut rejeter une réponse valide si l'embedding ou le seuil donne des scores insuffisants.
Il faut surveiller le hit@k, les faux « Je ne trouve pas », les réponses fidèles aux documents et les tentatives d'injection lors des réindexations.
