"""Mesures réelles TP8 avec Ollama ; écrire les résultats dans preuves/mesures_ollama.txt."""
import json
import time
from pathlib import Path
from maintai.llm import Incident, ollama, extraire_incident, ollama_incident
from maintai.rag.index import construire_index, chercher, ollama_embed
from maintai.rag.evaluate import charger_questions, est_trouve
from maintai.config import get_settings


def main():
    lignes = []
    def log(message):
        print(message, flush=True)
        lignes.append(str(message))
        Path('preuves').mkdir(exist_ok=True)
        Path('preuves/mesures_ollama.txt').write_text('\n'.join(lignes), encoding='utf-8')
    messages = Path('messages.txt').read_text(encoding='utf-8').splitlines()
    for impose in (False, True):
        valides = 0
        for message in messages:
            debut = time.perf_counter()
            brut = ollama('Extrais en JSON machine, symptome, urgence (1 à 3), temperature_c : '+message,
                          Incident.model_json_schema() if impose else None)
            try:
                Incident.model_validate_json(brut)
                valides += 1
                statut = 'valide'
            except ValueError:
                statut = 'invalide'
            log(f'{message} | {statut} | {time.perf_counter()-debut:.2f} s | {brut}')
        log(f'Schéma imposé={impose} : {valides}/{len(messages)}')
    for message in messages:
        debut = time.perf_counter()
        try:
            resultat = extraire_incident(message, ollama_incident).model_dump()
            log(f'Extraction : {message} | {json.dumps(resultat, ensure_ascii=False)} | {time.perf_counter()-debut:.2f} s')
        except ValueError as err:
            log(f'Extraction échouée : {message} | {err}')
    s = get_settings()
    questions = charger_questions()
    for taille, chevauchement in [(60,15),(30,10),(150,30)]:
        debut = time.perf_counter()
        index = construire_index(s.corpus_dir, ollama_embed, taille, chevauchement)
        index.enregistrer(s.index_dir)
        log(f'{taille}/{chevauchement} : {len(index.morceaux)} morceaux, {time.perf_counter()-debut:.2f} s')
        hits = [0,0]
        for q in questions:
            top = chercher(q['question'], index, ollama_embed, 3)
            for i,k in enumerate((1,3)):
                hits[i] += est_trouve(q, top[:k])
            if not est_trouve(q, top):
                log(f'Ratée : {q["question"]} | attendu : {q["source"]} / {q["attendu"]} | obtenu : {top[0]}')
        log(f'hit@1={hits[0]/len(questions):.3f}; hit@3={hits[1]/len(questions):.3f}')
        log(chercher('Que faire si la vibration dépasse 15 mm/s ?', index, ollama_embed))

if __name__ == '__main__':
    main()
