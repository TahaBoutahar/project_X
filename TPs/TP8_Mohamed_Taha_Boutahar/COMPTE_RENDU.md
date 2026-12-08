# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** …  ·  **Membres :** …  ·  **Date :** …

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
(.venv) (base) apah@MacBook-Air-2 maintai-starter-tp8 % ollama list
NAME                                                    ID              SIZE      MODIFIED      
embeddinggemma:latest                                   85462619ee72    621 MB    4 seconds ago    
qwen2.5:1.5b                                            65ec06548149    986 MB    4 seconds ago    
apah-brain:latest                                       b81db95c9a08    4.0 GB    5 weeks ago      
qwen2.5-coder:7b                                        dae161e27b0e    4.7 GB    6 weeks ago      
llama-guard3:1b                                         494147e06bf9    1.6 GB    6 weeks ago      
qwen3-vl:4b                                             a1b29c246319    3.3 GB    6 weeks ago      
granite4:3b                                             89962fcc7523    2.1 GB    6 weeks ago      
qwen3.5:4b                                              7f3251fa6878    4.0 GB    6 weeks ago      
hermes3-tools:latest                                    e5efbc4614d4    4.9 GB    6 weeks ago      
hf.co/NousResearch/Hermes-3-Llama-3.1-8B-GGUF:Q4_K_M    6d12e750a204    4.9 GB    4 months ago     python -m pytest tests/test_llm.py
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
21 failed, 52 passed, 4 warnings in 105.94s (0:01:45)
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : …  ·  Avec : …

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
10 passed in 0.14s
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
Message : la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
Temps : 5.060 s

Message : Compresseur C2 : bruit métallique au démarrage, rien d'urgent
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
Temps : 1.830 s```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

…

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

…

Vos fonctions `decouper` et `chercher` :

```
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    morceaux = []
    pas = taille - chevauchement
    for debut in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            break
    return morceaux



def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    vecteur_question = normaliser(embed([question]))[0]
    scores = index.vecteurs @ vecteur_question
    meilleurs = np.argsort(scores)[::-1][:k]
    return [
        {
            **index.morceaux[int(i)],
            "score": round(float(scores[i]), 3),
        }
        for i in meilleurs
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
text
Modèle d'embedding : embeddinggemma:latest

30 mots, chevauchement 5 :
98 morceaux de 30 mots (chevauchement 5), vecteurs de 768 nombres, 3 s
hit@1 = 0.80 (12/15 questions)
hit@3 = 0.93 (14/15 questions)

150 mots, chevauchement 30 :
22 morceaux de 150 mots (chevauchement 30), vecteurs de 768 nombres, 1 s
hit@1 = 0.87 (13/15 questions)
hit@3 = 1.00 (15/15 questions)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---:|---:|---:|---:|
| 30, 5 | 98 | 3 | 0,80 (12/15) | 0,93 (14/15) |
| 150, 30 | 22 | 1 | 0,87 (13/15) | 1,00 (15/15) |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?
```
Avec des morceaux de 30 mots, le premier résultat est bien un morceau de `rapport_incident_2024_03.md` (score 0,714), mais ce morceau ne contient pas la réponse attendue « graissage ». La recherche a privilégié le début du rapport, qui parle de la presse 3 et de son arrêt ; la cause apparaît plus loin dans le document. Le hit@3 exige que la bonne source et la réponse se trouvent dans un même morceau. Avec des morceaux de 150 mots, le hit@3 atteint 15/15.
```

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?
2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

…

## 7. Ce qui reste flou

…
