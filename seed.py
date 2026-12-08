"""
seed.py - builds the sample I WISH graph and saves it to wishes.rl

All data is made up: 100+ buyers, each making 6-10 wishes (~800 wishes in all),
14 product types, and dealers (electronics, kitchen, furniture, vehicles) with
several branches, each stocking real product models at their own list price.
Run:  python seed.py
"""
import random

import relate

DB_PATH = "wishes.rl"
random.seed(7)  # same data every run
N_RANDOM_BUYERS = 100
WISHES_PER_BUYER = (6, 10)

# ================================================================ places
CITIES = {
    "Hyderabad": ["Kondapur", "Gachibowli", "Madhapur", "Hitech City", "Kukatpally", "Miyapur",
                  "Nizampet", "Ameerpet", "Begumpet", "Secunderabad", "Tarnaka", "Uppal",
                  "Dilsukhnagar", "LB Nagar", "Banjara Hills", "Jubilee Hills", "Mehdipatnam",
                  "Attapur", "Manikonda", "Kompally"],
    "Bengaluru": ["Whitefield", "Marathahalli", "Indiranagar", "Koramangala", "HSR Layout",
                  "Electronic City", "Jayanagar", "Hebbal"],
}
NEXT_TO = [
    ("Kondapur", "Gachibowli"), ("Kondapur", "Madhapur"), ("Kondapur", "Hitech City"),
    ("Kondapur", "Nizampet"), ("Gachibowli", "Hitech City"), ("Gachibowli", "Manikonda"),
    ("Madhapur", "Hitech City"), ("Madhapur", "Jubilee Hills"), ("Madhapur", "Kukatpally"),
    ("Kukatpally", "Miyapur"), ("Kukatpally", "Nizampet"), ("Miyapur", "Nizampet"),
    ("Kukatpally", "Ameerpet"), ("Ameerpet", "Begumpet"), ("Ameerpet", "Banjara Hills"),
    ("Begumpet", "Secunderabad"), ("Secunderabad", "Tarnaka"), ("Tarnaka", "Uppal"),
    ("Uppal", "LB Nagar"), ("Dilsukhnagar", "LB Nagar"), ("Banjara Hills", "Jubilee Hills"),
    ("Banjara Hills", "Mehdipatnam"), ("Mehdipatnam", "Attapur"), ("Manikonda", "Attapur"),
    ("Kompally", "Secunderabad"), ("Kompally", "Miyapur"),
    ("Whitefield", "Marathahalli"), ("Marathahalli", "Indiranagar"), ("Indiranagar", "Koramangala"),
    ("Koramangala", "HSR Layout"), ("HSR Layout", "Electronic City"), ("Koramangala", "Jayanagar"),
    ("Indiranagar", "Hebbal"),
]

# ================================================================ products
CATEGORIES = {
    "TV": ["Sony", "LG", "Samsung", "TCL", "Xiaomi", "OnePlus"],
    "Fridge": ["LG", "Samsung", "Whirlpool", "Godrej", "Haier"],
    "AC": ["Daikin", "Voltas", "LG", "Blue Star", "Samsung"],
    "Washing Machine": ["LG", "Samsung", "IFB", "Bosch", "Whirlpool"],
    "Microwave": ["LG", "Samsung", "IFB", "Panasonic", "Morphy Richards"],
    "Laptop": ["Dell", "HP", "Lenovo", "Apple", "Asus"],
    "Phone": ["Apple", "Samsung", "OnePlus", "Xiaomi", "Vivo"],
    "Gas Stove": ["Prestige", "Pigeon", "Butterfly", "Sunflame", "Glen"],
    "Mixer Grinder": ["Preethi", "Prestige", "Butterfly", "Philips", "Bajaj"],
    "Water Purifier": ["Kent", "Aquaguard", "Pureit", "Livpure", "AO Smith"],
    "Mattress": ["Sleepwell", "Kurlon", "Wakefit", "Duroflex", "Sunday"],
    "Sofa": ["Urban Ladder", "Godrej Interio", "Nilkamal", "Durian", "Wakefit"],
    "Bike": ["Honda", "Hero", "Bajaj", "TVS", "Royal Enfield"],
    "Car": ["Maruti", "Hyundai", "Tata", "Mahindra", "Kia"],
}
SHOP_TYPES = {
    "electronics": ["TV", "Fridge", "AC", "Washing Machine", "Microwave", "Laptop", "Phone"],
    "kitchen": ["Gas Stove", "Mixer Grinder", "Water Purifier", "Microwave"],
    "furniture": ["Mattress", "Sofa"],
    "vehicles": ["Bike", "Car"],
}

