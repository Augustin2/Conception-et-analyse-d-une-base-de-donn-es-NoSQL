# Je copie et colle ce script  dans Power BI Desktop :
#   Accueil > Obtenir les données > Autre > Script Python
#
# Il lit la collection "logement" dans MongoDB et renvoie des tableaux
# pandas que Power BI importe comme des tables.
#
# Prérequis (une seule fois, dans PowerShell) :
#     py -3.12 -m pip install pymongo pandas matplotlib
# Et dans Power BI : Fichier > Options et paramètres > Options > Script Python
#     -> choisir le dossier de Python 3.12

from pymongo import MongoClient
import pandas as pd


# 1. Connexion à MongoDB (mon serveur écoute sur le port 27018)
client = MongoClient("mongodb://localhost:27018")
collection = client["tourisme_paris"]["logement"]

# 2. On ne demande que les champs utiles au tableau de bord
champs_utiles = {
    "_id": 1,
    "name": 1,
    "room_type": 1,
    "price": 1,
    "instant_bookable": 1,
    "location.neighbourhood_cleansed": 1,
    "location.point": 1,
    "availability.days_30": 1,
    "availability.has_availability": 1,
    "reviews.count": 1,
    "reviews.scores.rating": 1,
    "host.id": 1,
    "host.name": 1,
    "host.is_superhost": 1,
    "host.total_listings_count": 1,
}

# 3. Power BI n'accepte pas les données imbriquées :
#    on fabrique une ligne "à plat" par logement
lignes = []
for doc in collection.find({}, champs_utiles):
    # .get(champ, {}) évite une erreur si un sous-document est absent
    location = doc.get("location", {})
    availability = doc.get("availability", {})
    reviews = doc.get("reviews", {})
    host = doc.get("host", {})

    # Le point GeoJSON est stocké [longitude, latitude]
    coordonnees = location.get("point", {}).get("coordinates", [None, None])

    jours_libres = availability.get("days_30")
    if jours_libres is None:
        taux = None
    else:
        taux = (30 - jours_libres) / 30   # taux de réservation sur un mois

    ligne = {
        "id": doc["_id"],
        "nom": doc.get("name"),
        "type_logement": doc.get("room_type"),
        "prix": doc.get("price"),
        "reservable_instantanement": doc.get("instant_bookable"),
        "quartier": location.get("neighbourhood_cleansed"),
        "longitude": coordonnees[0],
        "latitude": coordonnees[1],
        "jours_libres_30": jours_libres,
        "taux_reservation": taux,
        "a_des_disponibilites": availability.get("has_availability"),
        "nombre_avis": reviews.get("count"),
        "note": reviews.get("scores", {}).get("rating"),
        "hote_id": host.get("id"),
        "hote_nom": host.get("name"),
        "super_hote": host.get("is_superhost") is True,
        "hote_nb_annonces_total": host.get("total_listings_count"),
    }
    lignes.append(ligne)

client.close()

# 4. Table principale : une ligne par logement
logements = pd.DataFrame(lignes)

# 5. Petite table des surfaces des quartiers (en km², bois compris)
#    pour calculer la densité dans Power BI
surfaces_km2 = {
    "Louvre": 1.83, "Bourse": 0.99, "Temple": 1.17, "Hôtel-de-Ville": 1.60,
    "Panthéon": 2.54, "Luxembourg": 2.15, "Palais-Bourbon": 4.09, "Élysée": 3.88,
    "Opéra": 2.18, "Entrepôt": 2.89, "Popincourt": 3.67, "Reuilly": 16.32,
    "Gobelins": 7.15, "Observatoire": 5.64, "Vaugirard": 8.50, "Passy": 16.37,
    "Batignolles-Monceau": 5.67, "Buttes-Montmartre": 6.01,
    "Buttes-Chaumont": 6.79, "Ménilmontant": 5.98,
}
quartiers = pd.DataFrame({
    "quartier": list(surfaces_km2.keys()),
    "surface_km2": list(surfaces_km2.values()),
})

# Power BI ne garde que les tableaux pandas (DataFrame) :
# il proposera donc les tables "logements" et "quartiers" dans le Navigateur.
