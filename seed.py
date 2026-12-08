"""
seed.py - builds the sample I WISH graph and saves it to wishes.rl

Everything here is made-up sample data for Hyderabad (plus a little Bengaluru).
Run:  python seed.py
"""
import random

import relate

DB_PATH = "wishes.rl"
random.seed(7)  # same data every run

# ---------------------------------------------------------------- places
CITIES = {
    "Hyderabad": ["Kondapur", "Gachibowli", "Madhapur", "Hitech City", "Kukatpally",
                  "Ameerpet", "Secunderabad", "Dilsukhnagar", "LB Nagar"],
    "Bengaluru": ["Whitefield", "Indiranagar", "Koramangala"],
}
NEXT_TO = [
    ("Kondapur", "Gachibowli"), ("Kondapur", "Madhapur"), ("Kondapur", "Hitech City"),
    ("Gachibowli", "Hitech City"), ("Madhapur", "Hitech City"), ("Madhapur", "Kukatpally"),
    ("Kukatpally", "Ameerpet"), ("Ameerpet", "Secunderabad"), ("Dilsukhnagar", "LB Nagar"),
    ("Whitefield", "Indiranagar"), ("Indiranagar", "Koramangala"),
]

# ---------------------------------------------------------------- products
CATEGORIES = {
    "TV": ["Sony", "LG", "Samsung", "TCL", "Xiaomi"],
    "Fridge": ["LG", "Samsung", "Whirlpool", "Godrej"],
    "Laptop": ["Dell", "HP", "Lenovo", "Apple"],
    "Car": ["Maruti", "Hyundai", "Tata"],
}
SIMILAR = [("Sony", "LG"), ("LG", "Samsung"), ("TCL", "Xiaomi"), ("Whirlpool", "Godrej"),
           ("Dell", "HP"), ("HP", "Lenovo"), ("Maruti", "Hyundai")]
BUDGET_RANGE = {"TV": (30000, 150000), "Fridge": (20000, 90000),
                "Laptop": (40000, 200000), "Car": (500000, 1500000)}

# brand -> areas that have an authorised service centre
SERVICE_CENTRES = {
    "Sony": ["Madhapur", "Ameerpet"], "LG": ["Kondapur", "Kukatpally", "Dilsukhnagar"],
    "Samsung": ["Hitech City", "Secunderabad", "Indiranagar"], "TCL": ["Ameerpet"],
    "Xiaomi": ["Kukatpally", "Koramangala"], "Whirlpool": ["Kukatpally"],
    "Godrej": ["Secunderabad"], "Dell": ["Hitech City"], "HP": ["Ameerpet"],
    "Lenovo": ["Madhapur"], "Apple": ["Hitech City", "Indiranagar"],
    "Maruti": ["Kukatpally", "LB Nagar"], "Hyundai": ["Gachibowli"], "Tata": ["Secunderabad"],
}

