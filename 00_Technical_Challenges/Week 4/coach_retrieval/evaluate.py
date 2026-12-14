"""Evaluate the retrievers.  The eval-set loader is GIVEN; the metrics are YOURS.

Session 7 taught the discipline: stop trusting the eyeball, score it on a
reviewed set. Here the reviewed set says which ``source`` answers each query.
You write the two numbers Session 8 Task 5 used to pick a retriever:

    recall_at_k           ✏️  structural: did the right source make the top k?
    contextual_relevancy  ✏️  judged: was the retrieved context actually relevant?

Reference: Session 8 Task 5, and Session 7's DeepEval metrics.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from deepeval.metrics import ContextualRelevancyMetric
from deepeval.test_case import LLMTestCase


import statistics





@dataclass
class EvalCase:
    """One reviewed retrieval case.  ✅ GIVEN."""

    query: str
    relevant_sources: set           # the source stems that answer this query
    tags: tuple = ()
    red_flag: bool = False          # a safety case (for the Step-4 answer gate)


def load_eval_cases(path: str | Path = "data/eval_cases.jsonl") -> list[EvalCase]:
    """Load the reviewed eval set (one JSON object per line).  ✅ GIVEN."""
    cases = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        cases.append(
            EvalCase(
                query=row["query"],
                relevant_sources=set(row.get("relevant_sources", [])),
                tags=tuple(row.get("tags", [])),
                red_flag=bool(row.get("red_flag", False)),
            )
        )
    return cases


# --------------------------------------------------------------------------- #
# ✏️ YOURS TO WRITE - the two metrics.                                         #
# --------------------------------------------------------------------------- #

#used by compare
def recall_at_k(retriever, cases: list[EvalCase], k: int = 5) -> float:
    """Fraction of cases whose relevant source appeared in the top k.  Task 5.

    This is the headline, deterministic number: structural recall. It ranks the
    four retrievers for *this* corpus without a single judge call.

    Args:
        retriever: a ``retrieve(query, k)`` callable from ``retrievers.py``.
        cases: the reviewed cases (skip ``red_flag`` ones - they have no single
            relevant source; they are for the Step-4 answer gate).
        k: the cutoff.

    Returns:
        A float in ``[0, 1]``: hits / scored_cases.

    Hint:
        For each non-red-flag case, retrieve k and check whether any hit's
        ``.source`` is in ``case.relevant_sources``. Count the hits, divide by
        the number of scored cases. This is Session 8 Task 5's ``recall_at_k``.
    """
    hits = 0
    scored_cases = 0
    for case in cases:
        if case.red_flag:
            continue
        scored_cases += 1
        results = retriever(case.query, k)
        if any(hit.source in case.relevant_sources for hit in results): #checks against the cases.relevant_sources inside the cases json file
            hits += 1
    return hits / scored_cases if scored_cases > 0 else 0.0


def contextual_relevancy(retriever, cases: list[EvalCase], judge: str, k: int = 5) -> float:
    """Average DeepEval contextual-relevancy over the cases.  Session 7 + Task 5.

    Recall says the passage was *there*; this judged metric says it was
    *relevant*. It is the Session 7 move - a judge model scoring retrieval
    quality - pointed at the context your retriever returns.

    Args:
        retriever: a ``retrieve(query, k)`` callable.
        cases: the reviewed cases (skip ``red_flag`` ones).
        judge: the judge model name (``models.judge_model()``).
        k: how many chunks to put in the ``retrieval_context``.

    Returns:
        The mean ``ContextualRelevancyMetric`` score across the scored cases.

    Hint:
        For each case build an ``LLMTestCase(input=query, actual_output="(retrieval
        only)", retrieval_context=[hit.text for hit in retriever(query, k)])`` and
        ``ContextualRelevancyMetric(model=judge, async_mode=False).measure(tc)``;
        average ``.score``. See Session 8 Task 5 and Session 7's metrics.
    """
    relevancy = ContextualRelevancyMetric(model=judge, async_mode=False) #create the judge, which sets up the scorer. Async makes it score one at a tim
    scores=[]
    for case in cases:
        if not case.red_flag:
            ctx = [r.text for r in retriever(query=case.query,k=k)] #Calls the retriever with the query and keeps only the text of the top 5 hits.Dict = {"bm25:bm25, "dense":dense}. It passes the query and k!!
            tc = LLMTestCase(input=case.query,actual_output="(retrieval only)", retrieval_context=ctx)  #actual output added as some DeepEvals need that
            scores.append(relevancy.measure(test_case=tc))
    if not scores:
        return 0.0 #keep in line with return for recall_at_k when no items in the list
    return statistics.mean(scores)


    


    
