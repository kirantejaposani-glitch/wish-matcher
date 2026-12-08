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

The same buyer also wants a fridge, a washing machine, a bike, a gas stove, a mattress… often 6–10 things at once. Dealers sell many products across several branches. Areas sit inside cities, and some areas are next door to each other. Brands have service centres in some areas and not others.

That's a web of connections, not a flat list, so the data lives in a graph.

**Who benefits:** buyers get a group price and know exactly what to ask for. Dealers get several ready buyers at once.

## The flow

```
WISH  ──match──▶  OTHER WISHES  ──▶  GROUP  ──match──▶  PRODUCTS IN STOCK NEARBY
              (loosen if needed)    (shared price       (list price, discount to ask,
                                     + brands)            gaps, bundle deals)
```

Every wish is handled **separately**: Ravi's TV wish, his mattress wish and his bike wish each find their own group and their own dealer.

1. **Wish → wishes:** other open wishes for the same product type, sharing at least one brand, with an overlapping budget, in the same area.
2. **Loosen, one condition at a time** (only if there aren't enough buyers), by walking the graph outward:
   next-door areas (`NEXT_TO`) → whole city (`PART_OF`) → budget ±15% → similar brands (`SIMILAR_TO`).
   The agent doesn't loosen silently. It writes the question to ask the buyer first.
3. **Group:** every member's budget must overlap with **everyone else's**, not just the first buyer's, and one wish counts per buyer. The output gives the price range the whole group agrees on, and the brands at least half the group accepts.
4. **Group → products:** actual models stocked by dealer branches in or next to the group's areas, in those brands. For each one: list price, the discount the group has to ask for to reach its price, and any gaps against the buyer's needs (warranty, free installation, free delivery, a service centre nearby).
5. **Bundle deals:** if 2+ members also want another product that a nearby dealer stocks, it suggests asking for a combined price.
6. **Save:** the proposed group is written back into the graph as a `Group` node.
7. **Buyer overview** (with `--buyer`): all of one buyer's wishes side by side, plus **one-stop dealers** that meet every need for several of that buyer's groups at once.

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
python matcher.py --buyer Ravi  # Ravi's 8 wishes, each matched separately, plus an overview
python matcher.py --buyer Meena # her TV wish has no exact match, so it loosens location
python matcher.py W001          # just one wish
python matcher.py --all         # every open wish, plus a summary
```

Output is printed and also saved to `matcher_output.txt`. No API keys or paid services are needed. A full `--all` run (828 wishes) takes about 1–2 minutes; one buyer takes a few seconds.

Sample result for one wish (shortened):

```
W001: Ravi wants a TV in Kondapur, Hyderabad
  budget Rs 50k-Rs 90k | brands LG, Samsung, Sony
  needs: warranty >= 2 yr, free install yes, free delivery yes, service centre nearby yes

  1) GROUP FOUND at step 0 (exact match): 5 buyers
    - Priya        Kondapur       Rs 60k-Rs 1.0L  shared brands: LG, Samsung
    - Arjun        Kondapur       Rs 45k-Rs 80k  shared brands: LG, Sony
    - Ayesha T     Kondapur       Rs 51k-Rs 77k  shared brands: LG, Sony
    - Sravan M     Kondapur       Rs 60k-Rs 77k  shared brands: LG
  2) PRICE RANGE THE WHOLE GROUP AGREES ON: Rs 60k-Rs 77k
  3) BRANDS THE GROUP AGREES ON: LG (5/5), Sony (3/5)
  4) PRODUCTS IN STOCK NEAR THE GROUP:
    - LG TV 50 inch     Sai Digital (Nizampet)
      list Rs 1.0L, ask 23% off -> Rs 77k | meets all needs
    - Sony TV 43 inch   Sri Balaji Electronics (Kondapur, Madhapur)
      list Rs 62k, already inside the group's range | gaps: warranty 1 yr
  5) BUNDLE IDEAS:
    - Ayesha T, Priya, Ravi also want a Fridge -> ... stock both; ask for a combined price
