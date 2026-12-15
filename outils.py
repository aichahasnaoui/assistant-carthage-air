"""Outils de l'assistant Carthage Air (tous en lecture seule)."""
import datetime as dt
import json
import math
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
import datetime as dt
import json
import math
import sqlite3
from contextlib import closing
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.tools import tool
from langchain_huggingface import HuggingFaceEmbeddings

CHROMA_DIR = "chroma_db"
DB_PATH = "data/carthage_air.sqlite"
MODELE_EMBEDDINGS = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# ---------------------------------------------------------------------------
# Passager connecté : fixé par l'application, jamais par le LLM (ENF-01)
# ---------------------------------------------------------------------------
_passager_id: str | None = None


def fixer_passager(passager_id: str) -> None:
    """Appelé par l'application (agent.py / app.py), jamais par le LLM."""
    global _passager_id
    _passager_id = passager_id


def _connexion() -> sqlite3.Connection:
    """Base ouverte en lecture seule (ENF-02)."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Outil 1 : RAG sur la politique (étape 1)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _charger_index() -> Chroma:
    embeddings = HuggingFaceEmbeddings(model_name=MODELE_EMBEDDINGS)
    return Chroma(persist_directory=CHROMA_DIR, embedding_function=embeddings)


@tool
def rechercher_politique(question: str) -> str:
    """Cherche dans la politique de Carthage Air (conditions de transport) :
    familles tarifaires, modification, annulation, remboursement, retards,
    vol annulé, bagages, enregistrement, enfants, animaux, hôtels, voitures,
    fidélité. Renvoie les 3 sections les plus pertinentes avec leur titre.
    À utiliser pour toute question sur une règle, un frais ou un droit."""
    try:
        resultats = _charger_index().similarity_search(question, k=3)
    except Exception as e:
        return f"Erreur lors de la recherche dans la politique : {e}"

    if not resultats:
        return "Aucune section de la politique ne correspond à cette question."

    blocs = []
    for doc in resultats:
        titre = doc.metadata.get("section", "Section inconnue")
        blocs.append(f"[{titre}]\n{doc.page_content}")
    return "\n\n---\n\n".join(blocs)


# ---------------------------------------------------------------------------
# Outil 2 : billets du passager connecté (étape 2)
# ---------------------------------------------------------------------------
@tool
def consulter_mes_vols() -> str:
    """Liste les billets confirmés du passager connecté : numéro de vol, date,
    heures, trajet (aéroports et villes), statut du vol (prévu, retardé,
    annulé) avec le retard éventuel, famille tarifaire (Light, Classic, Flex,
    Business), siège et prix payé en DT. À utiliser pour toute question sur
    les vols, billets ou réservations du passager. Ne prend aucun paramètre."""
    if _passager_id is None:
        return "Erreur : aucun passager n'est connecté."

    sql = """
        SELECT v.numero, v.date_depart, v.heure_depart, v.heure_arrivee,
               v.origine, o.ville, v.destination, d.ville,
               v.statut, v.retard_minutes,
               b.famille, b.siege, b.prix_paye
        FROM billets b
        JOIN vols v ON v.id = b.vol_id
        JOIN aeroports o ON o.code = v.origine
        JOIN aeroports d ON d.code = v.destination
        WHERE b.passager_id = ? AND b.statut = 'confirmé'
        ORDER BY v.date_depart, v.heure_depart
    """
    try:
        with closing(_connexion()) as con:
            lignes = con.execute(sql, (_passager_id,)).fetchall()
    except sqlite3.Error as e:
        return f"Erreur d'accès à la base de données : {e}"

    if not lignes:
        return "Aucun billet confirmé pour ce passager."

    sortie = []
    for (num, date_d, h_dep, h_arr, o_code, o_ville, d_code, d_ville,
         statut, retard, famille, siege, prix) in lignes:
        etat = f"vol {statut}"
        if retard and retard > 0:
            etat += f" (retard de {retard} min)"
        sortie.append(
            f"{num} | {date_d} {h_dep}->{h_arr} | "
            f"{o_code} ({o_ville}) -> {d_code} ({d_ville}) | {etat} | "
            f"{famille}, siège {siege}, payé {prix} DT"
        )
    return "\n".join(sortie)


# ---------------------------------------------------------------------------
# Outil 3 : recherche de vols entre deux villes (étape 2)
# ---------------------------------------------------------------------------
def _codes_aeroports(con: sqlite3.Connection, ville: str) -> list[str]:
    v = ville.strip()
    lignes = con.execute(
        "SELECT code FROM aeroports WHERE LOWER(ville) = LOWER(?) OR UPPER(code) = UPPER(?)",
        (v, v),
    ).fetchall()
    return [r[0] for r in lignes]


JOURS_RECHERCHE_MAX = 7  # durée maximale d'une recherche sur une période


@tool
def rechercher_vols(ville_depart: str, ville_arrivee: str, date: str,
                    date_fin: str = "") -> str:
    """Recherche les vols entre deux VILLES (pas des codes d'aéroport) à une
    date donnée, au format AAAA-MM-JJ. Pour une période (« entre demain et
    après-demain », « cette semaine », « le moins cher de la semaine »),
    renseigner aussi date_fin (7 jours au plus, date de début comprise).
    Renvoie pour chaque vol : numéro, heures, aéroports, statut, places
    restantes (COMPLET si 0) et prix actuels Light, Classic et Flex en DT,
    puis le vol Light le moins cher parmi ceux qui ont des places. Pour
    Paris, les aéroports CDG et ORY sont tous deux inclus. Convertir « demain »
    ou « le lendemain » en date à partir de la date du jour avant l'appel."""
    try:
        debut = dt.datetime.strptime(date, "%Y-%m-%d").date()
        fin = (dt.datetime.strptime(date_fin, "%Y-%m-%d").date()
               if date_fin else debut)
    except ValueError:
        return (f"Date invalide : « {date_fin or date} ». "
                "Utiliser le format AAAA-MM-JJ.")
    if fin < debut:
        return "La date de fin est avant la date de début."
    if (fin - debut).days > JOURS_RECHERCHE_MAX - 1:
        return f"Période trop longue : {JOURS_RECHERCHE_MAX} jours au plus."

    try:
        with closing(_connexion()) as con:
            codes_dep = _codes_aeroports(con, ville_depart)
            codes_arr = _codes_aeroports(con, ville_arrivee)

            if not codes_dep or not codes_arr:
                villes = [r[0] for r in con.execute(
                    "SELECT DISTINCT ville FROM aeroports ORDER BY ville")]
                inconnue = ville_depart if not codes_dep else ville_arrivee
                return (f"Ville inconnue : « {inconnue} ». "
                        f"Villes desservies : {', '.join(villes)}.")

            marq_dep = ",".join("?" * len(codes_dep))
            marq_arr = ",".join("?" * len(codes_arr))
            sql = f"""
                SELECT date_depart, numero, heure_depart, heure_arrivee,
                       origine, destination, statut, retard_minutes,
                       places_restantes, prix_light, prix_classic, prix_flex
                FROM vols
                WHERE date_depart BETWEEN ? AND ?
                  AND origine IN ({marq_dep})
                  AND destination IN ({marq_arr})
                ORDER BY date_depart, heure_depart
                LIMIT 40
            """
            lignes = con.execute(sql, (debut.isoformat(), fin.isoformat(),
                                       *codes_dep, *codes_arr)).fetchall()
    except sqlite3.Error as e:
        return f"Erreur d'accès à la base de données : {e}"

    une_seule_date = debut == fin
    quand = (f"le {debut.isoformat()}" if une_seule_date
             else f"du {debut.isoformat()} au {fin.isoformat()}")
    if not lignes:
        return f"Aucun vol de {ville_depart} vers {ville_arrivee} {quand}."

    sortie = [f"Vols {ville_depart} -> {ville_arrivee} {quand} :"]
    disponibles = []
    for (date_d, num, h_dep, h_arr, o, d, statut, retard, places,
         p_light, p_classic, p_flex) in lignes:
        etat = statut
        if retard and retard > 0:
            etat += f" ({retard} min)"
        dispo = "COMPLET" if places == 0 else f"{places} places"
        # Sur une période, la date est ajoutée après le numéro de vol
        ident = num if une_seule_date else f"{num} {date_d}"
        sortie.append(
            f"{ident} | {h_dep}->{h_arr} | {o}->{d} | {etat} | {dispo} | "
            f"Light {p_light} / Classic {p_classic} / Flex {p_flex} DT"
        )
        if places > 0 and statut in ("prévu", "retardé"):
            disponibles.append((p_light, date_d, num))

    # Le vol le moins cher est calculé ici, pas par le LLM
    if disponibles:
        prix, date_d, num = min(disponibles)
        sortie.append(f"Le moins cher (Light, avec places) : {num} le {date_d} "
                      f"à {prix} DT.")
    return "\n".join(sortie)


# ---------------------------------------------------------------------------
# Outil 4 : météo à destination, API Open-Meteo (étape 3)
# ---------------------------------------------------------------------------
URL_GEOCODAGE = "https://geocoding-api.open-meteo.com/v1/search"
URL_PREVISIONS = "https://api.open-meteo.com/v1/forecast"
DELAI_API = 10  # secondes
JOURS_MAX = 15  # prévisions disponibles : 15 jours au plus
CARTES_METEO: list[dict] = []  # lue puis vidée par app.py


def _get_json(url: str, params: dict) -> dict:
    requete = url + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(requete, timeout=DELAI_API) as reponse:
        return json.loads(reponse.read().decode("utf-8"))


@tool
def meteo_destination(ville: str, date: str) -> str:
    """Donne la météo prévue dans une ville à une date (AAAA-MM-JJ) :
    températures minimale et maximale en °C et risque de pluie en %.
    La date doit être comprise entre aujourd'hui et 15 jours dans le futur.
    À utiliser pour « quel temps fera-t-il à l'arrivée ». La date d'arrivée
    d'un billet s'obtient avec consulter_mes_vols."""
    try:
        jour = dt.datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        return f"Date invalide : « {date} ». Utiliser le format AAAA-MM-JJ."

    aujourdhui = dt.date.today()
    if jour < aujourdhui:
        return "La date est passée : aucune prévision disponible."
    if jour > aujourdhui + dt.timedelta(days=JOURS_MAX):
        return (f"Prévisions disponibles seulement jusqu'au "
                f"{aujourdhui + dt.timedelta(days=JOURS_MAX)} "
                f"({JOURS_MAX} jours au plus).")

    try:
        lieu = _get_json(URL_GEOCODAGE, {
            "name": ville, "count": 1, "language": "fr", "format": "json",
            "countryCode": "TN"})
        if not lieu.get("results"):
            lieu = _get_json(URL_GEOCODAGE, {
                "name": ville, "count": 1, "language": "fr", "format": "json"})
        if not lieu.get("results"):
            return f"Ville introuvable pour la météo : « {ville} »."
        trouve = lieu["results"][0]

        prev = _get_json(URL_PREVISIONS, {
            "latitude": trouve["latitude"],
            "longitude": trouve["longitude"],
            "daily": "temperature_2m_max,temperature_2m_min,"
                     "precipitation_probability_max,wind_speed_10m_max",
            "hourly": "temperature_2m",
            "timezone": "auto",
            "start_date": date,
            "end_date": date,
        })
        jours = prev["daily"]
        t_min = jours["temperature_2m_min"][0]
        t_max = jours["temperature_2m_max"][0]
        pluie = jours["precipitation_probability_max"][0]
        vent = jours["wind_speed_10m_max"][0]
        horaires = prev["hourly"]["temperature_2m"]
    except (urllib.error.URLError, TimeoutError, OSError):
        return ("Le service météo ne répond pas pour le moment. "
                "Réessayez plus tard.")
    except (KeyError, IndexError, ValueError):
        return "Réponse inattendue du service météo."
    pays = trouve.get("country", "")
    nom = f"{trouve.get('name', ville)} ({pays})" if pays else ville
    risque = "non disponible" if pluie is None else f"{pluie} %"
    t_min, t_max = math.floor(t_min + 0.5), math.floor(t_max + 0.5)
    # Icône (déterminée par le code)
    if pluie is not None and pluie >= 50:
        icone = "🌧️"
    elif t_max >= 30:
        icone = "🔥"
    elif t_max < 5:
        icone = "❄️"
    elif t_max < 12:
        icone = "🧥"
    elif pluie is not None and pluie >= 20:
        icone = "⛅"
    else:
        icone = "☀️"

    # Conseil détaillé (déterminé par le code)
    amplitude = t_max - t_min
    morceaux = []
    if t_max >= 30:
        morceaux.append("Il fera chaud : buvez beaucoup d'eau et protégez-vous du soleil.")
    elif t_max >= 22:
        morceaux.append("Temps doux : une tenue légère suffit.")
    elif t_max >= 12:
        morceaux.append("Temps agréable : prévoyez une veste légère pour le matin et le soir.")
    elif t_max >= 5:
        morceaux.append("Temps frais : prenez un manteau.")
    else:
        morceaux.append("Il fera très froid : manteau chaud, gants et bonnet.")
    if amplitude >= 8:
        morceaux.append("L'écart entre le matin et l'après-midi est important : habillez-vous en couches.")
    if pluie is not None and pluie >= 50:
        morceaux.append("Pluie probable : emportez un parapluie ou un imperméable.")
    elif pluie is not None and pluie >= 20:
        morceaux.append("Risque d'averses : un parapluie compact peut servir.")
    if vent is not None and vent >= 40:
        morceaux.append("Vent fort : attention en extérieur.")
    conseil = " ".join(morceaux)

    mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
            "août", "septembre", "octobre", "novembre", "décembre"]
    date_lisible = f"{jour.day} {mois[jour.month - 1]} {jour.year}"

    def plage(a, b):
        v = [x for x in horaires[a:b] if x is not None]
        if not v:
            return "n/d"
        lo, hi = math.floor(min(v) + 0.5), math.floor(max(v) + 0.5)
        return f"{lo} °C" if lo == hi else f"{lo} à {hi} °C"

    if vent is None:
        vent_txt = "n/d"
    elif vent < 20:
        vent_txt = "Faible"
    elif vent < 40:
        vent_txt = "Modéré"
    else:
        vent_txt = "Fort"

    CARTES_METEO.append({
        "ville": nom, "icone": icone, "date": date_lisible,
        "t_min": t_min, "t_max": t_max, "pluie": risque,
        "vent": f"{vent_txt} ({round(vent)} km/h)" if vent is not None else "n/d",
        "periodes": {"Matin": plage(6, 12), "Midi": plage(12, 14),
                     "Après-midi": plage(14, 18), "Soir": plage(18, 24)},
        "conseil": conseil,
    })

    return (f"{icone} Météo à {nom} le {date_lisible} : minimale {t_min} °C, "
            f"maximale {t_max} °C, risque de pluie {risque}. "
            f"Conseil : {conseil}")

