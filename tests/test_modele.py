from modele import BLOCS, apprendre, estimer, rang_relatif, risques
from test_radar import exemple


def complet(fiches):
    return [{**f, "ministere": "DfT", "texte": "Delay to approval", "annees_restantes": 3.0, "annees_depuis_debut": 2.0,
             "budget_annee_m": 5.0, "cout_total_m": None} for f in fiches]


def test_le_futur_ne_change_pas_le_modele():
    toutes = complet(exemple())
    passe = [f for f in toutes if f["edition"] <= 2019]
    truque = passe + [{**f, "retard_important": True, "ecart_mois": 99.0, "ministere": "X", "texte": "", "categorie": "autre", "budget_annee_m": 1e6}
                      for f in toutes if f["edition"] > 2019]
    assert risques(passe, 2019, BLOCS)[0] == risques(truque, 2019, BLOCS)[0]


def test_la_regression_apprend_le_bon_sens():
    modele = apprendre([{"note": 1.0}] * 40 + [{"note": 0.0}] * 40, [True] * 30 + [False] * 10 + [True] * 10 + [False] * 30)
    assert 0.5 < estimer(modele, {"note": 1.0}) < 0.75 and estimer(modele, {"note": 0.0}) < 0.5


def test_rang_relatif():
    assert rang_relatif({"a": 1, "b": 5, "c": 9, "d": None}) == {"a": 0, "b": 0.5, "c": 1, "d": 0.5}
