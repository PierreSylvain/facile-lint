# Projet : Assistant FALC (LLM 100 % local)

Assistant open source pour transcripteurs FALC (Facile À Lire et à Comprendre) :
conversion assistée de textes + **scoring automatique contre la grille d'autovérification officielle de l'Unapei** — la brique qui n'existe nulle part.

Le cadrage complet est dans `Cadrage_Assistant_FALC.docx` (v2). Le lire avant toute décision structurante.

## Décisions actées (juillet 2026)

- **Positionnement** : assistant du transcripteur, jamais « traducteur magique ». La règle d'or du FALC (relecture par des personnes en situation de handicap intellectuel) reste une étape humaine obligatoire, affichée dans chaque rapport.
- **Pitch** : « Le linter du FALC — il convertit, il score, il explique, et l'humain valide. »
- **LLM 100 % local** (décision v2) : Ollama + Mistral Small 3 ou Qwen3 14B quantifié. Aucun document ne quitte la machine — argument clé secteur public/médico-social. Cloud = option v3 opt-in uniquement.
- **Cœur technique** : taxonomie des ~50 règles Inclusion Europe en 3 familles — déterministes (code Python pur), sémantiques (LLM-juge, un prompt par règle, sorties JSON structurées), humaines (non automatisables, listées dans le rapport).
- **Seuil FALC** : score > 80 % (ou 16/20) sur la grille Unapei.
- **Stack** : Python/FastAPI, moteur de règles en module séparé testé unitairement, front léger (Streamlit ou HTML), Docker, CI GitHub Actions, monitoring Grafana.
- **MVP** : 3 briques — moteur de scoring, assistant de conversion (réécritures justifiées règle par règle + glossaire), interface chat web (texte collé ou .docx/.pdf).
- **Hors périmètre MVP** : mise en page/illustrations, certification/label, pictogrammes, multilingue.

## Roadmap (6 week-ends)

1. Grille Unapei → spécification exécutable (JSON/YAML) + moteur déterministe
2. Ollama + banc de comparaison des modèles locaux sur les règles sémantiques
3. Jeu d'évaluation (docs FALC publiés vs originaux) + calibration
4. Assistant de conversion (endpoint /convert, diff, glossaire)
5. API complète + front + support .docx/.pdf
6. Packaging open source + article Medium

## Points de vigilance

- « FALC » est une marque qualité gérée par l'Unapei → nom de projet neutre (repo GitHub : `facile-lint`), mention « non affilié » (voir README).
- **Licence de la grille (confirmée)** : CC BY-SA 4.0, Unapei/Koena, fondée sur le projet européen Pathways (https://easy-to-read.eu/fr/). `data/rules.yaml` (œuvre dérivée) est donc distribué sous la même licence CC BY-SA 4.0 — voir `data/LICENSE`. Le code du projet est en MIT (`LICENSE` racine).
- Jamais présenter une sortie comme « FALC validé » sans relecture humaine.
- Vérifier la fidélité au sens (entailment original ↔ simplifié) ; diff obligatoire.
- Qualité SLM < modèles frontière → maximiser le déterministe, éval comparative, LoRA envisageable en v3.

## Ressources officielles

- Règles + grille : https://falc.unapei.org/quest-ce-que-le-falc/les-regles-du-falc/
- Grille d'autovérification (XLSX) : https://www.unapei.org/wp-content/uploads/2020/01/liste_verification-falc-score_v2020-01-14-1.xlsx
- Explication de la grille (PDF) : https://www.unapei.org/wp-content/uploads/2020/01/explication_liste_verification_FALC-v2020-01-14.pdf
- Guide complet « L'information pour tous » (Inclusion Europe/Unapei) : https://www.unapei.org/publication/linformation-pour-tous-regles-europeennes-pour-une-information-facile-a-lire-et-a-comprendre/
- Concurrence/prior art : Cap'FALC (Unapei+Inria, pré-LLM, fermé), falcification.com, falc.be (~65 €/page), GPTs génériques.

## État d'avancement

- **Week-end 1 (terminé)** : grille Unapei (57 critères) formalisée en spécification exécutable `data/rules.yaml` (généré par `scripts/build_rules_spec.py` depuis `data/grille_unapei.xlsx`), classée par famille (32 déterministe / 22 sémantique / 3 humaine). Moteur déterministe testé unitairement dans `src/facile_lint/` (lib `facile-lint`, projet géré avec `uv`) : `text_checks.py` (19 règles sur texte brut), `docx_checks.py` (11 règles de mise en forme .docx), `engine.py` (`evaluate_document`, reproduit la formule de score officielle — poids 6/4/2, gestion "Pas concerné"/non-automatisable, note/20, seuil 80 %). 119 tests passent (`uv run pytest`).
- Règles sémantiques (LLM-juge) et humaines (ex. CI1, la règle d'or) sont recensées dans la spec mais pas encore évaluées : elles remontent en `regles_non_automatisables` dans le rapport.
- 11 règles (essentiellement Illustrations I3-I8, nécessitant une analyse d'image) sont marquées `automatisable_mvp: false`.

## Prochaine action

Week-end 2 : mise en place d'Ollama + banc de comparaison de 2-3 modèles locaux (Mistral Small 3, Qwen3...) sur les règles sémantiques listées dans `data/rules.yaml` (famille `semantique`) ; un prompt par règle, sorties structurées (JSON), agrégation dans `evaluate_document`.
