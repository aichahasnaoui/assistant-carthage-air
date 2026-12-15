"""Lot 5 : interface Streamlit de l'assistant Carthage Air.

Lancer avec :  uv run streamlit run app.py
"""
import html
import re
import sqlite3
from contextlib import closing

import pandas as pd
import streamlit as st

from agent import creer_agent, poser_question
import outils
import outils_actions
import journal
from outils import fixer_passager

DB_PATH = "data/carthage_air.sqlite"

EXEMPLES = [
    "Quels sont mes vols ?",
    "Combien me coûte de partir le lendemain ?",
    "Quel temps fera-t-il à mon arrivée, et mon billet est-il remboursable ?",
    "Quel est le poids maximum en soute ?",
    "Quels vols Tunis - Paris demain ?",
    "Mon vol a du retard, qu'ai-je droit ?",
    "Quel est le vol Tunis - Paris le moins cher cette semaine ?",
    "Combien font 785 DT en euros ?",
]

# famille d'outils -> (libellé, classe CSS) : mêmes couleurs que le cahier des charges
FAMILLES_OUTILS = {
    "rechercher_politique": ("Document", "badge-doc"),
    "consulter_mes_vols": ("Base de données", "badge-db"),
    "rechercher_vols": ("Base de données", "badge-db"),
    "meteo_destination": ("API externe", "badge-api"),
    "convertir_devise": ("API externe", "badge-api"),
    "calculer_cout_modification": ("Calcul", "badge-calc"),
}

STATUTS = {"prévu": "statut-prevu", "retardé": "statut-retarde",
           "annulé": "statut-annule", "effectué": "statut-prevu"}

CSS = """
<style>
.block-container { padding-top: 1.6rem; max-width: 880px; }

.banniere {
    background: linear-gradient(135deg, #14284b 0%, #20407a 100%);
    border-bottom: 4px solid #b3262d;
    border-radius: 14px;
    padding: 1.3rem 1.6rem;
    margin-bottom: 1.2rem;
    color: #ffffff;
}
.banniere .marque { letter-spacing: .38em; font-size: .78rem; font-weight: 700; opacity: .85; }
.banniere .titre { font-size: 1.65rem; font-weight: 700; margin: .25rem 0 .15rem 0; color: #ffffff; }
.banniere .sous-titre { opacity: .82; font-size: .93rem; }

.accueil {
    border: 1px dashed rgba(128,128,128,.55);
    border-radius: 12px;
    padding: .9rem 1.2rem;
    margin-bottom: .9rem;
}

.carte-passager {
    background: linear-gradient(135deg, #14284b 0%, #20407a 100%);
    color: #ffffff;
    border-radius: 12px;
    padding: .8rem 1rem;
    margin: .2rem 0 .9rem 0;
}
.carte-passager .nom { font-weight: 700; font-size: 1.05rem; }
.carte-passager .ident { opacity: .8; font-size: .82rem; letter-spacing: .08em; }

.carte-billet {
    border: 1px solid rgba(128,128,128,.28);
    border-left: 4px solid #b3262d;
    border-radius: 10px;
    padding: .55rem .75rem;
    margin-bottom: .55rem;
    font-size: .86rem;
    background: rgba(128,128,128,.07);
}
.carte-billet .trajet { font-weight: 700; font-size: .98rem; }
.carte-billet .detail { opacity: .8; margin: .1rem 0 .3rem 0; }

.badge {
    display: inline-block; padding: .08rem .55rem; border-radius: 999px;
    font-size: .72rem; font-weight: 600; margin-right: .3rem;
}
.badge-doc  { background: #dbe7fb; color: #1f3a68; }
.badge-db   { background: #f3e6c9; color: #6b4a10; }
.badge-api  { background: #d9efdc; color: #1e5a2b; }
.badge-calc { background: #f8dada; color: #8c1f28; }
.badge-famille  { background: #14284b; color: #ffffff; }
.statut-prevu   { background: #d9efdc; color: #1e5a2b; }
.statut-retarde { background: #fde8c8; color: #8a4b00; }
.statut-annule  { background: #f8dada; color: #8c1f28; }

div.stButton > button { border-radius: 10px; text-align: left; }
.pied { text-align: center; opacity: .55; font-size: .78rem; margin-top: 1.5rem; }
</style>
"""

