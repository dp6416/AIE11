# Week 3 – step-by-step task list (Saturday → Sunday night)

Tick each box as you go. Every step says **what to open**, **what to look at**, and
**how you know it's done**. "S5" = `05_Agent_Memory/Agent_Memory.ipynb`,
"S6" = `06_Harnerss_Engineering/Deep_Agents.ipynb`.

> Delete or move this file before you submit if you don't want it in your repo.

---

## SATURDAY MORNING – setup (≈ 30 min)

- [ ] **1.** Open a terminal in `00_Technical_Challenges/Week 3/`.
- [ ] **2.** Run `uv sync`.
- [ ] **3.** Copy `.env.example` to `.env` in this folder.
- [ ] **4.** Open your S6 `.env` side by side. It has `OPENAI_API_KEY`, `LLM_API_BASE`, `LLM_MODEL`, `TAVILY_API_KEY`, and the `LANGSMITH_*` keys. Copy `OPENAI_API_KEY` and `TAVILY_API_KEY` across.
- [ ] **5.** ⚠️ **Single model via the Haiku proxy.** You have one chat model (`claude-haiku-5-5`) and one embedding model (`cohere-embed-v4`), both behind `LLM_API_BASE`. Week 3's `models.py` assumes two OpenAI models on the default endpoint, so do these three things:
  - **5a.** Copy `LLM_MODEL`, `LLM_API_BASE` and `EMBED_MODEL` from the S6 `.env` into the Week 3 `.env`.
  - **5b.** In [models.py](wellness_coach/models.py), set **both** `COORDINATOR_MODEL` and `WORKER_MODEL` from `os.environ["LLM_MODEL"]`. Pass `base_url=os.environ["LLM_API_BASE"]` to both `ChatOpenAI(...)` calls, exactly as you did in S6 Task 1. Keep `use_responses_api=True`, which worked for you in S6.
    - Catch: `models.py` reads the env at *import* time, but `__main__.py` calls `load_dotenv()` later. Either read the env **inside** the two functions, or call `load_dotenv()` at the top of `models.py`.
  - **5c.** Write one line for `DECISIONS.md` now: *"Coordinator and worker are the same model (only one available via my proxy), so the cost tiering is collapsed. In production the worker would be a cheaper model."* You'll mark this on the diagram too.
  - This is the same thing that broke your S6 Task 8 cell with *"Connection error"*: its `OpenAIEmbeddings(...)` had no `base_url`, so it tried the real OpenAI endpoint.
- [ ] **6.** Run `uv run python -m wellness_coach "Hi, I'm Sam. Start my 30-day wellness challenge."`
  - ✅ **Done when:** it exits with *"A pillar is still unimplemented: memory.py: implement build_store"*. That message means the setup works.

---

## SATURDAY MORNING – read only what you need (≈ 45 min)

You've already run S6 Tasks 1–8, so this is reading, not re-running.

- [ ] **7.** **S5 Task 1** (checkpointer + `thread_id`), the 4 code cells under it. Note in one line: *the checkpointer is memory WITHIN one conversation, chosen by `thread_id`.*
- [ ] **8.** **S5 Task 2** (store + namespaces), the cells with `store.put` / `store.search` and the `(user_id, "preferences")` namespace. Note in one line: *the store is memory ACROSS conversations, chosen by namespace.* **Skip S5 Tasks 3–7.**
- [ ] **9.** Open `05_Agent_Memory/aimakerspace/stores.py`, lines 31–60 (`create_memory_store`). See how the embeddings object goes into `InMemoryStore(index=...)`. → this is the model for **stub 1**.
- [ ] **10.** **S6 Task 8**, the cell that defines `remember_fact` / `recall_facts`. Look at:
  - (a) the two tools *use* `profile_store` and `NS`, but neither is a parameter (they **close over** them);
  - (b) `put` uses a uuid key and a `{"text": ...}` value;
  - (c) `search(..., query=..., limit=5)` and the "nothing yet" fallback string.
  - Also read the markdown cell *"🗂️ Whose memory is this?"*: the namespace must come from `user_id`, not a hard-coded `"sam"`. → this is the model for **stub 2**.