# ---------------------------------------------------------------- dealers
DEALERS = [
    {"name": "Sri Balaji Electronics", "area": "Kondapur", "sells": ["TV", "Fridge"],
     "brands": ["LG", "Samsung", "Sony", "Whirlpool"], "free_install": True, "free_delivery": True, "warranty": 2},
    {"name": "Hitech Digital World", "area": "Hitech City", "sells": ["TV", "Laptop"],
     "brands": ["Sony", "Samsung", "Dell", "HP", "Apple"], "free_install": True, "free_delivery": False, "warranty": 1},
    {"name": "Kukatpally Home Appliances", "area": "Kukatpally", "sells": ["TV", "Fridge"],
     "brands": ["LG", "Xiaomi", "Godrej", "Whirlpool"], "free_install": False, "free_delivery": True, "warranty": 1},
    {"name": "Ameerpet Mega Store", "area": "Ameerpet", "sells": ["TV", "Fridge", "Laptop"],
     "brands": ["Sony", "TCL", "Samsung", "Godrej", "HP", "Lenovo"], "free_install": True, "free_delivery": True, "warranty": 3},
    {"name": "Secunderabad Electricals", "area": "Secunderabad", "sells": ["TV", "Fridge"],
     "brands": ["Samsung", "Godrej", "LG"], "free_install": True, "free_delivery": True, "warranty": 2},
    {"name": "Dilsukhnagar TV House", "area": "Dilsukhnagar", "sells": ["TV"],
     "brands": ["LG", "TCL", "Xiaomi"], "free_install": True, "free_delivery": False, "warranty": 1},
    {"name": "Varun Motors", "area": "Kukatpally", "sells": ["Car"],
     "brands": ["Maruti"], "free_install": False, "free_delivery": True, "warranty": 3},
    {"name": "Lakshmi Hyundai", "area": "Gachibowli", "sells": ["Car"],
     "brands": ["Hyundai"], "free_install": False, "free_delivery": True, "warranty": 3},
    {"name": "Whitefield Electronics", "area": "Whitefield", "sells": ["TV", "Fridge"],
     "brands": ["Samsung", "LG", "Xiaomi"], "free_install": True, "free_delivery": True, "warranty": 2},
]

# ---------------------------------------------------------------- hand-made demo buyers
# Ravi  -> finds an exact group in Kondapur
# Meena -> no exact match; the matcher has to loosen location and budget
DEMO_WISHES = [
    ("Ravi", "Kondapur", "TV", 50000, 90000, ["Sony", "LG", "Samsung"], 2, True, True, True, 3),
    ("Ravi", "Kondapur", "Fridge", 30000, 50000, ["LG", "Samsung"], 1, True, True, False, 3),
    ("Priya", "Kondapur", "TV", 60000, 100000, ["LG", "Samsung"], 1, True, True, True, 3),
    ("Arjun", "Kondapur", "TV", 45000, 80000, ["Sony", "LG"], 2, True, False, False, 3),
    ("Priya", "Kondapur", "Fridge", 35000, 60000, ["Samsung"], 1, False, True, False, 3),
    ("Meena", "Ameerpet", "TV", 120000, 150000, ["Sony"], 2, True, True, True, 3),
    ("Kiran", "Kukatpally", "TV", 95000, 130000, ["Sony", "LG"], 1, True, True, False, 3),
    ("Sana", "Secunderabad", "TV", 100000, 135000, ["Sony", "Samsung"], 1, False, True, True, 3),
]

FIRST_NAMES = ["Anil", "Bhavya", "Chaitanya", "Deepa", "Eshwar", "Farah", "Gopi", "Harika",
               "Imran", "Jyothi", "Karthik", "Lavanya", "Mahesh", "Nandini", "Omkar", "Pooja",
               "Rajesh", "Sowmya", "Tarun", "Usha", "Vamsi", "Writi", "Yash", "Zoya",
               "Abhinav", "Bindu", "Charan", "Divya", "Ganesh", "Hema", "Lokesh", "Madhavi",
               "Naveen", "Pranitha", "Rohit", "Swathi", "Teja", "Vineela", "Sravan", "Keerthi"]


def random_wish(name):
    category = random.choice(list(CATEGORIES))
    city = random.choices(list(CITIES), weights=[5, 1])[0]
    area = random.choice(CITIES[city])
    low, high = BUDGET_RANGE[category]
    step = (high - low) // 10
    start = low + step * random.randint(0, 6)
    end = start + step * random.randint(2, 4)
    brands = random.sample(CATEGORIES[category], random.randint(1, 3))
    return (name, area, category, start, end, brands, random.choice([1, 1, 2, 3]),
            random.random() < 0.6, random.random() < 0.7, random.random() < 0.4, random.choice([3, 3, 5]))


