"""Vérifications déterministes opérant sur le texte brut d'un document.

Chaque fonction implémente la méthode de vérification décrite dans
`data/rules.yaml` pour un critère de famille "deterministe" ne nécessitant
pas les métadonnées de mise en forme .docx (voir `docx_checks.py` pour
celles-ci). Toutes partagent la signature `(FalcDocument, Rule) -> RuleResult`
et sont enregistrées dans `TEXT_CHECKS`.

Ce sont des heuristiques, pas une analyse linguistique complète : chaque
fonction documente ses limites connues dans sa docstring.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from facile_lint.models import FalcDocument, Rule, RuleResult, Statut

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9])")
_WORD = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:[-'][A-Za-zÀ-ÖØ-öø-ÿ]+)*")


def split_sentences(text: str) -> list[str]:
    """Découpage de phrases par heuristique de ponctuation forte + majuscule.

    Ne gère pas les abréviations ("M. Dupont" sera coupé en deux) : acceptable
    pour du texte simplifié FALC, où les abréviations sont de toute façon
    proscrites (cf. CPM18).
    """
    text = text.strip()
    if not text:
        return []
    sentences = _SENTENCE_END.split(text)
    return [s.strip() for s in sentences if s.strip()]


def split_words(text: str) -> list[str]:
    return _WORD.findall(text)


def _result(
    rule: Rule, conforme: bool, details: str, extraits: tuple[str, ...] = ()
) -> RuleResult:
    statut = Statut.CONFORME if conforme else Statut.NON_CONFORME
    points = rule.poids if conforme else 0
    return RuleResult(
        rule_id=rule.id, statut=statut, points=points, details=details, extraits=extraits
    )


# --------------------------------------------------------------------------
# CI9 — profondeur de numérotation des sous-titres
# --------------------------------------------------------------------------

_NUMBERING_TOO_DEEP = re.compile(r"\b\d+(?:\.\d+){2,}\b")


def check_ci9_profondeur_numerotation(doc: FalcDocument, rule: Rule) -> RuleResult:
    matches = _NUMBERING_TOO_DEEP.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} numérotation(s) à plus de 2 niveaux détectée(s).",
            extraits=tuple(dict.fromkeys(matches))[:5],
        )
    return _result(rule, conforme=True, details="Aucune numérotation à plus de 2 niveaux.")


# --------------------------------------------------------------------------
# CI10 — notes de bas de page
# --------------------------------------------------------------------------

_FOOTNOTE_MARKER = re.compile(r"\[\d{1,3}\]|(?<=\w)[¹²³⁴⁵⁶⁷⁸⁹⁰]")


def check_ci10_notes_bas_de_page(doc: FalcDocument, rule: Rule) -> RuleResult:
    """Heuristique : repère les appels de note `[1]` ou en exposant unicode.

    Ne distingue pas un appel de note d'une citation de source (autorisée
    par la règle) : à confirmer manuellement si des appels sont détectés.
    """
    matches = _FOOTNOTE_MARKER.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=(
                f"{len(matches)} appel(s) de note détecté(s) — vérifier qu'il "
                "ne s'agit pas de citations de sources (autorisées)."
            ),
            extraits=tuple(matches[:5]),
        )
    return _result(rule, conforme=True, details="Aucun appel de note détecté.")


# --------------------------------------------------------------------------
# CPM1 — longueur des phrases
# --------------------------------------------------------------------------

SEUIL_MOTS_PAR_PHRASE = 20


def check_cpm1_phrases_courtes(doc: FalcDocument, rule: Rule) -> RuleResult:
    longues = [
        s for s in split_sentences(doc.texte) if len(split_words(s)) > SEUIL_MOTS_PAR_PHRASE
    ]
    if longues:
        return _result(
            rule,
            conforme=False,
            details=(
                f"{len(longues)} phrase(s) de plus de {SEUIL_MOTS_PAR_PHRASE} mots."
            ),
            extraits=tuple(longues[:3]),
        )
    return _result(
        rule, conforme=True, details=f"Toutes les phrases font {SEUIL_MOTS_PAR_PHRASE} mots ou moins."
    )


# --------------------------------------------------------------------------
# CPM8 — anglicismes
# --------------------------------------------------------------------------

ANGLICISMES = frozenset(
    {
        "meeting", "overbooké", "overbooke", "geek", "planning", "week-end", "weekend",
        "email", "mail", "business", "feedback", "brainstorming", "coach", "burn-out",
        "burnout", "deadline", "cool", "fun", "job", "shopping", "sponsor", "start-up",
        "startup", "workshop",
    }
)


def check_cpm8_anglicismes(doc: FalcDocument, rule: Rule) -> RuleResult:
    trouves = [w for w in split_words(doc.texte) if w.lower() in ANGLICISMES]
    if trouves:
        return _result(
            rule,
            conforme=False,
            details=f"{len(trouves)} anglicisme(s) détecté(s).",
            extraits=tuple(dict.fromkeys(w.lower() for w in trouves))[:5],
        )
    return _result(rule, conforme=True, details="Aucun anglicisme connu détecté.")


# --------------------------------------------------------------------------
# CPM9 — mots contractés (langage texto)
# --------------------------------------------------------------------------

MOTS_TEXTO = frozenset(
    {
        "mdr", "stp", "svp", "bcp", "pk", "pkoi", "jsp", "jsuis", "tqt", "dsl", "kdo",
        "tt", "qqn", "qqch", "auj", "tjs", "tjrs", "bjr", "bsr", "cc", "slt", "biz",
        "koi", "twa", "moi1", "koi29",
    }
)
_TEXTO_ALPHANUM = re.compile(r"\b[a-zA-Z]*\d+[a-zA-Z]+\d*\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b")


def check_cpm9_mots_contractes(doc: FalcDocument, rule: Rule) -> RuleResult:
    mots = split_words(doc.texte)
    connus = [w for w in mots if w.lower() in MOTS_TEXTO]
    alphanum = _TEXTO_ALPHANUM.findall(doc.texte)
    trouves = connus + alphanum
    if trouves:
        return _result(
            rule,
            conforme=False,
            details=f"{len(trouves)} mot(s) contracté(s)/langage texto détecté(s).",
            extraits=tuple(dict.fromkeys(trouves))[:5],
        )
    return _result(rule, conforme=True, details="Aucun mot contracté détecté.")


# --------------------------------------------------------------------------
# CPM10 — adresse directe au lecteur
# --------------------------------------------------------------------------

_VOUS = re.compile(r"\bvous\b", re.IGNORECASE)


def check_cpm10_adresse_directe(doc: FalcDocument, rule: Rule) -> RuleResult:
    occurrences = _VOUS.findall(doc.texte)
    if occurrences:
        return _result(
            rule, conforme=True, details=f"'vous' utilisé {len(occurrences)} fois."
        )
    return _result(
        rule, conforme=False, details="Le lecteur n'est jamais adressé directement ('vous')."
    )


# --------------------------------------------------------------------------
# CPM12 — phrases positives plutôt que négatives
# --------------------------------------------------------------------------

_NEGATION = re.compile(
    r"\bn['e]\w*\s+\w*\s*\b(pas|plus|jamais|rien|aucun\w*|personne)\b|\bsans\b", re.IGNORECASE
)
SEUIL_RATIO_NEGATIONS = 0.3


def check_cpm12_phrases_positives(doc: FalcDocument, rule: Rule) -> RuleResult:
    phrases = split_sentences(doc.texte)
    if not phrases:
        return _result(rule, conforme=True, details="Aucune phrase à analyser.")
    negatives = [p for p in phrases if _NEGATION.search(p)]
    ratio = len(negatives) / len(phrases)
    conforme = ratio <= SEUIL_RATIO_NEGATIONS
    return _result(
        rule,
        conforme=conforme,
        details=f"{len(negatives)}/{len(phrases)} phrases contiennent une tournure négative.",
        extraits=tuple(negatives[:3]),
    )


# --------------------------------------------------------------------------
# CPM13 — voix active plutôt que passive
# --------------------------------------------------------------------------

_PASSIVE = re.compile(
    r"\b(est|sont|était|étaient|sera|seront|a été|ont été|fut|furent)\s+\w+(é|ée|és|ées|i|ie|is|ies|u|ue|us|ues)\b",
    re.IGNORECASE,
)


def check_cpm13_voix_active(doc: FalcDocument, rule: Rule) -> RuleResult:
    """Heuristique être + participe passé — ne distingue pas l'adjectif attribut
    (« il est content ») de la voix passive (« il est aidé ») : faux positifs
    possibles, à revoir manuellement.
    """
    matches = _PASSIVE.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} tournure(s) évoquant la voix passive détectée(s).",
        )
    return _result(rule, conforme=True, details="Aucune voix passive probable détectée.")


# --------------------------------------------------------------------------
# CPM14 — ponctuation simple
# --------------------------------------------------------------------------

_PONCTUATION_COMPLEXE = re.compile(r"[;()]")


def check_cpm14_ponctuation_simple(doc: FalcDocument, rule: Rule) -> RuleResult:
    matches = _PONCTUATION_COMPLEXE.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} signe(s) de ponctuation complexe (';' ou parenthèses).",
        )
    return _result(rule, conforme=True, details="Pas de point-virgule ni de parenthèses.")


# --------------------------------------------------------------------------
# CPM15 — puces plutôt qu'énumérations à virgules
# --------------------------------------------------------------------------

_ENUMERATION_VIRGULES = re.compile(r"(?:[^,.\n]+,){2,}[^,.\n]+")


def check_cpm15_puces_vs_virgules(doc: FalcDocument, rule: Rule) -> RuleResult:
    phrases = split_sentences(doc.texte)
    suspectes = [p for p in phrases if _ENUMERATION_VIRGULES.search(p)]
    if suspectes:
        return _result(
            rule,
            conforme=False,
            details=(
                f"{len(suspectes)} phrase(s) avec une énumération à virgules "
                "(3 éléments ou plus) qui devrait être une liste à puces."
            ),
            extraits=tuple(suspectes[:3]),
        )
    return _result(rule, conforme=True, details="Aucune énumération à virgules détectée.")


# --------------------------------------------------------------------------
# CPM16 — nombres en chiffres
# --------------------------------------------------------------------------

MOTS_NOMBRES = frozenset(
    {
        "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix",
        "onze", "douze", "treize", "quatorze", "quinze", "seize", "vingt", "trente",
        "quarante", "cinquante", "soixante", "cent", "cents", "mille", "million",
        "millions", "milliard", "milliards",
    }
)


def check_cpm16_nombres_en_chiffres(doc: FalcDocument, rule: Rule) -> RuleResult:
    """"un"/"une" volontairement exclus (article très fréquent, trop de faux positifs)."""
    trouves = [w for w in split_words(doc.texte) if w.lower() in MOTS_NOMBRES]
    if trouves:
        return _result(
            rule,
            conforme=False,
            details=f"{len(trouves)} nombre(s) écrit(s) en lettres.",
            extraits=tuple(dict.fromkeys(w.lower() for w in trouves))[:5],
        )
    return _result(rule, conforme=True, details="Aucun nombre en lettres détecté.")


# --------------------------------------------------------------------------
# CPM17 — sigles expliqués
# --------------------------------------------------------------------------

_SIGLE = re.compile(r"\b[A-Z]{2,}\b")


def check_cpm17_sigles_expliques(doc: FalcDocument, rule: Rule) -> RuleResult:
    non_expliques = []
    for phrase in split_sentences(doc.texte):
        for sigle in _SIGLE.findall(phrase):
            if "(" not in phrase and ")" not in phrase:
                non_expliques.append(sigle)
    if non_expliques:
        return _result(
            rule,
            conforme=False,
            details=f"{len(non_expliques)} sigle(s) sans expansion visible entre parenthèses.",
            extraits=tuple(dict.fromkeys(non_expliques))[:5],
        )
    return _result(rule, conforme=True, details="Aucun sigle non expliqué détecté.")


# --------------------------------------------------------------------------
# CPM18 — abréviations
# --------------------------------------------------------------------------

_ABREVIATIONS = re.compile(
    r"\b(M\.|Mme|Mlle|Dr|etc\.|c\.-à-d\.|cf\.|ex\.|n°|tél\.|bd|av\.|env\.|pdt|qqf)\b"
)


def check_cpm18_pas_abreviations(doc: FalcDocument, rule: Rule) -> RuleResult:
    matches = _ABREVIATIONS.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} abréviation(s) détectée(s).",
            extraits=tuple(dict.fromkeys(matches))[:5],
        )
    return _result(rule, conforme=True, details="Aucune abréviation détectée.")


# --------------------------------------------------------------------------
# CPM19 — dates en toutes lettres
# --------------------------------------------------------------------------

_DATE_NUMERIQUE = re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b")


def check_cpm19_dates_en_lettres(doc: FalcDocument, rule: Rule) -> RuleResult:
    matches = _DATE_NUMERIQUE.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} date(s) au format numérique détectée(s).",
            extraits=tuple(matches[:5]),
        )
    return _result(rule, conforme=True, details="Aucune date au format numérique détectée.")


# --------------------------------------------------------------------------
# CPM20 — pourcentages et grands nombres
# --------------------------------------------------------------------------

_POURCENTAGE = re.compile(r"\d+(?:[.,]\d+)?\s?%")
_GRAND_NOMBRE = re.compile(r"\b\d{4,}\b")


def check_cpm20_pourcentages_grands_nombres(doc: FalcDocument, rule: Rule) -> RuleResult:
    matches = _POURCENTAGE.findall(doc.texte) + _GRAND_NOMBRE.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} pourcentage(s)/grand(s) nombre(s) non explicité(s).",
            extraits=tuple(matches[:5]),
        )
    return _result(rule, conforme=True, details="Aucun pourcentage ni grand nombre détecté.")


# --------------------------------------------------------------------------
# CPM21 — caractères spéciaux
# --------------------------------------------------------------------------

# NB : '?' volontairement exclu — c'est une ponctuation standard en français,
# largement utilisée dans le style interrogatif propre au FALC ; l'inclure
# produirait trop de faux positifs.
_CARACTERES_SPECIAUX = re.compile(r"[&<>#@]")


def check_cpm21_caracteres_speciaux(doc: FalcDocument, rule: Rule) -> RuleResult:
    matches = _CARACTERES_SPECIAUX.findall(doc.texte)
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} caractère(s) spécial(spéciaux) détecté(s) : {', '.join(sorted(set(matches)))}.",
        )
    return _result(rule, conforme=True, details="Aucun caractère spécial détecté.")


# --------------------------------------------------------------------------
# MP7 — chiffres romains
# --------------------------------------------------------------------------

_CHIFFRE_ROMAIN = re.compile(r"\b(?=[MDCLXVI])M{0,4}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|I{2,3}|V?I?)\b")


def check_mp7_pas_chiffres_romains(doc: FalcDocument, rule: Rule) -> RuleResult:
    """Restreint aux séquences de 2 caractères romains ou plus pour limiter les
    faux positifs sur des mots/sigles d'une seule lettre ("I", "V", "X")."""
    matches = [m for m in _CHIFFRE_ROMAIN.findall(doc.texte) if len(m) >= 2]
    if matches:
        return _result(
            rule,
            conforme=False,
            details=f"{len(matches)} chiffre(s) romain(s) probable(s) détecté(s).",
            extraits=tuple(matches[:5]),
        )
    return _result(rule, conforme=True, details="Aucun chiffre romain détecté.")


