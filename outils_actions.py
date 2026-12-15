"""Extension : annulation d'un billet avec confirmation explicite (section 13).

- preparer_annulation : outil du LLM, LECTURE SEULE, propose et calcule.
- executer_annulation : fonction Python appelée par le BOUTON, jamais par le LLM.
"""
import datetime as dt
import sqlite3
from contextlib import closing

from langchain_core.tools import tool

import outils  # on lit outils._passager_id et outils.DB_PATH au moment de l'appel

FRAIS_CLASSIC = 120      # politique, section 3
DELAI_ANNULATION_H = 3   # politique, section 3

# Proposition préparée par le LLM, lue puis vidée par app.py
ANNULATIONS_EN_ATTENTE: list[dict] = []


def calculer_remboursement(famille: str, prix_paye: float,
                           vol_annule_par_compagnie: bool) -> tuple[float, str]:
    """Règles de la politique (sections 3 et 4.1), appliquées par le code."""
    if vol_annule_par_compagnie:
        return float(prix_paye), ("Vol annulé par la compagnie : remboursement "
                                  "intégral (section 4.1).")
    cle = famille.strip().lower()
    if cle == "light":
        return 0.0, ("Billet Light non remboursable : seules les taxes d'aéroport "
                     "peuvent être remboursées, sur demande écrite (sections 1 et 3).")
    if cle == "classic":
        return max(0.0, prix_paye - FRAIS_CLASSIC), (
            f"Billet Classic : remboursement moins {FRAIS_CLASSIC} DT de frais "
            "(section 3).")
    if cle in ("flex", "business"):
        return float(prix_paye), (f"Billet {famille} : remboursement intégral, "
                                  "sans frais (section 3).")
    return 0.0, f"Famille inconnue : {famille}."


def _delai_depasse(date_depart: str, heure_depart: str) -> str | None:
    """Retourne un message de refus si l'annulation n'est plus possible."""
    depart = dt.datetime.strptime(f"{date_depart} {heure_depart}", "%Y-%m-%d %H:%M")
    maintenant = dt.datetime.now()
    if maintenant >= depart:
        return "Ce vol est déjà parti : l'annulation n'est plus possible."
    if maintenant > depart - dt.timedelta(hours=DELAI_ANNULATION_H):
        return (f"L'annulation n'est possible que jusqu'à {DELAI_ANNULATION_H} heures "
                "avant le départ (section 3). Passé ce délai, le billet est perdu "
                "en cas de non-présentation.")
    return None


_SQL_BILLET = """
    SELECT b.id, v.numero, v.date_depart, v.heure_depart, o.ville, d.ville,
           v.statut, b.famille, b.prix_paye, v.id
    FROM billets b
    JOIN vols v ON v.id = b.vol_id
    JOIN aeroports o ON o.code = v.origine
    JOIN aeroports d ON d.code = v.destination
    WHERE b.passager_id = ? AND b.statut = 'confirmé'
"""


