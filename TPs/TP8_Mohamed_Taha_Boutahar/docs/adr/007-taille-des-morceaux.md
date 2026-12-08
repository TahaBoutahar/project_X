# ADR 007 : taille des morceaux

Date : 08/12/2026 · Auteurs : [Mohamed Taha Boutahar]

## Contexte
MaintAI découpe les documents de maintenance en morceaux avant de calculer leurs embeddings. Il faut choisir une taille qui permette de retrouver la réponse dans le passage renvoyé, tout en limitant le nombre de vecteurs à indexer.

## Options étudiées
1. 30 mots, chevauchement 5 : 98 morceaux, indexation en 3 s, hit@1 de 0,80 et hit@3 de 0,93. Un petit morceau peut contenir le sujet de la question sans contenir la réponse.
2. 150 mots, chevauchement 30 : 22 morceaux, indexation en 1 s, hit@1 de 0,87 et hit@3 de 1,00. Les passages gardent davantage de contexte, mais sont moins ciblés.

## Décision
Choisir 150 mots avec un chevauchement de 30 mots. Sur les 15 questions d'évaluation, cette configuration obtient les meilleurs hit@1 et hit@3, avec moins de morceaux.

## Conséquences
Les trois premiers résultats contiennent le bon passage pour les 15 questions testées. Cette décision devra être revérifiée avec davantage de questions et de documents. Les durées de 3 s et 1 s peuvent varier selon le chargement du modèle.

Ces mesures utilisent `embeddinggemma:latest` à la place de `qwen3-embedding:0.6b`, le modèle indiqué dans le README du TP.