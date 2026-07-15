import pytest

from facile_lint.models import FalcDocument, Statut
from facile_lint.spec import load_spec_cached
from facile_lint.text_checks import TEXT_CHECKS, split_sentences, split_words

SPEC = load_spec_cached()


def _check(rule_id: str, texte: str):
    rule = SPEC.get(rule_id)
    doc = FalcDocument(texte=texte)
    return TEXT_CHECKS[rule_id](doc, rule)


def test_registry_couvre_bien_les_regles_deterministes_textuelles():
    for rule_id in TEXT_CHECKS:
        rule = SPEC.get(rule_id)
        assert rule.famille.value == "deterministe"


# -- split_sentences / split_words -----------------------------------------


def test_split_sentences_decoupe_sur_ponctuation_forte():
    assert split_sentences("Bonjour. Comment allez-vous ?") == [
        "Bonjour.",
        "Comment allez-vous ?",
    ]


def test_split_sentences_chaine_vide():
    assert split_sentences("   ") == []


def test_split_words_ignore_ponctuation():
    assert split_words("Bonjour, le chat-noir mange.") == ["Bonjour", "le", "chat-noir", "mange"]


# -- CI9 ---------------------------------------------------------------------


def test_ci9_conforme_sans_numerotation_profonde():
    r = _check("CI9", "Voici la section 1.2 du document.")
    assert r.statut is Statut.CONFORME


def test_ci9_non_conforme_avec_trois_niveaux():
    r = _check("CI9", "Voir la section 1.2.3 pour les détails.")
    assert r.statut is Statut.NON_CONFORME
    assert "1.2.3" in r.extraits


# -- CI10 ---------------------------------------------------------------------


def test_ci10_conforme_sans_appel_de_note():
    r = _check("CI10", "Un texte simple sans aucune note.")
    assert r.statut is Statut.CONFORME


