"""
matcher.py - the I WISH matching agent, running on the Relate graph in wishes.rl

The flow for one wish:
  1. WISH -> WISHES   find buyers with a matching wish (same product type, a shared
                      brand, overlapping budget, same area)
  2. LOOSEN           not enough buyers? loosen ONE condition at a time:
                      next-door areas -> whole city -> budget +/-15% -> similar brands
                      (and say what to ask the buyer before loosening)
  3. GROUP            keep only buyers whose budgets ALL overlap, so the group has
                      one shared price range
  4. GROUP -> PRODUCTS  find real product models in stock at dealer branches near the
                      group, in brands the group accepts. For each: list price, the
                      discount the group must ask for, and any gaps (warranty, free
                      installation, free delivery, service centre nearby)
  5. BUNDLE           members who also want another product the same dealer stocks
  6. SAVE             write the group back into the graph

Run:
  python matcher.py W001           one wish
  python matcher.py --buyer Ravi   every wish of one buyer, plus an overview and one-stop dealers
  python matcher.py --all          every open wish, plus a summary
Output is printed and also written to matcher_output.txt
"""
import math
import sys
from collections import Counter

import relate

DB_PATH = "wishes.rl"
BUDGET_STRETCH = 0.15      # how far the budget may be loosened
MAX_DISCOUNT_ASK = 0.25    # don't propose products needing more than 25% off
MIN_DISCOUNT_ASK = 0.80    # don't propose products more than 20% below the group's range
TOP_PRODUCTS = 5


# ------------------------------------------------------------------ graph reads
def q(db, cypher, params=None):
    return list(db.execute(cypher, params or {}))


def load_wish(db, wish_id):
    rows = q(db, """
        MATCH (b:Buyer)-[:WISHES]->(w:Wish {id: $id})-[:FOR]->(c:Category),
              (w)-[:IN]->(a:Area)-[:PART_OF]->(city:City),
              (w)-[:ACCEPTS]->(br:Brand)
        RETURN b.name AS buyer, c.name AS category, a.name AS area, city.name AS city,
               w.min AS min, w.max AS max, w.min_warranty AS warranty,
               w.free_install AS install, w.free_delivery AS delivery,
               w.service_nearby AS service, w.min_group AS min_group,
               collect(br.name) AS brands""", {"id": wish_id})
    return rows[0] if rows else None


def neighbour_areas(db, area):
    rows = q(db, "MATCH (:Area {name: $a})-[:NEXT_TO]-(n:Area) RETURN collect(DISTINCT n.name) AS n", {"a": area})
    return [area] + sorted(rows[0]["n"])


def neighbours_of_all(db, areas):
    rows = q(db, "UNWIND $areas AS a MATCH (:Area {name: a})-[:NEXT_TO]-(n:Area) RETURN collect(DISTINCT n.name) AS n",
             {"areas": areas})
    return sorted(set(areas) | set(rows[0]["n"]))


def city_areas(db, city):
    rows = q(db, "MATCH (a:Area)-[:PART_OF]->(:City {name: $c}) RETURN collect(a.name) AS a", {"c": city})
    return rows[0]["a"]


def similar_brands(db, brands, category):
    rows = q(db, """
        UNWIND $brands AS name
        MATCH (:Brand {name: name})-[:SIMILAR_TO]-(s:Brand)-[:MAKES]->(:Category {name: $cat})
        RETURN collect(DISTINCT s.name) AS s""", {"brands": brands, "cat": category})
    return sorted(set(brands) | set(rows[0]["s"]))


def find_matches(db, wish_id, areas, lo, hi, brands):
    return q(db, """
        MATCH (w:Wish {id: $id})-[:FOR]->(c:Category)<-[:FOR]-(o:Wish)-[:IN]->(a:Area),
              (buyer:Buyer)-[:WISHES]->(o), (lead:Buyer)-[:WISHES]->(w)
        WHERE o.id <> $id AND buyer.name <> lead.name AND o.status = 'open'
          AND a.name IN $areas AND o.min <= $hi AND o.max >= $lo
        MATCH (o)-[:ACCEPTS]->(br:Brand) WHERE br.name IN $brands
        RETURN o.id AS wish, buyer.name AS buyer, a.name AS area, o.min AS min, o.max AS max,
               collect(br.name) AS shared
        ORDER BY wish""",
             {"id": wish_id, "areas": areas, "lo": lo, "hi": hi, "brands": brands})


