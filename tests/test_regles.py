from datetime import date

import pytest

import regles as r


@pytest.mark.parametrize("libelle, champ", [
    ("GMPP ID", "id_officiel"), ("Major Projects ID", "id_officiel"),
    ("Financial Year Baseline (£m, Presented in 2024/25 Real Prices)", "budget_annee"),
    ("Financial Year Forecast (£m)", "prevision_annee"),
    ("Financial Year Variance (%)", "ecart_annee_pct"),
    ("In Year Variance Narrative", "commentaire_budget"),
    ("Whole Life Cost (£m)", "cout_total"), ("Costs Narrative", "commentaire_cout"),
    ("Benefits (£m)", "benefices"), ("Benefits Narrative", "commentaire_benefices"),
    ("Departmental Commentary on Delivery Confidence Assessment Rating", "commentaire_note"),
    ("Schedule Narrative", "commentaire_planning"),
    ("Senior Responsible Owner (SRO) Name", "responsable"),
    ("SRO Delivery Confidence Assessment", "note_ministere"),
    ("Does the project have an evaluation plan? (self reported)", "evaluation"),
    # Éditions anciennes
    ("Project - End Date (Latest approved end date)", "date_fin"),
    ("Departmental narrative on schedule, including any deviation from planned schedule", "commentaire_planning"),
    ("Departmental narrative on budgeted whole life costs", "commentaire_cout"),
    ("TOTAL Baseline Whole Life Costs (£m) (including Non-Government Costs)", "cout_total"),
])
def test_libelles(libelle, champ):
    assert r.nom_colonne(libelle) == champ


def test_dates():
    assert r.lire_date("05/04/2030") == (date(2030, 4, 5), None, None, None)
    assert r.lire_date("04/05/2030", americain=True)[0] == date(2030, 4, 5)
    assert r.lire_date("2030-03-31 00:00:00")[0] == date(2030, 3, 31)
    assert r.lire_date("Low: 01/01/2030, Mid: 30/06/2031, High: 31/12/2032") == (
        date(2031, 6, 30), date(2030, 1, 1), date(2032, 12, 31), None)
    assert r.lire_date("Mid: 30/06/2031, High: 31/12/2032")[:2] == (date(2031, 6, 30), None)


@pytest.mark.parametrize("texte, raison", [
    ("", "vide"), ("Section 43 - Commercial interests", "exempté"),
    ("Exempt under Section 43 – Commercial interests\u200b", "exempté"),
    ("The GMPP project is still at the planning stage (Pre-SOC or equivalent)", "projet en préparation"),
    ("Low: 31/03/2032, High: 31/12/2031", "fourchette sans date centrale"),
    ("No", "non fourni"), ("bientôt", "illisible"),
])
def test_date_absente_avec_sa_raison(texte, raison):
    assert r.lire_date(texte)[0] is None
    assert r.lire_date(texte)[3] == raison


def test_montants():
    assert r.lire_montant("1,234.50") == (1234.5, None, None, None)
    assert r.lire_montant("-12.5%")[0] == -12.5
    assert r.lire_montant("0")[0] == 0.0
    assert r.lire_montant("Low: 1.0, Mid: 2,000.5, High: 3000") == (2000.5, 1.0, 3000.0, None)
    assert r.lire_montant("Section 43 - Commercial interests") == (None, None, None, "exempté")
    assert r.lire_montant("12,5")[3] == "illisible"  # ni 12,5 ni 125 : on ne devine pas


def test_notes():
    assert r.lire_note("Amber/red") == ("ambre/rouge", None)
    assert r.lire_note("") == (None, "vide")
    assert r.note_retenue("rouge", "vert") == ("rouge", "autorité centrale")
    assert r.note_retenue(None, "vert") == ("vert", "responsable du projet")


def test_categories():
    assert r.lire_categorie("ICT") == r.lire_categorie("Information and Communications Technology (ICT)")
    assert r.lire_categorie("Government Transformation and Service Delivery") == "Transformation et services publics"
    assert r.lire_categorie("Infrastructure and Construction") == "Infrastructure et construction"
    assert r.lire_categorie("Military Capability") == "Capacité militaire"
    assert r.lire_categorie("") == "inconnue"


def test_nom_du_responsable_masque_dans_le_texte():
    noms = r.noms_responsables(["Jane  Example (interim)", "John Sample and Ann Other", "Exempt under Section 40", ""])
    assert set(noms) == {"Jane Example", "John Sample", "Ann Other"}
    # Le nom peut être celui du responsable d'un autre projet.
    assert r.masquer("Led by JANE EXAMPLE, then John Sample.", noms) == f"Led by {r.MASQUE}, then {r.MASQUE}."
    assert r.masquer("No name here", noms) == "No name here"


def test_cles_et_releves():
    assert r.cle_projet(" dft_0001_1112-q1 ", "A") == "DFT_0001_1112-Q1"
    assert r.cle_projet("", "Children's Homes") == "SANS-ID_CHILDREN-S-HOMES"
    assert r.date_releve(2020) == date(2019, 9, 30)
    assert r.date_releve(2021) == date(2021, 3, 31)


def test_lecture_csv_garde_le_texte_d_origine():
    cellules, encodage = r.lire_csv('a,"b  \nc"\n'.encode())
    assert cellules == [["a", "b  \nc"]] and encodage == "utf-8"
    assert r.lire_csv("£".encode("cp1252"))[1] == "cp1252"


def test_base_de_prix():
    assert r.base_prix("Whole Life Cost (£m, Presented in 2024/25 Real Prices)") == "prix réels 2024/25"
    assert r.base_prix("Whole Life Cost (£m)") == "non précisée"


@pytest.mark.parametrize("texte, attendu", [
    ("£1.37m", 1.37), ("-£2.60m", -2.6), ("œ2,302.50", 2302.5), ("ÿœ9941.96", 9941.96),
    ("$13.40", 13.4), (" £-   ", 0.0), ("0.00%", 0.0),
])
def test_montants_des_editions_anciennes(texte, attendu):
    assert r.lire_montant(texte) == (attendu, None, None, None)


@pytest.mark.parametrize("texte, raison", [
    ("19,853,558", "unité douteuse"), ("£20,494,997 (as of 14th January 2013)", "unité douteuse"),
    ("Data not provided by department", "non fourni"), ("-", "non fourni"),
    ("Budget variance less than 5%.", "pas de valeur exacte"), ("Inf", "pas de valeur exacte"),
])
def test_montants_absents(texte, raison):
    assert r.lire_montant(texte) == (None, None, None, raison)


def test_noms_simplifies():
    assert r.nom_simple("The A66 Project") == r.nom_simple("a66")
    assert r.nom_simple("School Building Programme (1)") != r.nom_simple("School Building Programme (2)")


def test_fichier_range_dans_la_mauvaise_edition():
    assert not r.bonne_edition(["Project name", "2014/2015 Budget (£million)"], 2014)
    assert r.bonne_edition(["Project name", "2014/2015 Budget (£million)"], 2015)
    assert not r.bonne_edition(["2018/19 TOTAL Baseline £m"], 2020)
    assert r.bonne_edition(["Financial Year Baseline (£m)"], 2021)  # aucune année écrite
