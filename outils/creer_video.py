"""Étape 11 : fabrique la vidéo de présentation (image, voix de synthèse et sous-titres).

    python outils/creer_video.py            # la vidéo complète
    python outils/creer_video.py --images   # seulement une image par phrase, pour relire

Tout tourne sur le PC, sans service payant. Voix : Piper, fr_FR-siwis-medium (données SIWIS, CC-BY 4.0),
à placer dans models/voix. Les chiffres viennent des tables exportées par src/exporter_power_bi.py.
"""
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parent.parent
DONNEES = Path("C:/Users/Public/projet-clair")
VOIX = RACINE / "models" / "voix" / "fr_FR-siwis-medium.onnx"
SORTIE = RACINE / "docs" / "video" / "projet-clair.mp4"
TRAVAIL = RACINE / "data" / "interim" / "video"
L, H, IPS = 1920, 1080, 25
FOND, BLEU, ORANGE, GRIS, NOIR, BLANC = "#F1F4F9", "#1F4E79", "#E07B39", "#64748B", "#1E293B", "#FFFFFF"
NUIT = "#0F2A44"

# (scène, texte affiché, texte lu s'il est différent)
PHRASES = [
    ("courbe0", "En 2013, le gouvernement britannique promet un nouveau réseau radio pour ses services d'urgence.", None),
    ("courbe1", "Fin prévue : décembre 2020. Les sept premiers rapports répètent la même date.", None),
    ("courbe2", "Puis elle glisse. Aujourd'hui, on annonce fin 2030 : presque dix ans de plus.", None),
    ("question", "Un seul rapport ne montre pas cette dérive. Projet Clair met bout à bout quatorze ans de rapports officiels.", None),
    ("chaine", "Databricks nettoie les fichiers en trois couches et retire le nom des responsables. Power BI montre le résultat.",
     "Data briks nettoie les fichiers en trois couches et retire le nom des responsables. Paoueur Bi Aïe montre le résultat."),
    ("portefeuille", "En 2026, 49 projets sur 138 ont reculé d'au moins six mois. C'est plus d'un sur trois.", None),
    ("verifier0", "Et le rapport officiel se contredit. Pour le drone Protector, la date publiée est juin 2030.", None),
    ("verifier1", "Mais le commentaire dit : inchangée, juin 2026. Douze projets sont dans ce cas.", None),
    ("verifier2", "On ne sait pas quelle date est juste. C'est la question à poser au chef de projet.", None),
    ("fiche", "Pour chaque projet, une fourchette est calculée d'après les projets semblables. Au test final, elle était juste huit fois sur dix.", None),
    ("radar", "La liste des projets à risque, elle, a raté sa cible : douze retards trouvés sur quarante. Pas mieux que la note officielle, et c'est écrit.", None),
    ("fin", "Projet Clair : des données publiques, des calculs vérifiés, et des limites dites clairement.", None),
]
PAUSE = 0.35