BUDGET_RANGE = {"TV": (25000, 200000), "Fridge": (20000, 120000), "AC": (30000, 90000),
                "Washing Machine": (18000, 80000), "Microwave": (6000, 35000),
                "Laptop": (35000, 250000), "Phone": (12000, 160000), "Gas Stove": (2500, 22000),
                "Mixer Grinder": (2500, 15000), "Water Purifier": (8000, 40000),
                "Mattress": (8000, 80000), "Sofa": (15000, 150000),
                "Bike": (75000, 350000), "Car": (600000, 2500000)}
MODELS = {"TV": ["32 inch", "43 inch", "50 inch", "55 inch", "65 inch"],
          "Fridge": ["190 L", "260 L", "340 L", "420 L", "560 L"],
          "AC": ["0.8 Ton", "1 Ton", "1.5 Ton", "1.5 Ton Inverter", "2 Ton"],
          "Washing Machine": ["6 kg", "7 kg", "8 kg", "9 kg", "10 kg"],
          "Microwave": ["20 L Solo", "23 L Grill", "25 L Convection", "28 L Convection", "32 L Convection"],
          "Laptop": ["Go", "Lite", "Plus", "Pro", "Ultra"], "Phone": ["Go", "Lite", "Plus", "Pro", "Ultra"],
          "Gas Stove": ["2 Burner", "3 Burner", "3 Burner Glass", "4 Burner", "4 Burner Hob"],
          "Mixer Grinder": ["500 W", "750 W", "750 W 4 Jar", "1000 W", "Juicer Mixer"],
          "Water Purifier": ["Gravity", "RO", "RO+UV", "RO+UV+UF", "RO Copper"],
          "Mattress": ["Single Foam", "Double Foam", "Queen Spring", "King Spring", "King Memory Foam"],
          "Sofa": ["2 Seater", "3 Seater", "L-Shape", "Recliner 3 Seater", "6 Seater Set"],
          "Bike": ["100cc", "125cc", "160cc", "250cc", "350cc"],
          "Car": ["Mini", "Hatchback", "Sedan", "Compact SUV", "SUV"]}
TIER_PRICE = [0.08, 0.25, 0.45, 0.65, 0.88]   # where each model sits inside the category budget range
TIER_WARRANTY = {"Bike": [2, 3, 3, 5, 5], "Car": [3, 3, 4, 5, 5], "Mattress": [3, 5, 5, 7, 10],
                 "Sofa": [1, 1, 2, 3, 5], "Gas Stove": [1, 2, 2, 2, 3]}
DEFAULT_WARRANTY = [1, 1, 2, 2, 3]

SIMILAR = [("Sony", "LG"), ("LG", "Samsung"), ("TCL", "Xiaomi"), ("Xiaomi", "OnePlus"),
           ("Whirlpool", "Godrej"), ("Godrej", "Haier"), ("Daikin", "Blue Star"), ("Voltas", "Blue Star"),
           ("IFB", "Bosch"), ("IFB", "Panasonic"), ("Panasonic", "Morphy Richards"),
           ("Dell", "HP"), ("HP", "Lenovo"), ("Lenovo", "Asus"), ("Apple", "Samsung"), ("Vivo", "Xiaomi"),
           ("Prestige", "Pigeon"), ("Butterfly", "Sunflame"), ("Sunflame", "Glen"), ("Preethi", "Butterfly"),
           ("Philips", "Bajaj"), ("Kent", "Aquaguard"), ("Pureit", "Livpure"), ("Aquaguard", "AO Smith"),
           ("Sleepwell", "Kurlon"), ("Wakefit", "Sunday"), ("Duroflex", "Sleepwell"),
           ("Urban Ladder", "Durian"), ("Godrej Interio", "Nilkamal"),
           ("Honda", "Hero"), ("Bajaj", "TVS"), ("Maruti", "Hyundai"), ("Hyundai", "Kia"), ("Tata", "Mahindra")]

