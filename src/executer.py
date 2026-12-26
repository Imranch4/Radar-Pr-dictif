"""Dépose les fichiers et le code dans Databricks, puis lance les notebooks.

Usage : python src/executer.py 2025 2026
        python src/executer.py --sans-depot   (relance seulement les calculs)
        python src/executer.py --sans-depot --depuis 05_signaux   (range les signaux lus par l'IA)
        python src/executer.py --sans-depot --depuis 06_radar     (calcule le radar)
"""
import argparse
import io
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

from databricks.sdk.service.jobs import NotebookTask, SubmitTask, TaskDependency
from databricks.sdk.service.workspace import ImportFormat, Language

from connexion import RACINE, client, sql

VOLUME = "/Volumes/workspace/bronze/fichiers"
NOTEBOOKS = ["01_bronze", "02_silver", "03_gold", "04_qualite"]
SIGNAUX, RADAR = "05_signaux", "06_radar"  # lancés à part, avec --depuis
MODULES = ["src/regles.py", "src/suivi.py", "src/dictionnaire.py", "src/signaux.py", "src/radar.py", "donnees_reference/noms_relus.csv"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("editions", nargs="*", type=int)
    parser.add_argument("--sans-depot", action="store_true")
    parser.add_argument("--depuis", choices=[*NOTEBOOKS, SIGNAUX, RADAR], default=NOTEBOOKS[0], help="ne relance qu'à partir de ce notebook")
    args = parser.parse_args()
    w = client()

    if not args.sans_depot:
        for couche in ("bronze", "silver", "gold"):
            sql(w, f"CREATE SCHEMA IF NOT EXISTS workspace.{couche}")
        sql(w, "CREATE VOLUME IF NOT EXISTS workspace.bronze.fichiers")

        def deposer(chemin: Path) -> None:
            w.files.upload(f"{VOLUME}/{chemin.parent.name}/{chemin.name}", io.BytesIO(chemin.read_bytes()), overwrite=True)

        chemins = [c for e in args.editions for c in sorted((RACINE / "data" / "raw" / str(e)).glob("*.csv"))]
        with ThreadPoolExecutor(4) as equipe:
            list(equipe.map(deposer, chemins))
        print(f"{len(chemins)} fichiers déposés")

    dossier = f"/Workspace/Users/{w.current_user.me().user_name}/projet-clair"
    w.workspace.mkdirs(dossier)
    for module in map(RACINE.joinpath, MODULES):
        if module.exists():
            w.workspace.upload(f"{dossier}/{module.name}", module.read_bytes(), format=ImportFormat.RAW, overwrite=True)
    if args.depuis == SIGNAUX:
        chemin = RACINE / "data" / "interim" / "signaux.jsonl"
        w.files.upload(f"{VOLUME}/signaux/{chemin.name}", io.BytesIO(chemin.read_bytes()), overwrite=True)
    a_lancer = [args.depuis] if args.depuis in (SIGNAUX, RADAR) else NOTEBOOKS[NOTEBOOKS.index(args.depuis):]
    for nom in a_lancer:
        w.workspace.upload(f"{dossier}/{nom}", (RACINE / "databricks" / f"{nom}.py").read_bytes(),
                           format=ImportFormat.SOURCE, language=Language.PYTHON, overwrite=True)

    debut = time.time()
    taches = [SubmitTask(task_key=nom, notebook_task=NotebookTask(notebook_path=f"{dossier}/{nom}"),
                         depends_on=[TaskDependency(a_lancer[i - 1])] if i else None)
              for i, nom in enumerate(a_lancer)]
    attente = w.jobs.submit(run_name="projet-clair", tasks=taches)
    try:
        attente.result(timeout=timedelta(minutes=9))
    except Exception as erreur:
        print("Échec :", str(erreur)[:200])
    for tache in sorted(w.jobs.get_run(attente.run_id).tasks, key=lambda t: t.start_time):
        sortie = w.jobs.get_run_output(tache.run_id)
        resultat = sortie.notebook_output.result if sortie.notebook_output else None
        print(tache.task_key, tache.state.result_state, resultat or sortie.error or "")
        if sortie.error_trace:
            print(re.sub(r"\x1b\[[\d;]*m", "", sortie.error_trace)[-800:])
    print(f"Durée : {time.time() - debut:.0f} s")


if __name__ == "__main__":
    main()