# ---------------------------------------------------------------------------
# Outil 5 : calcul du coût d'un changement de vol (étape 3)
# ---------------------------------------------------------------------------
FRAIS_MODIFICATION = {"light": 80, "classic": 40, "flex": 0, "business": 0}
NOMS_FAMILLES = {"light": "Light", "classic": "Classic",
                 "flex": "Flex", "business": "Business"}


@tool
def calculer_cout_modification(famille: str, prix_paye: float,
                               nouveau_prix: float,
                               vol_annule_par_compagnie: bool = False) -> str:
    """Calcule le coût exact d'un changement de vol : frais selon la famille
    tarifaire (Light, Classic, Flex, Business) + différence tarifaire si le
    nouveau vol est plus cher. Si le vol a été annulé par la compagnie, le
    changement est gratuit. Ne jamais calculer ce montant soi-même."""
    cle = famille.strip().lower()
    if cle not in FRAIS_MODIFICATION:
        return (f"Famille inconnue : « {famille} ». "
                "Familles valides : Light, Classic, Flex, Business.")
    if prix_paye < 0 or nouveau_prix < 0:
        return "Les prix doivent être positifs."

    nom = NOMS_FAMILLES[cle]
    if vol_annule_par_compagnie:
        return ("Vol annulé par la compagnie : changement gratuit "
                f"(frais 0 DT ; différence tarifaire 0 DT ; "
                f"total à payer : 0 DT), quelle que soit la famille ({nom}).")

    frais = FRAIS_MODIFICATION[cle]
    difference = max(0.0, nouveau_prix - prix_paye)
    total = frais + difference
    return (f"Frais de modification {nom} : {frais:g} DT ; "
            f"différence tarifaire : {difference:g} DT ; "
            f"total à payer : {total:g} DT.")


