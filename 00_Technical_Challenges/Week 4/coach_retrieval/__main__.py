"""`python -m coach_retrieval` - the terminal front door.  ✅ GIVEN.

Three subcommands:

    # answer a question through the coach, using one retriever
    uv run python -m coach_retrieval ask "how do I sleep better?" --retriever rerank

    # score one retriever on the reviewed eval set
    uv run python -m coach_retrieval eval --retriever hybrid --k 5

    # the deliverable: recall@k for all four retrievers, side by side
    uv run python -m coach_retrieval compare --k 5

This file is plumbing - it loads your key, builds the retriever(s) you implement,
and runs the piece you asked for. It implements no retriever and no metric; when
a stub is still unwritten, it tells you which file to open.
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv


from .corpus import load_corpus
from .models import coach_model, embedder, judge_model
from .retrievers import (
    build_bm25_retriever,
    build_dense_retriever,
    build_hybrid_retriever,
    build_rerank_retriever,
    load_reranker,
)

from langchain.agents import create_agent


RETRIEVER_NAMES = ["dense", "bm25", "hybrid", "rerank"]


def _build_retrievers(names: list[str]) -> dict:
    """Build only the retrievers asked for (reranker load is slow, so skip it unless needed)."""
    corpus = load_corpus()
    dense = build_dense_retriever(corpus, embedder()) #dense built
    built = {"dense": dense}
    if {"bm25", "hybrid", "rerank"} & set(names): #{"bm25", "hybrid", "rerank"} & {"rerank"}   # → {"rerank"}  not empty, True: build BM25
        bm25 = build_bm25_retriever(corpus)
        built["bm25"] = bm25
    if {"hybrid", "rerank"} & set(names):
        built["hybrid"] = build_hybrid_retriever(dense, built["bm25"]) #build hybrid using bm25 results so still hybrid in dictionary
    if "rerank" in names:
        built["rerank"] = build_rerank_retriever(built["hybrid"], load_reranker()) #keep building as cmd_compare used all
    return built #(variable) built: dict[str, Retriever]

    #dense
    #bm25
    #hybrid = dense , #bm25
    #rerank = hybrid

#Uses coach model to check 
def cmd_ask(args) -> None:
    from .agent import build_coach

    retriever = _build_retrievers([args.retriever])[args.retriever] #creates a dictionary. first we build the retriever using arguments from cli
    coach = build_coach(retriever)
    result = coach.invoke({"messages": [{"role": "user", "content": args.message}]})
    print(result["messages"][-1].content)

#Uses judge model to evaluate the retriever 
def cmd_eval(args) -> None:
    from .evaluate import contextual_relevancy, load_eval_cases, recall_at_k

    cases = load_eval_cases()
    retriever = _build_retrievers([args.retriever])[args.retriever] #choose from list of retrievers on which to evaluate - only 1. Actually runs the retreiever
    r = recall_at_k(retriever, cases, k=args.k) #The used retriever's chunk sources evaluated against the correct sources in the eval json, and scored. 
    print(f"{args.retriever:>7}  recall@{args.k}: {r:.0%}") #%scored against correct sources
    if not args.no_judge:
        rel = contextual_relevancy(retriever, cases, judge_model(), k=args.k) #this now checks whether the retriever sources are relevant using judge model and only for k chunks
        print(f"{args.retriever:>7}  contextual relevancy: {rel:.2f}")

#Compares souces' names against those from the retriever
def cmd_compare(args) -> None:
    from .evaluate import load_eval_cases, recall_at_k

    cases = load_eval_cases()
    built = _build_retrievers(RETRIEVER_NAMES) #only building the dictionary
    print(f"recall@{args.k} on {len(cases)} reviewed cases:\n")
    for name in RETRIEVER_NAMES:
        print(f"  {name:>7}  {recall_at_k(built[name], cases, k=args.k):.0%}")
    print("\n(which retriever does this corpus want? that is your Build/improve answer.)")


def main() -> None:
    parser = argparse.ArgumentParser(prog="coach_retrieval")
    sub = parser.add_subparsers(dest="cmd", required=True)

#p_ask  ask --message Some Message
    p_ask = sub.add_parser("ask", help="answer a question through the coach")
    p_ask.add_argument("message")
    p_ask.add_argument("--retriever", choices=RETRIEVER_NAMES, default="rerank")
    p_ask.set_defaults(func=cmd_ask)

    p_eval = sub.add_parser("eval", help="score one retriever on the eval set")
    p_eval.add_argument("--retriever", choices=RETRIEVER_NAMES, default="hybrid")
    p_eval.add_argument("--k", type=int, default=5)
    p_eval.add_argument("--no-judge", action="store_true", help="recall only, skip the judge calls")
    p_eval.set_defaults(func=cmd_eval)

    p_cmp = sub.add_parser("compare", help="recall@k for all four retrievers") 
    p_cmp.add_argument("--k", type=int, default=5)
    p_cmp.set_defaults(func=cmd_compare)

    args = parser.parse_args()

    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("No OPENAI_API_KEY found. Copy .env.example to .env in THIS folder and add your key.")

    try:
        args.func(args) #set_defaults will trigger the functions above with releavt arguments
    except NotImplementedError as e:
        sys.exit(f"\nA piece is still unimplemented:\n  {e}\n\nFill in the stubs, then run again. See the README.")


if __name__ == "__main__":
    main()
