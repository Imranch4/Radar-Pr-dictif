import random

from radar import classement, decrire, groupe, prevoir, resultats, trouves


def fiche(projet, edition, retard=None, **k):
    return {"projet_id": projet, "edition": edition, "categorie": "ICT", "categorie_deduite": False, "tranche_restante": "2 à 5 ans", "note": "ambre",
            "eligible_radar": True, "retard_important": retard, "ecart_mois": None if retard is None else 12.0 if retard else 0.0,
            "depassement_annuel": None, **k}


def exemple():
    alea = random.Random(1)
    return [fiche(f"P{i}", e, None if e == 2016 else alea.random() < 0.3, note=alea.choice(["rouge", "vert"]))
            for i in range(60) for e in range(2016, 2024) if alea.random() < 0.9]


def test_le_futur_ne_change_pas_la_prevision():
    passe = [f for f in exemple() if f["edition"] <= 2019]
    truque = passe + [{**f, "retard_important": True, "ecart_mois": 99.0, "categorie": "autre"} for f in exemple() if f["edition"] > 2019]
    assert prevoir(passe, 2019, ("passe", "note", "budget")) == prevoir(truque, 2019, ("passe", "note", "budget"))


def test_categorie_apprise_plus_tard_reste_inconnue():
    f = [fiche("A", 2018, categorie="Militaire", categorie_deduite=True), fiche("A", 2019, False, categorie="Militaire")]
    assert decrire(f[:1])["A", 2018]["categorie"] == "inconnue"
    assert decrire(f)["A", 2018]["categorie"] == "Militaire"


def test_passage_de_18_mois_exclu_et_projet_disparu():
    issues = resultats([fiche("A", 2020), fiche("A", 2021, True), fiche("A", 2022, True), fiche("B", 2021)])
    assert ("A", 2020) not in issues and issues["A", 2021] == ("retard", 12.0) and issues["B", 2021] == ("non confirmé", None)


def test_groupe_elargi_sous_30_cas():
    cas = {"categorie": "ICT", "tranche": "court"}
    meme, autre = [{"categorie": "ICT", "tranche": "court"}] * 29, [{"categorie": "X", "tranche": "court"}] * 5
    assert groupe(cas, meme + autre) == (2, meme + autre)
    assert groupe(cas, meme + meme[:1] + autre)[0] == 1
    assert groupe(cas, meme)[0] == 3


def test_egalites_comptees_en_moyenne():
    assert trouves([3, 2, 2, 1], [True, True, False, True], k=2) == 1.5
    assert classement([1, 1], [True, False]) == 0.5 and classement([2, 1], [True, False]) == 1