@tool
def preparer_annulation(numero_vol: str, date: str = "") -> str:
    """Prépare l'annulation d'un billet confirmé du passager connecté, SANS
    l'exécuter : vérifie le délai de 3 heures, calcule le remboursement selon
    la famille tarifaire et affiche un bouton de confirmation au passager.
    À utiliser uniquement quand le passager demande explicitement d'annuler un
    billet (pas pour « est-il remboursable ? »). Paramètres : numero_vol (ex.
    CT100) et date (AAAA-MM-JJ, seulement si le passager a plusieurs billets
    sur ce numéro). Cet outil n'annule jamais rien lui-même."""
    pid = outils._passager_id
    if pid is None:
        return "Erreur : aucun passager n'est connecté."

    sql, params = _SQL_BILLET + " AND UPPER(v.numero) = UPPER(?)", [pid, numero_vol.strip()]
    if date:
        try:
            dt.datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return f"Date invalide : « {date} ». Utiliser le format AAAA-MM-JJ."
        sql += " AND v.date_depart = ?"
        params.append(date)

    try:
        with closing(outils._connexion()) as con:
            lignes = con.execute(sql, params).fetchall()
    except sqlite3.Error as e:
        return f"Erreur d'accès à la base de données : {e}"

    if not lignes:
        return (f"Aucun billet confirmé du vol {numero_vol} pour ce passager : "
                "rien à annuler.")
    if len(lignes) > 1:
        dates = ", ".join(l[2] for l in lignes)
        return (f"Plusieurs billets confirmés sur {numero_vol} ({dates}). "
                "Demander au passager la date du vol à annuler.")

    (billet_id, numero, date_d, heure_d, ville_o, ville_a,
     statut_vol, famille, prix, _vol_id) = lignes[0]

    annule_compagnie = statut_vol == "annulé"
    if statut_vol == "effectué":
        return "Ce vol est déjà effectué : l'annulation est impossible."
    if not annule_compagnie:
        refus = _delai_depasse(date_d, heure_d)
        if refus:
            return refus

    montant, explication = calculer_remboursement(famille, prix, annule_compagnie)

    ANNULATIONS_EN_ATTENTE[:] = [{
        "billet_id": billet_id, "numero": numero, "date": date_d,
        "heure": heure_d, "trajet": f"{ville_o} → {ville_a}",
        "famille": famille, "prix_paye": prix,
        "remboursement": montant, "explication": explication,
    }]
    return (f"ANNULATION PRÉPARÉE, NON EXÉCUTÉE. Billet {numero} du {date_d} "
            f"à {heure_d} ({ville_o} -> {ville_a}), {famille}, payé {prix} DT. "
            f"Remboursement : {montant:g} DT. {explication} "
            "Le passager doit cliquer sur le bouton « Confirmer l'annulation » "
            "affiché sous la réponse. Le billet n'est PAS encore annulé.")


def executer_annulation(billet_id: str) -> str:
    """Appelée UNIQUEMENT par le bouton de confirmation (jamais par le LLM).
    Revérifie tout dans une transaction avant d'écrire."""
    pid = outils._passager_id
    if pid is None:
        return "Erreur : aucun passager n'est connecté."

    con = sqlite3.connect(outils.DB_PATH)  # connexion en ÉCRITURE, réservée ici
    try:
        con.execute("BEGIN IMMEDIATE")
        ligne = con.execute(
            _SQL_BILLET + " AND b.id = ?", (pid, billet_id)).fetchone()
        if ligne is None:
            con.rollback()
            return "Ce billet n'existe pas, n'est pas à vous ou est déjà annulé."

        (_, numero, date_d, heure_d, _vo, _va,
         statut_vol, famille, prix, vol_id) = ligne
        annule_compagnie = statut_vol == "annulé"
        if not annule_compagnie:
            refus = _delai_depasse(date_d, heure_d)
            if refus:
                con.rollback()
                return refus

        montant, _ = calculer_remboursement(famille, prix, annule_compagnie)
        con.execute(
            "UPDATE billets SET statut = 'annulé' "
            "WHERE id = ? AND passager_id = ? AND statut = 'confirmé'",
            (billet_id, pid))
        con.execute(
            "UPDATE vols SET places_restantes = MIN(capacite, places_restantes + 1) "
            "WHERE id = ?", (vol_id,))
        con.commit()
    except sqlite3.Error as e:
        con.rollback()
        return f"Erreur lors de l'annulation : {e}"
    finally:
        con.close()

    return (f"✅ **Billet {numero} annulé** · {date_d}\n\n"
            f"💰 Remboursement : **{montant:g} DT**, versé sur votre moyen de "
            "paiement d'origine sous 14 jours (section 3).\n\n"
            "Vous pouvez poser une autre question ou rechercher un nouveau vol.")
# ---------------------------------------------------------------------------
# Extension : modification d'un billet avec confirmation
# ---------------------------------------------------------------------------
MODIFICATIONS_EN_ATTENTE: list[dict] = []

_COL_PRIX = {"light": "prix_light", "classic": "prix_classic",
             "flex": "prix_flex", "business": "prix_business"}


def calculer_cout(famille: str, prix_paye: float, nouveau_prix: float,
                  annule_compagnie: bool) -> tuple[float, float, float]:
    """(frais, différence, total), règles de la politique."""
    if annule_compagnie:
        return 0.0, 0.0, 0.0
    frais = float(outils.FRAIS_MODIFICATION[famille.strip().lower()])
    diff = max(0.0, nouveau_prix - prix_paye)
    return frais, diff, frais + diff


