# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Harness, week 3

**What I changed**

I retuned the context middleware in `build_middleware`: the summarizer trigger went from 8000 to 20000 tokens, and tool-output clearing went from 6000 to 24000 tokens with `exclude_tools=["task"]` so specialist answers are never cleared. Separately, I fixed skills by routing `/skills/` through a `CompositeBackend`.

**Why**

Two failures from my Step 3 run, both in pillar ② (context management):

1. **Specialist answer lost (Turn B, when it was chosen as the first run).** The coach delegated (`task` in the trace) but then said the exercise specialist's report "came back cleared / empty" and wrote the week itself (in the terminal). Clearing was set to 6000, below the summarizer's 8000, so it was the first to fire, and it replaces older tool results with `[cleared]`. *Suspected cause, not proven:* I never inspected the context size at that call.
2. **The summarizer fired on nearly every model call.** I hooked its token check: a **one-message** conversation already counts **6151 tokens** (system prompt, tool schemas and skill listing), and it climbs to about 14.3K by the end of a normal Turn A. At a trigger of 8000 it fired from the second call on. Each firing is an extra model call through my proxy, and the proxy returned a bodiless `403` from that call on two separate runs (once after the plan and check-in were already saved). A request six times larger than the trigger, and 12 calls in a row, went through when I sent them on their own, so it was not size or rate (Haiku has enough capacity and I am not restricted by quick calls in succession). I could not reproduce the 403 outside the real run.

- **Before:** summarizer 8000 / clearing 6000. Turn B: `tools: recall_preferences, remember_preference, remember_preference, write_todos, task, ls, read_file, edit_file, write_todos`, and the coach said the specialist output was cleared. Summarizer archives of 2-3 blocks appeared within seconds of a fresh start; two runs ended in a 403.
- **After:** summarizer 20,000 / clearing 24,000 with `task` excluded. Turn B from a clean workspace: `tools: recall_preferences, remember_preference, remember_preference, task`, and the reply used the specialist's table (day / workout / dose / intensity) with no "cleared" message. No 403 in any later run (about eight runs including hooked ones).
- **Not isolated:** I changed three things at once (both triggers and `exclude_tools`), and the "after" Turn B started from an empty workspace while the "before" had an old plan file in it. So I can say the failure stopped recurring, not which change fixed it.
- **Cost:** with higher triggers the window grows larger before anything is compacted, so each call carries more tokens. I have only measured up to about 14K tokens; I have not run a long enough session to see the 20000 summarizer fire for real.

**Before / after on my Step 3 interactions**

| Check | Before (summarizer 8000, clearing 6000) | After (20000, 24000, `task` excluded) |
|---|---|---|
| Turn B delegates and the specialist's answer reaches the reply | fail: coach said the report "came back cleared / empty" and wrote the week itself | pass (clean workspace): `task` in the trace, reply used the specialist's table |
| Summarizer firing on a fresh one-message turn | fired from the second model call; 2-3 archive blocks within seconds | never fired in my hooked runs (peak counted context about 14.3K tokens) |
| Proxy `403` in the summarizer's model call | 2 runs ended in a 403 | none in about eight later runs |
| Turn A to E (plan, check-in, plan edit, weekly report) | not run on the old settings | all five pass |
| Regressions | n/a | none seen in A to F. Not tested: a session long enough to reach 20000, and the restart case (F3 fails for an unrelated reason, in-memory store). |

**Vibe check:** with the old numbers the coach was unreliable in a way I could feel: it would hand a task to a specialist and then act as if the answer never came, and a fresh session could crash before it finished. After the retune it behaves like the same agent without those two problems, and A to E ran start to finish. That matches the traces (a `task` call followed by a reply that used its table; no 403s). What it doesn't match is any claim that the retune made the coach smarter: delegation is still uneven (in both of today's Turn A runs the coach made two `task` calls and gave sleep no section; Turn B answered inline from the plan), and memory still misses on a request it considers trivial (F1) and after a restart (F3). I don't know whether the retune fixed the lost-answer failure on its own or only removed a trigger for it; I changed three settings at once and the "before" had a bigger context.

**Middleware numbers and why**
- Summarizer `trigger=("tokens", 20000)`, `keep=("messages", 15)`: the agent's fixed overhead is about 6K, so 8000 left almost no room for conversation. 20000 leaves roughly 14K for the work. Keeping 15 messages covers one planning turn (`recall`, `write_todos`, `task` x2-3, `write_file`) so the current turn is not summarized away mid-run.
- Clearing `trigger=24000`, `keep=3`, `exclude_tools=["task"]`: set above the summarizer so the summarizer condenses old messages first and clearing is only a backstop. Each trigger measures total context and fires independently, so list order only matters when both fire on the same call. Excluding `task` protects the delegation pillar's output directly.

