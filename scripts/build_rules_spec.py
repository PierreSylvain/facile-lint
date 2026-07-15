"""Formalise la grille d'autoévaluation Unapei (XLSX) en spécification exécutable (YAML).

Source officielle : feuille "checklist FALC access num" de
data/grille_unapei.xlsx (téléchargée depuis falc.unapei.org).

Usage :
    uv run python scripts/build_rules_spec.py
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import openpyxl
import yaml

ROOT = Path(__file__).resolve().parent.parent
XLSX_PATH = ROOT / "data" / "grille_unapei.xlsx"
OUTPUT_PATH = ROOT / "data" / "rules.yaml"
SHEET_NAME = "checklist FALC access num"
FIRST_DATA_ROW = 4  # ligne de CI1 dans la feuille Excel
LAST_DATA_ROW = 60  # ligne de MP18

CATEGORY_LABELS = {
    "CI": "Choix de l'information",
    "CPM": "Construction des phrases et choix des mots",
    "I": "Illustrations",
    "MP": "Mise en page",
}

PRIORITY_MAP = {
    # symbole -> (libellé, poids attribué à une réponse "Oui" dans la grille officielle)
    "+++": ("prioritaire", 6),
    "++": ("très importante", 4),
    "+": ("importante", 2),
}

# Lignes Excel où la grille officielle autorise la réponse "Pas concerné"
# (data validation "Oui,Non,Pas concerné" sur D28:D34 et D37:D42).
PAS_CONCERNE_ROWS = set(range(28, 35)) | set(range(37, 43))

# Classification par famille (déterministe / sémantique / humaine) + méthode de
# vérification envisagée. Ce travail de classification est le livrable central
# du week-end 1 : personne ne l'a formalisé publiquement pour la grille Unapei.
#
# automatisable_mvp=False signale les critères non couverts par le MVP texte/.docx
# (nécessitent une analyse d'image, ou sont purement déclaratifs/subjectifs) —
# ils restent listés dans le rapport comme étape humaine restante.
CLASSIFICATION: dict[str, dict[str, Any]] = {
    "CI1": dict(famille="humaine", automatisable_mvp=False, methode=(
        "Déclaratif : implication de personnes handicapées intellectuelles dans "
        "l'écriture ou la relecture. Non vérifiable automatiquement ; à documenter "
        "par le transcripteur et affiché comme étape obligatoire dans le rapport."
    )),
    "CI2": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : le texte précise-t-il clairement son public cible et son objet ?"
    )),
    "CI3": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : le texte évite-t-il la surcharge d'informations non essentielles ?"
    )),
    "CI4": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : les informations suivent-elles un ordre logique/chronologique ?"
    )),
    "CI5": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : l'information principale est-elle repérable rapidement "
        "(placée en début de document ou mise en avant) ?"
    )),
    "CI6": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : les informations sur un même sujet sont-elles regroupées "
        "dans un même paragraphe ?"
    )),
    "CI7": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : les titres annoncent-ils clairement le contenu qui suit ?"
    )),
    "CI8": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : les informations importantes sont-elles répétées si le "
        "document est long ?"
    )),
    "CI9": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Comptage des niveaux de titres/numérotation hiérarchique (ex. 1.2.1) : "
        "signale une profondeur supérieure à 2 niveaux."
    )),
    "CI10": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection d'appels de note de bas de page (ex. notes .docx, appels "
        "numérotés du type [1]) hors citations de sources."
    )),
    "CPM1": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Longueur des phrases (nombre de mots) comparée à un seuil (défaut : 15 mots)."
    )),
    "CPM2": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge, complété par un indicateur lexical (longueur moyenne des mots)."
    )),
    "CPM3": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : chaque mot difficile est-il expliqué dès sa première "
        "utilisation ?"
    )),
    "CPM4": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : les explications de mots difficiles sont-elles répétées si "
        "le document est long ?"
    )),
    "CPM5": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : le registre de langue est-il adapté à un public adulte ?"
    )),
    "CPM6": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : cohérence terminologique (le même mot désigne-t-il toujours "
        "la même chose) ?"
    )),
    "CPM7": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : détection de métaphores ou tournures figurées/abstraites."
    )),
    "CPM8": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection lexicale via une liste d'anglicismes/mots étrangers courants."
    )),
    "CPM9": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de mots contractés/langage texto via une liste d'abréviations "
        "SMS connues et des motifs (chiffres intégrés aux mots)."
    )),
    "CPM10": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Comptage des marques d'adresse directe au lecteur ('vous')."
    )),
    "CPM11": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : les pronoms sont-ils immédiatement rattachables à leur "
        "référent ?"
    )),
    "CPM12": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection des tournures négatives (ne...pas, aucun, jamais, sans...) "
        "rapportée au nombre de phrases."
    )),
    "CPM13": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Heuristique de détection de la voix passive (auxiliaire être + "
        "participe passé)."
    )),
    "CPM14": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de ponctuation complexe : point-virgule, parenthèses."
    )),
    "CPM15": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection d'énumérations à virgules (>= 3 éléments dans une phrase) "
        "qui devraient être présentées en liste à puces."
    )),
    "CPM16": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection des nombres écrits en toutes lettres (liste des mots-nombres "
        "français)."
    )),
    "CPM17": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de sigles (suites de majuscules) sans expansion explicative "
        "à proximité."
    )),
    "CPM18": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection d'abréviations courantes (liste fermée + points d'abréviation)."
    )),
    "CPM19": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de dates au format numérique (jj/mm/aaaa) plutôt qu'en "
        "toutes lettres."
    )),
    "CPM20": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de pourcentages et de grands nombres non explicités."
    )),
    "CPM21": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de caractères spéciaux interdits (&, <, ?, #, ...)."
    )),
    "I1": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : présence d'exemples concrets pour illustrer les idées "
        "complexes (texte, indépendant des images)."
    )),
    "I2": dict(famille="semantique", automatisable_mvp=True, methode=(
        "LLM-juge : les exemples sont-ils tirés de la vie quotidienne ?"
    )),
    "I3": dict(famille="semantique", automatisable_mvp=False, methode=(
        "Nécessite une analyse d'image (présence/pertinence des illustrations) "
        "— hors périmètre MVP texte/.docx, prévu en v2 (modèle multimodal)."
    )),
    "I4": dict(famille="semantique", automatisable_mvp=False, methode=(
        "Nécessite une analyse d'image (caractère adulte/enfantin) — hors "
        "périmètre MVP."
    )),
    "I5": dict(famille="semantique", automatisable_mvp=False, methode=(
        "Nécessite une analyse d'image (clarté, lien avec le texte) — hors "
        "périmètre MVP."
    )),
    "I6": dict(famille="semantique", automatisable_mvp=False, methode=(
        "Nécessite une analyse d'image (cohérence de style sur le document) — "
        "hors périmètre MVP."
    )),
    "I7": dict(famille="semantique", automatisable_mvp=False, methode=(
        "Nécessite une analyse d'image (réutilisation cohérente d'une image "
        "par idée) — hors périmètre MVP."
    )),
    "I8": dict(famille="semantique", automatisable_mvp=False, methode=(
        "Nécessite une analyse d'image/tableau (simplicité, légende) — hors "
        "périmètre MVP."
    )),
    "MP1": dict(famille="deterministe", automatisable_mvp=False, methode=(
        "Détection d'un arrière-plan de page — nécessite l'analyse des "
        "couleurs/images de fond de section, différé (v2)."
    )),
    "MP2": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Police sans empattement (ex. Tahoma/Arial/Verdana) et absence "
        "d'italique/souligné — métadonnées de mise en forme .docx."
    )),
    "MP3": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Taille de police >= 14 pt — métadonnées .docx."
    )),
    "MP4": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Une seule police utilisée dans tout le document — métadonnées .docx."
    )),
    "MP5": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de mots entiers en majuscules en dehors des titres courts."
    )),
    "MP6": dict(famille="deterministe", automatisable_mvp=False, methode=(
        "Contraste minimal entre couleurs — nécessite l'analyse des couleurs "
        "de mise en forme, différé (v2)."
    )),
    "MP7": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de chiffres romains par expression régulière."
    )),
    "MP8": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Vérification qu'une nouvelle phrase commence sur une nouvelle ligne "
        "(comparaison segmentation en phrases vs. retours à la ligne)."
    )),
    "MP9": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection de coupures de mots en fin de ligne (traits d'union suivis "
        "d'un saut de ligne)."
    )),
    "MP10": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Absence de retrait de première ligne de paragraphe — métadonnées .docx."
    )),
    "MP11": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Alignement à gauche des paragraphes — métadonnées .docx."
    )),
    "MP12": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Estimation de la densité de texte par page (nombre de mots rapporté "
        "au nombre de pages estimé)."
    )),
    "MP13": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection d'une mise en page en colonnes — métadonnées de section "
        ".docx."
    )),
    "MP14": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Marges >= 2 cm — métadonnées de section .docx."
    )),
    "MP15": dict(famille="humaine", automatisable_mvp=False, methode=(
        "Appréciation globale du format (facilité de manipulation/photocopie) "
        "— jugement contextuel, non automatisable."
    )),
    "MP16": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Détection d'un champ de numérotation de page en en-tête/pied de page "
        ".docx, si document multi-pages."
    )),
    "MP17": dict(famille="humaine", automatisable_mvp=False, methode=(
        "Présence du logo « facile à lire » en couverture — nécessite une "
        "analyse visuelle, hors périmètre MVP."
    )),
    "MP18": dict(famille="deterministe", automatisable_mvp=True, methode=(
        "Interlignage >= 1.5 — métadonnées .docx."
    )),
}


def _clean(text: str | None) -> str | None:
    if text is None:
        return None
    text = text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def _split_id_and_category(raw_first_cell: str) -> tuple[str, str]:
    """La première ligne de chaque catégorie mélange le libellé et l'id, ex.
    "Choix de l'information         CI1" -> ("CI1", "CI"). Les lignes
    suivantes ne contiennent que l'id, ex. "CI2".
    """
    raw = raw_first_cell.strip()
    match = re.search(r"([A-Z]+)(\d+)\s*$", raw)
    if not match:
        raise ValueError(f"Impossible d'extraire l'id depuis {raw_first_cell!r}")
    prefix, number = match.group(1), match.group(2)
    return f"{prefix}{number}", prefix


def extract_rules() -> list[dict[str, Any]]:
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True)
    ws = wb[SHEET_NAME]

    rules: list[dict[str, Any]] = []
    for numero_ordre, row_idx in enumerate(
        range(FIRST_DATA_ROW, LAST_DATA_ROW + 1), start=1
    ):
        row = ws[row_idx]
        raw_id_cell, texte, priorite, _reponse, _resultat, aide = (
            c.value for c in row[:6]
        )
        wcag_rgaa = _clean(row[6].value) if len(row) > 6 else None

        rule_id, prefix = _split_id_and_category(raw_id_cell)
        if priorite not in PRIORITY_MAP:
            raise ValueError(f"{rule_id}: priorité inattendue {priorite!r}")
        priorite_libelle, poids = PRIORITY_MAP[priorite]

        if rule_id not in CLASSIFICATION:
            raise ValueError(f"{rule_id}: pas de classification famille/méthode")
        classification = CLASSIFICATION[rule_id]

        rules.append(
            {
                "id": rule_id,
                "numero_ordre": numero_ordre,
                "categorie": prefix,
                "categorie_libelle": CATEGORY_LABELS[prefix],
                "texte": _clean(texte),
                "aide": _clean(aide),
                "priorite": priorite,
                "priorite_libelle": priorite_libelle,
                "poids": poids,
                "pas_concerne_autorise": row_idx in PAS_CONCERNE_ROWS,
                "famille": classification["famille"],
                "automatisable_mvp": classification["automatisable_mvp"],
                "methode_verification": classification["methode"],
                "correspondance_wcag_rgaa": wcag_rgaa,
            }
        )

    if len(rules) != len(CLASSIFICATION):
        raise ValueError(
            f"{len(rules)} règles extraites de la grille mais "
            f"{len(CLASSIFICATION)} classifiées"
        )
    return rules


def build_spec() -> dict[str, Any]:
    rules = extract_rules()
    score_max_total = sum(r["poids"] for r in rules)
    return {
        "meta": {
            "source": (
                "https://www.unapei.org/wp-content/uploads/2020/01/"
                "liste_verification-falc-score_v2020-01-14-1.xlsx"
            ),
            "version_grille": "2020-01-14",
            "nb_regles": len(rules),
            "avertissement": (
                "Non affilié à l'Unapei. Grille reproduite à des fins de "
                "vérification outillée ; un score élevé ne remplace jamais "
                "la relecture par des personnes en situation de handicap "
                "intellectuel (règle d'or du FALC, cf. critère CI1)."
            ),
            "scoring": {
                "description": (
                    "Reproduction de la formule officielle du classeur Excel "
                    "(feuille 'calculs ne pas toucher') : chaque règle répondue "
                    "'Oui' rapporte son poids (6/4/2 points selon la priorité "
                    "+++/++/+), chaque règle répondue 'Non' rapporte 0. Les "
                    "règles répondues 'Pas concerné' (autorisé uniquement pour "
                    "certaines règles CPM et I) sont retirées du score maximal "
                    "possible plutôt que comptées comme des échecs."
                ),
                "score_max_total": score_max_total,
                "seuil_falc_pourcentage": 80,
                "note_sur": 20,
            },
        },
        "regles": rules,
    }


def main() -> None:
    spec = build_spec()
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        yaml.dump(
            spec,
            f,
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
            width=100,
        )
    print(f"{spec['meta']['nb_regles']} règles écrites dans {OUTPUT_PATH}")
    print(f"Score max total (grille complète) : {spec['meta']['scoring']['score_max_total']}")


if __name__ == "__main__":
    main()
