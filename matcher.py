"""
matcher.py - the I WISH matching agent, running on the Relate graph in wishes.rl

For one wish it:
  1. looks for buyers with a matching wish (same product, a shared brand,
     overlapping budget, same area)
  2. if there are not enough of them, loosens ONE condition at a time:
     next-door areas -> whole city -> budget +/-15% -> similar brands
  3. finds dealers near the group that carry the brand most of the group accepts,
     and checks warranty, free installation, free delivery and service centres
  4. spots bundle deals (group members who also want another product that
     the same dealer sells)
  5. saves the proposed group back into the graph

Run:
  python matcher.py W001          one wish
  python matcher.py --buyer Meena every wish of one buyer
  python matcher.py --all         every open wish
Output is printed and also written to matcher_output.txt
"""
import sys
from collections import Counter

import relate

DB_PATH = "wishes.rl"
BUDGET_STRETCH = 0.15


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
    return [area] + rows[0]["n"]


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


def find_dealers(db, category, areas, brands):
    return q(db, """
        MATCH (d:Dealer)-[:SELLS]->(:Category {name: $cat}), (d)-[:IN]->(a:Area),
              (d)-[:CARRIES]->(b:Brand)
        WHERE a.name IN $areas AND b.name IN $brands
        OPTIONAL MATCH (b)-[:SERVICE_CENTRE_IN]->(s:Area) WHERE s.name IN $areas
        RETURN d.name AS dealer, a.name AS area, d.warranty AS warranty,
               d.free_install AS install, d.free_delivery AS delivery,
               collect(DISTINCT b.name) AS brands, collect(DISTINCT s.name) AS service_areas
        ORDER BY size(brands) DESC""", {"cat": category, "areas": areas, "brands": brands})


def find_bundles(db, members, category, areas):
    return q(db, """
        MATCH (b:Buyer)-[:WISHES]->(:Wish {status: 'open'})-[:FOR]->(c:Category)
        WHERE b.name IN $members AND c.name <> $cat
        WITH c, collect(DISTINCT b.name) AS buyers
        WHERE size(buyers) >= 2
        MATCH (d:Dealer)-[:SELLS]->(c), (d)-[:SELLS]->(:Category {name: $cat}), (d)-[:IN]->(a:Area)
        WHERE a.name IN $areas
        RETURN c.name AS other, buyers, collect(d.name) AS dealers""",
             {"members": members, "cat": category, "areas": areas})


# ------------------------------------------------------------------ graph write
def save_group(db, wish_id, step, wish_ids):
    group_id = "G-" + wish_id
    db.execute("MATCH (g:Group {id: $g}) DETACH DELETE g", {"g": group_id})
    db.execute("CREATE (:Group {id: $g, step: $s, status: 'proposed'})", {"g": group_id, "s": step})
    db.execute("UNWIND $ids AS i MATCH (g:Group {id: $g}), (w:Wish {id: i}) CREATE (w)-[:MEMBER_OF]->(g)",
               {"g": group_id, "ids": wish_ids})
    db.commit()
    return group_id


# ------------------------------------------------------------------ the loosening ladder
def build_steps(db, w):
    near = neighbour_areas(db, w["area"])
    city = city_areas(db, w["city"])
    lo_wide = int(w["min"] * (1 - BUDGET_STRETCH))
    hi_wide = int(w["max"] * (1 + BUDGET_STRETCH))
    similar = similar_brands(db, w["brands"], w["category"])
    return [
        ("exact match", [w["area"]], w["min"], w["max"], w["brands"], ""),
        ("next-door areas", near, w["min"], w["max"], w["brands"],
         f"include areas next to {w['area']} ({', '.join(near[1:])})"),
        ("whole city", city, w["min"], w["max"], w["brands"], f"include all of {w['city']}"),
        ("budget +/-15%", city, lo_wide, hi_wide, w["brands"],
         f"stretch budget to {rupees(lo_wide)}-{rupees(hi_wide)}"),
        ("similar brands", city, lo_wide, hi_wide, similar,
         f"also accept similar brands ({', '.join(b for b in similar if b not in w['brands'])})"),
    ]


def overlap(m, lo, hi):
    return min(m["max"], hi) - max(m["min"], lo)


def keep_compatible(matches, lo, hi):
    """Every member's budget must overlap with EVERYONE, not just the lead.
    Add buyers one by one (biggest overlap first) while a shared price range survives."""
    kept = []
    for m in sorted(matches, key=lambda m: -overlap(m, lo, hi)):
        new_lo, new_hi = max(lo, m["min"]), min(hi, m["max"])
        if new_lo > new_hi:
            continue
        kept.append(m)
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
            return step_no, label, changes, matches, areas, (price_lo, price_hi)
    return None, None, changes, [], [], None