st.set_page_config(page_title="Assistant Carthage Air", page_icon="✈️")
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data
def lister_passagers() -> dict:
    """Passagers de la base, en lecture seule : {libellé: identifiant}."""
    with closing(sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)) as con:
        lignes = con.execute(
            "SELECT id, prenom, nom FROM passagers ORDER BY id").fetchall()
    return {f"{i} - {prenom} {nom}": i for i, prenom, nom in lignes}


def billets_du_passager(passager_id: str) -> list:
    """Billets confirmés du passager connecté (affichage de la barre latérale)."""
    sql = """
        SELECT v.numero, v.date_depart, v.heure_depart, v.origine, v.destination,
               v.statut, v.retard_minutes, b.famille, b.prix_paye
        FROM billets b JOIN vols v ON v.id = b.vol_id
        WHERE b.passager_id = ? AND b.statut = 'confirmé'
        ORDER BY v.date_depart, v.heure_depart
    """
    try:
        with closing(sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)) as con:
            return con.execute(sql, (passager_id,)).fetchall()
    except sqlite3.Error:
        return []


MAX_ESSAIS = 3


def verifier_identite(ident: str, email: str):
    """Retourne (id, nom complet) si l'identifiant et l'e-mail correspondent."""
    try:
        with closing(sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)) as con:
            ligne = con.execute(
                "SELECT id, prenom, nom FROM passagers "
                "WHERE UPPER(id) = UPPER(?) AND LOWER(email) = LOWER(?)",
                (ident.strip(), email.strip())).fetchone()
    except sqlite3.Error:
        return None
    return (ligne[0], f"{ligne[1]} {ligne[2]}") if ligne else None


def ecran_connexion() -> None:
    st.markdown("### 🔐 Connexion")
    st.caption("Saisissez votre identifiant passager et l'adresse e-mail de votre réservation.")
    if st.session_state.get("echecs", 0) >= MAX_ESSAIS:
        st.error("Trop de tentatives. Rechargez la page pour réessayer.")
        return
    with st.form("connexion"):
        ident = st.text_input("Identifiant passager", placeholder="P1001")
        email = st.text_input("Adresse e-mail")
        envoye = st.form_submit_button("Se connecter", type="primary")
    if envoye:
        trouve = verifier_identite(ident, email)
        if trouve:
            st.session_state.auth = {"id": trouve[0], "nom": trouve[1]}
            st.session_state.echecs = 0
            journal.ecrire(trouve[0], "connexion")
            st.rerun()
        st.session_state.echecs = st.session_state.get("echecs", 0) + 1
        journal.ecrire(ident.strip()[:20] or None, "connexion_refusee")
        st.error("Identifiant ou e-mail incorrect.")


@st.cache_resource
def obtenir_agent(passager_id: str):
    """L'agent est créé une seule fois par passager (Streamlit relance le
    script à chaque interaction)."""
    return creer_agent(passager_id)


def badge_outil(nom: str) -> str:
    libelle, classe = FAMILLES_OUTILS.get(nom, ("Outil", "badge-db"))
    return f'<span class="badge {classe}">{libelle}</span>'


def afficher_carte_meteo(c: dict) -> None:
    with st.container(border=True):
        st.markdown(f"### {c['icone']} {c['ville']}")
        st.caption(c["date"])
        a, b, d = st.columns(3)
        a.metric("Minimale", f"{c['t_min']} °C")
        b.metric("Maximale", f"{c['t_max']} °C")
        d.metric("Pluie", c["pluie"])
        for moment, temp in c["periodes"].items():
            g, h = st.columns([2, 1])
            g.write(moment)
            h.write(f"**{temp}**")
        st.write(f"💨 Vent : {c['vent']}")
        st.markdown("**💡 Conseil**")
        for phrase in c["conseil"].split(". "):
            if phrase.strip():
                st.write("• " + phrase.strip().rstrip(".") + ".")


