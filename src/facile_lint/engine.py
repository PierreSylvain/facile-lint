"""Orchestration du moteur déterministe : applique les vérifications
disponibles à un document et calcule le score selon la formule officielle
de la grille Unapei (feuille "calculs ne pas toucher" du classeur source).

Formule reproduite :
    - chaque règle "Oui" (conforme) rapporte son poids (6/4/2 pts) ;
    - chaque règle "Non" (non conforme) rapporte 0 ;
    - chaque règle "Pas concerné" (ou non automatisable côté moteur) est
      retirée du score ET de son maximum, plutôt que comptée comme un échec ;
    - pourcentage = points obtenus / points maximum restant ;
    - note/20 = pourcentage * 20.

Les règles sémantiques (LLM-juge) et humaines ne sont pas évaluées ici :
elles apparaissent dans `ScoreReport.regles_non_automatisables` pour rester
visibles dans le rapport, conformément à la position du projet ("l'humain
valide").
"""

from __future__ import annotations

from collections import defaultdict

from facile_lint.docx_checks import DOCX_CHECKS
from facile_lint.models import FalcDocument, RuleResult, ScoreReport, SousScore, Statut
from facile_lint.spec import RulesSpec, load_spec_cached
from facile_lint.text_checks import TEXT_CHECKS

ALL_CHECKS = {**TEXT_CHECKS, **DOCX_CHECKS}

_ORDRE_PRIORITE = ("+++", "++", "+")


def evaluate_document(doc: FalcDocument, spec: RulesSpec | None = None) -> ScoreReport:
    spec = spec or load_spec_cached()

    resultats: list[RuleResult] = []
    for rule in spec.regles:
        check = ALL_CHECKS.get(rule.id)
        if check is not None:
            resultats.append(check(doc, rule))
        else:
            resultats.append(
                RuleResult(
                    rule_id=rule.id,
                    statut=Statut.NON_AUTOMATISABLE,
                    points=0,
                    details=rule.methode_verification,
                )
            )

    resultats_par_id = {r.rule_id: r for r in resultats}

    points_obtenus = 0
    points_max = 0
    poids_par_priorite: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # [obtenus, max]

    for rule in spec.regles:
        result = resultats_par_id[rule.id]
        if result.statut in (Statut.PAS_CONCERNE, Statut.NON_AUTOMATISABLE):
            continue
        points_max += rule.poids
        poids_par_priorite[rule.priorite][1] += rule.poids
        if result.statut is Statut.CONFORME:
            points_obtenus += result.points
            poids_par_priorite[rule.priorite][0] += result.points

    pourcentage = 100 * points_obtenus / points_max if points_max else 0.0
    note_sur_20 = pourcentage / 100 * spec.note_sur

    sous_scores = tuple(
        SousScore(
            priorite=priorite,
            priorite_libelle=next(
                r.priorite_libelle for r in spec.regles if r.priorite == priorite
            ),
            points_obtenus=poids_par_priorite[priorite][0],
            points_max=poids_par_priorite[priorite][1],
        )
        for priorite in _ORDRE_PRIORITE
        if poids_par_priorite[priorite][1] > 0
    )

    regles_non_automatisables = tuple(
        r.rule_id for r in resultats if r.statut is Statut.NON_AUTOMATISABLE
    )

    return ScoreReport(
        resultats=tuple(resultats),
        points_obtenus=points_obtenus,
        points_max=points_max,
        pourcentage=pourcentage,
        note_sur_20=note_sur_20,
        seuil_falc_atteint=pourcentage >= spec.seuil_falc_pourcentage,
        sous_scores_par_priorite=sous_scores,
        regles_non_automatisables=regles_non_automatisables,
    )


def document_depuis_texte(texte: str) -> FalcDocument:
    """Construit un `FalcDocument` minimal à partir de texte brut collé
    (sans métadonnées de mise en forme — les règles MP* nécessitant un
    .docx seront rapportées comme non automatisables)."""
    return FalcDocument(texte=texte)
