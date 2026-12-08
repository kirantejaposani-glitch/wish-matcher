# Wish Matcher

**Buyers who want the same thing, grouped so they can bargain together, using a Relate graph.**

## Use case

One person buying a TV alone pays the shop price. Ten people in the same part of town, wanting the same brands at a similar budget, can ask a dealer for a group price.

The hard part is **finding those ten people**. A real wish is never just "a TV". It is:

- a TV, budget ₹50k–90k
- brand Sony **or** LG **or** Samsung
- in Kondapur, Hyderabad
- at least 2 years of warranty, free installation, free delivery
- with a service centre nearby
- and only if at least 3 buyers join

Meanwhile the same buyer also wants a fridge, and the dealer who sells TVs also sells 100 other things. Areas sit inside cities, and some areas are next door to each other. Brands have service centres in some areas and not others.

That is a web of connections, not a flat list, so the data lives in a graph.

**Who benefits:** buyers get a group price, and dealers get several ready buyers at once.

## How it uses Relate

- **Mode:** single file, `wishes.rl`, committed to this repo
- **Why this mode:** one file is easy to commit, inspect and reopen. The matcher also **writes its proposed groups back** into the same file, so the result stays in the graph.
- **What the graph models:**

```
(Buyer)-[:WISHES]->(Wish)-[:FOR]->(Category)
(Wish)-[:ACCEPTS]->(Brand)            (Wish)-[:IN]->(Area)-[:PART_OF]->(City)
(Area)-[:NEXT_TO]-(Area)              (Brand)-[:SIMILAR_TO]-(Brand)
(Brand)-[:MAKES]->(Category)          (Brand)-[:SERVICE_CENTRE_IN]->(Area)
(Dealer)-[:IN]->(Area)                (Dealer)-[:SELLS]->(Category)
(Dealer)-[:CARRIES]->(Brand)          (Wish)-[:MEMBER_OF]->(Group)
```

Each wish stores its budget (`min`, `max`), minimum warranty, free install / free delivery / service-centre needs, and the smallest group size the buyer will accept.

### What the matching agent does for one wish

1. **Exact match:** other open wishes for the same product, sharing at least one brand, with an overlapping budget, in the same area.
2. **Near match:** if there aren't enough buyers, it loosens **one condition at a time**, walking the graph outward:
   next-door areas (`NEXT_TO`) → whole city (`PART_OF`) → budget ±15% → similar brands (`SIMILAR_TO`).
   It doesn't loosen silently: it writes the question to ask the buyer first ("Would you include Kukatpally and Secunderabad? Then you can join 4 other buyers.").
3. **Group-wide price check:** every member's budget must overlap with **everyone else's**, not just the first buyer's. It reports the price range the whole group agrees on.
4. **Best brand to bargain for:** the brand most of the group accepts.
5. **Dealers to contact:** dealers in or next to the group's areas who sell that brand. Each one is checked against warranty, free installation, free delivery and a nearby service centre, and any gaps are listed.
6. **Bundle deals:** if 2+ group members also want another product that the same dealer sells, it suggests a combined price.
7. **Saves the group** as a `Group` node in `wishes.rl`.

## Setup and run

Needs Python 3.9+.

```bash
pip install -r requirements.txt
python seed.py               # rebuilds the sample graph in wishes.rl
python matcher.py --buyer Ravi     # exact-match example
python matcher.py --buyer Meena    # near-match example (loosens location)
python matcher.py --all            # every open wish
```

Output is printed and also saved to `matcher_output.txt`. No API keys or paid services are needed.

Sample result:

```
W001: Ravi wants a TV in Kondapur, Hyderabad
  GROUP FOUND at step 0: exact match
    - Priya      Kondapur      Rs 60k-Rs 1.0L  shared brands: LG, Samsung
    - Arjun      Kondapur      Rs 45k-Rs 80k  shared brands: LG, Sony
  PRICE RANGE THE WHOLE GROUP AGREES ON: Rs 60k-Rs 80k
  BEST BRAND TO BARGAIN FOR: LG
  DEALERS THE BOT SHOULD EMAIL:
    - Sri Balaji Electronics (Kondapur) carries LG -> meets all needs
  BUNDLE IDEA: Priya, Ravi also want a Fridge. Sri Balaji Electronics sells both...
```

### Explore the graph yourself

```python
import relate
db = relate.connect("wishes.rl")
for row in db.execute("""
    MATCH (b:Buyer)-[:WISHES]->(w:Wish)-[:MEMBER_OF]->(:Group {id: 'G-W001'})
    RETURN b.name AS buyer, w.min AS min, w.max AS max"""):
    print(row)
```

Optional: if you have the Relate CLI installed, an AI agent (for example Claude Desktop) can query the same file over MCP:

```json
{ "mcpServers": { "relate": { "command": "relate",
  "args": ["serve", "--mcp", "stdio", "--database", "./wishes.rl", "--read-only"] } } }
```

## Where the data lives

`wishes.rl` in the repo root: 46 buyers, 61 wishes, 9 dealers, 12 areas in 2 cities, 14 brands, plus the groups the matcher proposed. All names and data are made up.

## Files

| File | What it does |
|---|---|
| `seed.py` | Builds the sample graph and saves it to `wishes.rl` |
| `matcher.py` | The matching agent |
| `wishes.rl` | The Relate graph (persistent store) |
| `matcher_output.txt` | Output of the last run |

## Background and tools used

This is the matching engine for **I WISH**, a collective-buying app idea of mine. The engine and all the code in this repo are new, written during the hackathon. No earlier code was reused.

- **Relate capabilities used:** embedded Python library (`relate-db` 1.5.0), single-file store, Cypher reads and writes, parameters, multi-hop traversal (`NEXT_TO`, `PART_OF`, `SIMILAR_TO`), and writing results back to the graph
- **Third-party tools:** none besides Python's standard library
- **AI tools:** Claude (Anthropic) was used significantly to help write the code and this README

## License

MIT
