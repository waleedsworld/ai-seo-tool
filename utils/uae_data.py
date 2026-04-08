"""
UAE geographic reference data for local SEO, location seeding, and admin pickers.

Brands store their own address (city/emirate) but do **not** auto-create rows here.
Use **Seed UAE Locations** (POST /api/locations/seed-uae) to populate this catalog once.
"""

# Seven UAE emirates → cities, neighborhoods/areas, and notable landmarks for content hints.
UAE_DATA = {
    "Abu Dhabi": {
        "cities": ["Abu Dhabi", "Al Ain"],
        "areas": [
            "Abu Dhabi Corniche", "Al Khalidiyah", "Al Bateen", "Saadiyat Island", "Yas Island",
            "Al Reem Island", "Mushrif", "Khalifa City", "Shakhbout City", "Masdar City",
            "Al Maryah Island", "Al Mushrif", "Tourist Club Area", "Electra Street", "Hamdan Street",
            "Al Ain Town Centre", "Al Jimi", "Al Ain Zoo area", "Jebel Hafeet approach",
        ],
        "landmarks": [
            "Sheikh Zayed Grand Mosque", "Louvre Abu Dhabi", "Emirates Palace", "Qasr Al Hosn",
            "Ferrari World Abu Dhabi", "Yas Marina Circuit",
        ],
    },
    "Dubai": {
        "cities": ["Dubai"],
        "areas": [
            "Dubai Marina", "Jumeirah Beach Residence", "Jumeirah", "Umm Suqeim", "Al Sufouh",
            "Downtown Dubai", "Business Bay", "DIFC", "Trade Centre", "City Walk", "La Mer",
            "Deira", "Bur Dubai", "Al Karama", "Oud Metha", "Garhoud", "Al Satwa", "Al Mankhool",
            "Dubai International City", "Discovery Gardens", "Green Community",
            "Motor City", "Dubai Sports City", "Dubai Studio City", "IMPZ", "Dubai Production City",
            "Jumeirah Village Circle", "Jumeirah Village Triangle", "Jumeirah Park", "Town Square",
            "Serena", "Mudon", "Remraam", "DAMAC Hills", "Arabian Ranches", "Arabian Ranches 2",
            "Dubai Hills Estate", "Mohammed Bin Rashid City", "Nad Al Sheba", "Al Barsha", "Tecom",
            "Barsha Heights", "Dubai Internet City", "Dubai Media City", "Dubai Knowledge Park",
            "The Greens", "Emirates Hills", "The Springs", "The Meadows", "The Lakes", "The Palm Jumeirah",
            "Palm Jumeirah", "Silicon Oasis", "Dubai Academic City", "Dubai Silicon Oasis",
            "Al Barari", "Al Quoz", "Al Warsan", "Nad Al Hammar", "Dubai South", "Expo City Dubai",
            "Dubai Investment Park", "Jebel Ali Village", "Bluewaters Island", "Dubai Harbour",
            "Dubai Creek Harbour", "Al Furjan", "The Villa", "Layan", "Dubailand",
        ],
        "landmarks": [
            "Burj Khalifa", "The Dubai Mall", "Dubai Frame", "Dubai Opera", "Gold Souk", "Spice Souk",
            "Dubai Marina Walk", "Ain Dubai", "Museum of the Future",
        ],
    },
    "Sharjah": {
        "cities": ["Sharjah"],
        "areas": [
            "Al Majaz", "Al Nahda", "Al Khan", "Muwaileh", "University City", "Rolla", "Al Qasimia",
            "Al Taawun", "Al Mamzar Sharjah", "Industrial Area", "Al Azra", "Kalba", "Khor Fakkan",
        ],
        "landmarks": ["Sharjah Museum of Islamic Civilization", "Al Noor Island", "Blue Souk"],
    },
    "Ajman": {
        "cities": ["Ajman"],
        "areas": [
            "Ajman City Centre", "Al Nuaimiya", "Emirates City", "Al Rawda", "Al Jurf", "Al Rashidiya",
            "Al Hamriya", "Al Bustan",
        ],
        "landmarks": ["Ajman Corniche", "Ajman Museum"],
    },
    "Umm Al Quwain": {
        "cities": ["Umm Al Quwain"],
        "areas": [
            "Umm Al Quwain City", "Al Salamah", "Al Raas", "Dreamland Aqua Park area", "Falaj Al Mualla",
        ],
        "landmarks": ["UAQ Corniche"],
    },
    "Ras Al Khaimah": {
        "cities": ["Ras Al Khaimah"],
        "areas": [
            "Al Nakheel", "Julphar", "Khuzam", "Al Hamra Village", "Mina Al Arab", "RAK Maritime City",
            "Al Dhait", "Al Rams",
        ],
        "landmarks": ["Jebel Jais", "National Museum of Ras Al Khaimah", "Al Marjan Island"],
    },
    "Fujairah": {
        "cities": ["Fujairah", "Dibba"],
        "areas": [
            "Fujairah City", "Dibba Fujairah", "Al Faseel", "Sakamkam", "Mirbah", "Qidfa",
        ],
        "landmarks": ["Fujairah Fort", "Al Bidyah Mosque", "Snoopy Island"],
    },
}


def get_all_emirates():
    """Return the seven UAE emirate names (sorted for stable API output)."""
    return sorted(UAE_DATA.keys())


def get_emirate_data(emirate: str):
    """Return cities, areas, and landmarks for one emirate (used by /api/locations/uae-data)."""
    return UAE_DATA.get(emirate, {})


def get_all_locations_flat():
    """
    Flat records for bulk seeding: one row per emirate + per city (if distinct) + per area.
    Matches Location model fields used at create time (name, emirate, city; optional type ignored by CSV).
    """
    locations: list[dict] = []
    for emirate, data in UAE_DATA.items():
        cities = data.get("cities") or []
        primary_city = cities[0] if cities else emirate
        locations.append({
            "name": emirate,
            "emirate": emirate,
            "city": primary_city,
        })
        for city in cities:
            if city and str(city).strip() != str(emirate).strip():
                locations.append({
                    "name": city,
                    "emirate": emirate,
                    "city": city,
                })
        for area in data.get("areas", []):
            locations.append({
                "name": area,
                "emirate": emirate,
                "city": primary_city,
            })
    return locations


# Software pricing models for keyword research (unchanged consumers)
PRICING_MODELS = [
    "free trial", "freemium", "per seat", "per user", "usage-based",
    "flat rate", "tiered pricing", "annual plan", "monthly subscription",
    "enterprise pricing", "open source", "self-hosted",
]

# Common software buyer intent modifiers
BUYER_INTENT_MODIFIERS = [
    "best", "top", "alternatives to", "vs", "pricing", "reviews",
    "free trial", "demo", "how to", "features", "integrations",
    "comparison", "for small business", "for enterprise", "for startups",
]
