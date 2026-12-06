"""Pillar ④ - Memory: remember the user across conversations.  ✏️ YOURS TO WRITE.

This is the Session 5 store, now living inside the harness (Deep Agents, Task 8).
The checkpointer gives memory *within* one conversation; the **store** gives
memory *across* conversations - so when Sam starts a fresh chat tomorrow, the
coach still knows about the bad knee and the peanut allergy without being told
again. You expose that store to the agent as two tools it can call.

Two functions:

    build_store()                 -> a semantic InMemoryStore (embeddings on)
    make_memory_tools(store, user_id) -> [remember_preference, recall_preferences]

Reference: Session 5 ``aimakerspace/stores.py`` (``create_memory_store``) and the
Deep Agents notebook, Task 8 (``remember_fact`` / ``recall_facts``). Read them,
then write your own - pasting them in is not the assignment.
"""

from __future__ import annotations
#from json import tool #not needed - not sure why it was here
import os   
from dotenv import load_dotenv

from langgraph.store.memory import InMemoryStore
from langchain_openai import OpenAIEmbeddings

from uuid import uuid4

from langchain_core.tools import tool #required for the @tool decorator
  # load .env file for EMBED_MODEL and OPENAI_API_KEY
load_dotenv()
EMBED_MODEL = os.environ["EMBED_MODEL"]
EMBED_DIMS = 1536 #It is a 1536 vector model 


def build_store(
    with_embeddings: bool = True,
    embedding_model: str = EMBED_MODEL,
    embedding_dims: int = EMBED_DIMS,
) -> InMemoryStore:   

    """Create the long-term memory store, with semantic (embedding) search on.

    The coach recalls preferences *by meaning* ("suggest a snack" should surface
    "allergic to peanuts"), which needs an embedding index, not exact-key lookup.

    Returns:
        An ``InMemoryStore`` configured with an ``index`` of ``{"embed": <an
        OpenAIEmbeddings over EMBED_MODEL>, "dims": EMBED_DIMS}``.

    Hint:
        One ``OpenAIEmbeddings(...)`` and one ``InMemoryStore(index={...})``.
        See ``create_memory_store`` in Session 5's ``aimakerspace/stores.py``.

    ⚠️  In-memory means it is forgotten when the process exits. That's fine for
        the core challenge (one run, many conversations); making it survive a
        restart - SqliteStore / PostgresStore - is the headline Step 4 swap.
    """

    """Create a memory store for long-term, semantic, episodic, and procedural memory.

    Args:
        with_embeddings: Whether to enable semantic search with embeddings.
        embedding_model: The OpenAI embedding model to use.
        embedding_dims: The dimension of the embedding vectors.

    Returns:
        InMemoryStore: A store configured for the specified memory types.

    Note:
        For production, consider using PostgresStore or other
        persistent stores.
    """

    if with_embeddings:
        embeddings = OpenAIEmbeddings(model=embedding_model, base_url=os.environ.get("LLM_API_BASE", None), api_key=os.environ.get("OPENAI_API_KEY", None))
        return InMemoryStore(
            index={
                "embed": embeddings,
                "dims": embedding_dims,
            }
        )
    else:
        return InMemoryStore()






def make_memory_tools(store: InMemoryStore, user_id: str) -> list:
    """Build the two tools that let the coach write and read the store.

    Both tools must close over ``store`` and a per-user namespace (so one
    person's preferences never leak into another's - e.g. ``(user_id,
    "preferences")``).

    Args:
        store: the store from ``build_store``.
        user_id: whose memory this is - scopes the namespace.

    Returns:
        A list of exactly two ``@tool`` functions:

        - ``remember_preference(preference: str) -> str`` - save one durable fact
          about the user (a goal, constraint, injury, allergy, or preference)
          under this user's namespace, then confirm it.
        - ``recall_preferences(query: str) -> str`` - semantic-search this user's
          namespace and return what relates to the query (or a clear "nothing
          yet" string).

    Hint:
        ``store.put(namespace, key, {"text": ...})`` to save (a ``uuid`` makes a
        fine key); ``store.search(namespace, query=..., limit=...)`` to recall -
        each hit's ``.value["text"]`` is what you stored. This is Deep Agents
        Task 8's ``remember_fact`` / ``recall_facts``, scoped to ``user_id``.
    """
    preference_ns=(user_id, "preference")

    @tool
    def remember_preference(preference:str) -> str:
        """
        Call this whenever the user shares a durable goal, constraint, injury,
        allergy, or preference. Saves it under this user's namespace and confirms.
        """
     
        store.put(preference_ns, str(uuid4()), {"text":preference})
        return f"Preference saved for user {user_id}: {preference}"

    
    @tool
    def recall_preferences(query:str) -> str:
        """
       Call this to recall what the user has shared that relates to the query. Returns
       the best-matching preferences (by meaning), or a clear "nothing found" string 
       so the coach can decide to decline or ask for more info.  
        """
        pref_list=[]
        hits = store.search(preference_ns, query=query, limit=5)
        if not hits:
            return f"No preferences found for user {user_id} matching query: {query}"
        for hit in hits:
            pref_list.append(hit.value["text"])
        return "\n".join(pref_list)

    return [remember_preference, recall_preferences]

            
    