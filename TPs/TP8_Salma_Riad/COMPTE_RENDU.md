# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** à renseigner · **Membres :** Salma Riad · **Date :** 08/12/2026

> Les prédictions sont des hypothèses proposées avant les mesures Ollama. Les mesures non exécutées sont signalées.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
Non exécuté : Ollama indisponible dans cet environnement.
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
Suite ciblée avant correction : 16 failed, 7 passed (preuves/tests_avant.txt). Suite complète bloquée par des dépendances absentes.
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 1/5 · Avec : 5/5 (hypothèses).

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)

def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            if essai == 0:
                consigne += f"\nRéponse invalide : {err.errors()[0]['msg']}. Corrige le JSON."
    raise ValueError("Le LLM n'a pas produit de JSON valide")

```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
À exécuter sur le PC avec Ollama : voir script mesurer_tp8.py.
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Exemple illustratif, non observé sur Ollama : pour « presse 3 chauffe, 85 °C », un JSON avec machine « presse 4 », symptome « surchauffe », urgence 3 et temperature_c 85 est valide mais désigne la mauvaise machine.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Je prévois un meilleur hit@1 pour 30 mots (moins de bruit) et un meilleur hit@3 pour 150 mots (contexte plus complet). À vérifier expérimentalement.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    morceaux = []
    for debut in range(0, len(mots), taille - chevauchement):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            break
    return morceaux

def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    if k <= 0:
        return []
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    indices = np.argsort(scores)[::-1][:k]
    return [{**index.morceaux[i], "score": round(float(scores[i]), 3)} for i in indices]

```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
Découpage réel du corpus : 118 morceaux (30/10), 55 (60/15), 22 (150/30). Mesures Ollama à réaliser.
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | À mesurer | À mesurer | À mesurer |
| 150, 30 | 22 | À mesurer | À mesurer | À mesurer |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

À identifier après les mesures Ollama ; le script affiche le premier résultat incorrect.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?
2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

**Réponses :**

1. L’injection du LLM permet de tester sans réseau ni serveur Ollama, notamment en CI.
2. Non : le faux LLM fournit une réponse prédéfinie ; le test vérifie seulement la logique de relance.
3. Les vecteurs doivent appartenir au même espace de représentation pour que le cosinus ait un sens.
4. Un score de 0,40 ne suffit pas : il faut comparer les scores et vérifier le contenu et la source.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

Branche prévue : `tp8`. PR, CI GitHub et tag non réalisés : dépôt distant non fourni. Tests ciblés après correction : **23 passed**. Suite complète non validée (mlflow, streamlit et installation du package manquants).

## 7. Ce qui reste flou

À approfondir : influence du chevauchement sur le classement et la qualité du contexte transmis au LLM.
