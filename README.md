# Wish Matcher

**Group buyers who want the same thing, then match the group to real products in stock nearby, so they can bargain together. Built on a Relate graph.**

## Use case

One person buying a TV alone pays the shop price. Five people near each other, wanting the same brands at a similar budget, can ask a dealer for a group price.

The hard part is the matching. A real wish is never just "a TV". It is:

- a TV, budget ₹50k–90k
- brand Sony **or** LG **or** Samsung
- in Kondapur, Hyderabad
- at least 2 years of warranty, free installation, free delivery, a service centre nearby
- and only if at least 3 buyers join

The same buyer also wants a fridge. Dealers sell many products across several branches. Areas sit inside cities, and some areas are next door to each other. Brands have service centres in some areas and not others.

That's a web of connections, not a flat list, so the data lives in a graph.

**Who benefits:** buyers get a group price and know exactly what to ask for. Dealers get several ready buyers at once.

## The flow

```
WISH  ──match──▶  OTHER WISHES  ──▶  GROUP  ──match──▶  PRODUCTS IN STOCK NEARBY
              (loosen if needed)    (shared price       (list price, discount to ask,
                                     + brands)            gaps, bundle deals)
```

1. **Wish → wishes:** other open wishes for the same product type, sharing at least one brand, with an overlapping budget, in the same area.
2. **Loosen, one condition at a time** (only if there aren't enough buyers), by walking the graph outward:
   next-door areas (`NEXT_TO`) → whole city (`PART_OF`) → budget ±15% → similar brands (`SIMILAR_TO`).
   The agent doesn't loosen silently. It writes the question to ask the buyer first.
3. **Group:** every member's budget must overlap with **everyone else's**, not just the first buyer's, and one wish counts per buyer. The output gives the price range the whole group agrees on, and the brands at least half the group accepts.
4. **Group → products:** actual models stocked by dealer branches in or next to the group's areas, in those brands. For each one: list price, the discount the group has to ask for to reach its price, and any gaps against the buyer's needs (warranty, free installation, free delivery, a service centre nearby).
5. **Bundle deals:** if 2+ members also want another product that a nearby dealer stocks, it suggests asking for a combined price.
6. **Save:** the proposed group is written back into the graph as a `Group` node.

## How it uses Relate

- **Mode:** single file, `wishes.rl`, committed to this repo
- **Why this mode:** one file is easy to commit, inspect and reopen. The matcher also **writes its groups back** into the same file, so the results live in the graph next to the data.
- **What the graph models:**

```
(Buyer)-[:WISHES]->(Wish)-[:FOR]->(Category)
(Wish)-[:ACCEPTS]->(Brand)               (Wish)-[:IN]->(Area)-[:PART_OF]->(City)
(Area)-[:NEXT_TO]-(Area)                 (Brand)-[:SIMILAR_TO]-(Brand)
(Brand)-[:MAKES]->(Category)             (Brand)-[:SERVICE_CENTRE_IN]->(Area)
(Product)-[:OF_BRAND]->(Brand)           (Product)-[:IS_A]->(Category)
(Dealer)-[:HAS_BRANCH_IN]->(Area)        (Dealer)-[:STOCKS {price}]->(Product)
(Wish)-[:MEMBER_OF]->(Group)
```

A wish stores its budget (`min`, `max`), minimum warranty, free install / free delivery / service-centre needs, and the smallest group the buyer will join. A product stores its warranty, and a dealer's `STOCKS` link stores that dealer's list price.

**Why a graph helps here:** one wish accepts several brands, one buyer has several wishes, one dealer has several branches and stocks dozens of products, and areas nest inside cities and border each other. In a spreadsheet those many-to-many links turn into lookups across many sheets. In Relate, each matching step is one Cypher query that follows the links, and loosening a condition just means following one more kind of link.

## Setup and run

Needs Python 3.9+.

```bash
pip install -r requirements.txt
python seed.py                  # rebuilds the sample graph in wishes.rl
python matcher.py --buyer Ravi  # exact match in his own area
python matcher.py --buyer Meena # no exact match: loosens location to the whole city
python matcher.py --all         # every open wish, plus a summary
```

Output is printed and also saved to `matcher_output.txt`. No API keys or paid services are needed. A full `--all` run takes about 10 seconds.

Sample result (shortened):

```
W001: Ravi wants a TV in Kondapur, Hyderabad
  budget Rs 50k-Rs 90k | brands LG, Samsung, Sony
  needs: warranty >= 2 yr, free install yes, free delivery yes, service centre nearby yes

  1) GROUP FOUND at step 0 (exact match): 4 buyers
    - Omkar K      Kondapur       Rs 51k-Rs 1.0L  shared brands: Sony
    - Priya        Kondapur       Rs 60k-Rs 1.0L  shared brands: LG, Samsung
    - Arjun        Kondapur       Rs 45k-Rs 80k  shared brands: LG, Sony
  2) PRICE RANGE THE WHOLE GROUP AGREES ON: Rs 60k-Rs 80k
  3) BRANDS THE GROUP AGREES ON: LG (3/4), Sony (3/4), Samsung (2/4)
  4) PRODUCTS IN STOCK NEAR THE GROUP:
    - Sony TV 50 inch      Sri Balaji Electronics (Kondapur, Madhapur)
      list Rs 1.0L, ask 21% off -> Rs 80k | meets all needs
    - Sony TV 43 inch      Bajaj Electronics Hub (Nizampet)
      list Rs 61k, already inside the group's range | gaps: warranty 1 yr
  5) BUNDLE IDEA: Priya, Ravi also want a Fridge. ... stock both - ask for a combined price.
```

### Explore the graph yourself

```python
import relate
db = relate.connect("wishes.rl")

# who is in Ravi's group?
for row in db.execute("""
    MATCH (b:Buyer)-[:WISHES]->(w:Wish)-[:MEMBER_OF]->(g:Group {id: 'G-W001'})
    RETURN b.name AS buyer, w.min AS min, w.max AS max, g.price_min AS group_min, g.price_max AS group_max"""):
    print(row)

# which dealers have a branch next to Kondapur and stock a Sony TV?
for row in db.execute("""
    MATCH (:Area {name: 'Kondapur'})-[:NEXT_TO]-(a:Area)<-[:HAS_BRANCH_IN]-(d:Dealer)-[s:STOCKS]->(p:Product)-[:OF_BRAND]->(:Brand {name: 'Sony'})
    MATCH (p)-[:IS_A]->(:Category {name: 'TV'})
    RETURN DISTINCT d.name AS dealer, a.name AS branch, p.name AS product, s.price AS price ORDER BY price"""):
    print(row)
```

Optional: if you have the Relate CLI installed, an AI agent (for example Claude Desktop) can query the same file over MCP:

```json
{ "mcpServers": { "relate": { "command": "relate",
  "args": ["serve", "--mcp", "stdio", "--database", "./wishes.rl", "--read-only"] } } }
```

## Where the data lives

`wishes.rl` in the repo root. It holds 306 buyers and 432 wishes across 8 product types (TV, fridge, AC, washing machine, laptop, phone, bike, car); 26 dealers with 1–4 branches each, stocking 205 product models at their own list prices; 28 areas in Hyderabad and Bengaluru; 30 brands with service centres; plus the 415 groups the matcher proposed. All names and data are made up and generated with a fixed random seed, so `python seed.py` always rebuilds the same graph.

Last full run: 415 of 432 wishes grouped (41 exact, 150 next-door areas, 194 whole city, 5 stretched budget, 25 similar brands), 17 still waiting, and 327 groups with a matching product in stock nearby.

## Files

| File | What it does |
|---|---|
| `seed.py` | Builds the sample graph and saves it to `wishes.rl` |
| `matcher.py` | The matching agent |
| `wishes.rl` | The Relate graph (persistent store) |
| `matcher_output.txt` | Output of the last `--all` run |

## Background and tools used

This is the matching engine for **I WISH**, a collective-buying app idea of mine. The engine and all the code in this repo are new, written during the hackathon. No earlier code was reused.

- **Relate capabilities used:** embedded Python library (`relate-db` 1.5.0), single-file store, Cypher reads and writes with parameters, `UNWIND` bulk loads, multi-hop traversal (`NEXT_TO`, `PART_OF`, `SIMILAR_TO`, `HAS_BRANCH_IN`, `STOCKS`), relationship properties (dealer price), and writing results back to the graph
- **Third-party tools:** none besides Python's standard library
- **AI tools:** Claude (Anthropic) was used significantly to help write the code and this README

## License

MIT
