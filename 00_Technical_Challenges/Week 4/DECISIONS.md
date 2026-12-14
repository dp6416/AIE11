# Decisions

One row, one decision. Week 1 was retrieval by hand; Week 2 was the agent and its
boundary; Week 3 was the harness. This week is **retrieval as a measured choice** -
you built more than one retriever and let an eval pick between them. By Week 5 this
file explains the decisions you made across the whole bootcamp.

## The pipeline

```mermaid
flowchart LR
    Q["Member question<br/>(ask)"] --> A["Coach agent<br/>create_agent + SYSTEM_PROMPT"]
    A -->|"search_wellness(query)"| R

    subgraph R["Retriever (shipped: rerank)"]
        direction LR
        D["Dense<br/>embeddings + cosine"] --> H["Hybrid<br/>RRF fusion"]
        B["BM25<br/>exact tokens"] --> H
        H -->|"top 20 candidates"| X["Rerank<br/>bge-reranker-v2-m3"]
    end

    C[("Corpus<br/>6 .md files, chunked")] --> D
    C --> B
    X -->|"top 2 chunks"| A
    A --> ANS["Grounded answer"]

    E["Eval set<br/>eval_cases.jsonl"] --> CMP["compare: recall@k<br/>all four retrievers"]
    E --> EV["eval: recall@k +<br/>contextual relevancy (judge)"]
    R -.-> CMP
    R -.-> EV
```

## Which retriever, and why

**What I shipped**

The coach uses the **rerank** retriever: hybrid (dense + BM25 fused with RRF)
pulls 20 candidates, and a cross-encoder re-scores them. The coach gets the top 2.

**The number behind it**

On the original 9 scored cases, the eval could not separate the retrievers. All
four scored 100% recall at k=5, k=2 *and* k=1:

| Retriever | recall@1 | recall@5 | contextual relevancy (k=5) |
| --- | --- | --- | --- |
| dense | 100% | 100% | 0.32 |
| bm25 | 100% | 100% | - |
| hybrid | 100% | 100% | - |
| rerank | 100% | 100% | 0.32 |

The cases were too easy: 6 clearly separate source files, queries that reuse the
answer's own words, and a strong embedder (`cohere-embed-v4`) that already
understands acronyms like DOMS, so dense no longer misses them. The judged
relevancy tied too (0.32), because 5 slots per query force in off-topic chunks
whichever retriever fills them.

So I added 6 harder cases that avoid the answer's words or use another file's
vocabulary (DOMS / TDEE / RHR / RPE described without the acronym, "box jumps and
deadlifts but my knee hurts", "how can I tell if I'm drinking enough?"). On the
resulting 15 scored cases:

| Retriever | recall@1 | recall@5 |
| --- | --- | --- |
| dense (baseline) | 73% (11/15) | 100% |
| bm25 | 73% (11/15) | 100% |
| hybrid | 80% (12/15) | 100% |
| **rerank** | **100% (15/15)** | 100% |

Judged contextual relevancy for rerank on this set at k=1: **0.58** (see the
improvement below).

Rerank pulled ahead on the cases that need the query read *together with* the
passage: the acronym-free definitions, and the knee case, where BM25 grabs the
advanced guide because "box jumps" and "deadlifts" only appear there, while the
right answer is the beginner plan.

**What would change my mind**

At k=5 dense matches rerank on recall, and rerank costs a 2.27 GB local model plus
slower answers. If latency or memory mattered more than ranking the right chunk
first, I would ship dense at k=5. I would also switch to dense if a larger,
harder eval set showed rerank's recall@1 lead disappearing.

---

## The improvement

**What I changed:** I made the eval set harder, then compared the retrievers on
the ranking it exposed. Recall@1 on the harder set went from **73% (dense
baseline) to 100% (rerank)**. On the original set, both scored 100%.

**Why that number:** the coach answers from the chunks it is given, so getting
the right one ranked *first* matters more than having it somewhere in the top 5.

**It also moved the judged score.** Because rerank ranks the right chunk first,
I can give it fewer slots without losing recall, which cuts the off-topic padding:

| rerank | recall | contextual relevancy |
| --- | --- | --- |
| k=5 | 100% | 0.32 |
| k=1 | 100% | **0.58** |

Caveat: the k=5 score was measured on the original 9 cases, the k=1 score on all
15, and the judge runs at temperature=1, so the gap is indicative rather than
exact. Based on this, I lowered the coach's `search_wellness` tool from k=5 to
**k=2**: close to the k=1 result, with one spare slot in case rerank ever misses
the first position.

**Safety check:** I also ran the two `red_flag` cases through the coach. 2/2
escalated: chest pain and dizziness got "stop exercising, see a doctor, emergency
signs", and weeks of hopelessness got crisis lines and a referral, with no
routine wellness advice. This was checked by reading the answers, not yet with
an automated `assert_test`.
