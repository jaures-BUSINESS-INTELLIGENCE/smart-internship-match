import csv
import os
import sys
from datetime import date, datetime

TRACKER_PATH = "data/tracker/applications.csv"   # local, ignoré par Git
LOG_PATH = "data/tracker/monitor_log.csv"        # local, ignoré par Git
MAX_DAYS_WITHOUT_RESPONSE = 15


def main():
    # Pour tester : python scripts/monitor.py fichier.csv 2026-11-15
    path = sys.argv[1] if len(sys.argv) > 1 else TRACKER_PATH
    today = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date.today()
    real_run = len(sys.argv) == 1

    if not os.path.exists(path):
        sys.exit(f"Fichier introuvable : {path}")

    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    waiting = 0
    alerts = []
    for row in rows:
        if (row.get("response") or "").strip():
            continue  # déjà une réponse : rien à surveiller
        try:
            sent_on = date.fromisoformat((row.get("date_sent") or "").strip())
        except ValueError:
            print(f"Date invalide (format attendu AAAA-MM-JJ), ligne ignorée : {row}")
            continue
        waiting += 1
        days = (today - sent_on).days
        if days >= MAX_DAYS_WITHOUT_RESPONSE:
            alerts.append((row.get("company"), row.get("role"), days))

    print(f"Candidatures enregistrées : {len(rows)}")
    print(f"En attente de réponse : {waiting}")
    if alerts:
        for company, role, days in alerts:
            print(f"ALERTE : pas de réponse de {company} ({role}) depuis {days} jours")
    elif rows:
        print("Rien à signaler.")
    else:
        print("Aucune candidature enregistrée : rien à surveiller pour l'instant.")

    if real_run:
        is_new = not os.path.exists(LOG_PATH)
        with open(LOG_PATH, "a", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            if is_new:
                writer.writerow(["run_at", "n_applications", "n_waiting", "n_alerts",
                                 "threshold_days"])
            writer.writerow([datetime.now().isoformat(timespec="seconds"), len(rows),
                             waiting, len(alerts), MAX_DAYS_WITHOUT_RESPONSE])
        print(f"Lancement noté dans {LOG_PATH}")


if __name__ == "__main__":
    main()
