import shutil, sqlite3, tempfile
import outils
import outils_actions as oa

tmp = tempfile.mktemp(suffix=".sqlite")
shutil.copy(outils.DB_PATH, tmp)
outils.DB_PATH = tmp
con = sqlite3.connect(tmp)


def date_billet(pid, numero):
    return con.execute(
        "SELECT v.date_depart FROM billets b JOIN vols v ON v.id=b.vol_id "
        "WHERE b.passager_id=? AND v.numero=? AND b.statut='confirmé'",
        (pid, numero)).fetchone()[0]


def preparer(pid, actuel, nouveau, date_nv):
    outils.fixer_passager(pid)
    oa.MODIFICATIONS_EN_ATTENTE.clear()
    msg = oa.preparer_modification.invoke({
        "numero_vol_actuel": actuel, "numero_nouveau_vol": nouveau,
        "date_nouveau_vol": date_nv})
    return msg, (oa.MODIFICATIONS_EN_ATTENTE[0] if oa.MODIFICATIONS_EN_ATTENTE else None)


def verif(nom, ok):
    print(("OK   " if ok else "ECHEC"), nom)


j1 = date_billet("P1001", "CT100")
m, d = preparer("P1001", "CT100", "CT102", j1)
verif("Classic 880 -> 935 : 40 + 55 = 95", d and d["total"] == 95)
m, d = preparer("P1001", "CT100", "CT104", j1)
verif("Vol complet refusé", d is None); print("  ", m)
m, d = preparer("P1001", "CT100", "CT100", j1)
verif("Même vol refusé", d is None)
m, d = preparer("P1006", "CT100", "CT102", j1)
verif("Billet d'un autre passager refusé", d is None)

j2 = date_billet("P1002", "CT116")
j2b = con.execute("SELECT date(?, '+1 day')", (j2,)).fetchone()[0]
m, d = preparer("P1002", "CT116", "CT116", j2b)
verif("Light 785 -> 910 : 80 + 125 = 205", d and d["total"] == 205)

j3 = date_billet("P1003", "CT108")
m, d = preparer("P1003", "CT108", "CT106", j3)
verif("Vol annulé par la compagnie : gratuit", d and d["total"] == 0)

# Exécution réelle sur la copie
m, d = preparer("P1001", "CT100", "CT102", j1)
av = con.execute("SELECT places_restantes FROM vols WHERE id=?", (d["nouveau_id"],)).fetchone()[0]
print(oa.executer_modification(d))
vol, paye = con.execute("SELECT vol_id, prix_paye FROM billets WHERE id=?", (d["billet_id"],)).fetchone()
ap = con.execute("SELECT places_restantes FROM vols WHERE id=?", (d["nouveau_id"],)).fetchone()[0]
verif("Billet déplacé sur le nouveau vol", vol == d["nouveau_id"])
verif("Prix payé mis à jour (935)", paye == 935)
verif("Place prise sur le nouveau vol (-1)", ap == av - 1)
print(oa.executer_modification(d))   # 2e fois : l'ancien vol ne correspond plus