def _valider_modification(con, pid, numero_actuel, date_actuelle,
                          numero_nouveau, date_nouveau, billet_id=None):
    """Retourne (erreur, donnees). Utilisée à la préparation ET à l'exécution."""
    sql = _SQL_BILLET + " AND UPPER(v.numero) = UPPER(?)"
    params = [pid, numero_actuel.strip()]
    if billet_id:
        sql, params = _SQL_BILLET + " AND b.id = ?", [pid, billet_id]
    elif date_actuelle:
        sql += " AND v.date_depart = ?"
        params.append(date_actuelle)
    billets = con.execute(sql, params).fetchall()
    if not billets:
        return "Aucun billet confirmé correspondant pour ce passager.", None
    if len(billets) > 1:
        return ("Plusieurs billets confirmés sur ce numéro : demander la date "
                "du vol à modifier."), None
    (bid, num_a, date_a, heure_a, ville_o, ville_d,
     statut_a, famille, prix, vol_a_id) = billets[0]

    annule = statut_a == "annulé"
    if statut_a == "effectué":
        return "Ce vol est déjà effectué : modification impossible.", None
    if not annule:
        refus = _delai_depasse(date_a, heure_a)
        if refus:
            return refus.replace("annulation", "modification").replace(
                "L'annulation", "La modification"), None

    col = _COL_PRIX[famille.strip().lower()]
    nv = con.execute(f"""
        SELECT v.id, v.numero, v.date_depart, v.heure_depart, v.heure_arrivee,
               v.statut, v.places_restantes, v.{col}, o.ville, d.ville
        FROM vols v
        JOIN aeroports o ON o.code = v.origine
        JOIN aeroports d ON d.code = v.destination
        WHERE UPPER(v.numero) = UPPER(?) AND v.date_depart = ?""",
        (numero_nouveau.strip(), date_nouveau)).fetchone()
    if nv is None:
        return f"Vol {numero_nouveau} introuvable le {date_nouveau}.", None
    (nv_id, nv_num, nv_date, nv_heure, nv_arr, nv_statut,
     nv_places, nv_prix, nv_o, nv_d) = nv

    if nv_id == vol_a_id:
        return "C'est déjà le vol du billet : rien à modifier.", None
    if (nv_o.lower(), nv_d.lower()) != (ville_o.lower(), ville_d.lower()):
        return (f"Le nouveau vol relie {nv_o} → {nv_d}, mais votre billet relie "
                f"{ville_o} → {ville_d}. Un changement de destination n'est pas "
                "une modification : il faut annuler puis racheter (section 2.2)."), None
    if nv_statut not in ("prévu", "retardé"):
        return f"Le vol {nv_num} est {nv_statut} : il ne peut pas être choisi.", None
    if dt.datetime.strptime(f"{nv_date} {nv_heure}", "%Y-%m-%d %H:%M") <= dt.datetime.now():
        return "Le nouveau vol est déjà parti.", None
    if nv_places <= 0:
        return f"Le vol {nv_num} du {nv_date} est complet.", None

    frais, diff, total = calculer_cout(famille, prix, nv_prix, annule)
    return None, {
        "billet_id": bid, "vol_actuel_id": vol_a_id, "numero_actuel": num_a,
        "date_actuelle": date_a, "heure_actuelle": heure_a,
        "trajet": f"{ville_o} → {ville_d}", "famille": famille,
        "prix_paye": prix, "siege": None,
        "nouveau_id": nv_id, "numero_nouveau": nv_num, "date_nouveau": nv_date,
        "heure_nouveau": nv_heure, "nouveau_prix": nv_prix,
        "frais": frais, "difference": diff, "total": total,
        "gratuit": annule,
    }


