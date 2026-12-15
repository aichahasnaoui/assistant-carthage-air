import sqlite3

con = sqlite3.connect("data/carthage_air.sqlite")
cur = con.cursor()

tables = [r[0] for r in cur.execute(
    "SELECT name FROM sqlite_master WHERE type='table'")]

for t in tables:
    n = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"\n=== {t} ({n} lignes) ===")
    for col in cur.execute(f"PRAGMA table_info({t})"):
        print("  ", col[1], col[2])
    for row in cur.execute(f"SELECT * FROM {t} LIMIT 2"):
        print("   ex:", row)

con.close()
