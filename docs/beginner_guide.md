# Beginner's guide to the project

The whole project explained from scratch, roughly in the order of the slides.
The talk tells one story with three network ideas (PageRank, betweenness, homophily). Some sections here (small world, communities, k-means roles, Saudi detail, which clue matters) are background that was cut from the slides but can come up in questions. For short answers to likely Q&A questions, see [qa_prep.md](qa_prep.md).

---

## 1. The big idea

Every football transfer is one club sending a player to another club, usually for money. If you draw every club as a **dot** and every transfer as an **arrow** between two dots, you get a **network**. The course calls it a graph.

You studied that network for 11 seasons (2015/16 to 2025/26) to answer three questions:

| | Question | In plain words |
|---|---|---|
| **RQ1** | **Who profits**, and is it getting more unequal? | Who earns from transfers, who pays, and did Saudi money change things? |
| **RQ2** | What **roles** do clubs play? | Who buys, who sells, who is a middleman, and does being a middleman pay? |
| **RQ3** | What **drives** a transfer? | Why does club A buy from club B and not from club C? |

### The one picture: the transfer ladder

The talk is built around one picture, which opens and closes the deck: **a ladder of leagues**.

- **Top rung:** England (the Premier League buys from everyone).
- **Second rung:** the rest of the Big-5 (Germany, France, Spain, Italy).
- **Middle rung:** the "stepping-stone" leagues (Portugal, the Netherlands, Belgium, plus Austria and Denmark).
- **Bottom rung:** South America (Brazil, Argentina).
- **A side branch:** Saudi Arabia, a dead end (it buys, but sells almost nothing back).

**Players climb** the ladder: 55% of paid transfers go to a club with a higher PageRank, carrying 63% of the money, and only 2–5% of transfers ever go back the other way. **Money falls**: every fee goes the opposite way to the player. The main question is **who catches the money on the way down**. The answer is the middle rungs.

The numbers next to each rung are **money received minus money spent** for the named countries added together, 2022/23–2025/26 (notebook 03, "Who profits?"):

| Rung | Countries | Net, 2022–26 |
|---|---|---|
| Top | England | −€5.0bn |
| Second | Germany +0.57, France +0.67, Spain +0.39, Italy −0.19 | +€1.4bn |
| Middle | Portugal +0.96, Netherlands +0.82, Belgium +0.81, Austria +0.35, Denmark +0.35 | **+€3.3bn** |
| Bottom | Brazil +0.55, Argentina +0.42 | +€1.0bn |
| Side branch | Saudi Arabia | −€1.8bn |

The ladder is a simplification. Real leagues don't sit on exact rungs, and the k-means roles only *roughly* match the rungs (73% of core hubs are Big-5 clubs, not 100%). Say this if you are asked.

---

## 2. The basic words you need

- **Node:** one dot. Here a node is a **club**.
- **Edge:** one arrow between two dots. Here an edge is a **transfer**.
- **Directed:** the arrow has a direction. It points the way the **player** goes, from the seller to the buyer. Money goes the opposite way.
- **Weighted:** each arrow has a number on it. Here the number is the **fee in €**.
- **Degree:** how many arrows touch a club, which tells you how many deals it did.
- **Strength:** the total € on those arrows.
  - **In-strength** counts arrows coming in, which means players arriving. That is **money spent**.
  - **Out-strength** counts arrows going out, which means players leaving. That is **money received**.

So Chelsea has a huge in-strength because it buys a lot, and Benfica has a huge out-strength because it sells a lot.

---

## 3. The data and how it was cleaned

The data comes from **Transfermarkt**, a public football website, through a free dataset on Kaggle. Before building the network, five things were cleaned:

1. **Only paid transfers count.**
   - A fee shows that both clubs really decided to make a deal.
   - Loans and free transfers have no price, so they are left out.
2. **Youth and B teams are merged into their main club.**
   - "Barcelona B → Barcelona" is a promotion inside one club, not a trade, so it would create fake arrows.
3. **At least one of the two clubs must be in a core league.**
   - The dataset only started covering 17 extra leagues in 2024/25.
   - Without this rule, the last two seasons would look huge just because more leagues were being recorded.
   - The rule keeps 91% of all the money, and it makes every season comparable.
