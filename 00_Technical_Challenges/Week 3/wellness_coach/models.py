"""Models and the sandboxed workspace - the parts that don't change.  ✅ GIVEN.

Same course proxy as Sessions 3–6:

  - COORDINATOR (``gpt-5.6-sol``)  - max capability; plans and delegates.
  - WORKER      (``gpt-5.4-mini``) - cheaper; staffs subagents and summarization.

Deep Agents defaults to Anthropic models, so we pass ``ChatOpenAI`` instances
explicitly (coordinator AND workers) to keep every call on the OpenAI proxy via
the Responses API. You should not need to edit this file.
"""

from __future__ import annotations

from pathlib import Path
import os #I imported this
from deepagents.backends import FilesystemBackend
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file

COORDINATOR_MODEL = os.environ["LLM_MODEL"]
WORKER_MODEL = os.environ["LLM_MODEL"] #Please note, thatI have to use the same model for both coordinator and worker because the course proxy only provides one model, so I set both to the same environment variable. In a real-world scenario, you might want to use different models for coordinator and worker based on their capabilities and cost considerations.


def coordinator_model() -> ChatOpenAI:
    """The max-capability model that reasons, plans, and delegates."""
    return ChatOpenAI(model=COORDINATOR_MODEL, use_responses_api=True,  base_url=os.environ["LLM_API_BASE"], api_key=os.environ["OPENAI_API_KEY"]) #use_responses_api=True ensures that the model uses the Responses API for all calls, which is necessary for the course proxy to function correctly. This allows the coordinator model to handle complex reasoning and planning tasks effectively.


def worker_model() -> ChatOpenAI:
    """The cheaper model for subagents and summarization (high-volume steps)."""
    return ChatOpenAI(model=WORKER_MODEL, use_responses_api=True, base_url=os.environ["LLM_API_BASE"], api_key=os.environ["OPENAI_API_KEY"])


def make_backend(workspace: str | Path = "workspace") -> FilesystemBackend:
    """A sandboxed filesystem the agent's file tools are confined to.

    ``virtual_mode=True`` restricts every ``ls`` / ``read_file`` / ``write_file``
    call to this folder, so the agent can never touch anything outside it. This
    is Pillar ② (context management): long outputs - the 30-day plan, each daily
    check-in, the weekly report - live on disk instead of clogging the window.
    """
    root = Path(workspace)
    root.mkdir(exist_ok=True)
    return FilesystemBackend(root_dir=str(root.absolute()), virtual_mode=True) 

#virtual mode briefly is a feature of the FilesystemBackend that restricts all file operations (like listing, reading, and writing files) to the specified root directory. This ensures that the agent cannot access or modify any files outside of this designated workspace, providing a secure and isolated environment for the agent's operations.
#for skills, a virtual_mode=true means that the agent can only access files within the skills directory and cannot access any files outside of it. 
# This is important for security and privacy reasons, as it prevents the agent from accessing sensitive or unrelated files on the host system. 
# It also ensures that the agent's behavior is predictable and consistent, as it can only interact with the files that are explicitly provided to it in the skills directory.