"""
make_picture.py - reads wishes.rl (Relate) and writes picture.html,
a step-by-step picture of the whole flow:

  Step 0  the spreadsheet way (how many linked sheets one match needs)
  Step 1  one buyer (Ravi) and his wishes
  Step 2  everyone's wishes
  Step 3  wishes sorted by product, and Ravi's groups
  Step 4  dealers, their branches and stock
  Step 5  each of Ravi's groups matched to a dealer and product

Run after seed.py:   python make_picture.py   then open picture.html in a browser
"""
import json
import re

import relate

from matcher import match_wish, price_note, rupees

DB_PATH = "wishes.rl"
DEMO_BUYER = "Ravi"
SHOP_TYPE = {"TV": "electronics", "Fridge": "electronics", "AC": "electronics",
             "Washing Machine": "electronics", "Microwave": "electronics", "Laptop": "electronics",
             "Phone": "electronics", "Gas Stove": "home", "Mixer Grinder": "home",
             "Water Purifier": "home", "Mattress": "home", "Sofa": "home", "Bike": "vehicles", "Car": "vehicles"}


def q(db, cypher, params=None):
    return list(db.execute(cypher, params or {}))


def one(db, cypher):
    return q(db, cypher)[0]["n"]


def sheet_counts(db):
    return [
        ("Buyers", one(db, "MATCH (n:Buyer) RETURN count(n) AS n")),
        ("Wishes", one(db, "MATCH (n:Wish) RETURN count(n) AS n")),
        ("Wish-Brands", one(db, "MATCH (:Wish)-[r:ACCEPTS]->() RETURN count(r) AS n")),
        ("Areas", one(db, "MATCH (n:Area) RETURN count(n) AS n")),
        ("Next-door areas", one(db, "MATCH ()-[r:NEXT_TO]->() RETURN count(r) AS n")),
        ("Dealers", one(db, "MATCH (n:Dealer) RETURN count(n) AS n")),
        ("Dealer branches", one(db, "MATCH ()-[r:HAS_BRANCH_IN]->() RETURN count(r) AS n")),
        ("Dealer stock + prices", one(db, "MATCH ()-[r:STOCKS]->() RETURN count(r) AS n")),
        ("Products", one(db, "MATCH (n:Product) RETURN count(n) AS n")),
        ("Service centres", one(db, "MATCH ()-[r:SERVICE_CENTRE_IN]->() RETURN count(r) AS n")),
    ]


def all_wishes(db):
    rows = q(db, """MATCH (b:Buyer)-[:WISHES]->(w:Wish)-[:FOR]->(c:Category)
                    RETURN w.id AS id, b.name AS buyer, c.name AS cat ORDER BY id""")
    return [{"id": r["id"], "cat": r["cat"], "type": SHOP_TYPE[r["cat"]], "ravi": r["buyer"] == DEMO_BUYER}
            for r in rows]


MAIN_ELECTRONICS = {"TV", "Fridge", "AC", "Washing Machine", "Laptop", "Phone"}  # microwave is sold by both kinds


def dealer_type(cats):
    if any(SHOP_TYPE[c] == "vehicles" for c in cats):
        return "vehicles"
    return "electronics" if MAIN_ELECTRONICS & set(cats) else "home"


def all_dealers(db):
    rows = q(db, """MATCH (d:Dealer)-[:STOCKS]->(p:Product)-[:IS_A]->(c:Category)
                    WITH d, collect(DISTINCT c.name) AS cats, count(DISTINCT p) AS products
                    MATCH (d)-[:HAS_BRANCH_IN]->(a:Area)
                    RETURN d.name AS name, cats, products, collect(a.name) AS branches ORDER BY name""")
    return [{"name": r["name"], "type": dealer_type(r["cats"]), "cats": sorted(r["cats"]),
             "products": r["products"], "branches": sorted(r["branches"])} for r in rows]


def group_members(db, wish_id):
    rows = q(db, """MATCH (b:Buyer)-[:WISHES]->(w:Wish)-[:MEMBER_OF]->(:Group {id: $g})
                    RETURN w.id AS id, b.name AS buyer""", {"g": "G-" + wish_id})
    return [{"id": r["id"], "buyer": r["buyer"]} for r in rows]


def ravi_wishes(db):
    rows = q(db, """MATCH (:Buyer {name: $n})-[:WISHES]->(w:Wish)-[:FOR]->(c:Category), (w)-[:ACCEPTS]->(b:Brand)
                    RETURN w.id AS id, c.name AS cat, w.min AS min, w.max AS max, collect(b.name) AS brands
                    ORDER BY id""", {"n": DEMO_BUYER})
    out = []
    for r in rows:
        _, info = match_wish(db, r["id"])  # same logic as matcher.py; also re-saves the group
        group = q(db, "MATCH (g:Group {id: $g}) RETURN g.price_min AS lo, g.price_max AS hi",
                  {"g": "G-" + r["id"]})
        best = info.get("best")
        out.append({
            "id": r["id"], "cat": r["cat"], "type": SHOP_TYPE[r["cat"]],
            "budget": f"{rupees(r['min'])}-{rupees(r['max'])}", "brands": sorted(r["brands"]),
            "step": info.get("step"), "size": info.get("size", 1),
            "price": f"{rupees(group[0]['lo'])}-{rupees(group[0]['hi'])}" if group else "",
            "members": group_members(db, r["id"]),
            "best": {"product": best["product"], "dealer": best["dealer"], "note": price_note(best),
                     "gaps": best["gaps"]} if best else None,
            "dealers": sorted(info.get("dealers", [])),
        })
    return out


def run_summary(db):
    """Groups come from the graph; 'with a product nearby' comes from the last `matcher.py --all` run, if any."""
    wishes = one(db, "MATCH (n:Wish) RETURN count(n) AS n")
    grouped = one(db, "MATCH (n:Group) RETURN count(n) AS n")
    found = re.search(r"product in stock nearby: (\d+)", open("matcher_output.txt").read())
    return {"grouped": grouped, "waiting": wishes - grouped, "with_product": int(found.group(1)) if found else None}


def main():
    db = relate.connect(DB_PATH)
    data = {"sheets": sheet_counts(db), "wishes": all_wishes(db), "dealers": all_dealers(db),
            "summary": run_summary(db), "ravi": ravi_wishes(db),
            "categories": sorted(SHOP_TYPE, key=lambda c: (list(SHOP_TYPE).index(c)))}
    db.close()
    page = open("picture_template.html").read().replace("/*DATA*/null", json.dumps(data))
    with open("picture.html", "w") as f:
        f.write(page)
    print(f"picture.html written: {len(data['wishes'])} wishes, {len(data['dealers'])} dealers, "
          f"{len(data['ravi'])} of {DEMO_BUYER}'s wishes")


if __name__ == "__main__":
    main()
