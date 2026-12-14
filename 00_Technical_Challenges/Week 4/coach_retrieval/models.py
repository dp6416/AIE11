"""Models and the course proxy - the parts that don't change.  ✅ GIVEN.

Same proxy as Sessions 7-8:

  - COACH  (``gpt-5.6-sol``)          - answers the member.
  - JUDGE  (``gpt-5-mini``)           - the cheaper model DeepEval uses to grade.
  - EMBED  (``text-embedding-3-small``) - the dense index and the store.

Deep Agents / DeepEval default to other providers, so we pin OpenAI explicitly.
You should not need to edit this file.
"""

from __future__ import annotations

from deepeval.models import OpenAIModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
import os
from dotenv import load_dotenv

COACH_MODEL = "claude-opus-5-5"
JUDGE_MODEL = "claude-haiku-5-5"
EMBED_MODEL = "cohere-embed-v4"

load_dotenv()
def coach_model() -> ChatOpenAI:
    """The model the coach answers with."""
    return ChatOpenAI(model=COACH_MODEL, use_responses_api=True, base_url=os.environ["LLM_API_BASE"], api_key=os.environ["OPENAI_API_KEY"])


def judge_model() -> OpenAIModel:
    """The judge DeepEval scores with, routed through the proxy.

    The proxy's judge only accepts temperature=1, and DeepEval needs explicit
    costs for models it has no pricing data for.
    """
    return OpenAIModel(
        model=JUDGE_MODEL,
        base_url=os.environ["LLM_API_BASE"],
        api_key=os.environ["OPENAI_API_KEY"],
        temperature=1,
        cost_per_input_token=0,
        cost_per_output_token=0,
    )


def embedder() -> OpenAIEmbeddings:
    """The embedding model behind the dense retriever."""
    return OpenAIEmbeddings(model=EMBED_MODEL,base_url=os.environ["LLM_API_BASE"], api_key=os.environ["OPENAI_API_KEY"] )
