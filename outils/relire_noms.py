"""Page locale pour décider si deux noms désignent le même projet (règle R10).

Usage : python outils/relire_noms.py   (ouvre http://127.0.0.1:8767)
Chaque réponse est enregistrée tout de suite dans donnees_reference/noms_relus.csv.
"""
import csv
import json
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "donnees_reference"
COUPLES, SORTIE, PORT = DOSSIER / "noms_a_relire.json", DOSSIER / "noms_relus.csv", 8767
COLONNES = ["edition_avant", "nom_avant", "edition_apres", "nom_apres", "meme_projet", "raison", "decide_par", "decide_le"]

PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8"><title>Même projet ?</title><style>
:root{color-scheme:light dark}body{font:17px/1.5 system-ui,sans-serif;margin:0;background:light-dark(#f5f6f8,#15181d);color:light-dark(#1c2430,#e6e9ee)}
main{max-width:1100px;margin:auto;padding:20px}h1{font-size:22px}.duo{display:grid;grid-template-columns:1fr 1fr;gap:18px}
article{background:light-dark(#fff,#1e232b);border:1px solid light-dark(#d9dee6,#343b47);border-radius:10px;padding:18px}
h2{font-size:19px;margin:4px 0}.i{opacity:.75;font-size:14px}.b{display:flex;gap:10px;margin:18px 0;flex-wrap:wrap}
button{font:inherit;color:inherit;background:light-dark(#fff,#1e232b);border:1px solid light-dark(#aab4c3,#4d586a);border-radius:8px;padding:10px 18px;cursor:pointer}
button.pris{background:light-dark(#dbe8ff,#23406f);border-color:#2f6fde}progress{width:100%}@media(max-width:760px){.duo{grid-template-columns:1fr}}</style>
<main><h1>Est-ce le même projet ?</h1><progress id="p"></progress><p id="n"></p><div class="duo"><article id="a"></article><article id="z"></article></div>
<div class="b"><button data-r="oui">Oui, le même (O)</button><button data-r="non">Non, deux projets (N)</button><button data-r="doute">Je ne sais pas (D)</button>
<button id="r">← Précédent</button><button id="s">Suivant →</button></div>
<p class="i">Regarde le nom, la date de début et la description. En cas de doute, choisis « Je ne sais pas » : les deux projets resteront séparés.</p></main><script>
const C=__C__,R=__R__,$=i=>document.getElementById(i),id=c=>c.edition_avant+"|"+c.nom_avant+"|"+c.edition_apres+"|"+c.nom_apres;
let k=Math.max(0,C.findIndex(c=>!R[id(c)]));
function carte(e,c,q){e.replaceChildren();for(const[t,v,k]of[["p","Édition "+c["edition_"+q]+" · "+c["ministere_"+q],"i"],["h2",c["nom_"+q]],["p","Début : "+(c["debut_"+q]||"non indiqué"),"i"],["p",c["description_"+q]||"Pas de description"]]){const x=document.createElement(t);x.textContent=v;if(k)x.className=k;e.append(x)}}
function voir(){const c=C[k],f=C.filter(c=>R[id(c)]).length;carte($("a"),c,"avant");carte($("z"),c,"apres");$("p").max=C.length;$("p").value=f;
$("n").textContent=f==C.length?"Terminé : les "+f+" couples sont relus. Tu peux fermer la page.":"Couple "+(k+1)+" sur "+C.length+" · "+f+" relus";
document.querySelectorAll("[data-r]").forEach(b=>b.classList.toggle("pris",R[id(c)]===b.dataset.r))}
async function rep(r){const c=C[k];const x=await fetch("/r",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({k,r})}).catch(()=>0);
if(!x||!x.ok)return alert("Réponse NON enregistrée : la page est-elle toujours lancée ?");R[id(c)]=r;if(k<C.length-1)k++;voir()}
document.querySelectorAll("[data-r]").forEach(b=>b.onclick=()=>rep(b.dataset.r));$("r").onclick=()=>{if(k)k--;voir()};$("s").onclick=()=>{if(k<C.length-1)k++;voir()};
onkeydown=e=>{if(e.repeat)return;const r={o:"oui",n:"non",d:"doute"}[e.key.toLowerCase()];if(r)rep(r)};voir()</script>"""


def cle(c: dict) -> str:
    return "|".join(str(c[k]) for k in ("edition_avant", "nom_avant", "edition_apres", "nom_apres"))


def lire() -> dict:
    if not SORTIE.exists():
        return {}
    with SORTIE.open(encoding="utf-8-sig", newline="") as f:
        return {cle(l): l for l in csv.DictReader(f)}


def main() -> None:
    couples, reponses = json.loads(COUPLES.read_text(encoding="utf-8")), lire()

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            j = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")
            html = PAGE.replace("__C__", j(couples)).replace("__R__", j({k: v["meme_projet"] for k, v in reponses.items()}))
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode())

        def do_POST(self):
            # Refuse une requête venue d'un autre site ouvert dans le navigateur.
            if self.headers.get("Origin") != f"http://127.0.0.1:{PORT}":
                return self.send_error(403)
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if d["r"] not in ("oui", "non", "doute"):
                return self.send_error(400)
            c = couples[d["k"]]
            reponses[cle(c)] = {**{k: c[k] for k in COLONNES[:4]}, "meme_projet": d["r"], "raison": "", "decide_par": "relecture humaine",
                                "decide_le": datetime.now().isoformat(timespec="seconds")}
            with SORTIE.open("w", encoding="utf-8", newline="") as f:
                e = csv.DictWriter(f, COLONNES)
                e.writeheader()
                e.writerows(reponses.values())
            self.send_response(204)
            self.end_headers()

        def log_message(self, *_):
            pass

    serveur = HTTPServer(("127.0.0.1", PORT), Page)
    print(f"Page ouverte : http://127.0.0.1:{PORT} (Ctrl+C pour arrêter)", flush=True)
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    serveur.serve_forever()


if __name__ == "__main__":
    main()
