"""Chaque test correspond à un piège réellement trouvé dans les fichiers officiels."""
import pandas as pd
import pytest

from faisabilite import dates_americaines, lire_date, lire_note, rapprocher


@pytest.mark.parametrize("texte, attendu", [
    ("2040-12-31", "2040-12-31"),
    ("2030-03-31 00:00:00", "2030-03-31"),
    ("05/04/2030", "2030-04-05"),  # ordre britannique : 5 avril
    ("Low: 01/01/2030, Mid: 30/06/2031, High: 31/12/2032", "2031-06-30"),
])
def test_dates_lues(texte, attendu):
    assert lire_date(texte) == pd.Timestamp(attendu)


@pytest.mark.parametrize("texte", [
    "", "TBD", "Reset", "Exempt under Section 43 of the Freedom of Information Act",
    "Low: 31/03/2032, High: 31/12/2031",  # pas de date centrale : on ne l'invente pas
])
def test_dates_absentes(texte):
    assert pd.isna(lire_date(texte))


def test_fichier_a_l_americaine():
    assert dates_americaines(["03/04/2015", "12/31/2015"])
    assert not dates_americaines(["03/04/2015", "31/12/2015"])
    assert lire_date("03/04/2015", americain=True) == pd.Timestamp("2015-03-04")


@pytest.mark.parametrize("texte, attendu", [
    ("Amber/red", "amber/red"), ("AMBER", "amber"), ("NA", "absente"),
    ("Section 43 - Commercial interests", "exempt"),
])
def test_notes(texte, attendu):
    assert lire_note(texte) == attendu


def _table(lignes, debut):
    return pd.DataFrame(lignes, columns=["id", "cle_nom"], index=range(debut, debut + len(lignes)))


def test_rapprochement_identifiant_avant_nom():
    avant = _table([("A1", "ancien nom"), ("", "smart meters implementation")], 0)
    apres = _table([("", "smart metering implementation"), ("A1", "nouveau nom")], 10)
    paires = {(i, j): m for i, j, m in rapprocher(avant, apres).itertuples(index=False)}
    assert paires == {(0, 11): "identifiant", (1, 10): "nom proche"}


def test_deux_identifiants_differents_ne_sont_pas_rapproches_par_ressemblance():
    assert rapprocher(_table([("A1", "school building 1")], 0), _table([("A2", "school building 2")], 10)).empty