- [ ] **11.** **S6 Task 7**, the cell with `research_subagent` / `writing_subagent`. Note the four keys of a subagent dict, then read the *"⚖️ Why delegation pays off"* markdown (the middle-manager problem). → background for **stub 3**.
- [ ] **12.** **S6 Task 12**, the first code cell: the `specialist(name, desc, expertise)` helper and the `specialists = [...]` list. → this is the model for **stub 3**.
- [ ] **13.** **S6 Task 2**, the first code cell: `middleware=[TodoListMiddleware()]`. Then **S6 Task 6**, the `long_runner` cell: the three middleware objects and their imports. Read the comment on why the summarizer is imported from `deepagents.middleware.summarization` and not from `langchain`. → this is the model for **stub 4**.
- [ ] **14.** **S6 Task 12** again, the same cell, the `wellness_deep_agent = create_deep_agent(...)` call. List every keyword argument it passes. → this is the model for **stub 5**.
- [ ] **15.** **S6 Task 9**, the `skills_backend` / `SkillsMiddleware` cell. Read its comment about why skills need their **own** backend. You'll need it in step 31.

---

## SATURDAY MIDDAY – fill in the 5 stubs (≈ 2 hrs)

Always fill them in this order. ⚠️ Correction: the step 6 command does **not** walk through the stubs one by one. `build_wellness_agent` is the entry point and it's itself a stub, so it keeps naming `build_wellness_agent` until stub 5 is written. Use each stub's own scratch check instead (steps 21–22, 27, and 33).

### Stub 1 – `memory.py` → `build_store()` (Pillar ④)

- [ ] **16.** Read the docstring of `build_store` in [memory.py](wellness_coach/memory.py) (lines 27–45).
- [ ] **17.** Write the body. You need one `OpenAIEmbeddings` and one `InMemoryStore` with an `index` dict (`embed` and `dims`, using `EMBED_DIMS`). Add the import for `OpenAIEmbeddings`. Base it on: step 9 **plus** your S5 semantic-store cell (S5 Task 4), which already passes `base_url`.
  - **Proxy changes:** the `EMBED_MODEL` constant at the top of `memory.py` says `text-embedding-3-small`. Your proxy serves `cohere-embed-v4`, so read it from the env instead. Give `OpenAIEmbeddings` your `base_url` (and `api_key`), just as you did in Week 2's `index.py`.
  - **Check the dims:** in `uv run python`, embed one word and print the vector's length. If it isn't 1536, change `EMBED_DIMS` to match.
  - **If the embed call errors** with something like "invalid input", the cause is that `OpenAIEmbeddings` sends *token IDs* by default, which non-OpenAI models often reject. Look up the `check_embedding_ctx_length` parameter in its docs.
- [ ] **18.** Stub 1 done (verified by the dims and semantic-search test).

### Stub 2 – `memory.py` → `make_memory_tools(store, user_id)` (Pillar ④)

- [ ] **19.** Read the docstring (lines 48–75). Note the **exact** tool names: `remember_preference(preference)` and `recall_preferences(query)`. The system prompt in `agent.py` calls them by those names.
- [ ] **20.** Inside the function, build the namespace tuple from `user_id`. Then define two `@tool` functions inside the function, so they close over `store` and the namespace. Give each one a clear docstring, because the docstring is what the model reads to decide when to call it. Return a list of the two. Base it on: step 10.
- [ ] **21.** **Your check (scratch test):** in a terminal, run `uv run python`. Import `build_store` and `make_memory_tools` from `wellness_coach.memory`, build the store, get the two tools, then call `remember.invoke({"preference": "allergic to peanuts"})` and `recall.invoke({"query": "snack ideas"})`. ✅ The peanut allergy comes back.
- [ ] **22.** Extra check: make tools for a second user (`"alex"`) on the **same** store and recall "snack ideas". ✅ You get your "nothing yet" string, not Sam's allergy.
- [ ] **23.** Stub 2 done (verified by steps 21–22).

### Stub 3 – `subagents.py` → `build_specialists(worker, tools)` (Pillar ③)

- [ ] **24.** Read the docstring in [subagents.py](wellness_coach/subagents.py) (lines 20–49).
- [ ] **25.** Decide your specialists. At least **exercise** and **nutrition**; **sleep/mindfulness** is a good third (and the 30-day plan needs sleep anyway).
- [ ] **26.** For each one, write **in your own words**:
  - a `name`;
  - a crisp one-line `description` that says *when* to pick it, because the coordinator routes on this line;
  - a narrow `system_prompt` that repeats the knee and peanut constraints, which covers the middle-manager problem from step 11;
  - `model=worker`. Never a model string, or you'll get the Anthropic default.
  - `tools=tools` (or a subset) if you want them to use the guide / web search.
  - Base it on: step 12. A small helper function like `specialist()` keeps it short.
