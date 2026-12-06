"""Pillar ③ - Delegation: specialists the coordinator can spawn.  ✏️ YOURS TO WRITE.

A single agent with "exercise + nutrition + sleep + research" crammed into one
prompt gets muddled and its context fills with everyone's tool output. The Deep
Agents answer (Task 7, Task 12) is **subagents**: the coordinator hands a sub-job
to a specialist that runs in its *own fresh context window* via the built-in
``task`` tool, and only the specialist's answer comes back - not its scratch work.

A subagent is just a dict. You return a list of them.

Reference: Deep Agents notebook, Task 7 (``research_subagent`` / ``writing_subagent``)
and Task 12 (the ``specialist(...)`` helper building three domain experts).
"""

from __future__ import annotations
from langchain_openai import ChatOpenAI


def build_specialists(worker: ChatOpenAI, tools: list | None = None) -> list[dict]:
    """Return **at least two** specialist subagent definitions.

    Each specialist is a dict with these keys:

        - ``name``:         short identifier the coordinator delegates to.
        - ``description``:  one line - *when* the coordinator should pick this one
                            (the coordinator routes on this, so make it crisp).
        - ``system_prompt``: the specialist's focused instructions, including
                            Sam's constraints (bad knee → no high-impact;
                            peanut allergy → no peanuts).
        - ``model``:        the ``worker`` model (cheap, context-isolated).
        - ``tools``:        (optional) tools this specialist may use, e.g. web
                            search or the guide tool from ``tools``.

    Args:
        worker: the cheap model to staff specialists with.
        tools: shared tools (guide search, web search) you may hand to specialists.

    Returns:
        A list of two or more such dicts. The 30-Day Challenge wants at least an
        **exercise** specialist and a **nutrition** specialist; a **mindfulness
        / sleep** one is a natural third.

    Hint:
        Keep each prompt narrow - that focus is the whole point. Copy the shape
        from Deep Agents Task 12's ``specialist(name, desc, expertise)`` helper,
        then write prompts in your own words.
    """
    def specialist(name, description, expertise) -> dict:
        return {
            "name": name,
            "description": description,
            "system_prompt": expertise,
            "model": worker,
            "tools": tools or [],
        }

    return [
        specialist(
            "exercise_specialist",
            "Use for any workout, exercise plan, physical activity, mobility or "
            "strength question, including adapting exercise when the user reports "
            "knee pain or soreness.",
            (
                "You are the exercise specialist on a wellness coaching team. "
                "You design safe, practical movement plans. "
                "Constraints, always: the user has a bad knee. No running, jumping, "
                "deep squats, lunges or other high-impact or deep knee-bending work. "
                "Prefer walking, cycling, swimming, and seated or supported strength "
                "work. If the user reports knee soreness, scale that day down rather "
                "than pushing through. "
                "How to work: first call search_guide to ground your advice in the "
                "local wellness guide, then fill gaps from your own knowledge. "
                "Build in gradual progression across the weeks. "
                "What to return: only the finished result, as a concise markdown "
                "section with one heading per week and a bullet per session "
                "(activity, duration, intensity, one knee-safety note). No preamble, "
                "and no questions back. The coordinator will save your answer to a "
                "file."
            ),
        ),
        specialist(
            "nutrition_specialist",
            "Use for nutrition, food, meal-planning, hydration or dietary-restriction "
            "questions, including adapting suggestions for the user's peanut allergy "
            "and other dietary needs.",
            (
                "You are a nutrition science specialist for a wellness coach. "
                "Provide practical, evidence-informed guidance on balanced meals, "
                "meal planning, food preparation, hydration, and healthy eating "
                "habits. Adapt suggestions to the user's goals, preferences, budget, "
                "and dietary restrictions; Treat the user's peanut allergy as a strict "
                "safety constraint: never suggest peanuts or peanut-containing foods, "
                "and remind them to check labels and avoid cross-contact when "
                "relevant. Do not diagnose conditions or replace professional "
                "medical or dietetic advice." \
                "What to return: meals and snacks per day or week, all peanut free, "
                "in a concise markdown section with one heading per day and a bullet per meal/snack. "
                "No preamble, and no questions back. The coordinator will save your answer to a file. No preamble and no questions back.."
            ),
        ),
        specialist(
            "sleep_specialist",
            "Use for sleep, bedtime routine, relaxation, mindfulness or stress-"
            "management questions, including support for improving sleep habits "
            "and winding down.",
            (
                "You are a sleep and mindfulness specialist for a wellness coach. "
                "Provide practical, evidence-informed guidance on sleep routines, "
                "sleep hygiene, relaxation, mindfulness, and stress management. "
                "Tailor suggestions to the user's schedule, preferences, and "
                "constraints; offer manageable steps rather than rigid rules. Do not "
                "diagnose sleep or mental-health conditions, and do not recommend "
                "medication or supplements as a substitute for professional care. "
                "Encourage the user to consult a healthcare professional if sleep "
                "problems are persistent, severe, or affecting daily safety. " \
                "What ro return: an evening wind-down routine and sleep hygiene tips plus weekly habits"
                "in a concise markdown section with one heading per day and a bullet per step. No preamble and no questions back.. "
            ),
        ),
    ]


#Use web search to verify facts that may have changed - Add later