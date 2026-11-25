# The Global Football Transfer Market as a Network (2015/16 – 2025/26)

Course project for **Social and Technological Networks**. Course requirements: [REQUIREMENTS.md](REQUIREMENTS.md).

We model the transfer market as a **directed, fee-weighted network**: nodes are clubs, and an edge `A → B` means a player moved from club A to club B for a fee. Edge weight = total fee paid (€) on that link in the period.

> **Direction convention.** Edges follow the **player**. Money flows the opposite way, so a club's **in-strength = money spent** (buying) and its **out-strength = money received** (selling).

## Research questions

1. **RQ1 – Structural change.** How has the market's structure changed since 2015/16? Is money increasingly concentrated in fewer clubs and leagues?
2. **RQ2 – Club roles.** Which clubs act as buyers, sellers or stepping-stone brokers, how do these roles map onto league tiers, and do clubs change roles over time?
3. **RQ3 – Drivers.** Do transfers follow homophily (same league/country/tier), prestige gaps or past ties? Which features best predict who trades with whom?

## Data

[Football Data from Transfermarkt](https://www.kaggle.com/datasets/davidcariboo/player-scores) by David Cariboo ([dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets)), scraped from Transfermarkt. Download the dataset from Kaggle and put its CSV files in `data/raw/` (the folder is git-ignored; the data is not redistributed here).

Scope decisions:
- Seasons **2015/16 – 2025/26**.
- Main network: **paid transfers only** (fee > 0). Loans, free and unknown-fee moves form a separate unweighted robustness network.
- Fees compared across seasons as **share of that season's total spend**; raw € kept for headline numbers.
- Club network + league-level roll-up of the same edges.

## Repository layout

```
data/raw/              Kaggle CSVs (git-ignored)
data/processed/        cleaned tables (git-ignored)
src/transfer_network/  reusable code: loading, cleaning, building, metrics, roles, drivers, plots
notebooks/             01_data → 06_figures, one per project phase
figures/               exported figures for the slides
slides/                presentation (.pptx)
docs/                  Q&A preparation and notes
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

Rebuild the slides from the figures:

```bash
python slides/build_slides.py
```

## Main results

| | Finding |
|---|---|
| **RQ1** | Paid volume €2.7bn → €10.9bn per season. Money spread over more clubs (top-10 share 40% → 27%) but concentrated in one league (Premier League ≈ 35% of spending; all 20 PL clubs > €50m in 2025/26). Heavy-tailed (log-normal, not power law), weak small world, weak communities that big fees cross. |
| **RQ2** | Four roles from network position: Core hub, Mid-market trader, Talent exporter, Pure buyer (k-means, ARI ≈ 0.92–0.94). Roles follow tiers (Cramér's V 0.37) but change: 33 of 46 pure buyers become traders or hubs. Brokers are non-Big-5 developing clubs. |
| **RQ3** | Same-country trade is 4.8× the null (3.5× by fee), slowly declining. Future links are predictable from the past network (AUC 0.91, AP 27× random). Proximity and size predict most on their own; homophily is the irreplaceable driver; the prestige gap adds nothing. |

Likely questions and answers for the Q&A: [docs/qa_prep.md](docs/qa_prep.md). Data cleaning decisions: [docs/data_quality.md](docs/data_quality.md).
