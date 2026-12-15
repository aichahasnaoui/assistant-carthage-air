import shutil, sqlite3, tempfile
import outils
import outils_actions as oa

tmp = tempfile.mktemp(suffix=".sqlite")
shutil.copy(outils.DB_PATH, tmp)
outils.DB_PATH = tmp          # tout le code lit outils.DB_PATH à l'appel


def preparer(pid, numero):
    outils.fixer_passager(pid)
    oa.ANNULATIONS_EN_ATTENTE.clear()
    msg = oa.preparer_annulation.invoke({"numero_vol": numero})
    return msg, (oa.ANNULATIONS_EN_ATTENTE[0] if oa.ANNULATIONS_EN_ATTENTE else None)


def verif(nom, ok):
    print(("OK   " if ok else "ECHEC"), nom)


m, a = preparer("P1002", "CT116");  verif("Light : 0 DT", a and a["remboursement"] == 0)
m, a = preparer("P1001", "CT100");  verif("Classic : 880-120 = 760", a and a["remboursement"] == 760)
m, a = preparer("P1004", "CT136");  verif("Flex : 775 intégral", a and a["remboursement"] == 775)
m, a = preparer("P1003", "CT108");  verif("Vol annulé : 730 intégral", a and a["remboursement"] == 730)
m, a = preparer("P1006", "CT100");  verif("Sécurité : billet d'un autre refusé", a is None)
m, a = preparer("P1005", "CT146");  verif("Vol du jour (retardé) : refus délai", a is None)
print(m)

# Exécution réelle sur la copie (Flex, P1004)
m, a = preparer("P1004", "CT136")
con = sqlite3.connect(tmp)
avant = con.execute("SELECT places_restantes FROM vols WHERE numero='CT136' "
                    "AND id=(SELECT vol_id FROM billets WHERE id=?)", (a["billet_id"],)).fetchone()[0]
print(oa.executer_annulation(a["billet_id"]))
statut = con.execute("SELECT statut FROM billets WHERE id=?", (a["billet_id"],)).fetchone()[0]
apres = con.execute("SELECT places_restantes FROM vols WHERE id=(SELECT vol_id FROM billets WHERE id=?)",
                    (a["billet_id"],)).fetchone()[0]
verif("Billet passé à 'annulé'", statut == "annulé")
verif("Place libérée (+1)", apres == avant + 1)
print(oa.executer_annulation(a["billet_id"]))   # 2e fois : doit refuser
outils.fixer_passager("P1001")
print(oa.executer_annulation(a["billet_id"]))   # autre passager : doit refuser