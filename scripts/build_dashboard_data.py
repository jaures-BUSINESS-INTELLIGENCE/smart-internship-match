import csv
import json
import os
import time
from collections import Counter

MATCHES_PATH = "data/offers/matches_all_local.json"
TRACKER_PATH = "data/tracker/applications.csv"   # local, ignoré par Git
REVIEW_PATH = "data/review/draft_review.csv"
OUTPUT_PATH = "docs/data/dashboard.json"


def read_csv(path):
    # Si le fichier n'existe pas encore : liste vide (donc des 0 honnêtes).
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    with open(MATCHES_PATH, encoding="utf-8") as f:
        data = json.load(f)
    offers = data["offers"]

    # KPI 1 : offres évaluables
    n_evaluable = sum(1 for o in offers if o["evaluable"])

    # KPI 2 : offres par mot de recherche
    by_term = {}
    for o in offers:
        term = o.get("search_term") or "inconnu"
        entry = by_term.setdefault(term, {"total": 0, "evaluable": 0})
        entry["total"] += 1
        if o["evaluable"]:
            entry["evaluable"] += 1

    # KPI 3 : toutes les compétences manquantes, classées par nombre puis par nom
    gap_counts = Counter(g for o in offers for g in o["gaps"])
    top_gaps = [{"skill": s, "count": c}
                for s, c in sorted(gap_counts.items(), key=lambda kv: (-kv[1], kv[0]))]

    # KPI 4 : répartition par niveau de score
    bands = {
        "eligible": sum(1 for o in offers if o["eligible"]),
        "score_positive": sum(1 for o in offers
                              if o["evaluable"] and not o["eligible"] and o["score"] > 0),
        "score_zero": sum(1 for o in offers if o["evaluable"] and o["score"] == 0),
        "not_evaluable": len(offers) - n_evaluable,
    }

    # KPI 5 : candidatures (tableau que TU remplis)
    tracker = read_csv(TRACKER_PATH)
    sent = len(tracker)
    answered = sum(1 for row in tracker if (row.get("response") or "").strip())

    # KPI 6 : relecture des brouillons (tableau que TU remplis)
    review = read_csv(REVIEW_PATH)
    by_version = Counter()
    for row in review:
        by_version[row["version"]] += int(row["unsupported_claims"])

    output = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "Adzuna (The Adzuna API)",
        "pipeline": {
            "n_offers": len(offers),
            "n_evaluable": n_evaluable,
            "n_truncated": sum(1 for o in offers if o.get("description_truncated")),
            "by_search_term": by_term,
        },
        "search": {
            "top_gaps": top_gaps,
            "gaps_based_on_n_offers": n_evaluable,
            "score_bands": bands,
        },
        "outcome": {"applications_sent": sent, "responses_received": answered},
        "quality": {"unsupported_claims_by_version": dict(by_version)},
    }

    os.makedirs("docs/data", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Écrit : {OUTPUT_PATH}")
    print(f"  offres : {len(offers)}, évaluables : {n_evaluable}")
    print(f"  compétences manquantes listées : {len(top_gaps)}")
    print(f"  candidatures : {sent}, réponses : {answered}")


if __name__ == "__main__":
    main()
