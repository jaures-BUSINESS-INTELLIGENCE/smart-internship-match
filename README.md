# Smart Internship Match

Projet 1 du cours de Business Intelligence (ENSIM, 5e année).
Auteur : Franck Nana Talom.

**Tableau de bord en ligne :** https://jaures-business-intelligence.github.io/smart-internship-match/

Ce dépôt contient une chaîne de traitement qui m'aide dans ma recherche de stage. Elle récupère des offres, en extrait les compétences demandées avec un modèle de langage local, compare ces compétences à mon profil, propose un brouillon de lettre et suit mes candidatures. Un tableau de bord résume l'ensemble.

## Chaîne de traitement

```
fetch_offers.py          offres Adzuna (workflow GitHub, à la demande)
        ↓
merge_offer_sources.py   format commun, une ligne par offre
        ↓
extract_offers.py        compétences et missions extraites par Ollama (qwen3:8b, en local)
        ↓
match_offers.py          score de chaque offre par rapport à mon profil
        ↓
draft_cv.py              brouillon de lettre pour une offre choisie
        ↓
build_dashboard_data.py  chiffres agrégés pour le tableau de bord
        ↓
docs/index.html          tableau de bord

monitor.py               alerte sur les candidatures sans réponse
```

## Source des offres

L'API France Travail (Offres d'emploi v2) refusait l'accès (`invalid_scope`). J'ai utilisé l'API Adzuna, proposée par le professeur, avec deux recherches : « stage data » et « stage devops », 50 offres chacune. Les termes « stage informatique » donnaient des résultats trop larges.

Les règles d'usage :

- actualisation manuelle, au plus une fois par semaine ;
- les identifiants Adzuna sont dans les secrets GitHub, jamais dans le code ;
- les offres brutes ne sont pas committées : le workflow les dépose en artefact (conservé 14 jours) et le fichier est listé dans `.gitignore`.

## Extraction des compétences

`extract_offers.py` envoie chaque description à Ollama (modèle qwen3:8b, sur mon ordinateur) avec une consigne qui demande un JSON : compétences requises, missions, expérience demandée, rémunération mentionnée.

## Mon indicateur : le score d'une offre

Pour chaque offre, je compare les compétences demandées à mon profil (niveau de 1 à 5 par compétence).

- **Couverture** : part des compétences demandées que je possède.
- **Force pondérée** : moyenne de mes niveaux sur toutes les compétences de l'offre ; une compétence que je n'ai pas compte pour 0.
- **Éligible** si la couverture atteint 75 % et que mon niveau moyen sur les compétences correspondantes atteint 3. Avec une seule compétence demandée, il faut un niveau d'au moins 4.
- Les offres éligibles passent toujours devant (bonus de 10 points), puis le classement suit la force pondérée.
- Une offre sans compétence extraite reçoit 0 et est marquée « non évaluable ».

J'ai choisi la force pondérée plutôt que la simple moyenne de mes compétences correspondantes. Avec la moyenne simple, une offre où je maîtrise 1 compétence sur 10 pouvait passer devant une offre où j'en maîtrise 5 sur 10.

## Résultats sur 100 offres

| Mesure | Valeur |
|---|---|
| Offres récupérées | 100 (50 « stage data », 50 « stage devops ») |
| Descriptions tronquées à 500 caractères | 100 % |
| Offres évaluables (au moins une compétence extraite) | 9 (6 data, 3 devops) |
| Éligibles / score positif / score nul / non évaluables | 0 / 4 / 5 / 91 |
| Offres sans compétence ni mission extraite | 75 |
| Compétences extraites absentes du texte | 0 sur 20 |
| Rémunérations trouvées | 0 |
| Entreprises différentes | 48 (dont 30 offres chez Thales) |

Les compétences qui me manquent le plus souvent : DevOps et IA (2 offres chacune), puis une quinzaine d'autres à 1 offre (Kubernetes, AWS, Azure, Databricks…).

La limite principale vient de la source. Adzuna ne fournit qu'un extrait de 500 caractères par annonce, ce qui laisse rarement de place à la liste des compétences. Le modèle n'a rien inventé (20 compétences sur 20 présentes dans le texte), mais il avait peu à lire. J'ai regardé Jooble comme alternative : il ne fournit lui aussi qu'un extrait, donc je suis resté sur Adzuna.

## Brouillons de lettres et erreurs de l'IA

`draft_cv.py` rédige un paragraphe de motivation à partir de l'offre, de mes compétences correspondantes et des preuves de mon profil. Les brouillons sont écrits dans `output/cv_drafts/`, qui n'est pas committé.

J'ai relu les brouillons de 3 offres et compté les affirmations non appuyées par mon profil :