# ================================================================ hand-made demo cases
# Fixed dealers and buyers so the README examples are always the same.
DEMO_DEALERS = [
    {"name": "Sri Balaji Electronics", "branches": ["Kondapur", "Madhapur"],
     "categories": ["TV", "Fridge", "Washing Machine", "Microwave"],
     "brands": ["LG", "Samsung", "Sony", "Whirlpool", "IFB"], "free_install": True, "free_delivery": True},
    {"name": "Ameerpet Mega Store", "branches": ["Ameerpet", "Begumpet"],
     "categories": ["TV", "Fridge", "AC", "Laptop"],
     "brands": ["Sony", "TCL", "Samsung", "Godrej", "HP", "Daikin"], "free_install": True, "free_delivery": True},
    {"name": "Kondapur Kitchen World", "branches": ["Kondapur", "Gachibowli"],
     "categories": ["Gas Stove", "Mixer Grinder", "Water Purifier"],
     "brands": ["Prestige", "Pigeon", "Preethi", "Kent", "Aquaguard", "Butterfly"],
     "free_install": True, "free_delivery": True},
    {"name": "Sleep and Sit Furnishings", "branches": ["Kondapur", "Hitech City", "Kukatpally"],
     "categories": ["Mattress", "Sofa"], "brands": ["Sleepwell", "Wakefit", "Kurlon", "Urban Ladder"],
     "free_install": True, "free_delivery": True},
]
# buyer, area, category, min, max, brands, warranty, install, delivery, service, min group
DEMO_WISHES = [
    ("Ravi", "Kondapur", "TV", 50000, 90000, ["Sony", "LG", "Samsung"], 2, True, True, True, 3),
    ("Ravi", "Kondapur", "Fridge", 30000, 50000, ["LG", "Samsung"], 1, True, True, False, 3),
    ("Ravi", "Kondapur", "Washing Machine", 30000, 45000, ["LG", "IFB"], 2, True, True, True, 3),
    ("Ravi", "Kondapur", "Laptop", 60000, 90000, ["Dell", "HP", "Lenovo"], 1, False, True, True, 3),
    ("Ravi", "Kondapur", "Bike", 100000, 140000, ["Honda", "TVS"], 2, False, True, True, 3),
    ("Ravi", "Kondapur", "Gas Stove", 5000, 9000, ["Prestige", "Pigeon"], 2, True, True, False, 3),
    ("Ravi", "Kondapur", "Mattress", 25000, 45000, ["Sleepwell", "Wakefit"], 5, False, True, False, 3),
    ("Ravi", "Kondapur", "Water Purifier", 12000, 20000, ["Kent", "Aquaguard"], 1, True, True, True, 3),
    ("Priya", "Kondapur", "TV", 60000, 100000, ["LG", "Samsung"], 1, True, True, True, 3),
    ("Priya", "Kondapur", "Fridge", 35000, 60000, ["Samsung"], 1, False, True, False, 3),
    ("Priya", "Kondapur", "Mattress", 30000, 50000, ["Wakefit", "Duroflex"], 3, False, True, False, 3),
    ("Priya", "Kondapur", "Gas Stove", 6000, 10000, ["Prestige"], 1, True, True, False, 3),
    ("Priya", "Kondapur", "Sofa", 40000, 70000, ["Urban Ladder"], 1, True, True, False, 3),
    ("Priya", "Kondapur", "Microwave", 10000, 16000, ["LG", "IFB"], 1, False, True, False, 3),
    ("Arjun", "Kondapur", "TV", 45000, 80000, ["Sony", "LG"], 2, True, False, False, 3),
    ("Arjun", "Kondapur", "Washing Machine", 28000, 40000, ["LG", "Samsung"], 1, True, True, False, 3),
    ("Arjun", "Kondapur", "Laptop", 55000, 85000, ["Dell", "Asus"], 1, False, False, False, 3),
    ("Arjun", "Kondapur", "Mattress", 28000, 40000, ["Sleepwell"], 5, False, True, False, 3),
    ("Arjun", "Kondapur", "Water Purifier", 13000, 18000, ["Kent"], 1, True, True, False, 3),
    ("Arjun", "Kondapur", "Phone", 30000, 50000, ["OnePlus", "Samsung"], 1, False, True, False, 3),
    ("Meena", "Tarnaka", "TV", 140000, 180000, ["Sony"], 2, True, True, True, 4),
    ("Meena", "Tarnaka", "AC", 45000, 60000, ["Daikin"], 2, True, True, True, 4),
    ("Meena", "Tarnaka", "Sofa", 60000, 90000, ["Godrej Interio"], 2, False, True, False, 4),
    ("Meena", "Tarnaka", "Mixer Grinder", 5000, 8000, ["Preethi"], 2, False, True, False, 4),
    ("Meena", "Tarnaka", "Phone", 70000, 110000, ["Apple"], 1, False, True, True, 4),
    ("Meena", "Tarnaka", "Microwave", 15000, 22000, ["Samsung", "LG"], 1, False, True, False, 4),
    ("Farooq", "Secunderabad", "TV", 130000, 170000, ["Sony", "Samsung"], 1, True, True, False, 3),
    ("Lalitha", "Uppal", "TV", 135000, 175000, ["Sony", "LG"], 1, False, True, True, 3),
]