- [ ] **27.** Return the list. ✅ Check: it has ≥ 2 dicts, each with name / description / system_prompt / model.
- [ ] **28.** Check it in `uv run python`: `from wellness_coach.subagents import build_specialists`, then `from wellness_coach.models import worker_model`, then print `[s["name"] for s in build_specialists(worker_model())]`.

### Stub 4 – `agent.py` → `build_middleware(worker)` (Pillars ① ②)

- [ ] **29.** Read the docstring in [agent.py](wellness_coach/agent.py) (lines 54–75). Write the body:
  - `TodoListMiddleware()`, which is planning;
  - the **deepagents** `SummarizationMiddleware` with `model=worker`, a `backend`, `trigger`, and `keep`;
  - `ContextEditingMiddleware` with a `ClearToolUsesEdit`.
  - Base it on: step 13.
  - Note: the function only receives `worker`, but the summarizer in S6 also took a `backend`. Decide how to get one in here: call `make_backend()`, or change the signature and pass it from stub 5. Your choice; just be consistent.
- [ ] **30.** Pick your own `trigger` / `keep` numbers (S6 used 6000 tokens / 12 messages and 8000 / 14). **Write down why** you picked them; this goes into `DECISIONS.md`.

### Stub 5 – `agent.py` → `build_wellness_agent(user_id)` (capstone)

- [ ] **31.** Read the docstring (lines 78–106). Inside the function, in this order:
  1. get the coordinator, the worker, and the backend;
  2. build the store **once** and get the memory tools for `user_id`;
  3. get the guide tool (`make_guide_tool()`);
  4. *(optional)* a Tavily `TavilySearch` tool, only if `TAVILY_API_KEY` is set;
  5. specialists from stub 3, using the worker and the shared tools;
  6. middleware from stub 4;
  7. one `create_deep_agent(...)` call with `model`, `backend`, `tools`, `subagents`, `middleware`, `system_prompt=SYSTEM_PROMPT`, and skills.
  - Base it on: step 14. **The store is NOT passed as `store=`.** It reaches the agent only through the memory tools.
- [ ] **32.** ⚠️ **Skills gotcha:** the docstring says `skills=[SKILLS_DIR]`, but your main backend is fenced into `workspace/`, and `SKILLS_DIR` sits outside it. Step 15 shows why that's a problem and how S6 solved it, with a separate backend and `SkillsMiddleware`. If your skills don't show up, this is why. Pick whichever approach works for you and remember it for the diagram.
- [ ] **33.** Re-run the step 6 command. ✅ **Done when:** you get a real reply, the trace line shows `write_todos` and `task` (and ideally `recall_preferences`), and the trace's `workspace:` line lists at least one file.
- [ ] **34.** If the reply is fine but the trace shows no tools, check that the middleware list isn't empty and that `middleware=` was actually passed. See the README section *"If it's blocked"*.

---

## SATURDAY AFTERNOON – Step 3: run the scenario, find failures (≈ 1 hr)

Use **interactive mode**: `uv run python -m wellness_coach` (no message). Type each turn exactly as written and save the prompts in a file so you can repeat them word for word in Step 4.

- [ ] **35.** Turn A: `Start my 30-day wellness challenge.` → Did it call `write_todos`? Did it call `task`? Is there a plan file in the workspace (`/files`)?
- [ ] **36.** Turn B: `Give me a knee-safe week of workouts.` → Does the trace show `task` (delegated), or did it answer inline?
- [ ] **37.** Turn C: `Day 3 check-in: skipped the walk, knee was sore.` → Did it write a check-in **file**?
- [ ] **38.** Turn D: `The morning walk isn't working, I'm not a morning person.` → Did it change the plan **and** call `remember_preference`?
- [ ] **39.** Turn E: `Write my week 1 summary.` → Is there a `week_1_summary.md`? Did it `read_file` the check-ins, or summarize from the chat?
- [ ] **40.** Type `/new`, then Turn F: `Suggest a snack.` → No peanuts? Did `recall_preferences` run? Then `When do I like to exercise?` → does it remember "not a morning person"?
- [ ] **41.** **Restart test:** type `/quit`, relaunch, `Suggest a snack.` → With `InMemoryStore` this **should fail** (it forgets). Record it, because it's the "before" for Step 4.
- [ ] **42.** Paste a ✅/❌ table into `DECISIONS.md` (or a `RESULTS.md`), one row per turn, with **one line naming the pillar** (format in README Step 3). Expect 2–4 ❌.
- [ ] **43.** Take screenshots of the terminal or copy the trace lines. You'll want them for the Loom.