# --------------------------------------------------------------------------
# MP8 — une phrase par ligne
# --------------------------------------------------------------------------


def check_mp8_une_phrase_par_ligne(doc: FalcDocument, rule: Rule) -> RuleResult:
    lignes = [l for l in doc.texte.split("\n") if l.strip()]
    fautives = [l for l in lignes if len(split_sentences(l)) > 1]
    if fautives:
        return _result(
            rule,
            conforme=False,
            details=f"{len(fautives)} ligne(s) contenant plus d'une phrase.",
            extraits=tuple(fautives[:3]),
        )
    return _result(rule, conforme=True, details="Une seule phrase par ligne.")


# --------------------------------------------------------------------------
# MP9 — pas de coupure de mots en fin de ligne
# --------------------------------------------------------------------------

_FIN_LIGNE_COUPEE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]-$")


def check_mp9_pas_de_cesure(doc: FalcDocument, rule: Rule) -> RuleResult:
    lignes = doc.texte.split("\n")
    fautives = [
        i
        for i, l in enumerate(lignes[:-1])
        if _FIN_LIGNE_COUPEE.search(l.rstrip())
        and lignes[i + 1].strip()
        and lignes[i + 1].strip()[0].islower()
    ]
    if fautives:
        return _result(
            rule, conforme=False, details=f"{len(fautives)} coupure(s) de mot en fin de ligne détectée(s)."
        )
    return _result(rule, conforme=True, details="Aucune coupure de mot en fin de ligne.")


TEXT_CHECKS: dict[str, Callable[[FalcDocument, Rule], RuleResult]] = {
    "CI9": check_ci9_profondeur_numerotation,
    "CI10": check_ci10_notes_bas_de_page,
    "CPM1": check_cpm1_phrases_courtes,
    "CPM8": check_cpm8_anglicismes,
    "CPM9": check_cpm9_mots_contractes,
    "CPM10": check_cpm10_adresse_directe,
    "CPM12": check_cpm12_phrases_positives,
    "CPM13": check_cpm13_voix_active,
    "CPM14": check_cpm14_ponctuation_simple,
    "CPM15": check_cpm15_puces_vs_virgules,
    "CPM16": check_cpm16_nombres_en_chiffres,
    "CPM17": check_cpm17_sigles_expliques,
    "CPM18": check_cpm18_pas_abreviations,
    "CPM19": check_cpm19_dates_en_lettres,
    "CPM20": check_cpm20_pourcentages_grands_nombres,
    "CPM21": check_cpm21_caracteres_speciaux,
    "MP7": check_mp7_pas_chiffres_romains,
    "MP8": check_mp8_une_phrase_par_ligne,
    "MP9": check_mp9_pas_de_cesure,
}
