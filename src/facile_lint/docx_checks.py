"""Vérifications déterministes portant sur la mise en forme .docx.

Nécessitent `FalcDocument.paragraphes` (et `.sections` pour les règles de
mise en page au niveau section). Quand ces métadonnées sont absentes — texte
collé sans document source, ou format non supporté — chaque fonction renvoie
un `RuleResult` de statut `NON_AUTOMATISABLE` plutôt que d'échouer : c'est à
l'appelant (`engine.py`) de décider comment l'agréger au score.
"""

from __future__ import annotations

from collections.abc import Callable

from facile_lint.models import FalcDocument, Rule, RuleResult, Statut

POLICES_SANS_EMPATTEMENT_ACCEPTEES = frozenset({"arial", "verdana", "tahoma"})
TAILLE_POLICE_MIN_PT = 14.0
INTERLIGNE_MIN = 1.5
MARGE_MIN_CM = 2.0
DENSITE_MAX_MOTS_PAR_PAGE = 300


def _non_automatisable(rule: Rule, raison: str) -> RuleResult:
    return RuleResult(rule_id=rule.id, statut=Statut.NON_AUTOMATISABLE, points=0, details=raison)


def _result(rule: Rule, conforme: bool, details: str) -> RuleResult:
    statut = Statut.CONFORME if conforme else Statut.NON_CONFORME
    points = rule.poids if conforme else 0
    return RuleResult(rule_id=rule.id, statut=statut, points=points, details=details)


def _require_paragraphes(doc: FalcDocument, rule: Rule) -> RuleResult | None:
    if not doc.a_mise_en_forme:
        return _non_automatisable(
            rule, "Document sans métadonnées de mise en forme (.docx requis)."
        )
    return None


def _require_sections(doc: FalcDocument, rule: Rule) -> RuleResult | None:
    if not doc.sections:
        return _non_automatisable(
            rule, "Document sans métadonnées de section .docx requises pour cette règle."
        )
    return None


# --------------------------------------------------------------------------
# MP2 — police sans empattement, sans italique ni souligné
# --------------------------------------------------------------------------


