import pytest

from signaux import verifier

TEXTE = "The schedule remains  challenging, and the supplier’s contract is not signed."


def reponse(*signaux, n=1, ton="prudent"):
    return {"fiches": [{"n": n, "ton": ton, "signaux": [{"type": t, "citation": c} for t, c in signaux]}]}


def test_citation_exacte_gardee():
    fiches, rejets = verifier(reponse(("planning_serre", "The schedule remains challenging"),
                                      ("difficulte", "the supplier's contract is not signed")), [TEXTE])
    assert len(fiches[0]["signaux"]) == 2 and not rejets


@pytest.mark.parametrize("type_, citation, raison", [
    ("planning_serre", "The schedule is very challenging", "citation introuvable"),
    ("planning_serre", "schedule remains ... not signed", "citation introuvable"),
    ("planning_serre", "challenging", "citation trop courte"),
    ("invente", "The schedule remains challenging", "type inconnu"),
])
def test_signal_rejete(type_, citation, raison):
    fiches, rejets = verifier(reponse((type_, citation)), [TEXTE])
    assert fiches[0]["signaux"] == [] and rejets[0]["raison"] == raison


def test_repetition_et_ton_inconnu():
    fiches, rejets = verifier(reponse(*[("planning_serre", "The schedule remains challenging")] * 2, ton="joyeux"), [TEXTE])
    assert len(fiches[0]["signaux"]) == 1 and rejets[0]["raison"] == "citation répétée" and fiches[0]["ton"] is None


def test_une_fiche_oubliee_fait_refuser_le_lot():
    with pytest.raises(ValueError):
        verifier(reponse(), [TEXTE, TEXTE])