def test_ci10_non_conforme_avec_appel_de_note():
    r = _check("CI10", "Une information importante[1] à retenir.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM1 : longueur des phrases ---------------------------------------------


def test_cpm1_conforme_phrases_courtes():
    r = _check("CPM1", "Le chat mange. Le chien dort.")
    assert r.statut is Statut.CONFORME
    assert r.points == SPEC.get("CPM1").poids


def test_cpm1_non_conforme_phrase_longue():
    phrase_longue = "Le chat " + "très ".join(["gros"] * 25) + " mange."
    r = _check("CPM1", phrase_longue)
    assert r.statut is Statut.NON_CONFORME
    assert r.points == 0


# -- CPM8 : anglicismes -------------------------------------------------------


def test_cpm8_conforme_sans_anglicisme():
    r = _check("CPM8", "Nous organisons une réunion demain.")
    assert r.statut is Statut.CONFORME


def test_cpm8_non_conforme_avec_anglicisme():
    r = _check("CPM8", "Nous avons un meeting demain avec le planning.")
    assert r.statut is Statut.NON_CONFORME
    assert "meeting" in r.extraits


# -- CPM9 : langage texto -----------------------------------------------------


def test_cpm9_conforme():
    r = _check("CPM9", "Merci beaucoup pour votre message.")
    assert r.statut is Statut.CONFORME


def test_cpm9_non_conforme():
    r = _check("CPM9", "mdr tqt on se voit stp")
    assert r.statut is Statut.NON_CONFORME


# -- CPM10 : adresse directe ---------------------------------------------------


def test_cpm10_conforme_si_vous_present():
    r = _check("CPM10", "Vous pouvez venir nous voir.")
    assert r.statut is Statut.CONFORME


def test_cpm10_non_conforme_si_vous_absent():
    r = _check("CPM10", "Les gens peuvent venir.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM12 : phrases positives -------------------------------------------------


def test_cpm12_conforme_sans_negation():
    texte = "Le chat mange. Le chien dort. Il fait beau. Nous sortons dehors."
    r = _check("CPM12", texte)
    assert r.statut is Statut.CONFORME


def test_cpm12_non_conforme_beaucoup_de_negations():
    texte = "Il ne mange pas. Il ne dort pas. Il ne sort jamais."
    r = _check("CPM12", texte)
    assert r.statut is Statut.NON_CONFORME


# -- CPM13 : voix passive -------------------------------------------------------


def test_cpm13_conforme_voix_active():
    r = _check("CPM13", "Le médecin vous enverra une lettre.")
    assert r.statut is Statut.CONFORME


def test_cpm13_non_conforme_voix_passive():
    r = _check("CPM13", "La lettre a été envoyée par le médecin.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM14 : ponctuation simple --------------------------------------------------


def test_cpm14_conforme_sans_ponctuation_complexe():
    r = _check("CPM14", "Le chat mange, il a faim.")
    assert r.statut is Statut.CONFORME


def test_cpm14_non_conforme_point_virgule():
    r = _check("CPM14", "Le chat mange; il a faim.")
    assert r.statut is Statut.NON_CONFORME


def test_cpm14_non_conforme_parentheses():
    r = _check("CPM14", "Le chat (qui a faim) mange.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM15 : puces vs virgules -----------------------------------------------


def test_cpm15_conforme_sans_enumeration():
    r = _check("CPM15", "Le chat mange et dort.")
    assert r.statut is Statut.CONFORME


def test_cpm15_non_conforme_enumeration_a_virgules():
    r = _check("CPM15", "Il faut du pain, du beurre, du fromage et du lait.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM16 : nombres en chiffres -----------------------------------------------


def test_cpm16_conforme_nombres_en_chiffres():
    r = _check("CPM16", "Il y a 5 paires de gants.")
    assert r.statut is Statut.CONFORME


def test_cpm16_non_conforme_nombre_en_lettres():
    r = _check("CPM16", "Il y a cinq paires de gants.")
    assert r.statut is Statut.NON_CONFORME
    assert "cinq" in r.extraits


def test_cpm16_un_et_une_ne_declenchent_pas_de_faux_positif():
    r = _check("CPM16", "Il y a une pomme et un poisson.")
    assert r.statut is Statut.CONFORME


# -- CPM17 : sigles expliqués ---------------------------------------------------


def test_cpm17_conforme_sigle_explique():
    r = _check("CPM17", "L'UE (Union européenne) est un groupe de pays.")
    assert r.statut is Statut.CONFORME


def test_cpm17_non_conforme_sigle_sans_explication():
    r = _check("CPM17", "L'UE regroupe plusieurs pays.")
    assert r.statut is Statut.NON_CONFORME
    assert "UE" in r.extraits


# -- CPM18 : abréviations --------------------------------------------------------


def test_cpm18_conforme_sans_abreviation():
    r = _check("CPM18", "Le docteur vous recevra.")
    assert r.statut is Statut.CONFORME


def test_cpm18_non_conforme_avec_abreviation():
    r = _check("CPM18", "Le Dr Martin vous recevra.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM19 : dates en toutes lettres ---------------------------------------------


def test_cpm19_conforme_date_en_lettres():
    r = _check("CPM19", "Le rendez-vous est mardi 12 septembre 2018.")
    assert r.statut is Statut.CONFORME


def test_cpm19_non_conforme_date_numerique():
    r = _check("CPM19", "Le rendez-vous est le 12/09/2018.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM20 : pourcentages et grands nombres --------------------------------------


def test_cpm20_conforme():
    r = _check("CPM20", "Peu de gens sont venus.")
    assert r.statut is Statut.CONFORME


def test_cpm20_non_conforme_pourcentage():
    r = _check("CPM20", "70% des gens sont venus.")
    assert r.statut is Statut.NON_CONFORME


def test_cpm20_non_conforme_grand_nombre():
    r = _check("CPM20", "12000 personnes sont venues.")
    assert r.statut is Statut.NON_CONFORME


# -- CPM21 : caractères spéciaux -------------------------------------------------


def test_cpm21_conforme():
    r = _check("CPM21", "Le chat et le chien jouent.")
    assert r.statut is Statut.CONFORME


def test_cpm21_non_conforme():
    r = _check("CPM21", "Le chat & le chien jouent.")
    assert r.statut is Statut.NON_CONFORME


# -- MP7 : chiffres romains -------------------------------------------------------


def test_mp7_conforme():
    r = _check("MP7", "Le chapitre 4 commence ici.")
    assert r.statut is Statut.CONFORME


def test_mp7_non_conforme():
    r = _check("MP7", "Le chapitre XIV commence ici.")
    assert r.statut is Statut.NON_CONFORME


# -- MP8 : une phrase par ligne ---------------------------------------------------


def test_mp8_conforme():
    r = _check("MP8", "Le chat mange.\nLe chien dort.")
    assert r.statut is Statut.CONFORME


def test_mp8_non_conforme():
    r = _check("MP8", "Le chat mange. Le chien dort.\nIl fait beau.")
    assert r.statut is Statut.NON_CONFORME


# -- MP9 : pas de césure -----------------------------------------------------------


def test_mp9_conforme():
    r = _check("MP9", "Le chat mange\nle croquettes.")
    assert r.statut is Statut.CONFORME


def test_mp9_non_conforme():
    r = _check("MP9", "Le chat mange les cro-\nquettes.")
    assert r.statut is Statut.NON_CONFORME


@pytest.mark.parametrize("rule_id", list(TEXT_CHECKS))
def test_toutes_les_verifications_texte_tolerent_un_texte_vide(rule_id):
    doc = FalcDocument(texte="")
    result = TEXT_CHECKS[rule_id](doc, SPEC.get(rule_id))
    assert result.rule_id == rule_id