def check_mp2_police_lisible(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    fautifs = [
        p
        for p in doc.paragraphes
        if p.texte.strip()
        and (
            (p.police_nom or "").lower() not in POLICES_SANS_EMPATTEMENT_ACCEPTEES
            or p.italique
            or p.souligne
        )
    ]
    if fautifs:
        return _result(
            rule,
            conforme=False,
            details=(
                f"{len(fautifs)} paragraphe(s) avec une police hors "
                f"{sorted(POLICES_SANS_EMPATTEMENT_ACCEPTEES)}, en italique ou souligné."
            ),
        )
    return _result(rule, conforme=True, details="Police sans empattement, sans italique ni souligné.")


# --------------------------------------------------------------------------
# MP3 — taille de police
# --------------------------------------------------------------------------


def check_mp3_taille_police(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    fautifs = [
        p
        for p in doc.paragraphes
        if p.texte.strip() and p.police_taille_pt is not None and p.police_taille_pt < TAILLE_POLICE_MIN_PT
    ]
    if fautifs:
        return _result(
            rule,
            conforme=False,
            details=f"{len(fautifs)} paragraphe(s) en dessous de {TAILLE_POLICE_MIN_PT:.0f} pt.",
        )
    return _result(rule, conforme=True, details=f"Taille de police >= {TAILLE_POLICE_MIN_PT:.0f} pt partout.")


# --------------------------------------------------------------------------
# MP4 — une seule police dans tout le document
# --------------------------------------------------------------------------


def check_mp4_police_unique(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    polices = {p.police_nom for p in doc.paragraphes if p.texte.strip() and p.police_nom}
    if len(polices) > 1:
        return _result(
            rule, conforme=False, details=f"{len(polices)} polices différentes utilisées : {sorted(polices)}."
        )
    return _result(rule, conforme=True, details="Une seule police utilisée.")


# --------------------------------------------------------------------------
# MP5 — pas de mots en capitales hors titres courts
# --------------------------------------------------------------------------


def check_mp5_pas_de_capitales(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    fautifs = [p for p in doc.paragraphes if p.tout_en_majuscules_hors_titre]
    if fautifs:
        return _result(
            rule, conforme=False, details=f"{len(fautifs)} paragraphe(s) en capitales hors titre court."
        )
    return _result(rule, conforme=True, details="Pas de texte en capitales hors titres courts.")


# --------------------------------------------------------------------------
# MP10 — pas de retrait de première ligne
# --------------------------------------------------------------------------


def check_mp10_pas_de_retrait(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    fautifs = [
        p
        for p in doc.paragraphes
        if p.texte.strip() and (p.retrait_premiere_ligne_cm or 0) > 0
    ]
    if fautifs:
        return _result(rule, conforme=False, details=f"{len(fautifs)} paragraphe(s) avec un retrait de première ligne.")
    return _result(rule, conforme=True, details="Pas de retrait de première ligne.")


# --------------------------------------------------------------------------
# MP11 — alignement à gauche
# --------------------------------------------------------------------------


def check_mp11_alignement_gauche(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    fautifs = [
        p
        for p in doc.paragraphes
        if p.texte.strip() and not p.est_titre and p.alignement not in (None, "gauche")
    ]
    if fautifs:
        return _result(
            rule, conforme=False, details=f"{len(fautifs)} paragraphe(s) non alignés à gauche."
        )
    return _result(rule, conforme=True, details="Texte aligné à gauche.")


# --------------------------------------------------------------------------
# MP12 — densité de texte par page
# --------------------------------------------------------------------------


def check_mp12_densite_texte(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    if not doc.nb_pages_estime:
        return _non_automatisable(rule, "Nombre de pages non disponible pour estimer la densité.")
    nb_mots = sum(len(p.texte.split()) for p in doc.paragraphes)
    densite = nb_mots / doc.nb_pages_estime
    conforme = densite <= DENSITE_MAX_MOTS_PAR_PAGE
    return _result(
        rule,
        conforme=conforme,
        details=f"~{densite:.0f} mots/page (seuil indicatif {DENSITE_MAX_MOTS_PAR_PAGE}).",
    )


# --------------------------------------------------------------------------
# MP13 — pas de colonnes
# --------------------------------------------------------------------------


def check_mp13_pas_de_colonnes(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_sections(doc, rule)) is not None:
        return early
    fautives = [s for s in doc.sections if (s.nb_colonnes or 1) > 1]
    if fautives:
        return _result(rule, conforme=False, details=f"{len(fautives)} section(s) en plusieurs colonnes.")
    return _result(rule, conforme=True, details="Aucune mise en page en colonnes.")


# --------------------------------------------------------------------------
# MP14 — marges larges
# --------------------------------------------------------------------------


def check_mp14_marges_larges(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_sections(doc, rule)) is not None:
        return early
    fautives = [
        s
        for s in doc.sections
        if any(
            (m or 0) < MARGE_MIN_CM
            for m in (s.marge_haut_cm, s.marge_bas_cm, s.marge_gauche_cm, s.marge_droite_cm)
        )
    ]
    if fautives:
        return _result(
            rule, conforme=False, details=f"{len(fautives)} section(s) avec une marge < {MARGE_MIN_CM:.1f} cm."
        )
    return _result(rule, conforme=True, details=f"Marges >= {MARGE_MIN_CM:.1f} cm partout.")


# --------------------------------------------------------------------------
# MP16 — numérotation des pages (document multi-pages)
# --------------------------------------------------------------------------


def check_mp16_numerotation_pages(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_sections(doc, rule)) is not None:
        return early
    if not doc.nb_pages_estime or doc.nb_pages_estime <= 1:
        return RuleResult(
            rule_id=rule.id,
            statut=Statut.PAS_CONCERNE,
            points=0,
            details="Document d'une seule page : numérotation non requise.",
        )
    conforme = any(s.a_numero_de_page for s in doc.sections)
    return _result(rule, conforme=conforme, details="Numéro de page détecté." if conforme else "Aucun numéro de page détecté.")


# --------------------------------------------------------------------------
# MP18 — interlignage
# --------------------------------------------------------------------------


def check_mp18_interlignage(doc: FalcDocument, rule: Rule) -> RuleResult:
    if (early := _require_paragraphes(doc, rule)) is not None:
        return early
    fautifs = [
        p
        for p in doc.paragraphes
        if p.texte.strip() and p.interligne is not None and p.interligne < INTERLIGNE_MIN
    ]
    if fautifs:
        return _result(
            rule, conforme=False, details=f"{len(fautifs)} paragraphe(s) avec un interlignage < {INTERLIGNE_MIN}."
        )
    return _result(rule, conforme=True, details=f"Interlignage >= {INTERLIGNE_MIN} partout.")


DOCX_CHECKS: dict[str, Callable[[FalcDocument, Rule], RuleResult]] = {
    "MP2": check_mp2_police_lisible,
    "MP3": check_mp3_taille_police,
    "MP4": check_mp4_police_unique,
    "MP5": check_mp5_pas_de_capitales,
    "MP10": check_mp10_pas_de_retrait,
    "MP11": check_mp11_alignement_gauche,
    "MP12": check_mp12_densite_texte,
    "MP13": check_mp13_pas_de_colonnes,
    "MP14": check_mp14_marges_larges,
    "MP16": check_mp16_numerotation_pages,
    "MP18": check_mp18_interlignage,
}