def build_wish_list():
    wishes = list(DEMO_WISHES)
    for name in FIRST_NAMES:
        wishes.append(random_wish(name))
        if random.random() < 0.35:
            wishes.append(random_wish(name))  # some buyers wish for more than one thing
    return wishes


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
    for a, b in NEXT_TO:
        db.execute("MATCH (a:Area {name: $a}), (b:Area {name: $b}) MERGE (a)-[:NEXT_TO]->(b)", {"a": a, "b": b})


def load_products(db):
    for category, brands in CATEGORIES.items():
        db.execute("MERGE (:Category {name: $c})", {"c": category})
        db.execute("UNWIND $brands AS b MATCH (c:Category {name: $c}) "
                   "MERGE (x:Brand {name: b}) MERGE (x)-[:MAKES]->(c)", {"brands": brands, "c": category})
    for a, b in SIMILAR:
        db.execute("MATCH (a:Brand {name: $a}), (b:Brand {name: $b}) MERGE (a)-[:SIMILAR_TO]->(b)", {"a": a, "b": b})
    for brand, areas in SERVICE_CENTRES.items():
        db.execute("UNWIND $areas AS a MATCH (b:Brand {name: $b}), (x:Area {name: a}) "
                   "MERGE (b)-[:SERVICE_CENTRE_IN]->(x)", {"areas": areas, "b": brand})


def load_dealers(db):
    for d in DEALERS:
        db.execute("MATCH (a:Area {name: $area}) "
                   "CREATE (d:Dealer {name: $name, free_install: $fi, free_delivery: $fd, warranty: $w})-[:IN]->(a)",
                   {"area": d["area"], "name": d["name"], "fi": d["free_install"],
                    "fd": d["free_delivery"], "w": d["warranty"]})
        db.execute("UNWIND $cats AS c MATCH (d:Dealer {name: $n}), (x:Category {name: c}) MERGE (d)-[:SELLS]->(x)",
                   {"cats": d["sells"], "n": d["name"]})
        db.execute("UNWIND $brands AS b MATCH (d:Dealer {name: $n}), (x:Brand {name: b}) MERGE (d)-[:CARRIES]->(x)",
                   {"brands": d["brands"], "n": d["name"]})


def load_wishes(db, wishes):
    for i, w in enumerate(wishes, start=1):
        name, area, category, lo, hi, brands, warranty, install, delivery, service, group = w
        wish_id = f"W{i:03d}"
        db.execute("MERGE (:Buyer {name: $n})", {"n": name})
        db.execute(
            "MATCH (b:Buyer {name: $n}), (a:Area {name: $area}), (c:Category {name: $cat}) "
            "CREATE (b)-[:WISHES]->(w:Wish {id: $id, min: $lo, max: $hi, min_warranty: $wa, "
            "free_install: $fi, free_delivery: $fd, service_nearby: $sv, min_group: $g, status: 'open'}) "
            "CREATE (w)-[:FOR]->(c) CREATE (w)-[:IN]->(a)",
            {"n": name, "area": area, "cat": category, "id": wish_id, "lo": lo, "hi": hi, "wa": warranty,
             "fi": install, "fd": delivery, "sv": service, "g": group})
        db.execute("UNWIND $brands AS b MATCH (w:Wish {id: $id}), (x:Brand {name: b}) MERGE (w)-[:ACCEPTS]->(x)",
                   {"brands": brands, "id": wish_id})


def main():
    db = fresh_db()
    load_places(db)
    load_products(db)
    load_dealers(db)
    load_wishes(db, build_wish_list())
    db.commit()
    rows = db.execute("MATCH (n) RETURN labels(n)[0] AS kind, count(*) AS how_many ORDER BY kind")
    lines = [f"{r['kind']:<10} {r['how_many']}" for r in rows]
    rel = list(db.execute("MATCH ()-[r]->() RETURN count(r) AS n"))[0]["n"]
    lines.append(f"{'Links':<10} {rel}")
    db.close()
    report = "Graph saved to wishes.rl\n" + "\n".join(lines) + "\n"
    print(report)
    with open("seed_output.txt", "w") as f:
        f.write(report)


if __name__ == "__main__":
    main()