CSS_ANNULATION = """\
<style>
.annul-carte {
    border-radius: 18px; padding: 22px 26px; margin: 18px 0 8px 0;
    background: linear-gradient(135deg, #2a1215 0%, #1b1d2b 60%, #14213d 100%);
    border: 1px solid rgba(239, 68, 68, 0.45);
    box-shadow: 0 8px 28px rgba(239, 68, 68, 0.15);
}
.annul-entete { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
.annul-pastille {
    width: 44px; height: 44px; border-radius: 50%; font-size: 22px;
    display: flex; align-items: center; justify-content: center;
    background: rgba(239, 68, 68, 0.18); border: 1px solid rgba(239, 68, 68, 0.5);
}
.annul-titre { font-size: 1.3rem; font-weight: 700; color: #fff; line-height: 1.2; }
.annul-sous { font-size: .85rem; color: #f87171; letter-spacing: .06em; text-transform: uppercase; }
.annul-trajet {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    background: rgba(255,255,255,.05); border-radius: 12px; padding: 14px 18px; margin: 10px 0;
}
.annul-ville { font-size: 1.15rem; font-weight: 600; color: #fff; }
.annul-avion { font-size: 1.4rem; color: #93c5fd; }
.annul-infos { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 14px 0; }
.annul-badge {
    padding: 4px 12px; border-radius: 999px; font-size: .82rem; font-weight: 600;
    background: rgba(147,197,253,.14); color: #bfdbfe; border: 1px solid rgba(147,197,253,.3);
}
.annul-montants { display: flex; gap: 12px; margin-bottom: 10px; }
.annul-case {
    flex: 1; border-radius: 12px; padding: 12px 16px;
    background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.08);
}
.annul-case small { color: #9ca3af; display: block; font-size: .78rem; }
.annul-case b { font-size: 1.4rem; color: #fff; }
.annul-case.ok { background: rgba(34,197,94,.12); border-color: rgba(34,197,94,.4); }
.annul-case.ok b { color: #4ade80; }
.annul-note { color: #9ca3af; font-size: .85rem; margin-top: 4px; }

/* Boutons de la carte */
.st-key-btn_confirmer button {
    background: transparent; color: #e5e7eb; border: 1px solid rgba(168,85,247,.55);
    border-radius: 12px; height: 3rem; font-weight: 600;
    transition: all .2s ease; padding: 0 18px;
}
.st-key-btn_confirmer button:hover {
    border-color: #a855f7; color: #c084fc; background: rgba(168,85,247,.14);
    box-shadow: 0 0 16px rgba(168,85,247,.35); transform: translateY(-2px);
}
.st-key-btn_refuser button {
    background: transparent; color: #e5e7eb; border: 1px solid rgba(255,255,255,.25);
    border-radius: 12px; height: 3rem; font-weight: 600; transition: all .2s ease;
    padding: 0 18px;
}
.st-key-btn_refuser button:hover { border-color: #4ade80; color: #4ade80; background: rgba(74,222,128,.08); }
.st-key-btn_confirmer, .st-key-btn_refuser { max-width: 320px; margin-left: auto; margin-right: auto; }
.st-key-btn_confirmer { margin-top: 10px; margin-bottom: -6px; }
.st-key-btn_confirmer button, .st-key-btn_refuser button { width: 100%; white-space: nowrap; }
</style>
"""


def afficher_annulation_en_attente() -> None:
    a = st.session_state.get("annulation")
    if not a:
        return
    ville_dep, _, ville_arr = a["trajet"].partition(" → ")
    perte = a["prix_paye"] - a["remboursement"]
    st.markdown(CSS_ANNULATION, unsafe_allow_html=True)
    st.markdown(f"""
<div class="annul-carte">
  <div class="annul-entete">
    <div class="annul-pastille">⚠️</div>
    <div>
      <div class="annul-sous">Confirmation requise</div>
      <div class="annul-titre">Annuler le vol {html.escape(str(a['numero']))} ?</div>
    </div>
  </div>
  <div class="annul-trajet">
    <span class="annul-ville">{html.escape(ville_dep)}</span>
    <span class="annul-avion">✈ ─ ─ ─ ─</span>
    <span class="annul-ville">{html.escape(ville_arr)}</span>
  </div>
  <div class="annul-infos">
    <span class="annul-badge">📅 {html.escape(str(a['date']))}</span>
    <span class="annul-badge">🕐 {html.escape(str(a['heure']))}</span>
    <span class="annul-badge">🎫 {html.escape(str(a['famille']))}</span>
  </div>
  <div class="annul-montants">
    <div class="annul-case"><small>Prix payé</small><b>{a['prix_paye']:g} DT</b></div>
    <div class="annul-case"><small>Frais retenus</small><b>{perte:g} DT</b></div>
    <div class="annul-case ok"><small>Remboursement</small><b>{a['remboursement']:g} DT</b></div>
  </div>
  <div class="annul-note">ℹ️ {html.escape(str(a['explication']))}</div>
</div>
""", unsafe_allow_html=True)

    if st.button("🗑️ Confirmer l'annulation", key="btn_confirmer"):
        msg = outils_actions.executer_annulation(a["billet_id"])
        journal.ecrire(passager_id, "annulation_confirmee",
                       f"{a['billet_id']} {a['numero']} {a['date']}")
        st.session_state.pop("annulation", None)
        st.session_state.messages.append(
            {"role": "assistant", "content": msg, "trace": []})
        st.rerun()
    if st.button("↩️ Garder mon billet", key="btn_refuser"):
        journal.ecrire(passager_id, "annulation_refusee",
                       a["billet_id"])
        st.session_state.pop("annulation", None)
        st.session_state.messages.append(
            {"role": "assistant",
             "content": "👍 D'accord, votre billet est conservé : rien n'a été annulé.",
             "trace": []})
        st.rerun()


