# Ce script crée les index de la collection "logement".
# Un index permet à MongoDB de trouver les documents beaucoup plus vite,
# comme l'index à la fin d'un livre.
#
# Avant de le lancer, il faut installer la bibliothèque pymongo :
#     pip install pymongo
#
# Ensuite, on lance le script avec :
#     python3 setup_indexes.py

from pymongo import MongoClient


# 1. On se connecte au serveur MongoDB
# Mon MongoDB écoute sur le port 27018
client = MongoClient("mongodb://localhost:27018")

# 2. On choisit la base de données et la collection
base = client["tourisme_paris"]
collection = base["logement"]

print("Connexion réussie !")
print("Nombre de logements dans la collection :", collection.count_documents({}))


# 3. On crée les index un par un

# Index géographique : pour chercher les logements proches d'un lieu
# "2dsphere" veut dire que MongoDB calcule les distances sur la Terre
collection.create_index([("location.point", "2dsphere")])
print("Index géographique créé")

# Index sur le quartier puis le prix
# 1 veut dire "ordre croissant"
# Utile pour chercher par exemple les logements pas chers dans un quartier
collection.create_index([("location.neighbourhood_cleansed", 1), ("price", 1)])
print("Index quartier + prix créé")

# Index sur l'identifiant de l'hôte
# Utile pour retrouver tous les logements d'un même hôte
collection.create_index([("host.id", 1)])
print("Index hôte créé")

# Index sur la note des voyageurs
# -1 veut dire "ordre décroissant" (les meilleures notes en premier)
collection.create_index([("reviews.scores.rating", -1)])
print("Index note créé")

# Index sur la liste des équipements (Wifi, Kitchen, etc.)
# Comme "amenities" est une liste, MongoDB indexe chaque équipement séparément
collection.create_index([("amenities", 1)])
print("Index équipements créé")

# Index texte : pour chercher des mots dans le titre et la description
# Attention : on ne peut avoir qu'un seul index texte par collection
collection.create_index([("name", "text"), ("description", "text")])
print("Index texte créé")


# 4. On affiche la liste des index pour vérifier
print()
print("Voici les index de la collection :")
for nom_index in collection.index_information():
    print("-", nom_index)


# 5. Petit test : les 5 logements les plus proches de Notre-Dame
print()
print("Test : 5 logements à moins de 500 m de Notre-Dame")

notre_dame = [2.3499, 48.8530]   # attention : longitude d'abord, puis latitude

recherche = {
    "location.point": {
        "$near": {
            "$geometry": {"type": "Point", "coordinates": notre_dame},
            "$maxDistance": 500   # distance en mètres
        }
    }
}

resultats = collection.find(recherche).limit(5)

for logement in resultats:
    print("-", logement.get("name"), ":", logement.get("price"), "$")


# 6. On ferme la connexion
client.close()
print()
print("Terminé !")
