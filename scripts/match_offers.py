import csv
import json
import os
import time


def normalize(skill):
    # "  Python " devient "python" : sans espaces autour, en minuscules.
    return skill.strip().lower()


def load_profile(path="data/profile/my_skills.csv"):
    profile = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            profile[row["skill"]] = {"level": int(row["level"]), "evidence": row["evidence"]}
    return profile


# Synonymes sûrs (abréviations seulement), en minuscules. Vide pour l'instant.
ALIASES = {"ml": "machine learning"}

# Règle d'éligibilité
MIN_COVERAGE = 0.75         # couverture minimale
MIN_STRENGTH = 3            # force minimale
MIN_STRENGTH_SINGLE = 4     # force minimale si l'offre ne demande qu'une compétence


def score_offer(profile, required_skills):
    # nom normalisé -> nom exact dans ton profil (ex. "power bi" -> "Power BI")
    lookup = {normalize(name): name for name in profile}

    # Compétences de l'offre : normalisées, sans doublons, dans l'ordre.
    required = []
    for skill in required_skills:
        key = normalize(skill)
        key = ALIASES.get(key, key)
        if key and key not in required:
            required.append(key)

    # Offre sans compétence extraite : non évaluable, score 0.
    if not required:
        return {"score": 0, "coverage": 0, "matched": [], "gaps": [],
                "evaluable": False, "eligible": False,
                "strength": 0, "weighted_strength": 0}

    matched = [lookup[key] for key in required if key in lookup]
    gaps = [key for key in required if key not in lookup]

    coverage = len(matched) / len(required)
    levels = [profile[name]["level"] for name in matched]
    strength = sum(levels) / len(levels) if levels else 0
    weighted_strength = sum(levels) / len(required)

    if len(required) == 1:
        eligible = strength >= MIN_STRENGTH_SINGLE
    else:
        eligible = coverage >= MIN_COVERAGE and strength >= MIN_STRENGTH

    score = weighted_strength + (10 if eligible else 0)

    return {"score": score, "coverage": coverage, "matched": matched, "gaps": gaps,
            "evaluable": True, "eligible": eligible,
            "strength": strength, "weighted_strength": weighted_strength}


def build_output(results, profile):
    gap_counts = {}
    matched_counts = {}
    for r in results:
        for g in r["gaps"]:
            gap_counts[g] = gap_counts.get(g, 0) + 1
        for s in r["matched"]:
            matched_counts[s] = matched_counts.get(s, 0) + 1
    top_gaps = sorted(gap_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]
    top_matched = sorted(matched_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]
    n_with_comp = sum(1 for r in results if r.get("compensation_mentioned"))
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_offers": len(results),
        "offers": results,
        "top_skill_gaps": [{"skill": s, "count": c} for s, c in top_gaps],
        "top_matched_skills": [
            {"skill": s, "count": c, "level": profile[s]["level"]} for s, c in top_matched
        ],
        "n_offers_with_compensation": n_with_comp,
    }


def main():
    profile = load_profile()
    with open("data/offers/structured_offers.json", encoding="utf-8") as f:
        data = json.load(f)

    results = []
    for offer in data["offers"]:
        m = score_offer(profile, offer["required_skills"])
        results.append({**offer, **m})

    results.sort(key=lambda r: r["score"], reverse=True)
    for r in results:
        print(f"  {r['score']:.3f}  {r['title']} @ {r['company']}  ({r['source']}, "
              f"coverage {r['coverage']:.0%}, gaps: {r['gaps']})")

    os.makedirs("data/offers", exist_ok=True)
    with open("data/offers/matches_all_local.json", "w", encoding="utf-8") as f:
        json.dump(build_output(results, profile), f, indent=2, ensure_ascii=False)
    print(f"Écrit : data/offers/matches_all_local.json ({len(results)} offres), local")

    public_results = [r for r in results if r.get("publishable", False)]
    os.makedirs("docs/data", exist_ok=True)
    with open("docs/data/matches.json", "w", encoding="utf-8") as f:
        json.dump(build_output(public_results, profile), f, indent=2, ensure_ascii=False)
    print(f"Écrit : docs/data/matches.json ({len(public_results)} sur {len(results)} offres publiables)")


if __name__ == "__main__":
    main()
