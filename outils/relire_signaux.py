"""Page locale pour relire les 80 commentaires tirés au sort (règle R20).

    python outils/relire_signaux.py            ouvre http://127.0.0.1:8768
    python outils/relire_signaux.py --bilan    calcule le taux d'accord

Chaque réponse est enregistrée tout de suite dans donnees_reference/signaux_relus.json.
La page ne montre ni le nom du projet, ni l'année, ni ce qui s'est passé ensuite.
"""
import json
import sys
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
from classer_signaux import FICHES, TIRAGE, deja_lues  # noqa: E402
from signaux import AVIS, LIBELLES, bilan, normaliser  # noqa: E402

SORTIE, PORT = RACINE / "donnees_reference" / "signaux_relus.json", 8768
OUBLI = ("non", "oui", "doute")

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Relecture</title><style>
:root{color-scheme:light dark}body{font:17px/1.6 system-ui,sans-serif;margin:0;background:light-dark(#f5f6f8,#15181d);color:light-dark(#1c2430,#e6e9ee)}
main{max-width:820px;margin:auto;padding:20px}article{background:light-dark(#fff,#1e232b);border:1px solid light-dark(#d9dee6,#343b47);border-radius:10px;padding:18px;max-height:46vh;overflow:auto;white-space:pre-wrap}
mark{background:light-dark(#ffe08a,#6b5313);color:inherit}.q{margin:14px 0;padding:12px 0;border-top:1px solid light-dark(#d9dee6,#343b47)}.b{display:flex;gap:10px;margin-top:8px;flex-wrap:wrap}
button{font:inherit;color:inherit;background:light-dark(#fff,#1e232b);border:1px solid light-dark(#aab4c3,#4d586a);border-radius:8px;padding:8px 16px;cursor:pointer}
button.pris{background:light-dark(#dbe8ff,#23406f);border-color:#2f6fde}button:disabled{opacity:.45;cursor:default}progress{width:100%}.i{opacity:.75;font-size:14px}</style>
<main><div lang="fr" translate="no"><progress id="p"></progress><p id="n" role="status"></p>
<p class="i">Texte en anglais ? Clic droit sur la page → « Traduire en français ».</p></div>
<article id="t"></article><div id="q"></div><div class="b" lang="fr" translate="no"><button id="r">← Précédent</button><button id="s">Suivant →</button></div></main><script>
const C=__C__,R=__R__,$=i=>document.getElementById(i);let k=Math.max(0,C.findIndex((c,i)=>!fini(i)));
function fini(i){const r=R[C[i].id];return !!r&&r.avis.length==C[i].signaux.length&&r.avis.every(Boolean)&&!!r.oubli}
function el(t,v,c){const x=document.createElement(t);if(v)x.textContent=v;if(c)x.className=c;return x}
function question(titre,cit,choix,pris,cb){const d=el("div","","q"),h=el("div",titre);h.lang="fr";h.translate=false;d.append(h);if(cit)d.append(el("em","“"+cit+"”"));
const b=el("div","","b");b.lang="fr";b.translate=false;for(const[v,l]of choix){const x=el("button",l,pris===v?"pris":"");x.onclick=()=>cb(v);b.append(x)}d.append(b);$("q").append(d)}
function voir(){const c=C[k],r=R[c.id]||{avis:[],oubli:""},f=C.filter((_,i)=>fini(i)).length;$("p").max=C.length;$("p").value=f;
$("n").textContent=f==C.length?"Terminé : les "+f+" commentaires sont relus. Tu peux fermer la page.":"Commentaire "+(k+1)+" sur "+C.length+" · "+f+" relus"+(f&&f%20==0?" · bon moment pour une pause":"");
const t=$("t");t.replaceChildren();let z=[];for(const s of c.signaux){const i=c.texte.indexOf(s.citation);if(i>=0)z.push([i,i+s.citation.length])}z.sort((a,b)=>a[0]-b[0]);
let o=0;for(const[a,b]of z){if(a<o)continue;t.append(c.texte.slice(o,a),el("mark",c.texte.slice(a,b)));o=b}t.append(c.texte.slice(o));
$("q").replaceChildren();c.signaux.forEach((s,i)=>question("La phrase dit-elle bien : « "+s.libelle+" » ?",s.citation,[["juste","Oui"],["faux","Non"],["doute","Je ne sais pas"]],r.avis[i],v=>rep(i,v)));
question(c.signaux.length?"L'IA a-t-elle oublié un autre signe de retard ?":"L'IA n'a rien trouvé. A-t-elle oublié un signe de retard ?","",[["non","Non, rien d'oublié"],["oui","Oui, un oubli"],["doute","Je ne sais pas"]],r.oubli,v=>rep("oubli",v));
$("r").disabled=!k;$("s").disabled=k==C.length-1}
async function rep(q,v){const c=C[k],a=R[c.id]||{avis:[],oubli:""},r={avis:c.signaux.map((_,i)=>a.avis[i]||""),oubli:a.oubli};if(q==="oubli")r.oubli=v;else r.avis[q]=v;
const x=await fetch("/r",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({k,...r})}).catch(()=>0);
if(!x||!x.ok)return alert("Réponse NON enregistrée : la page est-elle toujours lancée ?");R[c.id]=r;if(fini(k)&&k<C.length-1&&q==="oubli"){k++;scrollTo(0,0)}voir()}
$("r").onclick=()=>{k--;voir()};$("s").onclick=()=>{k++;voir()};voir()</script></html>"""


def cartes() -> list[dict]:
    """Les commentaires du tirage que l'IA a déjà lus, dans l'ordre du tirage."""
    textes = {(f["projet_id"], f["edition"]): f["texte"] for f in json.loads(FICHES.read_text(encoding="utf-8"))}
    lues = deja_lues()
    tirage = [tuple(c) for c in json.loads(TIRAGE.read_text(encoding="utf-8"))["fiches"]]
    return [{"id": f"{p}|{e}", "texte": normaliser(textes[p, e]),
             "signaux": [{**s, "libelle": LIBELLES[s["type"]]} for s in lues[p, e]["signaux"]]} for p, e in tirage if (p, e) in lues]


def lire() -> dict:
    return json.loads(SORTIE.read_text(encoding="utf-8")) if SORTIE.exists() else {}


def main() -> None:
    if "--bilan" in sys.argv:
        return print(json.dumps(bilan(lire()), ensure_ascii=False, indent=1))
    liste, reponses = cartes(), lire()
    if not liste:
        raise SystemExit("L'IA n'a encore lu aucun des 80 commentaires.")

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            j = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")
            html = PAGE.replace("__R__", j(reponses)).replace("__C__", j(liste))
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode())

        def do_POST(self):
            # Refuse une requête venue d'un autre site ouvert dans le navigateur.
            if self.headers.get("Origin") != f"http://127.0.0.1:{PORT}":
                return self.send_error(403)
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            c = liste[d["k"]]
            if len(d["avis"]) != len(c["signaux"]) or not set(d["avis"]) <= {"", *AVIS} or d["oubli"] not in ("", *OUBLI):
                return self.send_error(400)
            reponses[c["id"]] = {"avis": d["avis"], "oubli": d["oubli"], "le": f"{datetime.now():%Y-%m-%dT%H:%M:%S}"}
            SORTIE.write_text(json.dumps(reponses, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            self.send_response(204)
            self.end_headers()

        def log_message(self, *_):
            pass

    serveur = HTTPServer(("127.0.0.1", PORT), Page)
    print(f"{len(liste)} commentaires prêts sur 80. Page ouverte : http://127.0.0.1:{PORT} (Ctrl+C pour arrêter)", flush=True)
    if "--sans-navigateur" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    serveur.serve_forever()


if __name__ == "__main__":
    main()