def find_products(db, category, areas, brands):
    """Every model of the wanted brands, in stock at a dealer branch in or next to the group's areas."""
    return q(db, """
        MATCH (d:Dealer)-[s:STOCKS]->(p:Product)-[:IS_A]->(:Category {name: $cat}),
              (p)-[:OF_BRAND]->(b:Brand), (d)-[:HAS_BRANCH_IN]->(a:Area)
        WHERE a.name IN $areas AND b.name IN $brands
        OPTIONAL MATCH (b)-[:SERVICE_CENTRE_IN]->(sc:Area) WHERE sc.name IN $areas
        RETURN d.name AS dealer, collect(DISTINCT a.name) AS branches, p.name AS product, b.name AS brand,
               p.warranty AS warranty, s.price AS price, d.free_install AS install,
               d.free_delivery AS delivery, collect(DISTINCT sc.name) AS service_areas""",
             {"cat": category, "areas": areas, "brands": brands})


def find_bundles(db, members, category, areas):
    return q(db, """
        MATCH (b:Buyer)-[:WISHES]->(:Wish {status: 'open'})-[:FOR]->(c:Category)
        WHERE b.name IN $members AND c.name <> $cat
        WITH c, collect(DISTINCT b.name) AS buyers
        WHERE size(buyers) >= 2
        MATCH (d:Dealer)-[:STOCKS]->(:Product)-[:IS_A]->(c),
              (d)-[:STOCKS]->(:Product)-[:IS_A]->(:Category {name: $cat}),
              (d)-[:HAS_BRANCH_IN]->(a:Area)
        WHERE a.name IN $areas
        RETURN c.name AS other, buyers, collect(DISTINCT d.name) AS dealers""",
             {"members": members, "cat": category, "areas": areas})


# ------------------------------------------------------------------ graph write
def save_group(db, wish_id, step, wish_ids, price_lo, price_hi):
    group_id = "G-" + wish_id
    db.execute("MATCH (g:Group {id: $g}) DETACH DELETE g", {"g": group_id})
    db.execute("CREATE (:Group {id: $g, step: $s, price_min: $lo, price_max: $hi, status: 'proposed'})",
               {"g": group_id, "s": step, "lo": price_lo, "hi": price_hi})
    db.execute("UNWIND $ids AS i MATCH (g:Group {id: $g}), (w:Wish {id: i}) CREATE (w)-[:MEMBER_OF]->(g)",
               {"g": group_id, "ids": wish_ids})
    db.commit()
    return group_id


# ------------------------------------------------------------------ step 1-3: wish -> group
def build_steps(db, w):
    near = neighbour_areas(db, w["area"])
    city = city_areas(db, w["city"])
    lo_wide = int(w["min"] * (1 - BUDGET_STRETCH))
    hi_wide = int(w["max"] * (1 + BUDGET_STRETCH))
    similar = similar_brands(db, w["brands"], w["category"])
    extra = [b for b in similar if b not in w["brands"]]
    return [
        ("exact match", [w["area"]], w["min"], w["max"], w["brands"], ""),
        ("next-door areas", near, w["min"], w["max"], w["brands"],
         f"include areas next to {w['area']} ({', '.join(near[1:])})"),
        ("whole city", city, w["min"], w["max"], w["brands"], f"include all of {w['city']}"),
        ("budget +/-15%", city, lo_wide, hi_wide, w["brands"],
         f"stretch the budget to {rupees(lo_wide)}-{rupees(hi_wide)}"),
        ("similar brands", city, lo_wide, hi_wide, similar,
         f"also accept similar brands ({', '.join(extra)})" if extra else ""),
    ]


def overlap(m, lo, hi):
    return min(m["max"], hi) - max(m["min"], lo)


def keep_compatible(matches, lo, hi):
    """Every member's budget must overlap with EVERYONE, not just the lead.
    Add buyers one by one (biggest overlap first) while a shared price range survives."""
    kept, seen = [], set()
    for m in sorted(matches, key=lambda m: -overlap(m, lo, hi)):
        new_lo, new_hi = max(lo, m["min"]), min(hi, m["max"])
        if new_lo > new_hi or m["buyer"] in seen:
            continue
        kept.append(m)
        seen.add(m["buyer"])  # one wish per buyer
        lo, hi = new_lo, new_hi
    return kept, lo, hi


def first_step_that_works(db, wish_id, w, steps):
    needed = w["min_group"] - 1
    changes = []
    for step_no, (label, areas, lo, hi, brands, change) in enumerate(steps):
        changes = changes + [change] if change else changes
        found = find_matches(db, wish_id, areas, lo, hi, brands)
        matches, price_lo, price_hi = keep_compatible(found, lo, hi)
        if len(matches) >= needed:
            return step_no, label, changes, matches, (price_lo, price_hi)
    return None, None, changes, [], None


