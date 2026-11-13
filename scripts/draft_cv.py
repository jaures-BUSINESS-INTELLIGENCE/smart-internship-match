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

PROMPT_TEMPLATE = """Tu es un(e) assistant(e) de redaction. Redige UNIQUEMENT le paragraphe
d'accroche (3-4 phrases) d'une lettre de motivation en francais, pour l'offre suivante, en
mettant en avant UNIQUEMENT les competences du candidat qui correspondent reellement a l'offre
(n'invente aucune competence ou experience non listee ci-dessous).

Offre: {title} chez {company}
Missions: {responsibilities}
Competences requises correspondantes chez le candidat: {matched_skills}
Preuves concretes du candidat: {evidence}

Ne pas halluciner d'experience professionnelle non mentionnee. Style: direct, concret, pas de
formules creuses.
"""


def load_profile(path="data/profile/my_skills.csv"):
    profile = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            profile[row["skill"]] = row["evidence"]
    return profile


def call_ollama(prompt, retries=3, backoff=5):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                OLLAMA_URL,
                proxies={"http": None, "https": None},
                json={"model": MODEL, "prompt": prompt, "stream": False},
                timeout=(10, READ_TIMEOUT),
            )
            resp.raise_for_status()
            text = resp.json()["response"]
            # Retire un éventuel bloc de réflexion <think>...</think>
            text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
            return text.strip()
        except Exception as e:
            last_error = e
            print(f"  Tentative {attempt}/{retries} échouée : {e}")
            if attempt < retries:
                time.sleep(backoff)
    raise RuntimeError(f"Ollama injoignable après {retries} tentatives") from last_error


def main():
    profile = load_profile()
    with open("data/offers/matches_all_local.json", encoding="utf-8") as f:
        data = json.load(f)

    candidates = [o for o in data["offers"] if o["coverage"] >= MIN_COVERAGE][:TOP_N]
    print(f"Brouillons pour {len(candidates)} offres sur {data['n_offers']} "
          f"(couverture >= {MIN_COVERAGE:.0%}, top {TOP_N})")

    os.makedirs("output/cv_drafts", exist_ok=True)
    for offer in candidates:
        evidence = {s: profile[s] for s in offer["matched"] if s in profile}
        responsibilities = ", ".join(offer["responsibilities"]) or "non précisées"
        prompt = PROMPT_TEMPLATE.format(
            title=offer["title"],
            company=offer["company"] or "cette entreprise",
            responsibilities=responsibilities,
            matched_skills=", ".join(offer["matched"]),
            evidence=json.dumps(evidence, ensure_ascii=False),
        )
        print(f"  Rédaction : {offer['title']} @ {offer['company']}...")
        paragraph = call_ollama(prompt)
        out_path = f"output/cv_drafts/offer_{offer['id']}.txt"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"Offre : {offer['title']} @ {offer['company']}\n\n{paragraph}\n")
        print(f"    -> {out_path}")

    print("\nRappel : output/cv_drafts/ est ignoré par Git. Ce sont des brouillons "
          "personnels : relis-les et corrige-les toi-même, ne les committe jamais.")


if __name__ == "__main__":
    main()