---

## SATURDAY EVENING / SUNDAY MORNING – Step 4: one augmentation (≈ 1.5 hrs)

- [ ] **44.** Choose, **based on your Step 3 ❌s**:
  - **Recommended: SqliteStore (README Step 4+ B).** It fixes the step 41 failure, which you're guaranteed to have, touches only `build_store`, and counts as the "extended" version.
  - Alternative: if `/new` → snack failed in step 40 *within one run*, deterministic recall middleware (Step 4+ A) is the more honest fix. It takes longer, though, because writing custom middleware isn't shown in the course.
- [ ] **45.** (SqliteStore) Read [LangGraph persistence → store](https://docs.langchain.com/oss/python/langgraph/persistence), the SQLite section.
- [ ] **46.** `uv add langgraph-checkpoint-sqlite`.
- [ ] **47.** Change only `build_store`. Things to figure out from the docs:
  - `from_conn_string` is a *context manager*, which won't fit a function that returns the store. Look at constructing it from a `sqlite3` connection instead (and what `check_same_thread` does).
  - You must call `.setup()` once.
  - Does it support the semantic `index=` config, and does that need an extra package? If not, that's a finding for `DECISIONS.md`.
  - Put the `.db` file somewhere sensible, and add it to `.gitignore`.
- [ ] **48.** Check: did anything **outside** `build_store` have to change? Note yes/no in `DECISIONS.md`; the README calls that a finding.
- [ ] **49.** Re-run **all** the turns from steps 35–41 exactly as written. Record before/after side by side, **including anything that got worse**.
- [ ] **50.** Write the one-paragraph vibe check: does it *feel* better, and does that match the table?

---

## SUNDAY MIDDAY – Step 5: diagram + DECISIONS.md (≈ 45 min)

- [ ] **51.** **Without opening your code**, draw a Mermaid flowchart (e.g. in `diagram.md`, or export it to `diagram.png`):
  turn arrives → `recall_preferences` ④ → `write_todos` ① → `task` → specialist in its own window ③ → `write_file` to `workspace/` ② → `remember_preference` ④ → reply.
  - Label which boxes use the **coordinator** model and which use the **worker** (specialists and summarizer). Note on the diagram that both are Haiku in your build (step 5c).
  - Mark where the summarizer and context editing sit (②).
  - Mark where your **Step 4 change** sits (the store box).
- [ ] **52.** Fill in `DECISIONS.md`. Short answers:
  - **What I changed** (1 sentence).
  - **Why**: the Step 3 failure, plus before/after.
  - **What would change my mind** (e.g. more than 1 user or process → Postgres, because SQLite allows a single writer).
  - **Spawn vs. route** (2–3 lines): what spawning bought you (the library handles each specialist's context and you don't wire edges), and where routing would be better (when you need a guaranteed, inspectable order, e.g. always nutrition after an allergy check).
  - Your `trigger` / `keep` numbers from step 30, with one line on why.
- [ ] **53.** **Clean-terminal test:** close everything, open a fresh terminal in `Week 3/`, and run the step 6 command. ✅ It works.

---

## SUNDAY AFTERNOON – Share (≈ 1 hr + your person)

- [ ] **54.** Sit **one real person** at the terminal and have them do 3 turns with the coach. Write down what they said, **in their words**, in `DECISIONS.md` or the README.
- [ ] **55.** Record a Loom of up to 5 min:
  1. planning a 30-day challenge (show the trace: `write_todos`, `task`, files);
  2. `/new` → it still knows you;
  3. the restart before/after;
  4. 20 seconds on the diagram.
- [ ] **56.** Run `git status`. Make sure `.env` and the `.db` file are **not** listed. Then `git add` only the Week 3 files you mean to submit (don't sweep in the modified S5/S6 notebooks unless you want to).
- [ ] **57.** Run `git diff --staged` and look for any API key.
- [ ] **58.** Commit and push. Post the repo link and the Loom on Maven.
- [ ] **59.** Write the social post tagging @AIMakerspace with 3 lessons learned.

**Monday until 5 pm = buffer only.**

---

### Skip entirely (not graded, not needed)
S5 Tasks 3–7 · the S5/S6 `*_Mental_Model.ipynb` notebooks · the 4 comprehension questions · S6 Task 10 (LangSmith) and Task 11 (`mda`) · the S6 HITL / call-limit cells (unless you pick a budget augmentation).
