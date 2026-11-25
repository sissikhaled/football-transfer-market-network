# Data quality & cleaning decisions (Phase 1)

Source: Kaggle "Football Data from Transfermarkt" (dcaribou), files dated 2026-09-05; latest match in `games.csv`: 2026-07-06.
Code: [`src/transfer_network/clean.py`](../src/transfer_network/clean.py) · Walkthrough: [`notebooks/01_data.ipynb`](../notebooks/01_data.ipynb)

## Pipeline (rows / paid rows / paid € after each step)

| Step | Rows | Paid rows | Paid €bn |
|---|---:|---:|---:|
| Raw `transfers.csv` | 175,165 | 17,554 | 84.07 |
| Seasons 2015/16–2025/26 | 145,353 | 15,645 | 76.04 |
| Drop rows dated after snapshot (future contract-end entries) | 145,338 | 15,645 | 76.04 |
| Drop pseudo-clubs (Without Club, Retired, Unknown, Ban, Career break, Own Youth) | 139,030 | 15,637 | 76.04 |
| Merge youth/reserve teams into parent club | 139,030 | 15,637 | 76.04 |
| Drop self-loops (mostly academy → own first team) | 122,498 | 15,637 | 76.04 |
| Drop duplicates (none found) | 122,498 | 15,637 | 76.04 |
| **Coverage filter: ≥1 club in a core league that season** | **56,128** | **10,709** | **69.41** |

The coverage filter keeps **91% of paid fee volume** but only 68% of paid rows: the dropped transfers are mostly small deals between clubs outside the core.

## Decisions and why

1. **Coverage filter (14 core leagues).** `games.csv` shows that only 14 leagues are scraped for every season. These are ENG, ESP, ITA, GER, FRA, POR, NED, BEL, TUR, RUS, UKR, GRE, SCO and DEN. 17 more leagues, including Saudi Arabia, MLS, Brazil, Argentina and Japan, appear only from 2024/25. Keeping a transfer only if at least one club is in a core league makes all seasons comparable.
2. **Paid vs other.** `fee > 0` means paid, `fee = 0` means a loan or free transfer, and a missing fee means undisclosed. All are kept in the table with flags. The main network uses paid transfers only.
3. **Youth/reserve teams merged into the parent** (e.g. Man City U21 → Man City). The parent club receives the fee. Each parent is found by a verified manual override or a unique name match. The match is then checked against where that team's players actually went next. 4 name collisions carrying money were left unmerged rather than guessed:
   - Inter U20 → its players go to Internacional (Brazil)
   - Nacional U19 → Nacional of Uruguay
   - Santos U21 → Santos Laguna (Mexico)
   - In total, unresolved youth teams carry €62m (0.09% of fees).
4. **League and tier per club-season**, taken from the match data, so promotion and relegation are handled:
   - A club's league for a season is the core top flight it played in that season, or in the previous season.
   - Otherwise it is labelled `<country> (other)`. The country comes from `clubs.csv`.
   - Otherwise it is labelled `Unknown`.
5. **Season normalisation.** `fee_share` is a fee divided by that season's total paid volume, so it sums to 1 per season.

## Resulting edge list (paid)

| Season | Paid transfers | Paid €bn | Clubs (all moves) |
|---|---:|---:|---:|
| 2015/16 | 490 | 2.67 | 1,027 |
| 2016/17 | 554 | 3.55 | 1,150 |
| 2017/18 | 690 | 5.19 | 1,225 |
| 2018/19 | 787 | 5.21 | 1,324 |
| 2019/20 | 934 | 7.14 | 1,360 |
| 2020/21 | 740 | 4.41 | 1,287 |
| 2021/22 | 886 | 4.82 | 1,421 |
| 2022/23 | 1,196 | 7.33 | 1,502 |
| 2023/24 | 1,403 | 9.30 | 1,634 |
| 2024/25 | 1,468 | 8.93 | 1,524 |
| 2025/26 | 1,561 | 10.85 | 1,480 |

Money by tier, 2015–2025 combined. Spending is counted on the buyer side and receipts on the seller side:

| Tier | Spent €bn | Received €bn |
|---|---:|---:|
| Big-5 | 54.9 | 43.5 |
| Other core Europe | 8.9 | 14.1 |
| Core-country lower tiers | 0.6 | 2.6 |
| Outside core (known country) | 4.0 | 7.3 |
| Unknown | 1.0 | 2.0 |

## Limitations

- **Sampling.** Transfer histories exist only for players in the dataset's player table, i.e. players who appeared in covered leagues. A transfer into a core club can be missing if the player never played a league match for it.
- **Fees** are Transfermarkt's reported figures. Undisclosed fees are missing, and add-ons are not separated.
- **Unknown country** for clubs that never played in a covered league. These clubs are involved in 4.3% of fee volume.
- **Trades between two non-core clubs are excluded by design**, e.g. Brazil → Saudi Arabia.
