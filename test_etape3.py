from datetime import date, timedelta

from outils import calculer_cout_modification, meteo_destination

print("=== Calcul T05 : Light 785 -> 910 (attendu : 205 DT) ===")
print(calculer_cout_modification.invoke(
    {"famille": "Light", "prix_paye": 785, "nouveau_prix": 910}))

print("\n=== Calcul T03 : Classic 880 -> 960 (attendu : 120 DT) ===")
print(calculer_cout_modification.invoke(
    {"famille": "Classic", "prix_paye": 880, "nouveau_prix": 960}))

print("\n=== Flex, vol moins cher (attendu : 0 DT) ===")
print(calculer_cout_modification.invoke(
    {"famille": "Flex", "prix_paye": 775, "nouveau_prix": 700}))

print("\n=== Vol annulé par la compagnie (attendu : gratuit) ===")
print(calculer_cout_modification.invoke(
    {"famille": "Classic", "prix_paye": 730, "nouveau_prix": 960,
     "vol_annule_par_compagnie": True}))

print("\n=== Famille inconnue ===")
print(calculer_cout_modification.invoke(
    {"famille": "Premium", "prix_paye": 500, "nouveau_prix": 600}))

demain = (date.today() + timedelta(days=1)).isoformat()
print(f"\n=== Météo Paris le {demain} ===")
print(meteo_destination.invoke({"ville": "Paris", "date": demain}))

print("\n=== Météo trop lointaine ===")
lointain = (date.today() + timedelta(days=40)).isoformat()
print(meteo_destination.invoke({"ville": "Paris", "date": lointain}))

print("\n=== Ville inconnue ===")
print(meteo_destination.invoke({"ville": "Xyzzyville", "date": demain}))