```

And the overview for a buyer with many wishes:

```
RAVI: 8 wishes -> 8 joined a group
  TV               group of 5  (exact match) -> LG TV 50 inch at Sai Digital, ask 23% off -> Rs 77k
  Fridge           group of 4  (next-door areas) -> Samsung Fridge 260 L at Sai Digital, already inside the group's range
  Bike             group of 6  (next-door areas) -> Honda Bike 125cc at Varun Motors, already inside the group's range
  Mattress         group of 4  (exact match) -> Wakefit Mattress Queen Spring at Sleep and Sit Furnishings, ...
  ...
  ONE-STOP DEALERS (meet all needs for several of these groups):
    - Sri Balaji Electronics: 3 wishes (TV, Fridge, Washing Machine)
    - Kondapur Kitchen World: 2 wishes (Gas Stove, Water Purifier)
```

### See the whole flow as a picture

```bash
python make_picture.py   # reads wishes.rl and writes picture.html
```

Open `picture.html` in a browser and step through it with the buttons or the arrow keys:

0. **The spreadsheet way:** how many linked sheets one match needs
1. **One buyer:** Ravi and his 8 wishes
2. **Everyone:** all 828 wishes
3. **Groups:** wishes sorted by product, with Ravi's group pulled into a ring in each
4. **Dealers:** 45 shops with their branches and stock
5. **Match:** each of Ravi's groups linked to the shop and product that fits, plus one-stop shops

Hover over a dot or a shop for details. Everything on the page comes from `wishes.rl` and the same matching code.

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

`wishes.rl` in the repo root. It holds 106 buyers making 828 wishes (each random buyer makes 6–10 wishes, all for different products) across 14 product types: TV, fridge, AC, washing machine, microwave, laptop, phone, gas stove, mixer grinder, water purifier, mattress, sofa, bike and car. It also holds 45 dealers (electronics, kitchen, furniture and vehicle shops) with 1–4 branches each, stocking 355 product models at their own list prices; 28 areas in Hyderabad and Bengaluru; 53 brands with service centres; and the 807 groups the matcher proposed. All names and data are made up and generated with a fixed random seed, so `python seed.py` always rebuilds the same graph.

Last full run: 807 of 828 wishes grouped (78 exact, 250 next-door areas, 448 whole city, 10 stretched budget, 21 similar brands), 21 still waiting, and 641 groups with a matching product in stock nearby. A separate check over all 807 saved groups confirmed that each one has a single product type and city, no buyer appears twice, all budgets overlap the group's price range, and each group is at least as big as its buyer asked for.

## Files

| File | What it does |
|---|---|
| `seed.py` | Builds the sample graph and saves it to `wishes.rl` |
| `matcher.py` | The matching agent |
| `wishes.rl` | The Relate graph (persistent store) |
| `matcher_output.txt` | Output of the last `--all` run |
| `make_picture.py` | Reads the graph and builds `picture.html` |
| `picture_template.html` | The page layout `make_picture.py` fills in |
| `picture.html` | The step-by-step picture (open in a browser) |

## Background and tools used

This is the matching engine for **I WISH**, a collective-buying app idea of mine. The engine and all the code in this repo are new, written during the hackathon. No earlier code was reused.

- **Relate capabilities used:** embedded Python library (`relate-db` 1.5.0), single-file store, Cypher reads and writes with parameters, `UNWIND` bulk loads, multi-hop traversal (`NEXT_TO`, `PART_OF`, `SIMILAR_TO`, `HAS_BRANCH_IN`, `STOCKS`), relationship properties (dealer price), and writing results back to the graph
- **Third-party tools:** none besides Python's standard library
- **AI tools:** Claude (Anthropic) was used significantly to help write the code and this README

## License

MIT
