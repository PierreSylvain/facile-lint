# facile-lint

**Le linter du FALC — il convertit, il score, il explique, et l'humain valide.**
**The FALC linter — it converts, it scores, it explains, and the human validates.**

> ⚠️ Projet non affilié à l'Unapei. « FALC » (Facile À Lire et à Comprendre) est
> une marque qualité gérée par l'Unapei ; ce projet réutilise la grille
> d'autoévaluation officielle publiée par l'Unapei à des fins de vérification
> outillée, sans lien de certification ou d'affiliation.
>
> ⚠️ Not affiliated with Unapei. "FALC" is a quality mark managed by Unapei;
> this project reuses Unapei's officially published self-assessment checklist
> for tooled verification purposes only, with no certification or
> affiliation link.

## Le projet / The project

**FR** — `facile-lint` est un assistant open source pour les transcripteurs
FALC (Facile À Lire et à Comprendre) : il aide à convertir un texte standard
en version FALC et — c'est la brique inédite — il score automatiquement un
document contre la grille d'autovérification officielle de l'Unapei, règle
par règle, avec justifications. L'outil ne remplace jamais la relecture par
des personnes en situation de handicap intellectuel : cette étape humaine
reste obligatoire et est rappelée dans chaque rapport.

**EN** — `facile-lint` is an open-source assistant for FALC ("Easy-to-Read")
transcribers: it helps convert standard text into an easy-to-read version
and — the missing piece in the ecosystem — automatically scores a document
against Unapei's official self-assessment checklist, rule by rule, with
justifications. The tool never replaces proofreading by people with
intellectual disabilities: that human step stays mandatory and is surfaced
in every report.

Le LLM utilisé pour les règles sémantiques tourne 100 % en local (Ollama) :
aucun document ne quitte la machine.
*The LLM used for semantic rules runs 100% locally (Ollama): no document
ever leaves the machine.*

## État d'avancement

- ✅ **Week-end 1** — Grille Unapei (57 critères) formalisée en spécification
  exécutable ([`data/rules.yaml`](data/rules.yaml)), classée par famille
  (déterministe / sémantique / humaine). Moteur déterministe testé
  unitairement (119 tests).
- ⏳ **Week-end 2** — Ollama + banc de comparaison de modèles locaux sur les
  22 règles sémantiques.
- ⏳ Week-ends 3 à 6 — jeu d'évaluation, assistant de conversion, API +
  front, packaging.

Détail complet de la roadmap et des décisions de cadrage : voir
[`CLAUDE.md`](CLAUDE.md).

## Installation

Le projet est géré exclusivement avec [`uv`](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

## Usage

```python
from facile_lint import document_depuis_texte, evaluate_document

doc = document_depuis_texte(
    "Le chat mange.\nVous pouvez le voir jouer.\nIl fait beau aujourd'hui.\n"
)
rapport = evaluate_document(doc)

print(rapport.pourcentage)       # % sur les règles évaluées automatiquement
print(rapport.note_sur_20)       # note officielle Unapei, sur 20
print(rapport.seuil_falc_atteint)  # True si >= 80 %
```

`evaluate_document` applique les vérifications déterministes disponibles
(texte brut + mise en forme `.docx` le cas échéant) et reproduit la formule
de score officielle de la grille Unapei (poids 6/4/2 selon la priorité,
gestion du "Pas concerné"). Les règles sémantiques (LLM-juge) et humaines
(ex. l'implication de personnes en situation de handicap intellectuel dans
la relecture) ne sont pas encore automatisées : elles apparaissent dans
`rapport.regles_non_automatisables`.

## Structure du projet

```
data/
  grille_unapei.xlsx      # grille source (téléchargée depuis falc.unapei.org)
  rules.yaml              # spécification exécutable générée
scripts/
  build_rules_spec.py     # xlsx -> rules.yaml
src/facile_lint/
  models.py               # Rule, RuleResult, FalcDocument, ScoreReport...
  spec.py                 # chargement de rules.yaml
  text_checks.py          # règles déterministes sur texte brut
  docx_checks.py          # règles déterministes sur mise en forme .docx
  engine.py               # évaluation + calcul du score officiel
tests/
```

## Sources

- Règles du FALC : <https://falc.unapei.org/quest-ce-que-le-falc/les-regles-du-falc/>
- Grille d'autovérification (source de `data/rules.yaml`) : <https://www.unapei.org/wp-content/uploads/2020/01/liste_verification-falc-score_v2020-01-14-1.xlsx>
- Guide « L'information pour tous » (Inclusion Europe / Unapei)

## Licence

Licence double, par dossier :

- **Code** (`src/`, `tests/`, `scripts/`) : [MIT](LICENSE).
- **Données** (`data/`) : la grille d'autoévaluation Unapei/Koena et ses
  dérivés (dont `data/rules.yaml`) sont sous licence
  [Creative Commons BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.fr),
  fondée sur une œuvre du projet européen [Pathways](https://easy-to-read.eu/fr/).
  Détails et attribution complète : [`data/LICENSE`](data/LICENSE).