# ------------------------------------------------------------------ step 4: group -> products
def group_brands(w, matches):
    """Brands at least half the group (lead included) accepts, most popular first."""
    votes = Counter(w["brands"]) + Counter(b for m in matches for b in m["shared"])
    size = len(matches) + 1
    keep = [b for b, n in votes.most_common() if n >= math.ceil(size / 2)]
    return keep, votes, size


def product_gaps(p, w):
    gaps = []
    gaps += [f"warranty {p['warranty']} yr"] if p["warranty"] < w["warranty"] else []
    gaps += ["no free install"] if w["install"] and not p["install"] else []
    gaps += ["no free delivery"] if w["delivery"] and not p["delivery"] else []
    gaps += ["no service centre nearby"] if w["service"] and not p["service_areas"] else []
    return gaps


def score_products(products, w, price_lo, price_hi):
    """distance = how far the list price is from the group's range (0 = inside it)."""
    scored = []
    for p in products:
        discount = max(0.0, (p["price"] - price_hi) / p["price"])
        below = max(0.0, (price_lo - p["price"]) / price_lo)
        too_dear = discount > MAX_DISCOUNT_ASK
        too_basic = p["price"] < price_lo * MIN_DISCOUNT_ASK
        if too_dear or too_basic:
            continue
        scored.append({**p, "discount": discount, "below": below, "distance": discount + below,
                       "gaps": product_gaps(p, w), "target": min(p["price"], price_hi)})
    return sorted(scored, key=lambda p: (len(p["gaps"]), p["distance"], -p["price"]))


# ------------------------------------------------------------------ text helpers
def rupees(n):
    return f"Rs {n / 100000:.1f}L" if n >= 100000 else f"Rs {n // 1000}k"


def yes_no(flag):
    return "yes" if flag else "no"


def describe_wish(wish_id, w):
    return (f"{wish_id}: {w['buyer']} wants a {w['category']} in {w['area']}, {w['city']}\n"
            f"  budget {rupees(w['min'])}-{rupees(w['max'])} | brands {', '.join(sorted(w['brands']))}\n"
            f"  needs: warranty >= {w['warranty']} yr, free install {yes_no(w['install'])}, "
            f"free delivery {yes_no(w['delivery'])}, service centre nearby {yes_no(w['service'])}\n"
            f"  will join a group of at least {w['min_group']} buyers")


def price_note(p):
    if p["discount"] >= 0.005:
        return f"ask {p['discount'] * 100:.0f}% off -> {rupees(p['target'])}"
    if p["below"] >= 0.005:
        return f"{p['below'] * 100:.0f}% below the group's range (cheaper, smaller model)"
    return "already inside the group's range"


def describe_product(p):
    ask = price_note(p)
    fit = "meets all needs" if not p["gaps"] else "gaps: " + ", ".join(p["gaps"])
    return (f"    - {p['product']:<30} {p['dealer']} ({', '.join(sorted(p['branches']))})\n"
            f"      list {rupees(p['price'])}, {ask} | {fit}")


