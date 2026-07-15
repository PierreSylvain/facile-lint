import pytest

from facile_lint.docx_checks import DOCX_CHECKS
from facile_lint.models import FalcDocument, Paragraphe, SectionMiseEnPage, Statut
from facile_lint.spec import load_spec_cached

SPEC = load_spec_cached()


def _para(texte="Un paragraphe.", **kwargs):
    return Paragraphe(texte=texte, **kwargs)


def _check(rule_id: str, doc: FalcDocument):
    return DOCX_CHECKS[rule_id](doc, SPEC.get(rule_id))


def test_registry_couvre_bien_les_regles_deterministes_mise_en_forme():
    for rule_id in DOCX_CHECKS:
        rule = SPEC.get(rule_id)
        assert rule.famille.value == "deterministe"


@pytest.mark.parametrize("rule_id", list(DOCX_CHECKS))
def test_sans_metadonnees_docx_renvoie_non_automatisable(rule_id):
    doc = FalcDocument(texte="texte brut sans mise en forme")
    result = _check(rule_id, doc)
    assert result.statut is Statut.NON_AUTOMATISABLE


# -- MP2 : police lisible -----------------------------------------------------


def test_mp2_conforme():
    doc = FalcDocument(
        texte="x",
        paragraphes=(_para(police_nom="Arial", italique=False, souligne=False),),
    )
    assert _check("MP2", doc).statut is Statut.CONFORME


def test_mp2_non_conforme_police_avec_empattement():
    doc = FalcDocument(texte="x", paragraphes=(_para(police_nom="Times New Roman"),))
    assert _check("MP2", doc).statut is Statut.NON_CONFORME


def test_mp2_non_conforme_italique():
    doc = FalcDocument(texte="x", paragraphes=(_para(police_nom="Arial", italique=True),))
    assert _check("MP2", doc).statut is Statut.NON_CONFORME


# -- MP3 : taille de police -----------------------------------------------------


def test_mp3_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(police_taille_pt=14),))
    assert _check("MP3", doc).statut is Statut.CONFORME


def test_mp3_non_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(police_taille_pt=11),))
    assert _check("MP3", doc).statut is Statut.NON_CONFORME


# -- MP4 : police unique ---------------------------------------------------------


def test_mp4_conforme():
    doc = FalcDocument(
        texte="x",
        paragraphes=(_para(police_nom="Arial"), _para(police_nom="Arial")),
    )
    assert _check("MP4", doc).statut is Statut.CONFORME


def test_mp4_non_conforme():
    doc = FalcDocument(
        texte="x",
        paragraphes=(_para(police_nom="Arial"), _para(police_nom="Verdana")),
    )
    assert _check("MP4", doc).statut is Statut.NON_CONFORME


# -- MP5 : pas de capitales -------------------------------------------------------


def test_mp5_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(tout_en_majuscules_hors_titre=False),))
    assert _check("MP5", doc).statut is Statut.CONFORME


def test_mp5_non_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(tout_en_majuscules_hors_titre=True),))
    assert _check("MP5", doc).statut is Statut.NON_CONFORME


# -- MP10 : pas de retrait ----------------------------------------------------------


def test_mp10_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(retrait_premiere_ligne_cm=0),))
    assert _check("MP10", doc).statut is Statut.CONFORME


def test_mp10_non_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(retrait_premiere_ligne_cm=1.25),))
    assert _check("MP10", doc).statut is Statut.NON_CONFORME


# -- MP11 : alignement à gauche ------------------------------------------------------


def test_mp11_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(alignement="gauche"),))
    assert _check("MP11", doc).statut is Statut.CONFORME


def test_mp11_non_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(alignement="centre"),))
    assert _check("MP11", doc).statut is Statut.NON_CONFORME


def test_mp11_ignore_les_titres():
    doc = FalcDocument(
        texte="x", paragraphes=(_para(alignement="centre", est_titre=True),)
    )
    assert _check("MP11", doc).statut is Statut.CONFORME


# -- MP12 : densité de texte -----------------------------------------------------------


def test_mp12_sans_nb_pages_est_non_automatisable():
    doc = FalcDocument(texte="x", paragraphes=(_para(texte="mot " * 10),))
    assert _check("MP12", doc).statut is Statut.NON_AUTOMATISABLE


def test_mp12_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(texte="mot " * 100),), nb_pages_estime=1)
    assert _check("MP12", doc).statut is Statut.CONFORME


def test_mp12_non_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(texte="mot " * 1000),), nb_pages_estime=1)
    assert _check("MP12", doc).statut is Statut.NON_CONFORME


# -- MP13 : pas de colonnes --------------------------------------------------------------


def test_mp13_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(),), sections=(SectionMiseEnPage(nb_colonnes=1),))
    assert _check("MP13", doc).statut is Statut.CONFORME


def test_mp13_non_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(),), sections=(SectionMiseEnPage(nb_colonnes=2),))
    assert _check("MP13", doc).statut is Statut.NON_CONFORME


# -- MP14 : marges larges ------------------------------------------------------------------


def test_mp14_conforme():
    section = SectionMiseEnPage(marge_haut_cm=2.5, marge_bas_cm=2.5, marge_gauche_cm=2.5, marge_droite_cm=2.5)
    doc = FalcDocument(texte="x", paragraphes=(_para(),), sections=(section,))
    assert _check("MP14", doc).statut is Statut.CONFORME


def test_mp14_non_conforme():
    section = SectionMiseEnPage(marge_haut_cm=1.0, marge_bas_cm=2.5, marge_gauche_cm=2.5, marge_droite_cm=2.5)
    doc = FalcDocument(texte="x", paragraphes=(_para(),), sections=(section,))
    assert _check("MP14", doc).statut is Statut.NON_CONFORME


# -- MP16 : numérotation des pages -----------------------------------------------------------


def test_mp16_pas_concerne_document_une_page():
    doc = FalcDocument(
        texte="x", paragraphes=(_para(),), sections=(SectionMiseEnPage(),), nb_pages_estime=1
    )
    assert _check("MP16", doc).statut is Statut.PAS_CONCERNE


def test_mp16_conforme_multi_pages_avec_numero():
    doc = FalcDocument(
        texte="x",
        paragraphes=(_para(),),
        sections=(SectionMiseEnPage(a_numero_de_page=True),),
        nb_pages_estime=3,
    )
    assert _check("MP16", doc).statut is Statut.CONFORME


def test_mp16_non_conforme_multi_pages_sans_numero():
    doc = FalcDocument(
        texte="x",
        paragraphes=(_para(),),
        sections=(SectionMiseEnPage(a_numero_de_page=False),),
        nb_pages_estime=3,
    )
    assert _check("MP16", doc).statut is Statut.NON_CONFORME


# -- MP18 : interlignage --------------------------------------------------------------------


def test_mp18_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(interligne=1.5),))
    assert _check("MP18", doc).statut is Statut.CONFORME


def test_mp18_non_conforme():
    doc = FalcDocument(texte="x", paragraphes=(_para(interligne=1.0),))
    assert _check("MP18", doc).statut is Statut.NON_CONFORME