CSS_MODIF = """\
<style>
.st-key-btn_mod_confirmer button {
    background: transparent; color: #e5e7eb; border: 1px solid rgba(168,85,247,.55);
    border-radius: 12px; height: 3rem; font-weight: 600; width: 100%; white-space: nowrap;
    transition: all .2s ease;
}
.st-key-btn_mod_confirmer button:hover {
    border-color: #a855f7; color: #c084fc; background: rgba(168,85,247,.14);
    box-shadow: 0 0 16px rgba(168,85,247,.35); transform: translateY(-2px);
}
.st-key-btn_mod_refuser button {
    background: transparent; color: #e5e7eb; border: 1px solid rgba(255,255,255,.25);
    border-radius: 12px; height: 3rem; font-weight: 600; width: 100%; white-space: nowrap;
    transition: all .2s ease;
}
.st-key-btn_mod_refuser button:hover { border-color: #4ade80; color: #4ade80; background: rgba(74,222,128,.08); }
.st-key-btn_mod_confirmer, .st-key-btn_mod_refuser { max-width: 320px; }
.st-key-btn_mod_confirmer { margin-top: 10px; margin-bottom: -6px; }
.annul-carte.modif { border-color: rgba(168,85,247,.5); box-shadow: 0 8px 28px rgba(168,85,247,.15); }
</style>
"""


def afficher_modification_en_attente() -> None:
    m = st.session_state.get("modification")
    if not m:
        return
    st.markdown(CSS_ANNULATION + CSS_MODIF, unsafe_allow_html=True)
    ville_dep, _, ville_arr = m["trajet"].partition(" → ")
    total = "Gratuit" if m["gratuit"] else f"{m['total']:g} DT"
    st.markdown(f"""
<div class="annul-carte modif">
  <div class="annul-entete">
    <div class="annul-pastille">🔄</div>
    <div>
      <div class="annul-sous">Confirmation requise</div>
      <div class="annul-titre">Changer {html.escape(str(m['numero_actuel']))} ➜ {html.escape(str(m['numero_nouveau']))} ?</div>
    </div>
  </div>
  <div class="annul-trajet">
    <span class="annul-ville">{html.escape(ville_dep)}</span>
    <span class="annul-avion">✈ ─ ─ ─ ─</span>
    <span class="annul-ville">{html.escape(ville_arr)}</span>
  </div>
  <div class="annul-infos">
    <span class="annul-badge">📅 {html.escape(str(m['date_actuelle']))} ➜ {html.escape(str(m['date_nouveau']))}</span>
    <span class="annul-badge">🕐 {html.escape(str(m['heure_actuelle']))} ➜ {html.escape(str(m['heure_nouveau']))}</span>
    <span class="annul-badge">🎫 {html.escape(str(m['famille']))}</span>
  </div>
  <div class="annul-montants">
    <div class="annul-case"><small>Frais de modification</small><b>{m['frais']:g} DT</b></div>
    <div class="annul-case"><small>Différence tarifaire</small><b>{m['difference']:g} DT</b></div>
    <div class="annul-case ok"><small>Total à payer</small><b>{total}</b></div>
  </div>
  <div class="annul-note">ℹ️ Si le nouveau vol est moins cher, aucune somme n'est rendue (section 2.2).</div>
</div>
""", unsafe_allow_html=True)

    if st.button("🔄 Confirmer la modification", key="btn_mod_confirmer"):
        msg = outils_actions.executer_modification(m)
        journal.ecrire(st.session_state.passager, "modification_confirmee",
                       f"{m['billet_id']} {m['numero_actuel']}->{m['numero_nouveau']}")
        st.session_state.pop("modification", None)
        st.session_state.messages.append(
            {"role": "assistant", "content": msg, "trace": []})
        st.rerun()
    if st.button("↩️ Garder mon vol actuel", key="btn_mod_refuser"):
        journal.ecrire(st.session_state.passager, "modification_refusee",
                       m["billet_id"])
        st.session_state.pop("modification", None)
        st.session_state.messages.append(
            {"role": "assistant",
             "content": "👍 D'accord, votre vol actuel est conservé : rien n'a été modifié.",
             "trace": []})
        st.rerun()


