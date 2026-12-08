# TP8 — Salma Riad
Dans VS Code, ouvrir ce dossier. Dans PowerShell :
```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest
ollama list
python mesurer_tp8.py
```
Si les modèles manquent : `ollama pull qwen2.5:1.5b` puis `ollama pull qwen3-embedding:0.6b`.
Reporter les mesures de preuves/mesures_ollama.txt dans COMPTE_RENDU.md et l'ADR 007 ; vérifier les incidents valides mais faux. Pour GitHub, copier le contenu dans TP/TP8 du dépôt existant, déplacer .github/workflows/ci.yml à la racine du dépôt conformément au polycopié, créer la branche tp8, pousser et ouvrir la PR. Après validation et fusion, créer le tag tp8. Ne pas versionner .venv ni index/.