@lru_cache(None)
def police(taille: int, gras: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(f"C:/Windows/Fonts/{'seguisb' if gras else 'segoeui'}.ttf", taille)


def doux(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def texte(d, xy, t, taille, couleur=NOIR, gras=False, ancre="la"):
    d.text(xy, t, font=police(taille, gras), fill=couleur, anchor=ancre)


def lignes(t: str, taille: int, largeur: int, gras=False) -> list[str]:
    sortie = [""]
    for mot in t.split(" "):
        essai = f"{sortie[-1]} {mot}".strip()
        if police(taille, gras).getlength(essai) > largeur and sortie[-1] and mot not in (":", "?", "!"):
            sortie.append(mot)
        else:
            sortie[-1] = essai
    return sortie


def paragraphe(d, xy, t, taille, largeur, couleur=NOIR, gras=False, ancre="la"):
    for i, l in enumerate(lignes(t, taille, largeur, gras)):
        texte(d, (xy[0], xy[1] + i * int(taille * 1.35)), l, taille, couleur, gras, ancre)


def carte(d, boite, fond=BLANC, bord="#DCE3EC", epais=2):
    d.rounded_rectangle(boite, 18, fill=fond, outline=bord, width=epais)


def charger() -> dict:
    p, n = pd.read_parquet(DONNEES / "promesse.parquet"), pd.read_parquet(DONNEES / "projet.parquet")
    radio = p[p.projet_id == n.loc[n.projet.str.upper() == "EMERGENCY SERVICES MOBILE COMMUNICATIONS", "projet_id"].item()].sort_values("edition")
    drone = p[(p.projet_id == n.loc[n.projet.str.upper() == "PROTECTOR", "projet_id"].item()) & (p.edition == 2026)].iloc[0]
    a, preuve = p[p.edition == 2026], pd.read_parquet(DONNEES / "preuve.parquet")
    # La vidéo dit ces chiffres : si les données changent, on s'arrête ici.
    assert len(radio) == 14 and (radio.fin_annee.head(7) == 2020.92).all() and radio.fin_annee.iloc[-1] == 2030.83
    assert (a.ecart_mois.count(), a.retard_important.sum(), a.contradiction.sum()) == (138, 49, 12)
    assert str(drone.date_fin) == "2030-06-30" and "remained the same at 30/06/2026" in drone.commentaire_planning
    assert preuve[preuve.methode == "Radar"].retards_trouves.sum() == 12
    return {"radio": list(zip(radio.edition.astype(int), radio.fin_annee.astype(float)))}


def courbe(d, donnees, avance: float):
    """Dessine la courbe jusqu'au point numéro `avance` (0 à 13)."""
    texte(d, (110, 60), "Réseau radio des services d'urgence britanniques", 50, BLEU, True)
    texte(d, (110, 128), "Date de fin promise dans chaque rapport annuel", 32, GRIS)
    carte(d, (90, 195, 1830, 890))
    X = lambda a: 230 + (a - 2013) * 1330 / 13
    Y = lambda v: 800 - (v - 2020) * 510 / 11
    for v in range(2020, 2032, 2):
        d.line((210, Y(v), 1600, Y(v)), fill="#E6EBF2", width=2)
        texte(d, (190, Y(v)), str(v), 26, GRIS, ancre="rm")
    for a in range(2013, 2027):
        texte(d, (X(a), 835), str(a), 24, GRIS, ancre="mm")
    pts = donnees["radio"]
    n = int(avance)
    trace = [(X(a), Y(v)) for a, v in pts[:n + 1]]
    if n < 13:
        (x0, y0), (x1, y1) = (X(pts[n][0]), Y(pts[n][1])), (X(pts[n + 1][0]), Y(pts[n + 1][1]))
        r = avance - n
        trace.append((x0 + (x1 - x0) * r, y0 + (y1 - y0) * r))
    if len(trace) > 1:
        d.line(trace, fill=BLEU, width=9, joint="curve")
    for i, (a, v) in enumerate(pts[:n + 1]):
        d.ellipse((X(a) - 11, Y(v) - 11, X(a) + 11, Y(v) + 11), fill=ORANGE if v > 2021 else BLEU)
    x, y = trace[-1]
    fin = pts[min(n, 13)][1]
    texte(d, (x + 24, y - 12), str(int(fin)), 58, ORANGE if fin > 2021 else BLEU, True, "ls")
    if avance >= 13:
        texte(d, (X(2013), Y(2030.83) + 20), "+ 9,9 ans", 92, ORANGE, True, "lm")


@lru_cache(None)
def capture(nom: str) -> Image.Image:
    im = Image.open(RACINE / "docs" / "images" / f"{nom}.png").convert("RGB")
    if nom == "a_verifier":   # bouton « ... » de Power BI, affiché sous la souris pendant la capture
        ImageDraw.Draw(im).rectangle((893, 46, 925, 77), fill=im.getpixel((800, 52)))
    return im.resize((1340, round(1340 * im.height / im.width)), Image.LANCZOS)


def ecran(im, d, titre, nom, zone, force, grand, dessous, couleur=BLEU):
    """Une page du rapport à gauche, un cadre orange sur la zone utile, le chiffre clé à droite."""
    texte(d, (60, 42), titre, 46, BLEU, True)
    c, k = capture(nom), 1340 / 1166
    x0, y0 = 60, 130
    im.paste(c, (x0, y0))
    d.rectangle((x0 - 2, y0 - 2, x0 + c.width + 1, y0 + c.height + 1), outline="#C9D3E0", width=2)
    if force > 0:
        z = [x0 + zone[0] * k, y0 + zone[1] * k, x0 + zone[2] * k, y0 + zone[3] * k]
        e = 14 * (1 - force)
        d.rounded_rectangle((z[0] - e, z[1] - e, z[2] + e, z[3] + e), 10, outline=ORANGE, width=6)
        carte(d, (1430, 260, 1870, 740))
        texte(d, (1650, 390), grand, 92 if len(grand) < 9 else 72, couleur, True, "mm")
        paragraphe(d, (1650, 480), dessous, 34, 390, NOIR, ancre="ma")


def scene(nom: str, r: float, t: float, donnees: dict) -> Image.Image:
    """r : avancement de la phrase, de 0 à 1. t : secondes depuis son début."""
    im = Image.new("RGB", (L, H), FOND)
    d = ImageDraw.Draw(im)
    f = doux((t - 0.5) / 0.5)
    if nom == "courbe0":
        courbe(d, donnees, 0)
    elif nom == "courbe1":
        courbe(d, donnees, 6 * doux((r - 0.25) / 0.7))
    elif nom == "courbe2":
        courbe(d, donnees, 6 + 7 * doux(r / 0.75))
    elif nom == "question":
        im.paste(NUIT, (0, 0, L, H))
        texte(d, (960, 170), "Projet Clair", 110, BLANC, True, "mm")
        texte(d, (960, 270), "le radar des grands projets", 48, "#B8CCE0", ancre="mm")
        for i in range(14):
            a = doux((r * 1.25 - i * 0.055) / 0.12)
            if a:
                x, y = 135 + i * 120, 470 + (1 - a) * 60
                carte(d, (x, y, x + 100, y + 140), BLANC)
                for j in range(3):
                    d.line((x + 18, y + 75 + j * 18, x + 82, y + 75 + j * 18), fill="#C9D3E0", width=5)
                texte(d, (x + 50, y + 38), str(2013 + i), 30, BLEU, True, "mm")
        if r > 0.8:
            texte(d, (960, 740), "14 rapports officiels, 699 projets", 56, ORANGE, True, "mm")
    elif nom == "chaine":
        texte(d, (110, 70), "Des fichiers officiels au rapport", 50, BLEU, True)
        blocs = [("Fichiers officiels", "gov.uk, un format qui change selon les années", GRIS), ("Bronze", "Copie exacte, sans correction", "#A8683A"),
                 ("Silver", "Nettoyé, sans le nom des responsables", "#7B8794"), ("Gold", "Prêt à analyser", "#B8901F"), ("Power BI", "5 pages pour décider", BLEU)]
        for i, (titre, detail, coul) in enumerate(blocs):
            a = doux((r - i * 0.15) / 0.12)
            if a:
                x, y = 80 + i * 360, 370 + (1 - a) * 40
                carte(d, (x, y, x + 310, y + 290))
                d.rounded_rectangle((x, y, x + 310, y + 82), 18, fill=coul)
                texte(d, (x + 155, y + 41), titre, 32, BLANC, True, "mm")
                paragraphe(d, (x + 155, y + 110), detail, 30, 270, ancre="ma")
                if i:
                    d.polygon([(x - 38, y + 125), (x - 12, y + 145), (x - 38, y + 165)], fill=ORANGE)
        texte(d, (960, 285), "Databricks : PySpark et SQL", 34, GRIS, ancre="mm") if r > 0.2 else None
        d.line((440, 325, 1470, 325), fill="#C9D3E0", width=4) if r > 0.2 else None
    elif nom == "portefeuille":
        ecran(im, d, "Où sont les retards ?", "portefeuille", (15, 139, 574, 340), f, "36 %", "des projets ont reculé d'au moins 6 mois (49 sur 138)")
    elif nom.startswith("verifier"):
        etape = int(nom[-1])
        if etape == 2:
            ecran(im, d, "Le rapport officiel se contredit", "a_verifier", (15, 299, 1151, 604), f, "12", "projets où le texte contredit la date publiée", ORANGE)
        else:
            texte(d, (110, 60), "Drone Protector, rapport officiel 2026", 50, BLEU, True)
            texte(d, (110, 128), "Deux informations du même fichier, sur la même ligne", 32, GRIS)
            if etape or f > 0:
                carte(d, (130, 250, 930, 800))
                texte(d, (530, 330), "La date publiée", 40, GRIS, ancre="mm")
                texte(d, (530, 520), "juin 2030", 120, BLEU, True, "mm")
            if etape and f > 0:
                carte(d, (990, 250, 1790, 800), "#FFF6EF", ORANGE, 5)
                texte(d, (1390, 330), "Le commentaire", 40, GRIS, ancre="mm")
                texte(d, (1390, 520), "juin 2026", 120, ORANGE, True, "mm")
                texte(d, (1390, 680), "« remained the same at 30/06/2026 »", 34, NOIR, ancre="mm")
                texte(d, (1390, 730), "(inchangée)", 30, GRIS, ancre="mm")
    elif nom == "fiche":
        ecran(im, d, "Jusqu'où la date peut-elle reculer ?", "fiche_projet", (15, 139, 1151, 364), f, "80 %", "des fourchettes étaient justes au test final (502 sur 630)")
    elif nom == "radar":
        ecran(im, d, "La liste à regarder en premier", "radar", (15, 407, 683, 604), f, "12 sur 40", "Cible : 24. Note officielle : 12,8. Au hasard : 8,9.", ORANGE)
    else:
        im.paste(NUIT, (0, 0, L, H))
        texte(d, (960, 250), "Projet Clair", 120, BLANC, True, "mm")
        texte(d, (960, 355), "le radar des grands projets", 50, "#B8CCE0", ancre="mm")
        texte(d, (960, 520), "Databricks  ·  PySpark  ·  SQL  ·  Python  ·  Power BI", 42, ORANGE, True, "mm")
        for i, l in enumerate(["Projet personnel, sans lien officiel avec Framatome ni avec le gouvernement britannique.",
                               "Source : rapports annuels GMPP, gov.uk, Open Government Licence v3.0.",
                               "Voix de synthèse : Piper, voix SIWIS (CC-BY 4.0)."]):
            texte(d, (960, 660 + i * 50), l, 30, "#B8CCE0", ancre="mm")
    return im


def sous_titre(im: Image.Image, t: str) -> None:
    d = ImageDraw.Draw(im)
    ls = lignes(t, 38, 1560, True)
    haut = 1056 - len(ls) * 52 - 20
    large = max(police(38, True).getlength(l) for l in ls) / 2 + 34
    d.rounded_rectangle((960 - large, haut, 960 + large, 1056), 14, fill="#0B1B2B")
    for i, l in enumerate(ls):
        texte(d, (960, haut + 36 + i * 52), l, 38, BLANC, True, "mm")


def parler() -> list[float]:
    """Une piste son complète, et la durée de chaque phrase."""
    from piper_tts import PiperVoice, SynthesisConfig
    voix = PiperVoice.load(str(VOIX))
    morceaux, durees = [], []
    for _, affiche, lu in PHRASES:
        parts = list(voix.synthesize(lu or affiche, SynthesisConfig(length_scale=1.0)))
        taux = parts[0].sample_rate
        son = np.concatenate([x for p in parts for x in (p.audio_int16_array, np.zeros(int(0.18 * taux), np.int16))])
        n = int(np.ceil((len(son) / taux + PAUSE) * IPS))          # nombre entier d'images : le son reste calé
        morceaux.append(np.pad(son, (0, n * taux // IPS - len(son))))
        durees.append(n / IPS)
    with wave.open(str(TRAVAIL / "voix.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(taux)
        w.writeframes(np.concatenate(morceaux).tobytes())
    return durees


def main() -> None:
    TRAVAIL.mkdir(parents=True, exist_ok=True)
    donnees = charger()
    if "--images" in sys.argv:
        for i, (nom, t, _) in enumerate(PHRASES):
            im = scene(nom, 1, 9, donnees)
            sous_titre(im, t)
            im.resize((960, 540), Image.LANCZOS).save(TRAVAIL / f"{i:02}_{nom}.png")
        return
    durees = parler()
    print("durée :", round(sum(durees), 1), "s", durees)
    if "--voix" in sys.argv:
        return
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS),
                           "-i", "-", "-i", str(TRAVAIL / "voix.wav"), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", "-c:v", "libx264", "-threads", "4", "-preset", "veryfast",
                           "-tune", "stillimage", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(SORTIE)],
                          stdin=subprocess.PIPE)
    for (nom, t, _), duree in zip(PHRASES, durees):
        n, octets = round(duree * IPS), b""
        for k in range(n):
            im = scene(nom, min(k / IPS / (duree - PAUSE), 1), k / IPS, donnees) if nom.startswith(("courbe", "question", "chaine")) or k <= 26 else None
            if im is not None:
                sous_titre(im, t)
                octets = im.tobytes()
            ff.stdin.write(octets)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg a échoué")
    print(SORTIE.name, round(SORTIE.stat().st_size / 1e6, 1), "Mo")


if __name__ == "__main__":
    main()
