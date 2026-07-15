"""Chargement de la spécification exécutable (data/rules.yaml)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from facile_lint.models import Famille, Rule

DEFAULT_SPEC_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "rules.yaml"


@dataclass(frozen=True, slots=True)
class RulesSpec:
    version_grille: str
    source: str
    score_max_total: int
    seuil_falc_pourcentage: int
    note_sur: int
    regles: tuple[Rule, ...]

    def get(self, rule_id: str) -> Rule:
        for rule in self.regles:
            if rule.id == rule_id:
                return rule
        raise KeyError(f"Règle inconnue : {rule_id}")

    def par_famille(self, famille: Famille) -> tuple[Rule, ...]:
        return tuple(r for r in self.regles if r.famille is famille)


def _rule_from_dict(raw: dict) -> Rule:
    return Rule(
        id=raw["id"],
        numero_ordre=raw["numero_ordre"],
        categorie=raw["categorie"],
        categorie_libelle=raw["categorie_libelle"],
        texte=raw["texte"],
        aide=raw.get("aide"),
        priorite=raw["priorite"],
        priorite_libelle=raw["priorite_libelle"],
        poids=raw["poids"],
        pas_concerne_autorise=raw["pas_concerne_autorise"],
        famille=Famille(raw["famille"]),
        automatisable_mvp=raw["automatisable_mvp"],
        methode_verification=raw["methode_verification"],
        correspondance_wcag_rgaa=raw.get("correspondance_wcag_rgaa"),
    )


def load_spec(path: Path | None = None) -> RulesSpec:
    """Charge la spécification depuis un fichier YAML.

    Sans `path`, invalide le cache mémoïsé de `load_spec_cached` — préférer
    cette dernière quand le chemin par défaut convient.
    """
    spec_path = path or DEFAULT_SPEC_PATH
    with spec_path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    meta = raw["meta"]
    scoring = meta["scoring"]
    return RulesSpec(
        version_grille=meta["version_grille"],
        source=meta["source"],
        score_max_total=scoring["score_max_total"],
        seuil_falc_pourcentage=scoring["seuil_falc_pourcentage"],
        note_sur=scoring["note_sur"],
        regles=tuple(_rule_from_dict(r) for r in raw["regles"]),
    )


@lru_cache(maxsize=1)
def load_spec_cached() -> RulesSpec:
    return load_spec()
