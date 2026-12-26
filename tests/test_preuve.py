import importlib

from test_radar import fiche

final = importlib.import_module("test_final")


def test_bilan_et_retards_rates():
    fiches = [{**fiche(f"P{i:02}", e, None if e == 2016 else (i < 12 and e == 2019)), "nom": f"P{i:02}"} for i in range(40) for e in range(2016, 2020)]
    r = final.rapport(fiches, {("P00", 2018)}, (2018,))
    assert r["retards"] == 12 and r["principal"]["hasard"] == 3 and r["principal"]["note"] == 3
    assert r["retards_rates"] == 12 - r["principal"]["radar"]
    assert r["ecart_radar_note_95"][0] <= r["ecart_radar_note_95"][1]
