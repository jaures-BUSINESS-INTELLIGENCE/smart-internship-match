import json
import os
import re

RAW_PATH = "data/offers/raw_offers.json"
MERGED_PATH = "data/offers/merged_offers.json"

# Adzuna : on ne publie pas ses annonces tant qu'on n'a pas confirmé que c'est permis.
ADZUNA_PUBLISHABLE = False


def normalize_adzuna(raw_offers):
    normalized = []
    for o in raw_offers:
        title = o.get("title") or ""
        description = o.get("description") or ""
        created = o.get("created") or ""
        normalized.append({
            "id": f"adzuna_{o['id']}",
            "source": "adzuna",
            "title": title,
            "company": (o.get("company") or {}).get("display_name"),
            "location": (o.get("location") or {}).get("display_name"),
            "description": description,
            "description_truncated": description.endswith("…"),
            "url": o.get("redirect_url"),
            "date_posted": created[:10] if created else None,
            "search_term": o.get("search_term"),
            # Adzuna n'a pas de champ dédié : on le déduit du titre.
            "is_apprenticeship": bool(re.search(r"alternan|apprenti", title, re.I)),
            "accessible_disability": False,
            "publishable": ADZUNA_PUBLISHABLE,
        })
    return normalized


def main():
    with open(RAW_PATH, encoding="utf-8") as f:
        raw = json.load(f)

    merged = normalize_adzuna(raw["results"])
    print(f"Fusionné : {len(merged)} offres Adzuna")
    print("Descriptions tronquées :", sum(o["description_truncated"] for o in merged))

    os.makedirs("data/offers", exist_ok=True)
    with open(MERGED_PATH, "w", encoding="utf-8") as f:
        json.dump({"offers": merged}, f, indent=2, ensure_ascii=False)
    print(f"Écrit : {MERGED_PATH} (local, ignoré par Git)")


if __name__ == "__main__":
    main()
