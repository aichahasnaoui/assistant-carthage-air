from datetime import date, timedelta

from outils import (consulter_mes_vols, fixer_passager, rechercher_politique,
                    rechercher_vols)

demain = (date.today() + timedelta(days=1)).isoformat()

print("=== Politique : poids valise soute ===")
print(rechercher_politique.invoke({"question": "poids valise soute"})[:300])

print("\n=== P1001 : mes vols ===")
fixer_passager("P1001")
print(consulter_mes_vols.invoke({}))

print(f"\n=== Tunis -> Paris le {demain} ===")
print(rechercher_vols.invoke(
    {"ville_depart": "Tunis", "ville_arrivee": "Paris", "date": demain}))

print("\n=== P1003 : vol annulé ===")
fixer_passager("P1003")
print(consulter_mes_vols.invoke({}))

print("\n=== Cas d'erreur ===")
print(rechercher_vols.invoke(
    {"ville_depart": "Atlantis", "ville_arrivee": "Paris", "date": demain}))
print(rechercher_vols.invoke(
    {"ville_depart": "Tunis", "ville_arrivee": "Paris", "date": "demain"}))