**What would change my mind**

If a long session reaches 20000 and the summarizer's own call fails or produces a useless summary, I would lower the trigger and add a call budget (S6 Task 12). If tool-output clearing never fires and the window fills with large `read_file` results, I would lower the clearing trigger but keep `task` excluded.

## Step 3 results (A to F, one session, workspace cleared first)

| # | Turn | Result | Pillar and evidence |
|---|---|---|---|
| A | Start my 30-day wellness challenge | pass | ① `write_todos`, ③ `task` x2, ② `write_file` plan, ④ recall + 2 saves. Only two `task` calls and no sleep section in the reply (same in the earlier run today). |
| B | Give me a knee-safe week of workouts | pass | Answered inline from the plan on disk; no new tool calls. Delegation was shown in the clean-start run: `task`, specialist table used. |
| C | Day 3 check-in: skipped the walk, knee was sore | pass | ② `write_file` `/checkins/day_03.md`; noticed the plan's Day 3 is mobility, not a walk, and asked. |
| D | The morning walk isn't working, I'm not a morning person | pass | ④ saved preference, `edit_file` added a scheduling note to the plan (verified in the file). |
| E | Write my week 1 summary | pass | ② read `/checkins/`, wrote `/reports/week_1_summary.md`; marked 6 of 7 days "Not logged" instead of inventing them. |
| F1 | `/new`, "Suggest a snack" | **fail** | ④ no `recall_preferences` call; the reply treated the peanut allergy as hypothetical. |
| F2 | `/new`, "When do I like to exercise?" | pass | ④ `recall_preferences` returned "not a morning person"; the reply used it. |
| F3 | Quit, relaunch, same question | **fail (expected)** | ④ `recall_preferences` ran twice and found nothing: "I don't have that saved yet", then asked me to repeat it. `InMemoryStore` died with the process. The knee and allergy still appeared only because `SYSTEM_PROMPT` hard-codes them for Sam, not because of memory. The files in `workspace/` survived the restart. |

## Other findings (not fixed)

- **Memory is in-process only:** the store is `InMemoryStore`, so it survives `/new` but not a restart. Confirmed by F3: after a restart the coach recalled nothing and asked again. A SqliteStore or PostgresStore in `build_store` is the fix; I did not implement it for lack of time.
- **Recall is skipped on "trivial" requests (F1):** the prompt says to call `recall_preferences` first, but the coach skips it for a snack request. A prompt line saying to recall before *any* suggestion would likely fix it; not tested.
- **Delegation is not guaranteed:** in two of the last three Turn A runs the coordinator used two specialists, not three, and gave sleep no section. Turn B answered inline when the plan already held the answer.
- **Skills (fixed, partly verified):** the coach saw the skills but its file tools were fenced to `workspace/`, so `read_file` on `/skills/...` returned "not found". A `CompositeBackend` routing `/skills/` fixed it. I verified the backend directly (lists and reads both SKILL.md files, writes still land in `workspace/`), and the reply stopped saying the files were not found. I did not prove the coach read a SKILL.md. The skills folder is also writable through the composite.
- **Chat offers instead of action:** several replies end with "tell me X and I'll do Y" (e.g. offering to write check-in files) rather than doing it.
- **Unexplained archives:** `workspace/conversation_history/` gets files with `Summarized at` blocks in CLI runs even though my hooked runs show no summarization firing. Cause unknown.
- **Intermittent Windows path error:** one run failed with `...outside root directory` on a `write_file` inside `workspace/` (a `\\?\` long-path prefix). Seen once, not reproduced.
- **One model:** my proxy only serves `claude-haiku-5-5`, so coordinator and worker are the same model and the cost tiering is collapsed. In production the worker would be a cheaper model.

---

## Spawn vs. route: why a deep agent? 

The deep agents decides whether to use specialists - and even if you ask it for a wellness plan, it may not use (in this case) the sleep specialist (not used ). A route configured, could always ensure all three specialists are consulted. Routing wins when the order must be guaranteed and there is some level of a deterministic outcome required, even though the tools themselves may bring back information that is less relevant. But for this challange, spawning was the right call because there is no graph to wire, and each specialist received its own context. The coordinator could skip a specialist when the plan already had the answer like in Turn B. 