FIRST = ["Anil", "Bhavya", "Chaitanya", "Deepa", "Eshwar", "Farah", "Gopi", "Harika", "Imran", "Jyothi",
         "Karthik", "Lavanya", "Mahesh", "Nandini", "Omkar", "Pooja", "Rajesh", "Sowmya", "Tarun", "Usha",
         "Vamsi", "Yash", "Zoya", "Abhinav", "Bindu", "Charan", "Divya", "Ganesh", "Hema", "Lokesh",
         "Madhavi", "Naveen", "Pranitha", "Rohit", "Swathi", "Teja", "Vineela", "Sravan", "Keerthi", "Ayesha"]
LAST = ["R", "K", "S", "M", "P", "V", "N", "T"]
SHOP_NAMES = {
    "electronics": ["Sai Digital", "Bajaj Electronics Hub", "Vijay Sales Point", "Sangeetha Mobiles Plus",
                    "Lot Mobiles Corner", "Reliance Digital Store", "Croma Corner", "Happi Home Appliances",
                    "Venkateshwara Electronics", "Lakshmi Home World", "Pai Electronics", "Girias Home",
                    "Poorvika Gadgets", "Big C Appliances", "Ganesh Cool Corner", "Metro Home Studio"],
    "kitchen": ["Annapurna Kitchenware", "Sri Sai Home Needs", "Pure Water Solutions", "Ruchi Kitchen Mart",
                "Gruha Kitchen Store", "City Kitchen Depot", "Aqua Care Centre", "Nalabhima Appliances"],
    "furniture": ["Comfort Sleep Gallery", "Royal Oak Corner", "Sofa Studio", "Dream Beds",
                  "Home Town Furnish", "Greenwood Furniture", "Nest and Rest"],
    "vehicles": ["Varun Motors", "Lakshmi Hyundai", "Kun Auto", "Sree Bikes", "Royal Riders",
                 "Pavan TVS", "Mahavir Motors", "Kia Deccan", "Vijaya Honda", "Hero Point"],
}


# ================================================================ generators
def make_products():
    products = []
    for cat, brands in CATEGORIES.items():
        lo, hi = BUDGET_RANGE[cat]
        for brand in brands:
            for tier, model in enumerate(MODELS[cat]):
                price = int((lo + (hi - lo) * TIER_PRICE[tier]) * random.uniform(0.85, 1.15) / 100) * 100
                warranty = TIER_WARRANTY.get(cat, DEFAULT_WARRANTY)[tier]
                products.append({"name": f"{brand} {cat} {model}", "brand": brand, "category": cat,
                                 "mrp": price, "warranty": warranty})
    return products


