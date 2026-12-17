#!/usr/bin/env python3
"""
Convertit un export Inside Airbnb (listings.csv) en JSON Lines prêt pour MongoDB.

Usage :
    python3 csv_to_mongo.py listings.csv listings.json
    mongoimport --uri "mongodb://localhost:27017" --db airbnb --collection listings \
                --file listings.json --drop

Le fichier de sortie contient un document par ligne, en Extended JSON
(dates au format {"$date": ...}) que mongoimport comprend nativement.
"""
import ast
import csv
import json
import re
import sys

csv.field_size_limit(10**9)

NULLS = {"", "N/A", "n/a", "NaN", "nan", "None"}


# ---------- convertisseurs de types ----------
def s(v):
    """Texte nettoyé, None si vide."""
    if v is None or v.strip() in NULLS:
        return None
    v = v.replace("<br />", "\n").replace("<br/>", "\n").replace("<br>", "\n")
    return v.strip()


def i(v):
    v = s(v)
    if v is None:
        return None
    try:
        return int(float(v))
    except ValueError:
        return None


def f(v):
    v = s(v)
    if v is None:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def money(v):
    v = s(v)
    if v is None:
        return None
    try:
        return float(re.sub(r"[^\d.\-]", "", v))
    except ValueError:
        return None


def pct(v):
    v = s(v)
    if v is None:
        return None
    try:
        return float(v.rstrip("%")) / 100
    except ValueError:
        return None


def b(v):
    v = s(v)
    if v is None:
        return None
    return {"t": True, "f": False}.get(v.lower())


def date(v):
    v = s(v)
    if v is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return None
    return {"$date": f"{v}T00:00:00Z"}


def lst(v):
    """Listes stockées en texte : JSON ["a","b"] ou Python ['a','b']."""
    v = s(v)
    if v is None:
        return []
    for parser in (json.loads, ast.literal_eval):
        try:
            out = parser(v)
            if isinstance(out, list):
                return [str(x) for x in out]
        except Exception:
            pass
    return []


def clean(d):
    """Supprime récursivement les champs None et les sous-documents vides."""
    if isinstance(d, dict):
        out = {}
        for k, val in d.items():
            val = clean(val)
            if val is None or val == {}:
                continue
            out[k] = val
        return out
    return d


