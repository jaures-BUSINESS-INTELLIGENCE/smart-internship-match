import json
import os
import sys

import requests

APP_ID = os.environ.get("ADZUNA_APP_ID")
APP_KEY = os.environ.get("ADZUNA_APP_KEY")

SEARCH_URL = "https://api.adzuna.com/v1/api/jobs/fr/search/1"
# Une requête par terme de recherche.
SEARCH_TERMS = ["stage data", "stage devops"]
RESULTS_PER_PAGE = 50
OUTPUT_PATH = "data/offers/raw_offers.json"


def search(term):
    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "what": term,
        "results_per_page": RESULTS_PER_PAGE,
        "content-type": "application/json",
    }
    response = requests.get(SEARCH_URL, params=params, timeout=30)
    if response.status_code != 200:
        sys.exit(f"Requête Adzuna échouée pour '{term}' : HTTP {response.status_code}")
    return response.json()


def main():
    if not APP_ID or not APP_KEY:
        sys.exit("ADZUNA_APP_ID ou ADZUNA_APP_KEY est manquant.")

    unique = {}
    for term in SEARCH_TERMS:
        data = search(term)
        offers = data.get("results", [])
        print(f"'{term}' : {len(offers)} offres reçues (total annoncé : {data.get('count')})")
        for offer in offers:
            offer["search_term"] = term
            # Si la même offre sort deux fois, on garde la première.
            unique.setdefault(offer["id"], offer)

    all_offers = list(unique.values())

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({"search_terms": SEARCH_TERMS, "results": all_offers},
                  f, ensure_ascii=False, indent=2)

    print(f"Offres uniques : {len(all_offers)}")


if __name__ == "__main__":
    main()
