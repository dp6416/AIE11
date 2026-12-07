"""Pillars ①②  + the capstone assembly.  ✏️ YOURS TO WRITE.

This is Deep Agents Task 12 - the one ``create_deep_agent`` call that wires all
four pillars together into the Pocket Wellness Coach:

    ① Planning            -> TodoListMiddleware (the write_todos tool)
    ② Context management  -> the filesystem backend (given, in models.py)
                             + SummarizationMiddleware + ContextEditingMiddleware
    ③ Delegation          -> subagents (subagents.py)
    ④ Memory              -> the store's two tools (memory.py)

    ...plus skills (the shipped skills/ library) and a local guide tool + web
    search as the two grounding sources.

Two functions:

    build_middleware(worker)              -> Pillars ① and ②
    build_wellness_agent(user_id=...)     -> the whole coach

Reference: Deep Agents notebook, Task 2 (TodoListMiddleware), Task 6
(Summarization + ContextEditing), and Task 12 (the complete agent).
"""

from __future__ import annotations

from pathlib import Path

from .knowledge import make_guide_tool
from .memory import build_store, make_memory_tools
from .models import coordinator_model, make_backend, worker_model
from .subagents import build_specialists

from deepagents.middleware.summarization import SummarizationMiddleware 
from langchain.agents.middleware import ContextEditingMiddleware, ClearToolUsesEdit, TodoListMiddleware

from deepagents import create_deep_agent

from deepagents.backends import FilesystemBackend
from deepagents.middleware import SkillsMiddleware
from deepagents.backends import CompositeBackend

from langchain_tavily import TavilySearch
import os
from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file


SKILLS_DIR = str((Path(__file__).parent.parent / "skills").absolute())

SYSTEM_PROMPT = """You are the Pocket Wellness Coach - a deep agent running a \
30-Day Wellness Challenge for the user.

WORKFLOW for any non-trivial request:
1. recall_preferences to load what you already know about the user.
2. write_todos to lay out the steps, and keep it updated as you work.
3. Delegate domain work to your specialists via the task tool instead of doing
   it all yourself.
4. Follow a skill's SKILL.md when the request matches one.
5. Offload long outputs to files so the chat stays focused. The file root /
   is already the workspace - never start a path with "workspace/". Always use
   exactly these paths:
     - the 30-day plan:      /plan/30_day_plan.md
     - each daily check-in:  /checkins/day_NN.md  (two-digit day, e.g. day_03.md)
     - each weekly report:   /reports/week_N_summary.md
   Before writing, ls the folder and update an existing file instead of
   creating a duplicate. To write a weekly report, read that week's check-in
   files from /checkins/ - do not summarize from the chat.
6. remember_preference whenever the user shares a durable goal, constraint,
   injury, allergy, or preference.
7. Finish with a short summary and the list of files you wrote.

The user is Sam, who has a bad knee (no high-impact work) and a peanut allergy."""


def build_middleware(worker) -> list:
    """Return the middleware stack - Pillars ① (planning) and ② (context).

    Args:
        worker: the cheap model, used to run summarization so recaps are cheap.

    Returns:
        A list containing, at minimum:

        - a ``TodoListMiddleware()`` - Pillar ①, adds the ``write_todos`` tool so
          the coach plans the 30 days instead of improvising;
        - a ``SummarizationMiddleware(model=worker, trigger=..., keep=...)`` -
          Pillar ②, recaps old turns once history gets long;
        - (recommended) a ``ContextEditingMiddleware(edits=[ClearToolUsesEdit(
          ...)])`` - clears the heavy bodies of old tool results.

    Hint:
        A 30-day, multi-step, many-tool run is exactly what overflows a plain
        loop. Copy the stack from Deep Agents Task 6 and pick your own
        ``trigger`` / ``keep`` numbers - then justify them in DECISIONS.md.
    """
    return [TodoListMiddleware(), 
            SummarizationMiddleware(model=worker, trigger=("tokens", 20000), keep=("messages", 15), backend=make_backend()), 
            ContextEditingMiddleware(edits=[ClearToolUsesEdit(trigger=24000, keep=3, exclude_tools=["task",])])  
            ]
            




def build_wellness_agent(user_id: str = "sam"):
    """Assemble the complete Wellness Deep Agent - all four pillars in one call.

    Wire together the pieces the other modules give you and hand them to
    ``create_deep_agent``:

        - ``model``       = ``coordinator_model()``
        - ``backend``     = ``make_backend()``          (Pillar ②, given)
        - ``tools``       = the guide tool (``make_guide_tool()``), optional web
                            search, and the two memory tools
                            (``make_memory_tools(build_store(), user_id)``) - Pillar ④
        - ``subagents``   = ``build_specialists(worker_model(), tools=...)`` - Pillar ③
        - ``skills``      = ``[SKILLS_DIR]``
        - ``middleware``  = ``build_middleware(worker_model())`` - Pillars ①②
        - ``system_prompt`` = ``SYSTEM_PROMPT``

    Args:
        user_id: whose long-term memory this coach reads and writes.

    Returns:
        The compiled deep agent (call ``.invoke({"messages": [...]})`` on it).

    Hint:
        This is Deep Agents Task 12. ``from deepagents import create_deep_agent``.
        The store is NOT a ``create_deep_agent`` argument - it reaches the agent
        only through the two memory tools that close over it, so build the store
        once here and pass its tools in ``tools=``.
    """
    tavily = TavilySearch(api_key=os.environ.get("TAVILY_API_KEY", None)) #pass tavily as a tool

    skills_backend = FilesystemBackend(root_dir=SKILLS_DIR, virtual_mode=True)
    backend = CompositeBackend(default=make_backend(), routes={"/skills/": skills_backend}) #Filesystem backend for others and a backend for Skills root
    skills_mw = SkillsMiddleware(backend=backend, sources=["/skills/"])

    tools_da=[make_guide_tool(), tavily, *make_memory_tools(build_store(), user_id)] #deep agent receives guide and tavily
    tools_sa=[make_guide_tool(),  tavily] #subagent receives guide and tavily

    model = coordinator_model() #higher model orchestrating actions
    tools = tools_da #tools only for the deep agent
    subagent = build_specialists(worker_model(), tools=tools_sa) #subagents added with worker model (lower cost model) and tools only for sa and prompt
    middleware = [*build_middleware(worker_model()), skills_mw] #middleware is built with a worker model (lower cost model). Contains Middleware: ToDo, Summary and ContextEditing
    system_prompt = SYSTEM_PROMPT


    return create_deep_agent(model=model, backend=backend, tools=tools, subagents=subagent, 
                            middleware=middleware, system_prompt=system_prompt)