@tool
def preparer_modification(numero_vol_actuel: str, numero_nouveau_vol: str,
                          date_nouveau_vol: str,
                          date_vol_actuel: str = "") -> str:
    """Prépare le CHANGEMENT de vol d'un billet confirmé du passager connecté,
    SANS l'exécuter : vérifie délai de 3 h, même trajet, places libres, calcule
    frais + différence tarifaire et affiche un bouton de confirmation.
    À utiliser UNIQUEMENT si le passager demande explicitement de changer ou
    modifier son vol vers un vol précis (pas pour « combien ça coûte »).
    Chercher d'abord le nouveau vol avec rechercher_vols. Dates AAAA-MM-JJ.
    Cet outil ne modifie jamais rien lui-même."""
    pid = outils._passager_id
    if pid is None:
        return "Erreur : aucun passager n'est connecté."
    try:
        dt.datetime.strptime(date_nouveau_vol, "%Y-%m-%d")
        if date_vol_actuel:
            dt.datetime.strptime(date_vol_actuel, "%Y-%m-%d")
    except ValueError:
        return "Date invalide. Utiliser le format AAAA-MM-JJ."
    try:
        with closing(outils._connexion()) as con:
            erreur, d = _valider_modification(
                con, pid, numero_vol_actuel, date_vol_actuel,
                numero_nouveau_vol, date_nouveau_vol)
    except sqlite3.Error as e:
        return f"Erreur d'accès à la base de données : {e}"
    if erreur:
        return erreur
    MODIFICATIONS_EN_ATTENTE[:] = [d]
    cout = ("gratuit (vol annulé par la compagnie, section 4.1)" if d["gratuit"]
            else f"frais {d['frais']:g} DT + différence {d['difference']:g} DT "
                 f"= {d['total']:g} DT")
    return (f"MODIFICATION PRÉPARÉE, NON EXÉCUTÉE. {d['numero_actuel']} du "
            f"{d['date_actuelle']} -> {d['numero_nouveau']} du {d['date_nouveau']} "
            f"à {d['heure_nouveau']} ({d['famille']}). Coût : {cout}. "
            "Le passager doit cliquer sur « Confirmer la modification » sous la "
            "réponse. Le billet n'est PAS encore modifié.")


def executer_modification(d: dict) -> str:
    """Appelée UNIQUEMENT par le bouton. Revalide tout dans une transaction."""
    pid = outils._passager_id
    if pid is None:
        return "Erreur : aucun passager n'est connecté."
    con = sqlite3.connect(outils.DB_PATH)
    try:
        con.execute("BEGIN IMMEDIATE")
        erreur, v = _valider_modification(
            con, pid, d["numero_actuel"], d["date_actuelle"],
            d["numero_nouveau"], d["date_nouveau"], billet_id=d["billet_id"])
        if erreur:
            con.rollback()
            return erreur

        # Siège : on garde l'ancien s'il est libre, sinon le premier libre
        siege_actuel = con.execute("SELECT siege FROM billets WHERE id = ?",
                                   (v["billet_id"],)).fetchone()[0]
        pris = {r[0] for r in con.execute(
            "SELECT siege FROM billets WHERE vol_id = ?", (v["nouveau_id"],))}
        siege = siege_actuel if siege_actuel not in pris else next(
            (f"{r}{c}" for r in range(1, 41) for c in "ABCDEF"
             if f"{r}{c}" not in pris), None)
        if siege is None:
            con.rollback()
            return "Aucun siège libre sur le nouveau vol."

        nouveau_paye = v["prix_paye"] + v["difference"]
        con.execute(
            "UPDATE billets SET vol_id = ?, siege = ?, prix_paye = ? "
            "WHERE id = ? AND passager_id = ? AND statut = 'confirmé'",
            (v["nouveau_id"], siege, nouveau_paye, v["billet_id"], pid))
        con.execute("UPDATE vols SET places_restantes = places_restantes - 1 "
                    "WHERE id = ? AND places_restantes > 0", (v["nouveau_id"],))
        con.execute("UPDATE vols SET places_restantes = "
                    "MIN(capacite, places_restantes + 1) WHERE id = ?",
                    (v["vol_actuel_id"],))
        con.commit()
    except sqlite3.Error as e:
        con.rollback()
        return f"Erreur lors de la modification : {e}"
    finally:
        con.close()
    return (f"✅ **Billet modifié** : {v['numero_actuel']} ➜ "
            f"**{v['numero_nouveau']}** le {v['date_nouveau']} à "
            f"{v['heure_nouveau']}, siège {siege}.\n\n"
            f"💰 Total payé pour le changement : **{v['total']:g} DT** "
            f"(frais {v['frais']:g} DT + différence {v['difference']:g} DT).")