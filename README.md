# The Football Ladder: the transfer market around Europe's top leagues as a network (2015/16 – 2025/26)

Course project for **Social and Technological Networks**. Course requirements: [REQUIREMENTS.md](REQUIREMENTS.md).

**In one sentence:** the market works like a ladder of leagues. Players climb towards England, the money falls back down, and the middle rungs (Portugal, the Netherlands, Belgium; clubs like Benfica, Ajax and Salzburg) catch most of it.

| | |
|---|---|
| Network | the 14 top European leagues in the data and every club they trade with: 10,709 paid transfers between 1,476 clubs from 32 countries, €69.4bn in fees, 11 seasons |
| Who is at the top | PageRank: 6 of the 10 most prestigious clubs in 2022–26 are English (13 of 20); all six biggest league-to-league routes end in the Premier League |
| Who pays | England: −€5.0bn net in 2022–26 |
| Who earns | the "stepping-stone" leagues: +€3.3bn net in 2022–26 |
| A resale business | 3,698 players bought and later sold on by the same club: €9.5bn more than they cost; stepping-stone clubs get €2.16 back per €1 |
| Middlemen | today's highest-betweenness clubs are selling clubs, earning +€54m (median) vs +€11m for other clubs; the shift came after COVID |
| Prediction | of the model's 1,000 most likely new trading pairs, 261 really traded: 71× better than guessing |

We model the transfer market as a **directed, fee-weighted network**: nodes are clubs, and an edge `A → B` means a player moved from club A to club B for a fee. Edge weight = total fee paid (€) on that link in the period.

> **Direction convention.** Edges follow the **player**. Money flows the opposite way, so a club's **in-strength = money spent** (buying) and its **out-strength = money received** (selling).

## Research questions

1. **RQ1 – Who profits?** Who profits from the transfer network, and is it getting more unequal? Did Saudi Pro League spending (2023–) restructure it?
2. **RQ2 – Club roles.** Which roles do clubs play (buyers, sellers, stepping-stone brokers)? Do selling clubs act as brokers, and does that pay off? (Case study: Borussia Dortmund.)
3. **RQ3 – Drivers.** Do transfers follow homophily (same league/country/tier), prestige gaps or past ties? Which features best predict who trades with whom?

## Data

[Football Data from Transfermarkt](https://www.kaggle.com/datasets/davidcariboo/player-scores) by David Cariboo ([dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets)), scraped from Transfermarkt. Download the dataset from Kaggle and put its CSV files in `data/raw/` (the folder is git-ignored; the data is not redistributed here).

Scope decisions:
- Seasons **2015/16 – 2025/26**.
- Network: **paid transfers only** (fee > 0). Loans, free and unknown-fee moves have no price and are left out.
- Fees compared across seasons as **share of that season's total spend**; raw € kept for headline numbers.
- Club network + league-level roll-up of the same edges.

## Repository layout

```
data/raw/              Kaggle CSVs (git-ignored)
data/processed/        cleaned tables (git-ignored)
src/transfer_network/  reusable code: loading, cleaning, building, metrics, roles, drivers, plots
notebooks/             01_data → 06_figures, one per project phase
figures/               exported figures for the slides
slides/                presentation: build_slides.py builds transfer_network.pptx,
                       make_background.py draws the background picture (assets/)
docs/                  Q&A preparation, beginner's guide, data-quality notes
```

## Reproduce

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
jupyter lab
```

Then run the notebooks in order (each also runs headless: `jupyter nbconvert --to notebook --execute --inplace notebooks/0X_*.ipynb`).

Rebuild the slides (the two pictures first, then the deck):

```bash
python slides/make_background.py
python slides/make_network_picture.py
python slides/build_slides.py
```

`make_network_picture.py` draws the whole network (every club and link, sized by money) for the deck.

`python slides/build_slides.py --states` writes `slides/transfer_network_states.pptx`, with one static slide per click, which is useful for checking the builds.

## The presentation

`slides/transfer_network.pptx` has 8 slides, one per chapter: the cover, the idea (the ladder and three questions), the network (how it is built, and the whole network in one picture), RQ1 (who sits where: PageRank), RQ2 (the business: betweenness, with Dortmund as the example), RQ2 after COVID (the spending dip season by season, then how the ladder changed, then my reading of why), RQ3 (homophily and prediction) and the close: three network ideas, three answers, then the ladder's punchline. There is no separate theory slide: each network idea (PageRank, betweenness, homophily, the Erdős–Rényi random network) is explained on the part where it produces a finding, told as "using this network idea, I found…". Each slide reveals its parts click by click, with speaker notes timed to about 10 minutes. The whole deck is built in code (python-pptx), so every number on it traces back to the notebooks.

## Main results

| | Finding |
|---|---|
| **RQ1** | Selling leagues earn (Portugal, Netherlands, Belgium, France, Brazil; recently Germany and Spain); England pays about €5bn net in 2022–26. Top club earners: Benfica, Ajax, Salzburg. Saudi clubs spent €1.9bn from 2023 (10% of the market in 2023/24), 77% to Big-5 clubs, but sell almost nothing on; removing them barely changes the structure. Paid volume €2.7bn → €10.9bn per season. Money spread over more clubs (top-10 share 40% → 27%) but concentrated in one league (Premier League ≈ 35% of spending; all 20 PL clubs > €50m in 2025/26). Weak small world compared with an Erdős–Rényi graph of the same size; a one-way market (2–5% reciprocity); Louvain communities barely stronger than in the random graph. |
| **RQ2** | Four roles from four network features (money volume, buy/sell balance, PageRank, betweenness) with k-means: Core hub, Mid-market trader, Talent exporter, Pure buyer. Roles follow tiers (73% of Core hubs are Big-5) but change: 32 of 43 pure buyers become traders or hubs. Brokers (highest betweenness) moved from rich clubs before COVID to selling clubs today, and now it pays: median net income +€54m vs +€11m for other clubs. Dortmund: ≈ €587m resale profit, but a broker only before COVID. |
| **RQ3** | Same-country trade is 4.8× a random shuffle (3.5× by fee), slowly declining. Future links are predictable from the past network (logistic regression: AUC 0.91, average precision 27× random). Shared partners and size predict most on their own; homophily is the irreplaceable driver; the prestige gap adds nothing. |

Likely questions and answers for the Q&A: [docs/qa_prep.md](docs/qa_prep.md). Plain-language walkthrough: [docs/beginner_guide.md](docs/beginner_guide.md). Data cleaning decisions: [docs/data_quality.md](docs/data_quality.md).

## Licence

The code, notebooks, slides and documents in this repository are released under the [MIT Licence](LICENSE). The transfer data is **not** included: it comes from Transfermarkt via the dcaribou dataset and is subject to its own terms.