def afficher_trace(trace: list) -> None:
    """Raisonnement : chaque outil appelé, ses arguments, un extrait du résultat."""
    if not trace:
        return
    with st.status(f"Raisonnement : {len(trace)} outil(s) utilisé(s)",
                   state="complete", expanded=False):
        for i, etape in enumerate(trace, 1):
            st.markdown(f"**{i}.** {badge_outil(etape['outil'])} `{etape['outil']}`",
                        unsafe_allow_html=True)
            if etape["arguments"]:
                st.json(etape["arguments"], expanded=False)
            st.code(etape["resultat"][:300], language=None)


MOTIF_VOL = re.compile(
    r"^(CT\d+)(?: (\d{4}-\d{2}-\d{2}))? \|.*?"
    r"Light (\d+) / Classic (\d+) / Flex (\d+) DT", re.MULTILINE)
MOTIF_DATE_ENTETE = re.compile(r"le (\d{4}-\d{2}-\d{2}) :")


def afficher_graphique_prix(trace: list) -> None:
    """Graphique des prix quand l'agent a trouvé plusieurs vols."""
    vols = {}
    for etape in trace:
        if etape["outil"] != "rechercher_vols":
            continue
        resultat = etape["resultat"]
        entete = MOTIF_DATE_ENTETE.search(resultat.split("\n", 1)[0])
        date_unique = entete.group(1) if entete else ""
        for numero, date_d, light, classic, flex in MOTIF_VOL.findall(resultat):
            vols[(date_d or date_unique, numero)] = (
                int(light), int(classic), int(flex))
    if len(vols) < 2:
        return

    plusieurs_dates = len({date_d for date_d, _ in vols}) > 1
    lignes = {}
    for (date_d, numero), (light, classic, flex) in sorted(vols.items()):
        etiquette = f"{numero} ({date_d[5:]})" if plusieurs_dates else numero
        lignes[etiquette] = {"Light": light, "Classic": classic, "Flex": flex}
    with st.expander("📊 Comparer les prix (DT)", expanded=True):
        st.bar_chart(pd.DataFrame.from_dict(lignes, orient="index"))


def carte_billet(ligne: tuple) -> str:
    numero, date_d, heure, origine, destination, statut, retard, famille, prix = ligne
    classe = STATUTS.get(statut, "statut-prevu")
    etat = statut + (f" +{retard} min" if retard else "")
    return (
        '<div class="carte-billet">'
        f'<div class="trajet">{html.escape(numero)} &nbsp;{html.escape(origine)} → '
        f'{html.escape(destination)}</div>'
        f'<div class="detail">{html.escape(date_d)} à {html.escape(heure)} '
        f'· {prix} DT</div>'
        f'<span class="badge badge-famille">{html.escape(famille)}</span>'
        f'<span class="badge {classe}">{html.escape(etat)}</span>'
        '</div>'
    )


# --- Bannière ---------------------------------------------------------------
st.markdown(
    '<div class="banniere">'
    '<div class="marque">CARTHAGE AIR</div>'
    '<div class="titre">✈ Assistant client</div>'
    '<div class="sous-titre">Vos vols, les règles de la compagnie, la météo et '
    'le coût d\'un changement : posez votre question.</div>'
    '</div>',
    unsafe_allow_html=True,
)

