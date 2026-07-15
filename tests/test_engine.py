from facile_lint.engine import document_depuis_texte, evaluate_document
from facile_lint.models import Statut
from facile_lint.spec import load_spec_cached
from facile_lint.text_checks import TEXT_CHECKS

SPEC = load_spec_cached()

TEXTE_CONFORME = (
    "Le chat mange.\n"
    "Vous pouvez le voir jouer.\n"
    "Il fait beau aujourd'hui.\n"
)

TEXTE_NON_CONFORME = (
    "Le chat mange les cro-\n"
    "quettes; il en a mangé cinq.\n"
    "La lettre a été envoyée par le facteur (voir ci-dessous).\n"
    "Le rendez-vous est le 12/09/2024 avec mdr comme code.\n"
)


def test_document_depuis_texte_sans_mise_en_forme():
    doc = document_depuis_texte("Bonjour.")
    assert doc.texte == "Bonjour."
    assert doc.paragraphes is None
    assert not doc.a_mise_en_forme


def test_evaluate_document_produit_un_resultat_par_regle():
    doc = document_depuis_texte(TEXTE_CONFORME)
    rapport = evaluate_document(doc, spec=SPEC)
    assert len(rapport.resultats) == len(SPEC.regles)
    assert {r.rule_id for r in rapport.resultats} == {r.id for r in SPEC.regles}


def test_regles_non_couvertes_par_texte_brut_sont_non_automatisables():
    doc = document_depuis_texte(TEXTE_CONFORME)
    rapport = evaluate_document(doc, spec=SPEC)
    ids_non_automatisables = set(rapport.regles_non_automatisables)

    # les règles sémantiques/humaines ne sont jamais évaluées par ce moteur
    for rule in SPEC.regles:
        if rule.famille.value in ("semantique", "humaine"):
            assert rule.id in ids_non_automatisables

    # les règles de mise en forme .docx ne peuvent pas être évaluées sans
    # métadonnées de mise en forme
    for rule_id in ("MP2", "MP3", "MP4", "MP18"):
        assert rule_id in ids_non_automatisables


def test_points_max_ne_compte_que_les_regles_effectivement_evaluees():
    doc = document_depuis_texte(TEXTE_CONFORME)
    rapport = evaluate_document(doc, spec=SPEC)
    poids_attendu = sum(SPEC.get(rule_id).poids for rule_id in TEXT_CHECKS)
    assert rapport.points_max == poids_attendu


def test_texte_conforme_score_eleve():
    doc = document_depuis_texte(TEXTE_CONFORME)
    rapport = evaluate_document(doc, spec=SPEC)
    assert rapport.pourcentage == 100.0
    assert rapport.seuil_falc_atteint is True
    assert rapport.note_sur_20 == 20.0


def test_texte_non_conforme_score_bas():
    doc = document_depuis_texte(TEXTE_NON_CONFORME)
    rapport = evaluate_document(doc, spec=SPEC)
    assert rapport.pourcentage < SPEC.seuil_falc_pourcentage
    assert rapport.seuil_falc_atteint is False

    non_conformes = {r.rule_id for r in rapport.resultats if r.statut is Statut.NON_CONFORME}
    assert {"MP9", "CPM14", "CPM16", "CPM19", "CPM9"}.issubset(non_conformes)


def test_sous_scores_par_priorite_somme_au_score_global():
    doc = document_depuis_texte(TEXTE_NON_CONFORME)
    rapport = evaluate_document(doc, spec=SPEC)
    assert sum(s.points_obtenus for s in rapport.sous_scores_par_priorite) == rapport.points_obtenus
    assert sum(s.points_max for s in rapport.sous_scores_par_priorite) == rapport.points_max
    # les 3 niveaux de priorité sont bien représentés parmi les règles texte
    assert {s.priorite for s in rapport.sous_scores_par_priorite} == {"+++", "++", "+"}


def test_texte_vide():
    doc = document_depuis_texte("")
    rapport = evaluate_document(doc, spec=SPEC)
    assert rapport.points_max > 0
    assert 0.0 <= rapport.pourcentage <= 100.0
