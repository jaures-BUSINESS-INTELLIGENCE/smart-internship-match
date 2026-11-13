import csv
import json
import os
import re
import time

import requests

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen3:8b"
READ_TIMEOUT = 600
TOP_N = 3
MIN_COVERAGE = 0.3
VERSION = "v2"

LEVEL_LABELS = {1: "notions", 2: "debutant", 3: "intermediaire", 4: "avance", 5: "expert"}

PROMPT_TEMPLATE = """Tu es un(e) assistant(e) de redaction. Redige UNIQUEMENT le paragraphe
d'accroche d'une lettre de motivation en francais, en EXACTEMENT 3 phrases :
1) pourquoi le stage interesse le candidat (cite seulement l'intitule du poste et l'entreprise) ;
2) UNE experience concrete du candidat, reprise des preuves ci-dessous, sans rien ajouter ;
3) le niveau reel du candidat (donne ci-dessous) et ce qu'il souhaite apprendre pendant le stage.

REGLES STRICTES :
- N'affirme rien sur le candidat qui ne figure pas mot pour mot dans les "Preuves".
- Les missions de l'offre sont du CONTEXTE : ne les presente JAMAIS comme une experience du candidat.
- Utilise le niveau indique, sans l'exagerer : n'ecris jamais "expert", "expertise" ni "je maitrise".
- Ne dis pas que le candidat connait ou a utilise les "Competences non couvertes".
- Mots et expressions interdits : passionne, convaincu, enthousiaste, insights, valeur ajoutee,
  "au coeur", "correspond directement", "optimisation", "robustesse".
- N'utilise aucun adjectif qui s'accorde au genre du candidat.
- Style direct et concret.

Offre : {title} chez {company}
Contexte de l'offre (missions, a ne PAS attribuer au candidat) : {responsibilities}
Competences du candidat en commun avec l'offre, avec leur niveau : {matched_levels}
Preuves concretes du candidat : {evidence}
Competences non couvertes par le candidat (ne pas les mentionner comme acquises) : {gaps}
"""


def load_profile(path="data/profile/my_skills.csv"):
    profile = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            profile[row["skill"]] = {"level": int(row["level"]), "evidence": row["evidence"]}
    return profile


def call_ollama(prompt, retries=3, backoff=5):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                OLLAMA_URL,
                proxies={"http": None, "https": None},
                json={"model": MODEL, "prompt": prompt, "stream": False,
