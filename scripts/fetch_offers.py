import json
import os
import sys

import requests

# Les clés viennent des secrets GitHub, jamais écrites dans le code.
APP_ID = os.environ.get("ADZUNA_APP_ID")
APP_KEY = os.environ.get("ADZUNA_APP_KEY")

# "fr" = marché français, "1" = première page de résultats.
SEARCH_URL = "https://api.adzuna.com/v1/api/jobs/fr/search/1"
SEARCH_PARAMS = {
    "what": "stage informatique",
    "results_per_page": 50,
    "content-type": "application/json",
}
OUTPUT_PATH = "data/offers/raw_offers.json"


def main():
    if not APP_ID or not APP_KEY:
        sys.exit("ADZUNA_APP_ID ou ADZUNA_APP_KEY est manquant.")

    params = dict(SEARCH_PARAMS)
    params["app_id"] = APP_ID
    params["app_key"] = APP_KEY

    response = requests.get(SEARCH_URL, params=params, timeout=30)
    if response.status_code != 200:
        sys.exit(f"Requête Adzuna échouée : HTTP {response.status_code}")

    data = response.json()
    offers = data.get("results", [])

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Offres reçues : {len(offers)} (total annoncé : {data.get('count')})")
    if offers:
        print("Champs de la 1re offre :", sorted(offers[0].keys()))
        lengths = [len(o.get("description") or "") for o in offers]
        print("Longueur des descriptions (min / moyenne / max) :",
              min(lengths), round(sum(lengths) / len(lengths)), max(lengths))


if __name__ == "__main__":
    main()