# ------------------------------------------------------------------ text helpers
def rupees(n):
    return f"Rs {n / 100000:.1f}L" if n >= 100000 else f"Rs {n // 1000}k"


def yes_no(flag):
    return "yes" if flag else "no"


def dealer_gaps(d, w):
    gaps = []
    gaps += [f"warranty only {d['warranty']} yr"] if d["warranty"] < w["warranty"] else []
    gaps += ["no free installation"] if w["install"] and not d["install"] else []
    gaps += ["no free delivery"] if w["delivery"] and not d["delivery"] else []
    gaps += ["no service centre nearby"] if w["service"] and not d["service_areas"] else []
    return gaps


def describe_wish(wish_id, w):
    return (f"{wish_id}: {w['buyer']} wants a {w['category']} in {w['area']}, {w['city']}\n"
            f"  budget {rupees(w['min'])}-{rupees(w['max'])} | brands {', '.join(sorted(w['brands']))}\n"
            f"  needs: warranty >= {w['warranty']} yr, free install {yes_no(w['install'])}, "
            f"free delivery {yes_no(w['delivery'])}, service centre nearby {yes_no(w['service'])}\n"
            f"  group size wanted: {w['min_group']} buyers")


# ------------------------------------------------------------------ one wish, start to finish
def match_wish(db, wish_id):
    w = load_wish(db, wish_id)
    if w is None:
        return f"{wish_id}: not found\n"
    out = [describe_wish(wish_id, w), ""]
    steps = build_steps(db, w)
    step_no, label, changes, matches, areas, price = first_step_that_works(db, wish_id, w, steps)

    if step_no is None:
        out.append("  NO GROUP YET, even after loosening everything. The wish stays open and waits.")
        return "\n".join(out) + "\n"

    out.append(f"  GROUP FOUND at step {step_no}: {label}")
    for m in matches:
        out.append(f"    - {m['buyer']:<10} {m['area']:<13} {rupees(m['min'])}-{rupees(m['max'])}"
                   f"  shared brands: {', '.join(sorted(m['shared']))}")

    if changes:
        out.append("")
        out.append(f"  ASK {w['buyer'].upper()} FIRST (no exact group, so the agent suggests):")
        out.append(f"    \"Would you {' and '.join(changes)}? Then you can join "
                   f"{len(matches)} other buyers.\"")

    out.append("")
    out.append(f"  PRICE RANGE THE WHOLE GROUP AGREES ON: {rupees(price[0])}-{rupees(price[1])}")

    brand_votes = Counter(b for m in matches for b in m["shared"])
    top_brands = [b for b, n in brand_votes.most_common() if n == brand_votes.most_common(1)[0][1]]
    out.append("")
    out.append(f"  BEST BRAND TO BARGAIN FOR: {', '.join(top_brands)} "
               f"(accepted by {brand_votes[top_brands[0]]} of {len(matches)} matched buyers)")

    group_areas = sorted(set(areas) | {m["area"] for m in matches})
    dealers = find_dealers(db, w["category"], group_areas, top_brands)
    out.append("")
    out.append("  DEALERS THE BOT SHOULD EMAIL:" if dealers else "  No dealer nearby carries that brand yet.")
    for d in dealers:
        gaps = dealer_gaps(d, w)
        verdict = "meets all needs" if not gaps else "gaps: " + ", ".join(gaps)
        out.append(f"    - {d['dealer']} ({d['area']}) carries {', '.join(sorted(d['brands']))} -> {verdict}")

    members = [w["buyer"]] + [m["buyer"] for m in matches]
    bundles = find_bundles(db, members, w["category"], group_areas)
    for b in bundles:
        out.append("")
        out.append(f"  BUNDLE IDEA: {', '.join(sorted(b['buyers']))} also want a {b['other']}. "
                   f"{', '.join(b['dealers'])} sells both, so ask for a combined price.")

    group_id = save_group(db, wish_id, label, [wish_id] + [m["wish"] for m in matches])
    out.append("")
    out.append(f"  Saved as {group_id} in wishes.rl")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ command line
def wish_ids_from_args(db, args):
    if not args:
        return ["W001"]
    if args[0] == "--all":
        return [r["id"] for r in q(db, "MATCH (w:Wish {status: 'open'}) RETURN w.id AS id ORDER BY id")]
    if args[0] == "--buyer":
        return [r["id"] for r in q(db, "MATCH (:Buyer {name: $n})-[:WISHES]->(w:Wish) RETURN w.id AS id ORDER BY id",
                                   {"n": args[1]})]
    return args


def main():
    db = relate.connect(DB_PATH)
    ids = wish_ids_from_args(db, sys.argv[1:])
    report = "\n".join(match_wish(db, i) for i in ids)
    db.close()
    print(report)
    with open("matcher_output.txt", "w") as f:
        f.write(report)


if __name__ == "__main__":
    main()
