from facile_lint.models import Famille
from facile_lint.spec import load_spec_cached


def test_charge_57_regles():
    spec = load_spec_cached()
    assert len(spec.regles) == 57


def test_score_max_total_180_points():
    spec = load_spec_cached()
    assert spec.score_max_total == 180
    assert sum(r.poids for r in spec.regles) == 180


def test_seuil_falc_80_pourcent():
    spec = load_spec_cached()
    assert spec.seuil_falc_pourcentage == 80
    assert spec.note_sur == 20


def test_chaque_regle_a_un_identifiant_unique():
    spec = load_spec_cached()
    ids = [r.id for r in spec.regles]
    assert len(ids) == len(set(ids))


def test_poids_coherent_avec_la_priorite():
    spec = load_spec_cached()
    attendu = {"+++": 6, "++": 4, "+": 2}
    for rule in spec.regles:
        assert rule.poids == attendu[rule.priorite], rule.id


def test_get_renvoie_la_bonne_regle():
    spec = load_spec_cached()
    rule = spec.get("CPM1")
    assert rule.texte.startswith("Les phrases sont-elles courtes")


def test_get_leve_key_error_si_inconnue():
    spec = load_spec_cached()
    try:
        spec.get("XX99")
    except KeyError:
        pass
    else:
        raise AssertionError("KeyError attendu")


def test_par_famille_partitionne_toutes_les_regles():
    spec = load_spec_cached()
    total = sum(len(spec.par_famille(f)) for f in Famille)
    assert total == len(spec.regles)


def test_regle_dor_ci1_est_humaine_et_non_automatisable():
    """CI1 (implication des personnes handicapées) est la règle d'or du FALC :
    jamais automatisable, cf. CLAUDE.md."""
    spec = load_spec_cached()
    ci1 = spec.get("CI1")
    assert ci1.famille is Famille.HUMAINE
    assert ci1.automatisable_mvp is False
