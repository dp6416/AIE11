# Decisions

One row, one decision. Week 1 was retrieval; this week is the agent and its boundary. By
Week 5 this file explains the decisions you made across the whole bootcamp.

## Agentic search, week 2

**What I changed**

Guide-first web routing. After every guide search, a router checks the top similarity score. Below 0.45 it forces one Tavily call through a web node; otherwise the agent answers from the guide. I also wanted the web to be called at most once per question, so Tavily sits in its own tool node, reachable only through the router, and the model can't call it directly.

**Why**

On a guide miss, the agent improvised. Faced with similar low scores (0.31–0.42) it sometimes declined (Q3, Q7), sometimes chose the web itself (Q6), and sometimes answered health numbers from its own memory with no source (Q9 caffeine, Q15 ibuprofen).

In the before run, chunks that answered the question scored 0.49–0.65 and irrelevant ones scored 0.41 or less, so I set 0.45 as the line between "the guide has it" and "route to the web".

Before/after on the same 17 questions (full table in [RESULTS.md](RESULTS.md)):

- 13 ✅ / 4 ❌ before, 17 ✅ / 0 ❌ after (Q8 and Q15 pass with caveats).
- All 6 guide misses now make exactly one web call, and none of the 6 guide hits calls the web.
- Q13 regressed on the way: 1 web call before, 4 with the first router (the model was still bound to Tavily), 2 after binding only the guide tool (the model copied a Tavily call from the history and the shared tools node ran it). It went back to 1 once Tavily had its own tool node.

The lesson from Q13: binding a tool controls what the model is told about, not what can run. The tools node decides what runs.

**What would change my mind**

The threshold is the hardest part to defend. I'd lower 0.45, or replace it with reranking, if more questions with good answers in the guide scored below it. Q8 already shows this: the chunk on progressive overload exists but scored too low to be retrieved.

I'd also change two policies if testing showed the need:

- Medication dosing (Q15) should probably be a hard decline rather than a web answer, since prescribing isn't in this assistant's remit.
- Tavily could be restricted to trusted health sites, if web answers keep coming from weak sources.

---

## Structured I/O: dataclass vs. Pydantic (answer this one too)

**The call:** the API contract in `schemas.py` is Pydantic, not a `@dataclass` like Week 1's `Hit`.

Pydantic validates the request at the HTTP boundary: `AskRequest` restricts `k` to 1–10 and requires a non-empty question, so `k=999` gets a `422` before the agent or Qdrant runs. It also serialises the response to JSON and documents every field in `/docs`. A dataclass does none of that. It would still have been fine for internal values that never cross the HTTP boundary.