# --- Barre latérale : passager, billets, exemples -----------------------------
passagers = lister_passagers()
choix = st.sidebar.selectbox("Passager connecté", list(passagers))
passager_id = passagers[choix]
nom_passager = choix.split(" - ", 1)[1]

# Changer de passager démarre une nouvelle conversation
if st.session_state.get("passager") != passager_id:
    st.session_state.passager = passager_id
    st.session_state.messages = []
    st.session_state.historique = []
    st.session_state.pop("annulation", None)
    st.session_state.pop("modification", None)
    st.session_state.pop("question_en_attente", None)

# Le passager est fixé par le code, à chaque exécution (ENF-01)
fixer_passager(passager_id)

st.sidebar.markdown(
    f'<div class="carte-passager"><div class="nom">{html.escape(nom_passager)}</div>'
    f'<div class="ident">{html.escape(passager_id)}</div></div>',
    unsafe_allow_html=True,
)

st.sidebar.markdown("**Mes billets**")
billets = billets_du_passager(passager_id)
if billets:
    st.sidebar.markdown("".join(carte_billet(b) for b in billets),
                        unsafe_allow_html=True)
else:
    st.sidebar.caption("Aucun billet confirmé.")

with st.sidebar.expander("🧾 Mon activité"):
    for horo, action, detail in journal.derniers(passager_id):
        st.caption(f"{horo} · {action} {detail}")

st.sidebar.markdown("**Exemples de questions**")
for i, exemple in enumerate(EXEMPLES):
    if st.sidebar.button(exemple, key=f"exemple_{i}", use_container_width=True):
        st.session_state.question_en_attente = exemple

# --- Conversation -------------------------------------------------------------
try:
    agent = obtenir_agent(passager_id)
except RuntimeError as erreur:
    st.error(str(erreur))
    st.stop()

for message in st.session_state.messages:
    avatar = "🧳" if message["role"] == "user" else "✈️"
    with st.chat_message(message["role"], avatar=avatar):
        if message["role"] == "assistant":
            afficher_trace(message.get("trace", []))
        st.markdown(message["content"])
        if message["role"] == "assistant":
            afficher_graphique_prix(message.get("trace", []))

# Écran d'accueil : suggestions cliquables tant que la conversation est vide
if not st.session_state.messages and "question_en_attente" not in st.session_state:
    st.markdown(
        f'<div class="accueil">Bonjour <b>{html.escape(nom_passager)}</b>, '
        'comment puis-je vous aider ? Écrivez votre question ou choisissez une '
        'suggestion :</div>',
        unsafe_allow_html=True,
    )
    colonnes = st.columns(2)
    for i, exemple in enumerate(EXEMPLES[:4]):
        with colonnes[i % 2]:
            if st.button(exemple, key=f"accueil_{i}", use_container_width=True):
                st.session_state.question_en_attente = exemple
                st.rerun()

saisie = st.chat_input("Posez votre question à l'assistant Carthage Air")
question = st.session_state.pop("question_en_attente", None) or saisie

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="🧳"):
        st.markdown(question)

    with st.chat_message("assistant", avatar="✈️"):
        with st.spinner("Je consulte les outils..."):
            outils.CARTES_METEO.clear()
            outils_actions.ANNULATIONS_EN_ATTENTE.clear()
            outils_actions.MODIFICATIONS_EN_ATTENTE.clear()
            reponse, trace, historique = poser_question(
                agent, st.session_state.historique, question)
        if outils_actions.MODIFICATIONS_EN_ATTENTE:
            st.session_state.modification = dict(
                outils_actions.MODIFICATIONS_EN_ATTENTE[-1])
            st.session_state.pop("annulation", None)
        elif outils_actions.ANNULATIONS_EN_ATTENTE:
            st.session_state.annulation = dict(
                outils_actions.ANNULATIONS_EN_ATTENTE[-1])
            st.session_state.pop("modification", None)
        afficher_trace(trace)
        for carte in outils.CARTES_METEO:
            afficher_carte_meteo(carte)
        st.markdown(reponse)
        afficher_graphique_prix(trace)

    st.session_state.historique = historique
    st.session_state.messages.append(
        {"role": "assistant", "content": reponse, "trace": trace})

afficher_annulation_en_attente()
afficher_modification_en_attente()

st.markdown('<div class="pied">Carthage Air est une compagnie fictive · '
            'projet pédagogique ESSAT</div>', unsafe_allow_html=True)
