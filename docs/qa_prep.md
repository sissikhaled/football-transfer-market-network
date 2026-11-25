# Q&A preparation

Short answers to the questions most likely to come up in the 5-minute Q&A, grouped by topic.
Each answer is a sentence or two you can say, followed by details to use if asked a follow-up.
Every number comes from the notebooks: see `data/processed/headline_numbers.csv` and the `rq*_*.csv` files.

---

## 1. Data and network construction

**Why only paid transfers in the main network?**
A fee is a real economic decision by both clubs, and it gives the edge a meaningful weight.
Loans and free transfers have no price: a loan return is not a "sale".
*Detail:* free and loan moves are kept in a separate unweighted "all moves" network (56,128 moves) used as a robustness check.

**Which way do the edges point, and why?**
They point the way the **player** moves (seller → buyer), as Transfermarkt records it. Money flows the other way.
So **in-strength = money spent** and **out-strength = money received**.
*Detail:* following the player makes PageRank a "prestige" score: a club is important if it receives players from other important destinations.

**Why the "at least one core-league club" filter?**
The dataset added 17 leagues only in 2024/25.
Without the filter, the last two seasons would look like the market exploded simply because more leagues are recorded (coverage bias).
Keeping a transfer only if one club is in the 14 leagues covered in every season keeps 91% of all fees and makes seasons comparable.
*Detail:* the cost is that transfers between two non-core clubs (e.g. Brazil → Saudi Arabia) are not in the data. So "outside core" clubs are only seen through their trade with core clubs.

**Why merge youth and reserve teams?**
"Barcelona B → Barcelona" is a promotion inside one club, not a trade between clubs.
Leaving it in would create fake edges and self-loop-like structure.
*Detail:* merging used verified ID overrides, then unique name matches. Ambiguous names (Inter U20 → Internacional, "Sparta") were checked by hand.

**Why normalise fees by season (fee_share)?**
Total spending quadrupled, so raw euros are not comparable across seasons.
Shares tell you how the money is distributed, independent of how much there is. Raw euros are kept for headline numbers.

**How reliable are Transfermarkt fees?**
They are reported or estimated fees, without add-ons, and some deals are undisclosed (recorded as no fee).
That is a limitation. But the main results are about structure and relative shares, which are robust to moderate noise in individual fees.

---

## 2. RQ1: structure and change

**What does "small world" mean here, and is the network one?**
Small world = short paths like a random graph (L ≈ L_rand) **and** much higher clustering (C ≫ C_rand) (Watts–Strogatz).
Paths are as short as in an Erdős–Rényi graph with the same n and m (L/L_rand 0.9–0.98).
Clustering is 1.3–4.6× random (σ = 1.4–5.2), but in absolute terms it is tiny (C ≈ 0.01–0.03). So it is only a **weak** small world.
*Why low clustering?* Directed buyer–seller trade is close to bipartite: sellers sell to buyers, and buyers rarely sell back to the same partners (reciprocity 2–5%).

**Why compare to Erdős–Rényi and not something else?**
ER G(n, m) is the textbook baseline: what you'd see if edges were placed at random with the same density.
For modularity I used the stricter **configuration model**, which keeps every club's degree, because degree heterogeneity alone creates apparent communities.

**Is it a power law / scale-free network?**
No. The tails are heavy, but a **log-normal** fits significantly better than a power law (Vuong likelihood-ratio test, R < 0, p < 0.01).
Following Clauset–Shalizi–Newman: fit x_min and α by maximum likelihood, then compare against alternatives. Never judge a straight line on a log-log plot.
*Interpretation:* log-normals come from multiplicative growth (revenue × success × previous spending). Preferential attachment would predict a power law.

**The Gini of spending rises, so isn't the market more concentrated?**
Gini rises partly because more small clubs enter the network each season (360 → 661 clubs), and Gini is sensitive to the number of small values.
The size-robust measures (top-10 share 40% → 27%, falling HHI) show money **spreading** over more clubs.
The concentration is at league level: the Premier League keeps ~35% of spending, and all 20 PL clubs spent > €50m in 2025/26 (7 in 2015/16).

**Modularity falls over time. Doesn't that mean communities dissolve?**
Mostly a size artefact. Modularity depends on network size and density (Guimerà et al. 2004: even random graphs have high Q).
When seasons are compared on subsamples of equal size, the drop disappears. And observed Q is only slightly above the configuration-model null.

**What does "weighted modularity below the null" mean?**
With fees as weights, observed Q is *lower* than when the same fees are placed at random on the same edges.
So the big fees run **between** communities, not inside them: expensive transfers are disproportionately cross-community (cross-border).
This matches RQ3 (homophily is weaker by fee than by count).

**Reciprocity is 2–5%. Isn't that just because of paid-only edges?**
Partly. In the all-moves network (with loans) reciprocity is about 50%, because loans go out and come back.
For paid transfers, low reciprocity is the real finding: money flows in one direction along a hierarchy.

---

## 3. RQ2: roles

**Why these six features?**
Each captures a different aspect of position:
- **volume:** size
- **balance:** buyer vs seller
- **PageRank:** prestige
- **HITS hub:** supplier of strong buyers
- **betweenness:** stepping stone
- **participation coefficient:** spread across communities, i.e. bridge

HITS authority was left out because it is almost identical to spending.

**Why unweighted betweenness? Didn't you plan 1/fee distances?**
Yes, I tested weighted betweenness with distance = 1/fee. Big fees become "short" edges, so almost every shortest path runs through the richest buyers.
That measure just duplicated spending. Money is already in volume and PageRank.
Unweighted directed betweenness measures the structural stepping-stone position (A → X → C), which is what brokerage means.