# ---------- mapping ligne CSV -> document ----------
def to_doc(r):
    lat, lon = f(r.get("latitude")), f(r.get("longitude"))
    doc = {
        "_id": i(r["id"]),
        "listing_url": s(r.get("listing_url")),
        "name": s(r.get("name")),
        "description": s(r.get("description")),
        "neighborhood_overview": s(r.get("neighborhood_overview")),
        "picture_url": s(r.get("picture_url")),
        "property_type": s(r.get("property_type")),
        "room_type": s(r.get("room_type")),
        "accommodates": i(r.get("accommodates")),
        "bathrooms": f(r.get("bathrooms")),
        "bathrooms_text": s(r.get("bathrooms_text")),
        "bedrooms": i(r.get("bedrooms")),
        "beds": i(r.get("beds")),
        "amenities": lst(r.get("amenities")),
        "price": money(r.get("price")),
        "license": s(r.get("license")),
        "instant_bookable": b(r.get("instant_bookable")),
        "scrape": {
            "id": s(r.get("scrape_id")),
            "last_scraped": date(r.get("last_scraped")),
            "source": s(r.get("source")),
            "calendar_last_scraped": date(r.get("calendar_last_scraped")),
        },
        "host": {
            "id": i(r.get("host_id")),
            "url": s(r.get("host_url")),
            "name": s(r.get("host_name")),
            "since": date(r.get("host_since")),
            "location": s(r.get("host_location")),
            "about": s(r.get("host_about")),
            "response_time": s(r.get("host_response_time")),
            "response_rate": pct(r.get("host_response_rate")),
            "acceptance_rate": pct(r.get("host_acceptance_rate")),
            "is_superhost": b(r.get("host_is_superhost")),
            "thumbnail_url": s(r.get("host_thumbnail_url")),
            "picture_url": s(r.get("host_picture_url")),
            "neighbourhood": s(r.get("host_neighbourhood")),
            "listings_count": i(r.get("host_listings_count")),
            "total_listings_count": i(r.get("host_total_listings_count")),
            "verifications": lst(r.get("host_verifications")),
            "has_profile_pic": b(r.get("host_has_profile_pic")),
            "identity_verified": b(r.get("host_identity_verified")),
            "calculated_listings_count": {
                "total": i(r.get("calculated_host_listings_count")),
                "entire_homes": i(r.get("calculated_host_listings_count_entire_homes")),
                "private_rooms": i(r.get("calculated_host_listings_count_private_rooms")),
                "shared_rooms": i(r.get("calculated_host_listings_count_shared_rooms")),
            },
        },
        "location": {
            "neighbourhood": s(r.get("neighbourhood")),
            "neighbourhood_cleansed": s(r.get("neighbourhood_cleansed")),
            "neighbourhood_group": s(r.get("neighbourhood_group_cleansed")),
            # GeoJSON : [longitude, latitude] — utilisable avec un index 2dsphere
            "point": {"type": "Point", "coordinates": [lon, lat]}
            if lat is not None and lon is not None else None,
        },
        "nights": {
            "minimum": i(r.get("minimum_nights")),
            "maximum": i(r.get("maximum_nights")),
            "minimum_minimum": i(r.get("minimum_minimum_nights")),
            "maximum_minimum": i(r.get("maximum_minimum_nights")),
            "minimum_maximum": i(r.get("minimum_maximum_nights")),
            "maximum_maximum": i(r.get("maximum_maximum_nights")),
            "minimum_avg_ntm": f(r.get("minimum_nights_avg_ntm")),
            "maximum_avg_ntm": f(r.get("maximum_nights_avg_ntm")),
        },
        "availability": {
            "has_availability": b(r.get("has_availability")),
            "calendar_updated": s(r.get("calendar_updated")),
            "days_30": i(r.get("availability_30")),
            "days_60": i(r.get("availability_60")),
            "days_90": i(r.get("availability_90")),
            "days_365": i(r.get("availability_365")),
        },
        "reviews": {
            "count": i(r.get("number_of_reviews")),
            "count_ltm": i(r.get("number_of_reviews_ltm")),
            "count_l30d": i(r.get("number_of_reviews_l30d")),
            "first": date(r.get("first_review")),
            "last": date(r.get("last_review")),
            "per_month": f(r.get("reviews_per_month")),
            "scores": {
                "rating": f(r.get("review_scores_rating")),
                "accuracy": f(r.get("review_scores_accuracy")),
                "cleanliness": f(r.get("review_scores_cleanliness")),
                "checkin": f(r.get("review_scores_checkin")),
                "communication": f(r.get("review_scores_communication")),
                "location": f(r.get("review_scores_location")),
                "value": f(r.get("review_scores_value")),
            },
        },
    }
    return clean(doc)


def main(src, dst):
    ok, skipped = 0, 0
    with open(src, encoding="utf-8", newline="") as fin, \
         open(dst, "w", encoding="utf-8") as fout:
        reader = csv.DictReader(fin)
        expected = len(reader.fieldnames)
        for r in reader:
            # Ligne tronquée (colonnes manquantes) ou sans id : on l'écarte
            if None in r.values() or len(r) != expected or not s(r.get("id")):
                skipped += 1
                print(f"Ligne ignorée (incomplète) : id={r.get('id')}", file=sys.stderr)
                continue
            fout.write(json.dumps(to_doc(r), ensure_ascii=False) + "\n")
            ok += 1
    print(f"{ok} documents écrits dans {dst}, {skipped} ligne(s) ignorée(s).", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage : python3 csv_to_mongo.py <listings.csv> <sortie.json>")
    main(sys.argv[1], sys.argv[2])