| Version | Consigne | Affirmations non appuyées |
|---|---|---|
| v1 | consigne simple | 15 (6, 4, 5) |
| v2 | 3 phrases, liste de mots interdits, niveaux de compétence fournis, température 0,2 | 2 (0, 1, 1) |

Erreurs observées en v1 : vocabulaire de l'offre repris comme si c'était mon expérience, niveau exagéré (« expertise », « je maîtrise »), formules creuses, capacité non prouvée (« déploiement automatisé »). En v2, deux règles ont encore été ignorées : le mot interdit « optimisation » est apparu, et l'accord des adjectifs au féminin a été fait 3 fois sur 3.

Cette comparaison a des limites : 3 offres seulement, un seul relecteur (moi), et plusieurs changements faits en même temps entre v1 et v2.

## Tableau de bord

`docs/index.html` lit `docs/data/dashboard.json`, produit par `build_dashboard_data.py`. Il ne contient que des chiffres agrégés, sans titre, entreprise ni lien d'offre, tant que le professeur n'a pas confirmé que l'affichage d'annonces Adzuna est permis.

| Section | Indicateur |
|---|---|
| Santé de la chaîne | offres évaluables (9 sur 100) ; offres par mot de recherche |
| Efficacité de la recherche | compétences manquantes ; répartition des offres par score |
| Résultat | candidatures envoyées et réponses reçues |
| Qualité de l'IA | affirmations non appuyées, v1 contre v2 |

Adresse en ligne : https://jaures-business-intelligence.github.io/smart-internship-match/

Pour l'ouvrir en local :

```
cd docs
python -m http.server 8000
```

puis http://localhost:8000.

## Surveillance des candidatures

`monitor.py` lit mon suivi de candidatures (tenu en local dans `data/tracker/`, non committé) et signale chaque candidature restée sans réponse plus de 15 jours. Chaque lancement réel ajoute une ligne à `data/tracker/monitor_log.csv`.

- Test simulé (15 novembre) : 3 candidatures fictives, 1 alerte (45 jours sans réponse), comme prévu.
- Premier lancement réel (16 novembre) : 0 candidature enregistrée, 0 alerte.

## Structure du dépôt

```
.github/workflows/fetch_offers.yml   récupération des offres (manuel, artefact)
scripts/
  fetch_offers.py
  merge_offer_sources.py
  extract_offers.py
  match_offers.py
  draft_cv.py
  build_dashboard_data.py
  monitor.py
data/review/draft_review.csv         comptage des erreurs v1 / v2
docs/index.html                      tableau de bord
docs/data/dashboard.json             chiffres agrégés
.gitignore                           offres, brouillons et suivi exclus
```

## Lancer la chaîne en local

```
python scripts/merge_offer_sources.py
python scripts/extract_offers.py
python scripts/match_offers.py
python scripts/build_dashboard_data.py
python scripts/monitor.py
```

Il faut d'abord télécharger l'artefact `raw-offers` du workflow et placer `raw_offers.json` dans `data/offers/`. L'extraction demande Ollama avec le modèle qwen3:8b.

## Confidentialité

Ne sont jamais committés : les offres brutes et traitées, mon suivi de candidatures, mes brouillons de lettres, les identifiants d'API.

Le dépôt est public. Le tableau de bord n'affiche que des chiffres agrégés : aucun titre, nom d'entreprise ou lien d'annonce Adzuna n'est publié.

Au début du projet, `raw_offers.json` avait été committé par erreur. J'ai repassé le dépôt en privé, retiré le fichier, puis supprimé ce fichier de tout l'historique Git (`git filter-repo`) avant de rendre le dépôt public.

## Difficultés rencontrées

- API France Travail inaccessible, d'où le passage à Adzuna.
- Descriptions limitées à 500 caractères : seulement 9 offres sur 100 évaluables. J'avais d'abord estimé à 61 le nombre d'offres contenant un mot technique ; le comptage réel a donné 9.
- Fichier d'offres committé par erreur (voir Confidentialité). Le workflow qui committait les offres a été remplacé par un artefact, et le fichier a été retiré de l'historique.
- Windows : encodage UTF-8 à forcer, commandes `echo` cassées sous PowerShell (fichiers CSV créés avec le Bloc-notes), erreur d'indentation en collant une seule ligne dans un script Python.
- Trois appels à Ollama ont dépassé 300 secondes ; j'ai allongé le délai d'attente.

## Limites

- 100 offres, 2 mots de recherche, une seule date de collecte.
- Descriptions tronquées : le score repose sur peu de texte.
- Profil de compétences noté par moi-même.
- Évaluation des brouillons sur 3 offres, par un seul relecteur.