**Why k-means and why k = 4?**
k-means on standardised features is simple and interpretable: centroids give each role a profile.
k was chosen by the highest silhouette (0.28 at k = 4). The partition is stable: ARI ≈ 0.94 across random seeds, ≈ 0.92 on 80% subsamples.
*Limitation:* a silhouette of 0.28 means the roles overlap. They are a useful simplification of a continuum, not sharp types.

**How were the roles named?**
From the standardised centroids, with rules written after inspecting them:
- highest volume → Core hub
- most buyer-heavy of the rest → Pure buyer
- lowest PageRank of the rest → Talent exporter
- the remaining cluster → Mid-market trader

**Why are Al-Hilal and Al-Ittihad "Core hubs", not "Pure buyers"?**
In the recent era their volume and PageRank are as high as top European clubs, so volume dominates. Smaller Saudi clubs (Al-Qadsiah, NEOM) are Pure buyers.
In the COVID era Al-Hilal was a Pure buyer, an example of the "invest first, then trade" transition.

**What's the link to weak ties?**
Granovetter: bridges between groups carry novel information and opportunities.
Here, brokers have high participation (trade spread across Louvain communities) and high betweenness. They are developing clubs (Benfica, Feyenoord, Shakhtar), not the richest ones.
Clubs in the top 10% by betweenness have higher participation than other active clubs (Mann–Whitney p = 5·10⁻⁷).

**How strong is the role–tier link?**
χ² test p < 0.001, Cramér's V = 0.37 (moderate to strong).
74% of Core hubs are Big-5 clubs and 49% of Talent exporters are outside core. But 20% of Core hubs come from other European leagues, so role is not just tier.

---

## 4. RQ3: drivers

**How does the homophily null model work?**
Within each season the buying side of every transfer is randomly permuted ("stub matching").
Each club keeps its number of purchases and sales, and fees stay on their transfers; only who-buys-from-whom is random.
200 permutations give the expected within-country share (7.3%) to compare with the observed one (34.7%).

**What is the assortativity coefficient?**
Newman's r = (Tr e − ‖e²‖) / (1 − ‖e²‖), from the mixing matrix e.
r = 1 if all trade is within groups, 0 if mixing is random given group sizes. Country r = 0.30 by count, 0.21 by fee.

**Why is the edge-prediction split temporal?**
A random split would leak future structure into the features (e.g. a common neighbour formed later).
Training: features from 2015–19 → labels in 2019–22. Testing: features from 2015–22 → labels in 2022–26.
That is the honest question: can the past predict the next era?

**Why report average precision and not only AUC?**
Only 0.37% of candidate pairs trade. With rare positives, AUC can look high while the top predictions are mostly wrong.
Average precision and precision@k measure whether the top-ranked pairs are right. AP 0.10 is 27× the base rate, and 26% of the top-1,000 pairs traded.

**You sampled 20 negatives per positive for training. Doesn't that bias results?**
Case-control sampling changes the model's intercept (predicted probabilities), not the ranking of pairs.
Evaluation is on **all** 1.19M test pairs at the true base rate, so AUC and AP are unaffected.

**Isn't the model just predicting repeat deals?**
No. 82.5% of the test-window links are between clubs that never traded before, and AUC on those new pairs alone is 0.89.

**Why does the ablation disagree with "proximity is best"?**
They answer different questions:
- **"Alone":** how much a feature group predicts by itself (total association). Proximity is best (AP 0.072), then size (0.061).
- **"Drop":** how much is lost when the group is removed (unique contribution). Homophily is largest (−20% AP).

Proximity and size overlap (big clubs have many partners), so each can replace the other. Same-country preference cannot be replaced by anything else.

**Why not just read the logistic regression coefficients?**
The features are correlated (e.g. common neighbours, Adamic–Adar and preferential attachment), so individual coefficients are unstable and can even flip sign.
Group ablation and permutation importance measure contribution in terms of predictive performance, which is robust to that.

**Which link-prediction heuristics relate to course theory?**
- **Common neighbours / Jaccard / Adamic–Adar:** triadic closure (friends of friends become friends). Adamic–Adar down-weights hub neighbours.
- **Preferential attachment** (out-degree × in-degree): rich-get-richer (Barabási–Albert).

**Does prestige drive transfers?**
Money does flow upward: 55% of transfers and 63% of fees go to a club with higher PageRank.
But the prestige gap adds nothing to prediction once size and proximity are known. Big clubs buy from both bigger and smaller clubs, so the gap's direction does not tell you *whether* two clubs trade.

**Is this causal?**
No. Edge prediction shows which features are associated with future links.
Mechanisms (scouting and agent networks behind proximity, budgets behind size, language, work permits and regulation behind homophily) are plausible interpretations, not tested causes.

---

## 5. General

**What would you do with more time?**
- Node embeddings (node2vec) or spectral clustering as alternative role detection.
- Cascade models: does a record sale trigger a chain of purchases?
- An agent layer (a bipartite club–agent network).
- Linking fees to club finances.

**What was the biggest methodological lesson?**
Network measures depend on size. Two apparent trends (rising Gini, falling modularity) were artefacts of the network growing from 360 to 661 clubs.
Null models and equal-size subsampling were essential before interpreting any trend.

**How do you know the results aren't driven by the cleaning choices?**
The RQ1 structure metrics were recomputed on the all-moves network (notebook 03). The qualitative picture holds; the differences (reciprocity ≈ 50%, clustering 12–22× random) come from loan relationships. Roles and drivers were computed on paid transfers only.
The coverage filter keeps 91% of fees. Youth merges were validated by checking where each merged team's players moved next (`docs/data_quality.md`).
