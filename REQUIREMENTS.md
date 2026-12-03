# Course Requirements — Social and Technological Networks

Reference copy of the project requirements, kept verbatim so every decision in this repo can be checked against them.

---

## Presentation

I am required to present the project in an approximately 10-minute presentation (supported with slides), outlining its objectives, theoretical background, methodology, and main results.

The presentation will be followed by a brief (up to 5 minutes) discussion with questions about the project and its theoretical background. I am expected to explain my methodological choices, clarify aspects of the implementation, and demonstrate my understanding of the underlying theoretical concepts.

## Project

The project should be driven by one or more research questions that I aim to answer using the theoretical and practical knowledge acquired during the course. The goal is not simply to apply network metrics or analytical methods, but to use them to investigate a meaningful problem, interpret the results, and draw well-supported conclusions.

Domain knowledge is useful because it provides the context needed to identify meaningful questions, understand what the network represents, and interpret the results. It also helps assess whether the findings are plausible, relevant, or surprising in the context of the chosen domain.

## Data

Examples of network datasets and links to network dataset collections are available on the following link: https://elearning.unideb.hu/mod/page/view.php?id=509162

These resources are intended as starting points rather than a restrictive list. Students are free to use any suitable network dataset or other datasets from which a network can be constructed. For example, a network may be constructed from datasets containing social interactions, collaborations, transactions, or other relationships between entities.

---

## How this project meets the requirements

| Requirement | How it is addressed | Where |
|---|---|---|
| ~10-minute presentation with slides | 8-slide `.pptx`, one slide per chapter (cover, idea, network, RQ1, RQ2, RQ2 after COVID, RQ3, close), built around one picture (the transfer ladder); each slide plays its parts click by click and speaker notes timed to ~10 min | `slides/transfer_network.pptx`, built by `slides/build_slides.py` |
| Objectives | Three research questions (RQ1–RQ3, see README) | `README.md`, slide 2 |
| Theoretical background | Directed weighted graphs, Erdős–Rényi random graphs and small world, community detection (Louvain), ranking (PageRank), betweenness & weak ties, homophily, edge prediction | each idea is explained where it is used: PageRank and the Erdős–Rényi random network (slide 4), betweenness (slides 5–6), homophily and the 200 shuffles (slide 7); the rest in `docs/qa_prep.md` |
| Methodology | Network construction and the whole network drawn (slide 3), random-baseline comparisons (slides 4 and 7); documented per phase in notebooks and `src/transfer_network/` | slides 3, 4, 7, `notebooks/` |
| Main results | RQ1 who sits where and who profits, RQ2 middlemen and the resale business (Dortmund, after COVID), RQ3 drivers; conclusions | slides 4–8 |
| Q&A: explain choices & implementation | Q&A crib sheet covering every methodological choice | `docs/qa_prep.md` |
| Research-question driven, not just metrics | Each metric is tied to a specific RQ and interpreted | notebooks 03–05 |
| Domain knowledge / plausibility | Sanity checks against well-known transfers and market events (COVID, recent spending surges) | notebooks 02–03 |
| Data: network built from transaction data | Club-to-club transfers (Transfermarkt via dcaribou dataset) as directed, fee-weighted edges | `data/`, notebook 01–02 |

## Course topics available to draw on

Graph theory · Probability · Cascades · Influence maximization · Strong and weak ties, betweenness, homophily · Erdős–Rényi random graphs · Web graphs and ranking pages · Distances, metrics and network constructions · Community detection and clustering · Spectral graph theory · Network embedding · Graph kernels and kernel methods · Power law networks · Small world networks · Classification · Epidemics and gossip · Edge prediction · Miscellaneous topics.
