"""Journal des actions sensibles (connexions, annulations)."""
import datetime as dt
import sqlite3
from contextlib import closing

JOURNAL_PATH = "data/journal.sqlite"


def _con():
    con = sqlite3.connect(JOURNAL_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS journal (
        id INTEGER PRIMARY KEY, horodatage TEXT NOT NULL,
        passager TEXT, action TEXT NOT NULL, detail TEXT)""")
    return con


def ecrire(passager: str | None, action: str, detail: str = "") -> None:
    with closing(_con()) as con:
        con.execute(
            "INSERT INTO journal (horodatage, passager, action, detail) VALUES (?,?,?,?)",
            (dt.datetime.now().isoformat(timespec="seconds"), passager, action, detail))
        con.commit()


def derniers(passager: str, n: int = 8) -> list:
    with closing(_con()) as con:
        return con.execute(
            "SELECT horodatage, action, detail FROM journal "
            "WHERE passager = ? ORDER BY id DESC LIMIT ?", (passager, n)).fetchall()