def make_service_centres():
    brands = sorted({b for bs in CATEGORIES.values() for b in bs})
    centres = {b: random.sample(CITIES["Hyderabad"], random.randint(1, 4)) +
               random.sample(CITIES["Bengaluru"], random.randint(0, 2)) for b in brands}
    for brand, areas in {"Sony": ["Madhapur", "Ameerpet", "Tarnaka"], "LG": ["Kondapur"],
                         "Kent": ["Kondapur"], "IFB": ["Hitech City"]}.items():
        centres[brand] = sorted(set(centres[brand]) | set(areas))
    return centres


def random_shop(name, shop_type):
    city = random.choices(list(CITIES), weights=[3, 1])[0]
    cats = SHOP_TYPES[shop_type]
    cats = random.sample(cats, random.randint(2, min(5, len(cats)))) if len(cats) > 2 else cats
    pool = sorted({b for c in cats for b in CATEGORIES[c]})
    brands = random.sample(pool, min(len(pool), random.randint(3, 8)))
    return {"name": name, "branches": random.sample(CITIES[city], random.randint(1, 4)), "categories": cats,
            "brands": brands, "free_install": random.random() < 0.6, "free_delivery": random.random() < 0.75}


def random_vehicle_dealer(name):
    city = random.choices(list(CITIES), weights=[3, 1])[0]
    cat = random.choice(SHOP_TYPES["vehicles"])
    return {"name": name, "branches": random.sample(CITIES[city], random.randint(1, 3)), "categories": [cat],
            "brands": [random.choice(CATEGORIES[cat])], "free_install": False,
            "free_delivery": random.random() < 0.5}


def make_dealers():
    dealers = list(DEMO_DEALERS)
    for shop_type in ["electronics", "kitchen", "furniture"]:
        dealers += [random_shop(n, shop_type) for n in SHOP_NAMES[shop_type]]
    dealers += [random_vehicle_dealer(n) for n in SHOP_NAMES["vehicles"]]
    return dealers


def random_wish(name, area, cat):
    lo, hi = BUDGET_RANGE[cat]
    step = (hi - lo) / 20
    start = lo + step * random.randint(0, 13)
    end = start + step * random.randint(2, 6)
    return (name, area, cat, int(start / 100) * 100, int(end / 100) * 100,
            random.sample(CATEGORIES[cat], random.randint(1, 3)), random.choice([1, 1, 2, 3]),
            random.random() < 0.6, random.random() < 0.7, random.random() < 0.4, random.choice([3, 3, 4, 5]))


def random_buyer_wishes(name):
    """One buyer, one home area, 6-10 wishes - each for a different product."""
    city = random.choices(list(CITIES), weights=[3, 1])[0]
    area = random.choice(CITIES[city])
    cats = random.sample(list(CATEGORIES), random.randint(*WISHES_PER_BUYER))
    return [random_wish(name, area, c) for c in cats]


def make_wishes():
    wishes = list(DEMO_WISHES)
    names = random.sample([f"{f} {l}" for f in FIRST for l in LAST], N_RANDOM_BUYERS)
    for name in names:
        wishes += random_buyer_wishes(name)
    return wishes


# ================================================================ loaders
def fresh_db():
    db = relate.connect(DB_PATH)
    db.execute("MATCH (n) DETACH DELETE n")  # start clean every run
    db.commit()
    return db


def load_places(db):
    for city, areas in CITIES.items():
        db.execute("MERGE (:City {name: $c})", {"c": city})
        db.execute("UNWIND $areas AS a MATCH (c:City {name: $c}) "
                   "MERGE (x:Area {name: a}) MERGE (x)-[:PART_OF]->(c)", {"areas": areas, "c": city})
    db.execute("UNWIND $pairs AS p MATCH (a:Area {name: p[0]}), (b:Area {name: p[1]}) MERGE (a)-[:NEXT_TO]->(b)",
               {"pairs": [list(p) for p in NEXT_TO]})


