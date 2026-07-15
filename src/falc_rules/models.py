"""Modèles de données partagés par la spécification et le moteur de règles."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Famille(str, Enum):
    DETERMINISTE = "deterministe"
    SEMANTIQUE = "semantique"
    HUMAINE = "humaine"


class Statut(str, Enum):
    CONFORME = "conforme"
    NON_CONFORME = "non_conforme"
    PAS_CONCERNE = "pas_concerne"
    NON_AUTOMATISABLE = "non_automatisable"


@dataclass(frozen=True, slots=True)
class Rule:
    """Un critère de la grille d'autoévaluation Unapei."""

    id: str
    numero_ordre: int
    categorie: str
    categorie_libelle: str
    texte: str
    aide: str | None
    priorite: str
    priorite_libelle: str
    poids: int
    pas_concerne_autorise: bool
    famille: Famille
    automatisable_mvp: bool
    methode_verification: str
    correspondance_wcag_rgaa: str | None


@dataclass(frozen=True, slots=True)
class RuleResult:
    """Résultat de la vérification d'une règle sur un document donné."""

    rule_id: str
    statut: Statut
    points: int
    details: str
    extraits: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class Paragraphe:
    """Un paragraphe de texte, avec la mise en forme .docx éventuellement associée."""

    texte: str
    police_nom: str | None = None
    police_taille_pt: float | None = None
    gras: bool | None = None
    italique: bool | None = None
    souligne: bool | None = None
    tout_en_majuscules_hors_titre: bool | None = None
    alignement: str | None = None  # "gauche" | "droite" | "centre" | "justifie"
    retrait_premiere_ligne_cm: float | None = None
    interligne: float | None = None
    est_titre: bool = False
    niveau_titre: int | None = None


@dataclass(frozen=True, slots=True)
class SectionMiseEnPage:
    """Métadonnées de mise en page au niveau d'une section .docx."""

    nb_colonnes: int | None = None
    marge_haut_cm: float | None = None
    marge_bas_cm: float | None = None
    marge_gauche_cm: float | None = None
    marge_droite_cm: float | None = None
    a_numero_de_page: bool | None = None


@dataclass(frozen=True, slots=True)
class FalcDocument:
    """Document à évaluer.

    `texte` est toujours disponible (texte brut, une chaîne par paragraphe
    concaténée par des sauts de ligne). `paragraphes` et `sections` ne sont
    renseignés que si le document source est un .docx : ils permettent les
    vérifications déterministes portant sur la mise en forme.
    """

    texte: str
    paragraphes: tuple[Paragraphe, ...] | None = None
    sections: tuple[SectionMiseEnPage, ...] | None = None
    nb_pages_estime: int | None = None

    @property
    def a_mise_en_forme(self) -> bool:
        return self.paragraphes is not None


@dataclass(frozen=True, slots=True)
class SousScore:
    priorite: str
    priorite_libelle: str
    points_obtenus: int
    points_max: int

    @property
    def pourcentage(self) -> float:
        return 100 * self.points_obtenus / self.points_max if self.points_max else 0.0


@dataclass(frozen=True, slots=True)
class ScoreReport:
    """Reproduction du calcul de la grille officielle."""

    resultats: tuple[RuleResult, ...]
    points_obtenus: int
    points_max: int
    pourcentage: float
    note_sur_20: float
    seuil_falc_atteint: bool
    sous_scores_par_priorite: tuple[SousScore, ...]
    regles_non_automatisables: tuple[str, ...]
