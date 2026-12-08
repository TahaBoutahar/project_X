# ADR 007 : Taille des morceaux

Date : 08/12/2026 · Auteur : Salma Riad

## Contexte
La recherche doit retrouver la procédure pertinente tout en limitant la quantité de texte transmise au LLM en séance 11.

## Options étudiées
- 30 mots, chevauchement 10 : 118 morceaux mesurés ; contexte précis mais fragmenté.
- 150 mots, chevauchement 30 : 22 morceaux mesurés ; contexte riche mais plus de texte potentiellement inutile.
- Référence : 60 mots, chevauchement 15 : 55 morceaux mesurés.

## Décision
Provisoire : conserver 60/15, compromis du starter. La décision définitive dépend des hit@1, hit@3 et durées obtenus avec Ollama ; aucune mesure de pertinence réelle n’est disponible ici.

## Conséquences
Pour trois résultats, jusqu’à 180 mots avec 60/15, contre 90 avec 30/10 et 450 avec 150/30. Surveiller la pertinence et le coût du contexte. Compléter la décision après exécution de mesurer_tp8.py.
