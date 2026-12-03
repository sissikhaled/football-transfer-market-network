# Q&A preparation

Short answers to the questions most likely to come up in the 5-minute Q&A, grouped by topic.
The slides tell one story with three network ideas. Analyses that were cut from the slides to keep that story (k-means roles, Louvain communities and clustering, the Saudi detail, Dortmund's eras, the clue-by-clue test, the transfer calendar, the side facts) are still answered here, so you can bring them in if asked.
Every number comes from the notebooks: see `data/processed/headline_numbers.csv` and the `rq*_*.csv` files.

---


## 0. The ladder picture and the story (slides 2, 3, 4 and 8)

**Is the "ladder" a real result or just a metaphor?**
It is a picture that summarises three measured facts. 55% of paid transfers (63% of fees) go to a club with a higher PageRank. Only 2–5% of transfers ever have one going back (reciprocity). And net transfer income falls from the middle rungs up to England. The exact rungs are my grouping of countries, so the picture is a simplification.

**How were the rung numbers computed?**
Money received minus money spent for each country, 2022/23–2025/26 (notebook 03, "Who profits?"), added up over the countries named on each rung. For example, the middle rung is Portugal +0.96, Netherlands +0.82, Belgium +0.81, Austria +0.35 and Denmark +0.35, which gives +€3.3bn. Countries that are not named (for example Türkiye −0.36) are left out.

**Did any method find the ladder without being told the leagues?** (k-means, not on the slides any more)
Roughly. k-means only sees four network numbers per club and no league. Its groups line up with the rungs: 73% of core hubs are Big-5 clubs, 44% of mid-market traders come from mid-size leagues, and 58% of talent exporters come from outside the main leagues. It is a tendency, not a perfect match.

**Why does the first slide not say which country is on which rung?**
The rungs are defined by position, not by name: the top is where careers end up (highest PageRank), the stepping stones are where players pass through, the bottom is where they start. The names come only after the data shows them: on slide 4 the routes and PageRank reveal the top, then the money ladder reveals the rest.

**Is the network too small? It is only 14 leagues.**
No. The 14 leagues are what the dataset covers in detail (398 clubs). Every club that bought from or sold to them is in the network too: 1,476 clubs from 32 countries, 9,221 club-to-club links, 10,709 paid transfers. Everything except the ladder summary is computed club by club. The real limit is coverage, not size: deals that never touch these 14 leagues (a Brazilian club selling to another Brazilian club) are missing, so the claims are about **the transfer market around Europe's top leagues**, not the whole world market. That is how the talk phrases it.

**How do you know England is at the top, not just the biggest spender?**
PageRank (notebook 06, from `rq2_club_roles.csv`): in 2022–26, 6 of the 10 clubs with the highest PageRank are English, and 13 of the top 20 (5 of 10 before COVID, 6 of 10 during COVID). PageRank does not count money spent; it counts who sells to you and how prestigious they are. On top of that, the six biggest league-to-league routes all end in the Premier League, and 55% of transfers go to a club with higher PageRank.

**What does the whole-network picture on slide 3 show, and how was it drawn?**
Every club with a paid transfer in 2015/16–2025/26 (1,476) is a dot, sized by the money it moved; every pair of clubs that traded is a line (9,221 links), thicker and brighter for bigger fees. Colours are country groups. The layout is a spring (force-directed) layout: linked clubs pull together, others push apart, so the busy, heavily linked clubs end up in the centre and occasional partners at the edge. Then the picture is squeezed a little so the dense centre is readable (`slides/make_network_picture.py`). Positions have no meaning on their own; only "centre vs edge" does.

**Where did Saudi Arabia, the club roles and Dortmund's eras go?**
Cut to keep one story. Saudi Arabia is still on the money ladder (−€1.8bn, a dead end); the details are below (section 2). The k-means roles agree with the ladder but are not one of the three ideas. Dortmund stays as the example of the resale business; that it stopped being a middleman (17th → 31st → 152nd by betweenness) fits the after-COVID shift.

**"Behind the passion, a resale business": what exactly is the €9.5bn?**
3,698 players were bought by a club for a fee and later sold on by that same club (notebook 06). They cost €25.7bn and were sold for €35.3bn. Typically a player was kept 2.1 years and sold for 1.33× his price. Per €1 paid, the stepping-stone leagues got €2.16 back (65% sold for more), the rest of the Big-5 €1.36, England €1.10 (only half sold for more).

**Why does €2.16 back per €1 go with only 65% of players sold for more? Isn't that a contradiction?**
No, they measure different things, which is why only the euro figure is on the slide. €2.16 is money: everything the stepping-stone clubs received for these players, divided by everything they paid. 65% counts players: how many were individually sold for more than they cost. A few very big sales (a player bought for €10m and sold for €100m) push the money far up, even though one player in three was sold for less. Elsewhere it is €1.51 with 64%: almost the same share of players, but smaller hits.
**Is that profit?** No. These are fees only: wages, training costs, agent fees and bonuses are not in the data. Academy players (bought for €0) are not counted either, so the real "sell for more" business is bigger (Pulisic, Gittens).

**Why can England keep paying more than it earns?**
Not from this data: the network only sees transfer fees. English clubs spent €13.4bn in 2022–26 on 694 players, 464 from abroad, from 27 foreign countries. The money comes from outside the network: TV rights, sponsors, prize money. That is said on the slide as context, labelled "outside my data".

**Did COVID really change spending, or is it just the eras?**
Season by season (notebook 06, the "COVID dip" cell): the market grew from €2.7bn (2015/16) to €7.1bn (2019/20), fell to €4.4bn in 2020/21, and reached a record €10.9bn in 2025/26. Germany, France, Spain and Italy together halved their spending in one season (€4.3bn → €2.1bn); England barely slowed (€1.8bn → €1.5bn), and in 2022/23 England paid 44% of all fees. That is shown as a chart on slide 6, before the "new shape" part.

**What changed after COVID, and why?**
What the data shows (notebook 06): the rest of the Big-5's share of all spending fell from 52% (2015–19) to 39% (2022–26). Germany (−€0.08bn → +€0.57bn) and Spain (−€0.15bn → +€0.39bn) turned from payers into earners. The share of South America's sales that go straight to England rose from 11% to 32%. The No. 1 middleman changed from Juventus to Benfica, and the typical middleman's net income from +€5m to +€54m.
Why is my interpretation, not a result: COVID emptied stadiums, so clubs without England's TV money had to sell; English clubs kept spending, under the post-Brexit rules (from 2021: work-permit points for foreign players, no EU signings under 18); so England buys more directly from lower rungs and the selling clubs took over the middleman role. The data shows when it changed, not why.

**Which patterns repeat?** (notebook 06; cut from the slides because they repeat what the RQ1 and RQ3 parts already show, but useful if asked)
- One rung at a time: 1,580 moves up the ladder vs 783 down (2:1, 3.5:1 in money); 73% of upward moves climb exactly one rung; median fee €7m going up vs €3.5m going down.
- Pipelines: 1,156 club pairs traded twice or more (221 pairs three or more times), covering 25% of paid transfers. Same owners (Salzburg → Leipzig, Red Bull; Watford → Udinese, the Pozzo family), partner clubs (Roma → Sassuolo, Juventus → Sassuolo, Man City → Southampton), small to big (Brighton → Chelsea, Genoa → Juventus).
- England first: top foreign buyer for Germany (56% of export money), France (44%), Netherlands (39%), Portugal (35%), Belgium (28%), Brazil (24%). Austria sells mostly to Germany (45%), Argentina to Italy (24%).
- Calendar: 69% of paid transfers in July–August, 18% in January.

**Why is there no theory slide?**
Each idea is explained at the moment it produces a finding, so nothing is said twice: PageRank on the routes part (who is at the top), the Erdős–Rényi random network on "one market", betweenness on the middlemen, homophily on "clubs trade at home". Small world, triangles and Louvain communities all said the same thing as the Erdős–Rényi check (one connected market). If asked: Louvain modularity 0.50 vs 0.48 at random, triangles 2.6 vs 0.7 per 100 (as in notebook 03).

**What is the Erdős–Rényi random network, how is it used, and what did it show?**
- *What it is:* a network built by chance. Take the same number of clubs (661 in 2025/26) and the same number of links (1,497), and place every link between two random clubs. Nothing about leagues, money or prestige goes into it.
- *How it is used:* as a yardstick. If the real market and the random one look the same on some measure, that feature is just what any network of that size would have, nothing special about football. If they differ, the difference is a real pattern.
- *What was compared:* the average number of transfers between two clubs (shortest path). Real market 4.3 steps, random 4.5. Also communities (Louvain 0.50 vs 0.48) and clustering.
- *Conclusion:* the real market is as tightly connected as pure chance, and its communities are no stronger than random ones. So it is one connected market, one ladder, not separate regional markets (an "English market", a "South American market"). What is not random is the direction (55% of transfers go up in PageRank) and who trades with whom (homophily, tested with a different yardstick: 200 shuffles of who bought from whom).

**Why is the background picture blurred?**
It is a style choice: a procedurally drawn match with motion blur (`slides/make_background.py`), so no photo licence is needed.

---

## 1. Data and network construction

**Why only paid transfers?**
A fee is a real economic decision by both clubs, and it gives the edge a meaningful weight.
Loans and free transfers have no price: a loan return is not a "sale".

**Which way do the edges point, and why?**
They point the way the **player** moves (seller → buyer), as Transfermarkt records it. Money flows the other way.
So **in-strength = money spent** and **out-strength = money received**.
*Detail:* following the player makes PageRank a "prestige" score: a club is important if it receives players from other important clubs.

**What is the difference between degree and strength?**
Degree counts how many trading partners (edges) a club has. Strength adds up the fees on those edges, so it measures money.

**Why the "at least one core-league club" filter?**
The dataset added 17 leagues only in 2024/25.
Without the filter, the last two seasons would look like the market exploded simply because more leagues are recorded.
Keeping a transfer only if one club is in the 14 leagues covered in every season keeps 91% of all fees and makes seasons comparable.
*Cost:* transfers between two non-core clubs (e.g. Brazil → Saudi Arabia) are not in the data.

**Why merge youth and reserve teams?**
"Barcelona B → Barcelona" is a promotion inside one club, not a trade between clubs. Leaving it in would create fake edges.

**Why normalise fees by season?**
Total spending quadrupled, so raw euros are not comparable across seasons.
Shares tell you how the money is distributed, independent of how much there is. Raw euros are kept for headline numbers.

**How reliable are Transfermarkt fees?**
They are reported or estimated fees, without add-ons, and some deals are undisclosed.
That is a limitation. But the main results are about structure and relative shares, which are robust to moderate noise in individual fees.

---

**Where do the route facts on slide 4 come from?**
Notebook 06. The six biggest routes between leagues (by total fees, players' direction) all end in the Premier League; the largest is Bundesliga → Premier League, €2.8bn. Record fee: Neymar, Barcelona → PSG, €222m (2017). Most trading partners: Benfica, 127 clubs. Salzburg → Leipzig: 11 paid transfers, €193m; both clubs are owned by Red Bull. (The record, Benfica's 127 partners and the Red Bull link were cut from the slide as side facts; they don't change the story.)

## 2. RQ1: structure and change

**What does "small world" mean, and is the network one?**
Small world = short paths like a random graph **and** much higher clustering than a random graph (Watts–Strogatz).
Paths are as short as in an Erdős–Rényi graph with the same number of clubs and transfers (about 4–5 steps).
Clustering is 1.3–5× random, but in absolute terms it is tiny (0.01–0.03). So it is only a **weak** small world.

**What is clustering?**
The share of a club's partners that also trade with each other, i.e. how many triangles there are.

**Why is clustering so low?**
The market runs one way: sellers sell to bigger clubs, and those clubs rarely sell back. Only 2–5% of transfers have one going back (reciprocity). With trade going up a ladder, triangles are rare.

**What is an Erdős–Rényi graph and why use it?**
A random graph with the same number of nodes and edges, where every edge is placed completely at random.
It is the baseline: it tells you what you would see if there were no structure at all. If the real network differs from it, the difference is real structure.

**How do you measure concentration?**
With the share of all spending by the 10 biggest spenders. It fell from 40% to 27%: money spreads over more clubs.
But it concentrates in one league: the Premier League keeps about 35% of all spending, and all 20 PL clubs spent more than €50m in 2025/26 (only 7 in 2015/16).

**Who profits from the network?**
Net transfer income = money received − money spent (out-strength − in-strength).
Countries: Portugal, the Netherlands, Belgium, France and Brazil earn in every era. England pays: about €3.0bn net in 2015–19 and €5.0bn in 2022–26. Germany and Spain switched from small payers to earners recently.
Clubs over 11 seasons: Benfica (+€629m), Ajax, Salzburg, Lille, Monaco, Sporting and Porto earn most; Man Utd (−€1.45bn), Chelsea, PSG, Man City and Arsenal pay most.

**Is net transfer income the same as profit?**
No. It is only transfer fees. Wages, add-ons and other costs are not in the data. So "profits" here means "earns more from transfers than it pays".

**Is it getting more unequal?**
Not among clubs. The top-10 spenders' share fell from 40% to 27%, and the top-10 sellers' share of income from 30% to 20%: money is spread over more clubs on both sides.
Between leagues it is stable: the Premier League pays about a third of all fees in almost every season. Inside England it spread: 7 PL clubs spent over €50m in 2015/16, all 20 in 2025/26.

**Did the Saudi Pro League restructure the network?**
It added a big buyer, but not a new structure.
- Size: almost nothing before 2023, then €896m in 2023/24 (about 10% of the market; Al-Hilal was the 3rd-biggest spender), then about half that.
- Where the money went: 77% to Big-5 clubs, most to the Premier League (€633m over 2023–26; 15% of England's sales income in 2023/24).
- Dead end: €1.9bn spent, €0.08bn received. Saudi clubs don't sell players on, so they are never stepping stones.
- Test: removing the Saudi clubs and recomputing barely changes the top-10 share (30% → 31% in 2023/24) or reciprocity.

**Why does Saudi Arabia not change the structure if it spent so much?**
Structure is about who connects to whom. Saudi clubs only receive players: they add arrows that end at them and never continue. Paths between other clubs don't go through them, and the European core keeps trading as before.

**What does Louvain do?**
It finds groups of clubs that trade mostly with each other. It tries to maximise modularity Q: the share of links inside groups minus what you would expect at random.

**What did you find about communities?**
Louvain finds groups with Q ≈ 0.5–0.7, which sounds high. But Louvain on an Erdős–Rényi random graph of the same size gets almost the same Q.
So the real communities are weak: the market is not split into closed blocks, such as separate national markets.

**Why compare each season with its own random graph?**
The network grows from 360 to 661 clubs, and some measures change with size alone.
Example: Q falls from 0.68 to 0.50 over time, which looks like the market integrating. But the random graph's Q falls just as much (0.67 → 0.48), so the drop is only the network getting bigger and denser.

---

## 3. RQ2: roles

**How were the roles found?**
Each club in each era gets four numbers describing its network position:
- **money volume:** how much money goes through the club (in-strength + out-strength)
- **buy/sell balance:** mostly buyer (+1) or mostly seller (−1)
- **PageRank:** prestige
- **betweenness:** stepping-stone position

k-means then groups clubs with similar numbers. Only clubs with at least €10m volume and 3 paid transfers in the era are grouped; the rest are "Peripheral".

**What is k-means?**
You choose the number of groups k. The algorithm places k centres, assigns each club to the nearest centre, moves each centre to the middle of its clubs, and repeats until nothing changes.
The four numbers are first rescaled to the same scale (mean 0, standard deviation 1), so money in euros does not dominate.

**Why four groups?**
I tried k = 3 to 8 and used the **silhouette score**: for each club, how much closer it is to its own group than to the nearest other group (from −1 to +1). It is highest at k = 4 (0.37).
The roles are still a simplification: some clubs sit between two roles.

**What is PageRank?**
Google's web-page ranking. A club gets a high score if players come to it from clubs that themselves have high scores. Here it measures prestige as a destination.

**What is betweenness?**
How often a club lies on the shortest path between two other clubs. High betweenness = stepping stone, the B in A → B → C.

**How were the roles named?**
From the average features of each group: highest volume → Core hub; most buyer-heavy → Pure buyer; lowest PageRank → Talent exporter; the remaining group → Mid-market trader.

**Why is Al-Hilal a "Core hub" but Al-Ittihad a "Pure buyer"?**
In the recent era Al-Hilal also sold players and moves a lot of money, like top European clubs. Al-Ittihad, Al-Qadsiah and NEOM bought almost without selling, so their balance is close to +1.

**Do roles just follow league tiers?**
Partly. 73% of Core hubs are Big-5 clubs and 58% of Talent exporters are outside the core leagues. But 23% of Core hubs come from other European leagues (Benfica, Porto, Ajax), so role is not just league.

**Do clubs change roles?**
Core hubs stay Core hubs 83% of the time. Pure buyers rarely stay: 32 of 43 become traders or hubs in the next era. They invest first, then start selling players on.

**What's the link to weak ties?**
Granovetter: ties that bridge different groups bring new information and opportunities.
The clubs with the highest betweenness in the recent era are developing clubs (Benfica, Feyenoord, Shakhtar, Midtjylland, Copenhagen), not the richest ones. They buy from one region (e.g. South America) and sell to another (e.g. England): they are the bridges.
Over all eras, only 29% of the top-10% betweenness clubs are also top-10% spenders.

**Do selling clubs act as brokers, and does it pay off?**
Today, yes. In the recent era, 74% of the top-10% betweenness clubs are net sellers, and their median net income is +€54m vs +€11m for all other active clubs. Only 29% of them are Big-5 clubs.
Before COVID it was different: the brokers included rich buyers like Juventus, Man City, Inter and Barcelona, and their median net income (+€5m) was below other clubs' (+€10m).
This is association, not proof that the bridge position causes the profit.

**What about Dortmund? Isn't it a selling club?**
Yes. Over the 11 seasons it sold 61 players for €1.06bn, after paying €0.47bn for them: about €587m resale profit. Examples: Dembélé €35m → €148m, Bellingham €30m → €127m, Pulisic and Gittens from the academy (€64m, €56m), Haaland €20m → €60m. €849m of its sales went to England and Spain.
It is a Core hub in every era, like Ajax and Benfica.
But it is a broker only before COVID (betweenness rank 17 of 238 active clubs). Recently it ranks 152 of 371: it buys mostly from other Bundesliga clubs and sells to England, and those clubs also trade with England directly, so few shortest paths need Dortmund. Ajax and Benfica buy in South America and Scandinavia, so they stay bridges.

**Why are Lewandowski and Adeyemi not on the Dortmund chart?**
Lewandowski left Dortmund on a free transfer in 2014, before the data window, so there is no fee. Adeyemi (bought for €30m in 2022) has not been sold yet.

**Where do Dortmund's purchase prices come from?**
From the full Transfermarkt transfer history in the same dataset, including deals before 2015 (e.g. Aubameyang 2013, Hummels 2009). Sancho's purchase is recorded there as €20.6m.

**Why unweighted betweenness?**
Money is already in volume and PageRank. Betweenness should measure position only: whether a club sits between other clubs. So it counts transfer steps and ignores fees.

---

## 4. RQ3: drivers

**What is homophily?**
"Birds of a feather": similar nodes connect more than chance would predict. Here: clubs from the same country.

**How does the random shuffle work?**
Within each season I randomly reassign who bought each transferred player. Every club keeps its number of purchases and sales; only who-buys-from-whom becomes random.
Doing this 200 times gives the share of same-country transfers expected by chance (7.3%) to compare with the real share (34.7%).

**What is assortativity r?**
One number for homophily: 1 if all trade is within the same country, 0 if mixing is random. Country r = 0.30 by count and 0.21 by fee. It is slowly falling (0.33 → 0.23) but stays far above 0.

**Why is homophily lower by fee?**
Expensive transfers are more international: big clubs buy the best players wherever they are.

**How does the edge prediction work?**
For every pair of clubs I compute features from the past network:
- same country, league or tier (homophily)
- number of shared trading partners, i.e. common neighbours (proximity, triadic closure)
- size: preferential attachment (sales of the seller × purchases of the buyer), plus each club's spending and sales
- past ties between the two clubs
- the PageRank gap (prestige)

A logistic regression learns from these features which pairs trade in the next period. It is trained on all 644,000 candidate pairs of the training period.

**Why is the split by time?**
The model learns from the past and is tested on the future, like real life, so it cannot cheat with information from later seasons.
Training: features from 2015–19 → transfers in 2019–22. Testing: features from 2015–22 → transfers in 2022–26.

**What is logistic regression?**
A simple model that turns a weighted sum of the features into a probability between 0 and 1 that the pair will trade.

**What does "71× better than guessing" mean?**
Of the 1,000 pairs of clubs the model rated most likely to trade, 261 really traded in 2022–26. Only 0.37% of all pairs trade, so 1,000 random pairs would contain about 4. 261 / 3.7 ≈ 71.

**What is AUC?**
Pick a random pair that traded and a random pair that didn't. AUC is the chance the model ranks the trading pair higher. 0.5 = guessing, 1 = perfect. Here 0.91.

**Why also average precision?**
Only 0.37% of club pairs trade (4,377 of 1.19 million test pairs). With so few real links, AUC can look good while the top guesses are mostly wrong.
Average precision checks whether the top-ranked pairs are right: 0.10, which is 27× better than guessing. And 26% of the top 1,000 pairs really traded.

**Isn't the model just predicting repeat deals?**
No. 82.5% of the real future links are between clubs that never traded before, and AUC on those new pairs alone is 0.89.

**What do "group alone" and "removing a group" mean on the chart?**
- **Alone:** a model with only one group of features. Proximity is best, then size.
- **Removing:** the full model without that group. Removing homophily hurts most (−20%).

Proximity and size overlap (big clubs have many partners), so one can replace the other. Nothing replaces same-country preference.

**Does prestige drive transfers?**
Money does flow upward: 63% of fees go to a club with higher PageRank.
But the prestige gap adds nothing once size and shared partners are known. Big clubs buy from both bigger and smaller clubs, so the gap does not tell you *whether* two clubs trade.

**Which course ideas are behind the features?**
- **Shared partners:** triadic closure (friends of friends become friends).
- **Preferential attachment:** rich get richer (Barabási–Albert).
- **Same country:** homophily.

**Is this causal?**
No. Edge prediction shows which features go together with future transfers. Scouting networks, budgets, language or work permits are plausible reasons, not tested causes.

---

## 5. General

**What would you do with more time?**
- Network embeddings or spectral clustering as another way to find roles.
- Cascades: does a record sale trigger a chain of purchases?
- Players' agents as a hidden layer behind shared partners.
- Linking fees to club finances.

**Why didn't you use more advanced methods?**
I chose the simplest method that answers each question: one random-graph baseline (Erdős–Rényi) for structure, four features for roles, and one simple model (logistic regression) for prediction.
More complex versions (more role features, a random forest) gave the same conclusions, so they added complexity without changing the answer.

**What was the biggest methodological lesson?**
Network measures depend on size. Community strength seemed to fall over time, but a random graph of the same size fell just as much. Always compare with a random baseline of the same size before believing a trend.
