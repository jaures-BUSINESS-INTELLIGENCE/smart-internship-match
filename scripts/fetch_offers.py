import json, os, sys, time
import requests

# API "Offres d'emploi v2" de France Travail, connexion OAuth2 (client_credentials).
# Remarque importante sur le filtre de contrat : l'API n'a PAS de type de contrat
# "stage" (un stage est encadré par une convention de stage signée avec l'école,
# pas par un contrat de travail). On cherche donc par MOTS-CLÉS dans le texte
# des offres ("stage" ou "stagiaire"), et le filtre de contrat reste facultatif.

TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=/partenaire"
SEARCH_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
REFERENTIEL_CONTRATS_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/referentiel/typesContrats"

# Les identifiants sont lus dans les variables d'environnement (les Secrets GitHub),
# jamais écrits dans le code.
CLIENT_ID = os.environ["FRANCETRAVAIL_CLIENT_ID"]
CLIENT_SECRET = os.environ["FRANCETRAVAIL_CLIENT_SECRET"]
SCOPE = "api_offresdemploiv2 o2dsoffre"

# Ta recherche. À modifier selon ce que tu cherches.
# - "stage informatique" : large, car "stage data" seul donnait zéro résultat.
# - Pas de filtre de ville : la recherche est nationale.
SEARCH_PARAMS = {
    "motsCles": "stage informatique",
    "sort": "1",          # tri par date, les plus récentes d'abord
    "range": "0-49",      # les 50 premiers résultats
}

def get_access_token(retries=4, backoff=5):
    # Demande un jeton à France Travail. Si ça échoue, réessaie jusqu'à 4 fois.
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "scope": SCOPE,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=(10, 20),
            )
            resp.raise_for_status()
            return resp.json()["access_token"]
        except requests.exceptions.RequestException as e:
            last_error = e
            print(f"  token request attempt {attempt}/{retries} failed: {e}")
            if hasattr(e, "response") and e.response is not None:
                print(f"  response body: {e.response.text[:500]}")
            if attempt < retries:
                time.sleep(backoff * attempt)
    raise RuntimeError(f"Could not obtain access token after {retries} attempts") from last_error

def try_resolve_contract_type_code(token, label_substring="stage"):
    """Essai facultatif : cherche dans la liste officielle des types de contrat un code
    dont le libellé contient "stage". Ne plante jamais : renvoie None s'il n'y en a pas
    (ce qui est attendu, voir plus haut)."""
    try:
        resp = requests.get(
            REFERENTIEL_CONTRATS_URL,
            headers={"Authorization": f"Bearer {token}"},
            timeout=(10, 20),
        )
        resp.raise_for_status()
        all_types = resp.json()
        print("Available contract types:", json.dumps(all_types, ensure_ascii=False))
        for t in all_types:
            if label_substring.lower() in t.get("libelle", "").lower():
                print(f"Resolved '{label_substring}' -> code '{t['code']}' ({t['libelle']})")
                return t["code"]
        print(f"No contract type matches '{label_substring}' -- proceeding with keyword search only "
              f"(this is expected: 'stage' is not part of this API's contract-type taxonomy).")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Could not fetch contract-type referentiel ({e}) -- proceeding with keyword search only.")
        return None

def search_offers(token, retries=4, backoff=5):
    # Lance la recherche d'offres, avec la même logique de nouvelles tentatives.
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(
                SEARCH_URL,
                params=SEARCH_PARAMS,
                headers={"Authorization": f"Bearer {token}"},
                timeout=(10, 30),
            )
            print(f"  search attempt {attempt}/{retries}: HTTP {resp.status_code}, "
                  f"body starts with: {resp.text[:200]!r}")
            # 206 = succès partiel (résultat paginé normal). 204 = aucun résultat (corps vide).
            # Ce ne sont PAS des erreurs. Tout le reste en est une.
            if resp.status_code == 204:
                return {"resultats": []}
            if resp.status_code not in (200, 206):
                resp.raise_for_status()
            return resp.json()
        except requests.exceptions.RequestException as e:
            last_error = e
            print(f"  search attempt {attempt}/{retries} failed: {e}")
            if hasattr(e, "response") and e.response is not None:
                print(f"  response body: {e.response.text[:500]}")
            if attempt < retries:
                time.sleep(backoff * attempt)
    raise RuntimeError(f"Could not search offers after {retries} attempts") from last_error

def main():
    print("Requesting access token...")
    token = get_access_token()

    print("Checking whether a 'stage' contract type code exists...")
    code = try_resolve_contract_type_code(token, "stage")
    if code:
        SEARCH_PARAMS["typeContrat"] = code

    print("Got token, searching offers...")
    data = search_offers(token)
    offers = data.get("resultats", [])
    print(f"Found {len(offers)} offers")

    os.makedirs("data/offers", exist_ok=True)
    with open("data/offers/raw_offers.json", "w") as f:
        json.dump({"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "search_params": SEARCH_PARAMS, "offers": offers}, f, indent=2, ensure_ascii=False)
    print("Wrote data/offers/raw_offers.json")
    if offers:
        print("First offer preview:", json.dumps(offers[0], ensure_ascii=False, indent=2)[:800])

if __name__ == "__main__":
    main()
