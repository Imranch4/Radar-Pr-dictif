from comparer_signaux import SANS, aident, en_indices, scores
from radar import FACTEURS, RETENUE, prevoir
from test_radar import exemple


def lectures(fiches):
    return {(f["projet_id"], f["edition"]): en_indices("inquiet" if f["retard_important"] else "rassurant", 2 if f["retard_important"] else 0, False) for f in fiches}


def test_sans_signaux_le_radar_ne_change_pas():
    fiches = exemple()
    attendu = {p["projet_id"]: round(p["risque"], 9) for p in prevoir(fiches, 2019, FACTEURS[RETENUE])}
    assert {p: round(r, 9) for p, r in scores(fiches, lectures(fiches), 2019, ()).items()} == attendu


def test_les_lectures_et_les_fiches_du_futur_ne_changent_rien():
    fiches = exemple()
    lu = lectures(fiches)
    passe = [f for f in fiches if f["edition"] <= 2019]
    truque = {c: v if c[1] <= 2019 else en_indices("inquiet", 3, True) for c, v in lu.items()}
    futur = passe + [{**f, "retard_important": True} for f in fiches if f["edition"] > 2019]
    assert scores(passe, lu, 2019, ("signaux", "annonce", "ton")) == scores(futur, truque, 2019, ("signaux", "annonce", "ton"))


def test_un_signal_lie_aux_retards_augmente_le_risque():
    # Chaque projet qui aura un retard dans l'édition suivante reçoit un ton inquiet : le risque doit monter.
    fiches = exemple()
    suite = {(f["projet_id"], f["edition"] - 1): f["retard_important"] for f in fiches}
    lu = {(f["projet_id"], f["edition"]): en_indices("inquiet" if suite.get((f["projet_id"], f["edition"])) else "rassurant", 0, False) for f in fiches}
    avant, apres = scores(fiches, lu, 2019, ()), scores(fiches, lu, 2019, ("ton",))
    assert all((apres[p] > avant[p]) == (lu[p, 2019]["ton"] == "inquiet") for p in avant)


def test_regle_de_choix():
    base = [{"classement": 0.6, "trouves": 3}] * 6
    mesures = {SANS: base, "bonne": [{"classement": 0.65, "trouves": 3}] * 6, "moins de retards": [{"classement": 0.65, "trouves": 2}] * 6,
               "gain trop petit": [{"classement": 0.61, "trouves": 3}] * 6,
               "une seule édition": [{"classement": 0.9, "trouves": 3}] + [{"classement": 0.6, "trouves": 3}] * 5}
    assert aident(mesures) == ["bonne"]


def test_categories():
    assert en_indices(None, 3, True) == {"signaux": "2 ou 3", "annonce": "oui", "ton": "inconnu"}
    assert en_indices("prudent", 1, False)["signaux"] == "1"