# ---------------------------------------------------------------------------
# Outil 6 : conversion de devises, API de taux de change (extension)
# ---------------------------------------------------------------------------
URL_DEVISES = "https://open.er-api.com/v6/latest/"


@tool
def convertir_devise(montant: float, devise_cible: str = "EUR",
                     devise_source: str = "TND") -> str:
    """Convertit un montant d'une devise à une autre au taux du jour. Par
    défaut : des dinars tunisiens (TND) en euros (EUR). Codes à 3 lettres :
    TND, EUR, USD, GBP, TRY... À utiliser pour « combien ça fait en euros ».
    Ne jamais faire une conversion de devise soi-même."""
    source = devise_source.strip().upper()
    cible = devise_cible.strip().upper()
    for code in (source, cible):
        if len(code) != 3 or not code.isalpha():
            return (f"Code de devise invalide : « {code} ». "
                    "Utiliser 3 lettres (TND, EUR, USD...).")
    if montant < 0:
        return "Le montant doit être positif."

    try:
        donnees = _get_json(URL_DEVISES + source, {})
        if donnees.get("result") != "success":
            return f"Devise inconnue : « {source} »."
        taux = donnees["rates"].get(cible)
        if taux is None:
            return f"Devise inconnue : « {cible} »."
    except urllib.error.HTTPError:
        return f"Devise inconnue ou non prise en charge : « {source} »."
    except (urllib.error.URLError, TimeoutError, OSError):
        return ("Le service de conversion ne répond pas pour le moment. "
                "Réessayez plus tard.")
    except (KeyError, ValueError, TypeError, AttributeError):
        return "Réponse inattendue du service de conversion."

    return (f"{montant:g} {source} = {montant * taux:.2f} {cible} "
            f"(taux du jour : 1 {source} = {taux:.4f} {cible}).")
