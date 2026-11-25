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

Then run the notebooks in order.