4. **Fees are turned into shares of each season's total.**
   - Total spending roughly **quadrupled** over the period, so a €50m fee in 2015 is not the same as €50m in 2025.
   - A share like "this deal was 0.5% of the season's money" can be compared across years.
5. **Clubs are grouped into tiers:**
   - the **Big-5** leagues (England, Spain, Italy, Germany, France),
   - **other core European leagues** (Portugal, Netherlands, and so on),
   - **outside core** (Brazil, Saudi Arabia, and others).

---

## 3b. A few facts about the network

- **What it covers:** the transfer market around Europe's top leagues: the 14 leagues in the data plus every club they trade with (1,476 clubs from 32 countries). Not the whole world market.
- **The whole network in one picture** (slide 3): each dot is a club (bigger = more money moved), each line a link (thicker = bigger fees). The big, heavily linked clubs sit in the centre; talent comes in from the edges.
- The six biggest routes between leagues all lead **into England**. German clubs alone sold players to English clubs for €2.8bn.
- **Using PageRank:** 6 of the 10 most prestigious clubs in 2022–26 are English (13 of the top 20). That is why England is the top of the ladder.

## 4. RQ1: Who profits, and is it getting more unequal?

### a) Who profits?

**Net transfer income** = money a club received from sales − money it spent on buying. In network words: out-strength − in-strength. Positive means it earns from the network; negative means it pays into it. (This is not the club's full profit: wages are not in the data.)

**Result:**

- **Countries that earn:** Portugal, the Netherlands, Belgium, France and Brazil, in every period. Recently Germany and Spain also switched to earning.
- **The country that pays:** England, about €5bn net over the last four seasons. Saudi Arabia is now the second-biggest payer.
- **Clubs that earn most (11 seasons):** Benfica (+€629m), Ajax, Salzburg, Lille, Monaco, Sporting, Porto: clubs that develop players and sell them.
- **Clubs that pay most:** Man Utd (−€1.45bn), Chelsea, PSG, Man City, Arsenal.

So money flows from the rich leagues, mostly England, to the clubs that develop and sell players.

### b) Is it getting more unequal?

The measure is simple: the **top-10 share**, the percentage of all spending done by the 10 biggest spenders.

**Result:**

- Total spending went from **€2.7bn to €10.9bn** per season.
- Among clubs, money is **spreading out**. The top-10 share fell from **40% to 27%**.
- But the concentration moved to **one league**. The **Premier League alone spends about 35%** of all the money. In 2025/26, all 20 PL clubs spent more than €50m; in 2015/16, only 7 did.
- On the selling side too, the 10 biggest sellers' share of income fell from 30% to 20%.
- So: **not more unequal among clubs**. Between leagues it is stable: England pays about a third every season.

### c) Did Saudi money restructure the network?

- Saudi clubs spent almost nothing until 2023, then **€896m in 2023/24**, about 10% of the whole market.
- **77%** of that money went to Big-5 clubs, most of all to the Premier League.
- It is a **dead end**: €1.9bn in, only €0.08bn out. Players go to Saudi Arabia and don't come back into the network.
- **Test:** remove the Saudi clubs and recompute the measures. Almost nothing changes.
- **Answer:** a big new buyer at the edge, but not a new structure.

### d) Is it a "small world"?

**On the slides this is the "one market" part.** The comparison uses an **Erdős–Rényi random network**: the same number of clubs and links as the real market, but every link placed by chance. It is a yardstick. Whatever the real market shares with it is just what any network of that size would have; only the differences count as real patterns. Result: two real clubs are 4.3 transfers apart, random ones 4.5, so the market is one connected ladder, not separate regional markets.

A small world has two properties:

- **Short paths:** you can get from any club to any other club in only a few steps, like "six degrees of separation".
- **High clustering:** your partners also trade with each other, the way your friends often know each other.

To judge whether a value is high or low, you need something to compare it against. That reference is called a **random baseline**. Here it is an **Erdős–Rényi graph**: the same number of clubs and arrows, but with the arrows placed completely at random.

**Result:** the paths are as short as in the random graph (about 4–5 steps). Clustering is 1.3–5× higher than random, but it is still tiny in absolute terms (about 0.01–0.03). So the network is only a **weak small world**.

The reason clustering is so low is that the trade is one-way: sellers sell to bigger clubs, and those clubs rarely sell back. Only 2–5% of the arrows have an arrow going back the other way. This share is called **reciprocity**. Money flows up a ladder.

### e) Communities

**Louvain** is an algorithm that finds groups of clubs that trade mostly with each other. **Modularity (Q)** measures how strong those groups are.

Louvain always finds *some* groups, even in a random network. So the groups are compared with Louvain on the same Erdős–Rényi random graph.

**Result:**

- Louvain finds groups with Q ≈ 0.5–0.7, but the random graph scores almost the same. So the groups are **weak**: the market is not split into closed national markets.
- Q falls over time (0.68 → 0.50), but the random graph's Q falls just as much. So the drop only comes from the network getting bigger.

**The main lesson of RQ1:** network numbers change when the network changes size. You always need a fair comparison, a **random graph of the same size**, before believing a trend.

---

## 5. RQ2: What roles do clubs play?

### a) Describing each club by its network position

Each club gets four numbers, in each era:

| Measure | What it means in football terms |
|---|---|
| **Money volume** | How much money passes through the club |
| **Buy/sell balance** | Does it mostly buy or mostly sell? |
| **PageRank** | Prestige: it receives players from other important clubs. This is Google's web-page ranking idea. |
| **Betweenness** | A stepping stone, the B in A → B → C |

### b) Grouping similar clubs

**k-means** is an algorithm that puts clubs with similar numbers into the same group:

1. Choose the number of groups (here 4).
2. Place 4 centres, and assign each club to the nearest centre.
3. Move each centre to the middle of its clubs.
4. Repeat until nothing changes.

To choose the number of groups, the **silhouette score** checks how much closer each club is to its own group than to the nearest other group. It was highest for 4 groups.

| Role | Plain meaning | Examples |
|---|---|---|
| **Core hub** | Big, prestigious, both buys and sells | Chelsea, Man City, Benfica, Dortmund |
| **Mid-market trader** | Medium activity, sells more than it buys | River Plate, Watford, Basel |
| **Talent exporter** | Mainly sells, low prestige | Fluminense, Corinthians, Vélez |
| **Pure buyer** | Mainly buys | Al-Ittihad, Al-Qadsiah, Paris FC |

### c) Do roles match league tiers?

Partly:

- 73% of Core hubs are Big-5 clubs.
- 58% of Talent exporters are outside the core leagues.
- But 23% of Core hubs come from smaller European leagues, such as Benfica, Porto and Ajax. So the role you play is **not just about which league you are in**.

Roles also change: a Core hub stays a Core hub 83% of the time, but 32 of 43 Pure buyers become traders or hubs in the next era. They invest first, then start selling.

### d) The weak ties idea (Granovetter)

**Granovetter's weak ties idea** (a sociology theory) says that connections between different groups bring new opportunities.

The clubs with the highest betweenness, the bridges, are **developing clubs** like Benfica, Feyenoord and Shakhtar, not the richest ones. They buy from one region and sell to another.

### d2) Behind the passion: a resale business

Clubs don't only buy players to win trophies. Look at every player a club **bought for a fee and later sold on** (notebook 06):

- **3,698 players**, bought for **€25.7bn** and sold for **€35.3bn**: **€9.5bn more** than they cost. Typically kept about 2 years and sold for a third more.
- Per €1 paid, the money back depends on the rung: **stepping stones €2.16**, elsewhere €1.51, rest of the Big-5 €1.36, **England €1.10**. (Careful: this is money back, not the share of players sold at a profit. At the stepping stones 65% of players were sold for more than they cost; a few huge sales are what double the money.)
- So the business model "find talent, buy cheap, develop, sell up the ladder" is real, and the stepping stones are best at it.
- **Careful:** these are fees only. Wages, training and agent costs are not in the data, so it is not "profit". Academy players (bought for €0) are not counted, so the real business is even bigger.

### e) Does being a broker pay?

Compare the top-10% clubs by betweenness (the brokers) with everyone else, using net transfer income:

- **Before COVID** the brokers were often rich clubs that paid a lot (Juventus, Man City, Barcelona).
- **Today** they are selling clubs (Benfica, Feyenoord, Shakhtar, Ajax). 74% of them earn more than they spend, with a median of **+€54m** against **+€11m** for other clubs. So today, yes, it pays (association, not proof of cause).

### f) Dortmund

- **A very profitable seller.** The 61 players Dortmund sold brought €1.06bn; it had paid €0.47bn for them, so about **€587m profit**. Dembélé €35m → €148m, Bellingham €30m → €127m, Pulisic and Gittens from the academy.
- **But a broker only before COVID** (betweenness rank 17). Today it is rank 152: it buys mostly from other German clubs and sells to England, and those clubs also trade with England directly, so it is the last step before the top, not a bridge between regions.
- Lewandowski isn't in the data as a sale: he left on a free transfer in 2014, before the data starts.

### g) What changed after COVID, and why?

First, something strange: **clubs stopped spending**. The market grew every season up to €7.1bn (2019/20), then fell to €4.4bn in 2020/21. Germany, France, Spain and Italy halved their spending in one season (€4.3bn → €2.1bn), while England barely slowed (€1.8bn → €1.5bn). When the money came back it was bigger than ever (€10.9bn in 2025/26), and England led the return (44% of all fees in 2022/23).

Then the ladder changed shape (before COVID 2015–19 → today 2022–26):

- Germany, France, Spain and Italy paid **52%** of all fees; now **39%**.
- **Germany and Spain turned from payers into earners.**
- **32%** of South America's sales now go straight to England (was 11%).
- The No. 1 middleman changed from **Juventus to Benfica**; the typical middleman's income from +€5m to **+€54m**.

Why (this is **your interpretation**, the data only shows when): COVID emptied stadiums, so clubs without England's TV money had to sell; English clubs kept spending, under post-Brexit rules from 2021 (work-permit points, no EU signings under 18); so England buys directly from lower rungs, and the selling clubs took over the middleman role.

---

## 6. RQ3: What drives a transfer?

### a) Homophily ("birds of a feather")

**Question:** do clubs prefer trading with clubs from the same country?

- **Observed:** 34.7% of transfers are between clubs in the same country.
- **Expected by chance:** 7.3%.

To get the "by chance" number, the buyers were randomly shuffled 200 times while keeping each club's number of deals the same. This is the **random baseline**: what the market would look like if nobody had any preference.

So same-country trade is about **5× more common than chance**. The **assortativity coefficient** r says the same thing as one number, where 0 means random and 1 means only domestic: 0.30 when you count transfers, and 0.21 when you weight them by fee. The lower number for fees means **big-money deals are more international**. It is slowly falling (0.33 → 0.23), but it stays far above random.

### a2) Patterns that repeat (background, not on the slides)

- **One rung at a time:** 2 moves up the ladder for every move down (3.5:1 in money); 73% of upward moves climb exactly one rung; the median fee doubles on the way up (€7m vs €3.5m going down).
- **Pipelines:** a quarter of paid transfers are between two clubs that trade again. Same owners (Salzburg → Leipzig; Watford → Udinese), partner clubs (Roma → Sassuolo), small to big (Brighton → Chelsea, 6 players, €270m).
- **England first:** the top foreign buyer for Germany (56%), France (44%), the Netherlands (39%), Portugal, Belgium and Brazil. Austria sells mostly to Germany, Argentina to Italy.
- **A fixed calendar:** 69% of paid transfers in July–August, 18% in January.

### b) Predicting future transfers

Here you train a model to guess which pairs of clubs will trade in the future.

- **Training:** data from 2015–19 is used to predict links in 2019–22.
- **Testing:** data from 2015–22 is used to predict links in 2022–26.
- This is a **temporal split**: the model only ever sees the past, like real life, so it cannot cheat.

The clues (features) it uses:

- **Proximity:** shared trading partners. If two clubs both trade with the same third club, they will probably trade with each other. This is called **triadic closure**.
- **Size:** big clubs trade more. In the model this is called **preferential attachment** ("rich get richer").
- **Homophily:** same country, same league, same tier.
- **Prestige gap:** the difference in PageRank between the two clubs.
- **Past ties:** whether the two clubs have traded before.

The model is a **logistic regression**: a simple model that turns a weighted sum of the clues into a probability that two clubs will trade.

### c) How good is it?

- **AUC = 0.91.** Pick one pair that traded and one that didn't: 91% of the time the model ranks the real pair higher. 0.5 would be guessing.
- But only **0.37%** of all possible club pairs actually trade. That is like finding needles in a haystack, so you also check the top of the ranking:
  - Of the model's top 1,000 guesses, **261 really happened**. 1,000 random pairs would contain only about 4, so that is about **71× better than guessing**.
  - **Average precision** (the same idea over the whole ranking) is **27× better than guessing**.
- **Not just repeat deals:** 82.5% of the future links are between clubs that never traded before, and the model still scores 0.89 AUC on those.

### d) Which clue matters most?

The clues were tested in two ways:

- **"Alone":** use only one group of clues. **Proximity** is best, then **size**.
- **"Removing":** remove one group of clues and see how much the model loses. **Homophily** causes the biggest loss (−20%).

The two tests answer different questions:

- Proximity and size overlap, because big clubs have many partners, so one can stand in for the other.
- Nothing can replace the same-country preference. It is **unique** information.
- The prestige gap adds nothing once you know size and proximity, even though 63% of fees flow to a club with higher PageRank.

**Important:** this shows **association, not cause**. You can suggest reasons, like scouting networks, budgets, language or work permits, but you did not prove them.

---

## 7. The whole story in five sentences (your conclusion)

1. **Who profits:** players climb the ladder and money falls. **England is the engine**: it pays (−€5.0bn in 2022–26), funded by TV, sponsor and prize money outside the network, and that buys it the world's talent. The **stepping stones catch the money** (Portugal, the Netherlands, Belgium: +€3.3bn; Benfica, Ajax, Salzburg). Among clubs it is **not more unequal**.
2. **Saudi money** added a big buyer that pays Europe's top clubs, but it is a dead end and did **not change the structure**.
3. **Behind the passion, a resale business** (+€9.5bn on players bought and sold on; stepping stones double their money). Today's middlemen are **selling clubs, and it pays**. The shift happened **after COVID**. Dortmund sells at a big profit but is a middleman only before COVID.
4. Transfers are driven by **who you already know** (shared partners), **how big you are**, and **where you are** (same country), and they follow **repeating patterns**: one rung at a time, fixed pipelines, England first, a fixed calendar. The same-country preference is the one that nothing else can replace.
5. **The method lesson:** network numbers depend on network size, so always compare against a **fair random baseline**.

---

## 8. If you only remember one sentence per method

| Method | One-line explanation |
|---|---|
| Net transfer income | Money received − money spent (out-strength − in-strength). |
| Random baseline | "What would we see if there were no pattern at all?" Then compare reality to that. |
| Erdős–Rényi graph | A random network with the same number of clubs and transfers. |
| Small world | Short paths like a random graph, but much more clustering. |
| Clustering | How many of a club's partners also trade with each other (triangles). |
| Louvain | Finds groups that trade mostly among themselves. |
| PageRank | You are important if important clubs are connected to you. |
| Betweenness | How often you sit on the shortest route between other clubs. |
| k-means | Puts similar clubs into the same group. |
| Silhouette score | How well separated the groups are; used to pick 4 groups. |
| Homophily | Similar clubs trade with each other more than chance predicts. |
| Edge prediction | Guess which pairs of clubs will trade next, from the past network. |
| Logistic regression | Turns the clues into a probability that two clubs trade. |
| Temporal split | Learn from the past, test on the future, so there is no cheating. |
| AUC | How often a real link is ranked above a non-link (0.5 = guessing). |
| Average precision | "Are my top guesses actually right?" Useful when real links are rare. |
