from suivi import suivre


def fiche(edition, cle, nom, officiel=""):
    return {"edition": edition, "cle_projet": cle, "nom": nom, "id_officiel": officiel}


def test_identifiant_malgre_un_changement_de_nom():
    r = suivre([fiche(2021, "A", "Ancien nom", "A"), fiche(2022, "A", "Nouveau nom", "A")])
    assert r[(2021, "A")] == ("A", "première apparition") and r[(2022, "A")] == ("A", "identifiant")


def test_nom_identique_puis_identifiant_donne_un_seul_projet():
    r = suivre([fiche(2019, "N", "The A66 Project"), fiche(2020, "X1", "A66", "X1"), fiche(2021, "X1", "Route", "X1")])
    assert {v[0] for v in r.values()} == {"X1"}


def test_nom_proche_seulement_si_valide():
    f = [fiche(2017, "N1", "Smart Meters"), fiche(2018, "N2", "Smart Metering")]
    assert len({v[0] for v in suivre(f).values()}) == 2
    r = suivre(f, {("smart meters", "smart metering")})
    assert len({v[0] for v in r.values()}) == 1 and r[(2018, "N2")][1] == "nom proche vérifié"


def test_deux_identifiants_differents_restent_deux_projets():
    f = [fiche(2021, "A", "Ecoles", "A"), fiche(2022, "B", "Ecoles", "B")]
    assert len({v[0] for v in suivre(f, {("ecoles", "ecoles")}).values()}) == 2


def test_un_projet_absent_une_annee_est_retrouve():
    r = suivre([fiche(2014, "N", "Hubs"), fiche(2015, "M", "Autre"), fiche(2016, "N", "Hubs")])
    assert r[(2014, "N")][0] == r[(2016, "N")][0]