def load_catalogue(db, products, centres):
    for cat, brands in CATEGORIES.items():
        db.execute("MERGE (:Category {name: $c})", {"c": cat})
        db.execute("UNWIND $brands AS b MATCH (c:Category {name: $c}) "
                   "MERGE (x:Brand {name: b}) MERGE (x)-[:MAKES]->(c)", {"brands": brands, "c": cat})
    db.execute("UNWIND $pairs AS p MATCH (a:Brand {name: p[0]}), (b:Brand {name: p[1]}) MERGE (a)-[:SIMILAR_TO]->(b)",
               {"pairs": [list(p) for p in SIMILAR]})
    db.execute("UNWIND $rows AS r MATCH (b:Brand {name: r.brand}), (c:Category {name: r.category}) "
               "CREATE (p:Product {name: r.name, mrp: r.mrp, warranty: r.warranty}) "
               "CREATE (p)-[:OF_BRAND]->(b) CREATE (p)-[:IS_A]->(c)", {"rows": products})
    rows = [{"brand": b, "area": a} for b, areas in centres.items() for a in areas]
    db.execute("UNWIND $rows AS r MATCH (b:Brand {name: r.brand}), (a:Area {name: r.area}) "
               "MERGE (b)-[:SERVICE_CENTRE_IN]->(a)", {"rows": rows})


def load_dealers(db, dealers, products):
    for d in dealers:
        db.execute("CREATE (:Dealer {name: $n, free_install: $fi, free_delivery: $fd})",
                   {"n": d["name"], "fi": d["free_install"], "fd": d["free_delivery"]})
        db.execute("UNWIND $areas AS a MATCH (d:Dealer {name: $n}), (x:Area {name: a}) CREATE (d)-[:HAS_BRANCH_IN]->(x)",
                   {"areas": d["branches"], "n": d["name"]})
        stock = [{"p": p["name"], "price": int(p["mrp"] * random.uniform(0.93, 1.05) / 100) * 100}
                 for p in products if p["category"] in d["categories"] and p["brand"] in d["brands"]]
        db.execute("UNWIND $stock AS s MATCH (d:Dealer {name: $n}), (p:Product {name: s.p}) "
                   "CREATE (d)-[:STOCKS {price: s.price}]->(p)", {"stock": stock, "n": d["name"]})


def load_wishes(db, wishes):
    rows = []
    for i, w in enumerate(wishes, start=1):
        name, area, cat, lo, hi, brands, warranty, install, delivery, service, group = w
        rows.append({"id": f"W{i:03d}", "buyer": name, "area": area, "cat": cat, "lo": lo, "hi": hi,
                     "brands": brands, "wa": warranty, "fi": install, "fd": delivery, "sv": service, "g": group})
    db.execute("UNWIND $rows AS r MERGE (:Buyer {name: r.buyer})", {"rows": rows})
    db.execute(
        "UNWIND $rows AS r MATCH (b:Buyer {name: r.buyer}), (a:Area {name: r.area}), (c:Category {name: r.cat}) "
        "CREATE (b)-[:WISHES]->(w:Wish {id: r.id, min: r.lo, max: r.hi, min_warranty: r.wa, free_install: r.fi, "
        "free_delivery: r.fd, service_nearby: r.sv, min_group: r.g, status: 'open'}) "
        "CREATE (w)-[:FOR]->(c) CREATE (w)-[:IN]->(a)", {"rows": rows})
    db.execute("UNWIND $rows AS r UNWIND r.brands AS b MATCH (w:Wish {id: r.id}), (x:Brand {name: b}) "
               "CREATE (w)-[:ACCEPTS]->(x)", {"rows": rows})


def main():
    db = fresh_db()
    products = make_products()
    load_places(db)
    load_catalogue(db, products, make_service_centres())
    load_dealers(db, make_dealers(), products)
    load_wishes(db, make_wishes())
    db.commit()
    rows = db.execute("MATCH (n) RETURN labels(n)[0] AS kind, count(*) AS how_many ORDER BY kind")
    lines = [f"{r['kind']:<10} {r['how_many']}" for r in rows]
    links = list(db.execute("MATCH ()-[r]->() RETURN count(r) AS n"))[0]["n"]
    lines.append(f"{'Links':<10} {links}")
    db.close()
    report = "Graph saved to wishes.rl\n" + "\n".join(lines) + "\n"
    print(report)
    with open("seed_output.txt", "w") as f:
        f.write(report)


if __name__ == "__main__":
    main()