# ------------------------------------------------------------------ one wish, start to finish
def match_wish(db, wish_id):
    w = load_wish(db, wish_id)
    if w is None:
        return f"{wish_id}: not found\n", None
    out = [describe_wish(wish_id, w), ""]
    steps = build_steps(db, w)
    step_no, label, changes, matches, price = first_step_that_works(db, wish_id, w, steps)

    if step_no is None:
        out.append("  NO GROUP YET, even after loosening everything. The wish stays open and waits.")
        return "\n".join(out) + "\n", {"step": None, "category": w["category"], "buyer": w["buyer"]}

    out.append(f"  1) GROUP FOUND at step {step_no} ({label}): {len(matches) + 1} buyers")
    for m in matches:
        out.append(f"    - {m['buyer']:<12} {m['area']:<14} {rupees(m['min'])}-{rupees(m['max'])}"
                   f"  shared brands: {', '.join(sorted(m['shared']))}")

    if changes:
        out.append("")
        out.append(f"  ASK {w['buyer'].upper()} FIRST (no exact group, so the agent suggests):")
        out.append(f"    \"Would you {' and '.join(changes)}? Then you can join {len(matches)} other buyers.\"")

    out.append("")
    out.append(f"  2) PRICE RANGE THE WHOLE GROUP AGREES ON: {rupees(price[0])}-{rupees(price[1])}")

    brands, votes, size = group_brands(w, matches)
    out.append(f"  3) BRANDS THE GROUP AGREES ON: " +
               ", ".join(f"{b} ({votes[b]}/{size})" for b in brands))

    group_areas = sorted({w["area"]} | {m["area"] for m in matches})
    search_areas = neighbours_of_all(db, group_areas)
    products = score_products(find_products(db, w["category"], search_areas, brands), w, price[0], price[1])
    out.append("")
    out.append(f"  4) PRODUCTS IN STOCK NEAR THE GROUP (dealer branches in {len(search_areas)} nearby areas):")
    out += [describe_product(p) for p in products[:TOP_PRODUCTS]]
    out += ["    none yet - no nearby dealer stocks these brands in this price range"] if not products else []

    members = [w["buyer"]] + [m["buyer"] for m in matches]
    bundles = sorted(find_bundles(db, members, w["category"], search_areas), key=lambda b: -len(b["buyers"]))
    out += ["", f"  5) BUNDLE IDEAS (group members who also want something else from the same shops):"] if bundles else []
    for b in bundles:
        out.append(f"    - {', '.join(sorted(b['buyers']))} also want a {b['other']} -> "
                   f"{', '.join(sorted(b['dealers'])[:3])} stock both; ask for a combined price")

    group_id = save_group(db, wish_id, label, [wish_id] + [m["wish"] for m in matches], price[0], price[1])
    out.append("")
    out.append(f"  Saved as {group_id} in wishes.rl")
    info = {"step": label, "products": len(products), "category": w["category"], "buyer": w["buyer"],
            "size": len(matches) + 1, "best": products[0] if products else None,
            "dealers": {p["dealer"] for p in products if not p["gaps"]}}
    return "\n".join(out) + "\n", info


# ------------------------------------------------------------------ command line
def wish_ids_from_args(db, args):
    if not args:
        return ["W001"]
    if args[0] == "--all":
        return [r["id"] for r in q(db, "MATCH (w:Wish {status: 'open'}) RETURN w.id AS id ORDER BY id")]
    if args[0] == "--buyer":
        return [r["id"] for r in q(db, "MATCH (:Buyer {name: $n})-[:WISHES]->(w:Wish) RETURN w.id AS id ORDER BY id",
                                   {"n": " ".join(args[1:])})]
    return args


def overview_line(r):
    if r["step"] is None:
        return f"  {r['category']:<16} still waiting for enough buyers"
    best = r["best"]
    product = f"{best['product']} at {best['dealer']}, {price_note(best)}" if best else "no product nearby yet"
    return f"  {r['category']:<16} group of {r['size']:<2} ({r['step']}) -> {product}"


def buyer_overview(results):
    """All of one buyer's wishes side by side, plus dealers that can serve several of them in one go."""
    if not results:
        return ""
    buyer = results[0]["buyer"]
    grouped = [r for r in results if r["step"]]
    lines = ["", "=" * 60, f"{buyer.upper()}: {len(results)} wishes -> {len(grouped)} joined a group",
             *[overview_line(r) for r in results]]
    dealer_count = Counter(d for r in grouped for d in r["dealers"])
    one_stop = [(d, n) for d, n in dealer_count.most_common(3) if n >= 2]
    lines += ["", "  ONE-STOP DEALERS (meet all needs for several of these groups):"] if one_stop else []
    for d, n in one_stop:
        cats = [r["category"] for r in grouped if d in r["dealers"]]
        lines.append(f"    - {d}: {n} wishes ({', '.join(cats)})")
    return "\n".join(lines) + "\n"


def summary(results):
    steps = Counter(r["step"] for r in results)
    grouped = len(results) - steps[None]
    with_products = sum(1 for r in results if r["step"] and r["products"])
    lines = ["", "=" * 60, f"SUMMARY: {len(results)} wishes checked",
             f"  grouped: {grouped}   still waiting: {steps[None]}",
             f"  groups with a product in stock nearby: {with_products}"]
    lines += [f"  found at '{s}': {n}" for s, n in steps.items() if s]
    return "\n".join(lines) + "\n"


def main():
    db = relate.connect(DB_PATH)
    args = sys.argv[1:]
    pairs = [match_wish(db, i) for i in wish_ids_from_args(db, args)]
    db.close()
    results = [r for _, r in pairs if r]
    report = "\n".join(text for text, _ in pairs)
    report += summary(results) if args[:1] == ["--all"] else ""
    report += buyer_overview(results) if args[:1] == ["--buyer"] else ""
    print(report)
    with open("matcher_output.txt", "w") as f:
        f.write(report)


if __name__ == "__main__":
    main()
