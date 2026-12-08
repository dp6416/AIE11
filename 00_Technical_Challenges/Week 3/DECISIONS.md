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

1. **Specialist answer lost (Turn B, first run).** The coach delegated (`task` in the trace) but then said the exercise specialist's report "came back cleared / empty" and wrote the week itself. Clearing was set to 6000, below the summarizer's 8000, so it was the first to fire, and it replaces older tool results with `[cleared]`. *Suspected cause, not proven:* I never inspected the context size at that call.
2. **The summarizer fired on nearly every model call.** I hooked its token check: a **one-message** conversation already counts **6151 tokens** (system prompt, tool schemas and skill listing), and it climbs to about 14.3K by the end of a normal Turn A. At a trigger of 8000 it fired from the second call on. Each firing is an extra model call through my proxy, and the proxy returned a bodiless `403` from that call on two separate runs (once after the plan and check-in were already saved). A request six times larger than the trigger, and 12 calls in a row, went through when I sent them on their own, so it was not size or rate. I could not reproduce the 403 outside the real run.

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
| B | Give me a knee-safe week of workouts | pass | Answered inline from the plan on disk; no new tool calls. Delegation was shown in the clean-start run: `task`, specialist table used (also ran B from the start to see if tasks would be selected). |
| C | Day 3 check-in: skipped the walk, knee was sore | pass | ② `write_file` `/checkins/day_03.md`; noticed the plan's Day 3 is mobility, not a walk, and asked. |
| D | The morning walk isn't working, I'm not a morning person | pass | ④ saved preference, `edit_file` added a scheduling note to the plan (verified in the file). |
| E | Write my week 1 summary | pass | ② read `/checkins/`, wrote `/reports/week_1_summary.md`; marked 6 of 7 days "Not logged" instead of inventing them. |
| F1 | `/new`, "Suggest a snack" | **fail** | ④ no `recall_preferences` call; the reply treated the peanut allergy as hypothetical. |
| F2 | `/new`, "When do I like to exercise?" | pass | ④ `recall_preferences` returned "not a morning person"; the reply used it. |
| F3 | Quit, relaunch, same question | **fail (expected)** | ④ `recall_preferences` ran twice and found nothing: "I don't have that saved yet", then asked me to repeat it. `InMemoryStore` died with the process. The knee and allergy still appeared only because `SYSTEM_PROMPT` hard-codes them for Sam, not because of memory. The files in `workspace/` survived the restart. |

## Other findings (not fixed)

- **Hard-coded user in the prompts (found by the tester):** `SYSTEM_PROMPT` and the exercise and nutrition specialist prompts all assume Sam's knee and peanut allergy. `--user` separates memory, not prompts, so another user gets Sam's constraints, is addressed as "Sam", and (after `/new`) keeps them even after saying they don't apply. See the real-person test.
- **Memory is in-process only:** the store is `InMemoryStore`, so it survives `/new` but not a restart. Confirmed by F3: after a restart the coach recalled nothing and asked again. A SqliteStore or PostgresStore in `build_store` is the fix; I did not implement it for lack of time.
- **Recall is skipped on "trivial" requests (F1):** the prompt says to call `recall_preferences` first, but the coach skips it for a snack request. A prompt line saying to recall before *any* suggestion would likely fix it; not tested.
- **Delegation is not guaranteed:** in both of today's Turn A runs the coordinator made two `task` calls, not three, and gave sleep no section (the traces don't name the specialist, so I infer sleep was the one skipped). Turn B answered inline when the plan already held the answer.
- **Skills (fixed, partly verified):** the coach saw the skills but its file tools were fenced to `workspace/`, so `read_file` on `/skills/...` returned "not found". A `CompositeBackend` routing `/skills/` fixed it. I verified the backend directly (lists and reads both SKILL.md files, writes still land in `workspace/`), and the reply stopped saying the files were not found. I did not prove the coach read a SKILL.md. The skills folder is also writable through the composite.
- **Chat offers instead of action:** several replies end with "tell me X and I'll do Y" (e.g. offering to write check-in files) rather than doing it.
- **Unexplained archives:** `workspace/conversation_history/` gets files with `Summarized at` blocks in CLI runs even though my hooked runs show no summarization firing. Cause unknown.
- **Intermittent Windows path error:** one run failed with `...outside root directory` on a `write_file` inside `workspace/` (a `\\?\` long-path prefix). Seen once, not reproduced.
- **One model:** my proxy only serves `claude-haiku-5-5`, so coordinator and worker are the same model and the cost tiering is collapsed. In production the worker would be a cheaper model.

---

## Spawn vs. route: why a deep agent? 

The deep agent decides whether to use specialists - and even if you ask it for a wellness plan, it may not use (in this case) the sleep specialist. A route configured, could always ensure all three specialists are consulted. Routing wins when the order must be guaranteed and there is some level of a deterministic outcome required, even though the tools themselves may bring back information that is less relevant. But for this challenge, spawning was the right call because there is no graph to wire, and each specialist received its own context. The coordinator could skip a specialist when the plan already had the answer like in Turn B. 


---

## Real-person test (one tester, three turns plus a `/new` check)

**Setup:** `uv run python -m wellness_coach --user <name>`, with `workspace/` cleared first. The `--user` flag separates the memory store, not the prompts.

**Turn 1, in their words:** "I am struggling to sleep by 11pm. Write me a 5 day wellness plan."

**Their reaction:** "Reply seems a bit repetitive for each day." They also called the plan "boring and generic" when I asked.

**What the trace showed:**
- Followed the request: 5 days, not the default 30, with a wind-down, screen cutoff, caffeine cutoff and a "get up after 20 minutes" rule.
- Delegated once. The trace doesn't name the specialist, but the content was sleep, so it was most likely the sleep specialist. The first time a sleep-only request clearly used it. I checked in LangSmith and it was the sleep specialist.
- Saved three preferences, including the knee and peanut allergy the tester never mentioned.

**What went wrong:**
- **Sam's constraints applied to the tester.** The reply said "knee-friendly" and "every snack is peanut-free", and saved the knee and allergy to the tester's profile. Cause: `SYSTEM_PROMPT` ("The user is Sam…") and the exercise and nutrition specialist prompts all hard-code Sam's constraints. `--user` separates memory, not prompts.
- **Repetitive:** about 1,150 words, with the same five headings every day. Only small details change, so the reply repeats the routine.
- **Wrong target time:** the goal says "asleep by 11:00 pm", but lights-out is 11:00 pm on all five days, and Day 2 says "aim to be in bed by 11 pm". Lights-out for "asleep by 11" should be earlier, roughly 10:30 pm.
- **Unasked:** the coach didn't ask the tester's current bedtime or sleep pattern before writing the plan.

**Turn 2 (a deliberate correction):** "It turns out I do not have knee problems and a peanut allergy. I am free of both medical issues. Rewrite the plan."

**Result:** the rewritten plan had no knee, peanut or allergy content (0 matches in `plan/5_day_sleep_plan.md`), so within that conversation the user's correction overrode the hard-coded prompts for the plan (it did not survive `/new`, see below). Trace: three `remember_preference` calls, then `task`, `ls`, `write_file`, then a second `remember_preference`, `task`, `write_file`. The reply admits the old knee and peanut entries are still in the store and can't be deleted with the tools, so a later `recall` may return both ("The earlier entries are still stored, and I can't delete them with the tools I have, but the correction supersedes them. If you start a daily check-in or weekly report, I'll use the corrected profile"). Still repetitive (same five headings each day) and still "lights out at 11 pm" on all five days.

**Turn 3:** "I tried the plan. I fell asleep by 11.30am but woke up at 4am for half an hour followed by a deep sleep until 7am."

**Result:** the coach wrote `/checkins/day_01.md` with the late sleep onset, the 4am waking and a Day 2 follow-up (cooler room, avoid the clock, breathing), and did not change the plan. It read "11.30am" as 11:30 pm and asked the user to confirm. It still repeated the 11:00 pm lights-out target, so the bedtime contradiction from Turn 1 is unfixed. The reply doesn't say what the three `remember_preference` calls saved.

**What this means:** the coach's behaviour is shaped by defaults written for one user. The tester could correct it, but the specialist prompts still carry Sam's constraints, and the plan's structure comes from a "what to return" instruction that asks for the same headings every day. The fix would be to take user constraints from memory into every `task` brief, ask for the user's bedtime before planning, and compute lights-out from the target sleep time.

**`/new` check (the correction did not survive):**

After `/new`, the tester sent "I want to eat some peanut butter" and then "I want to eat peanut butter and jam sandwich". Both replies refused or warned: the first said "I can't recommend peanut butter, since you have a peanut allergy" (LangSmith shows a single model call with no tool calls), and the second opened "Sam, please don't make this one" and applied Sam's allergy and epinephrine advice. The tester had said twice that they have no allergy. Neither reply called `recall_preferences`.

Within the same conversation, before `/new`, the coach had accepted the correction ("Go ahead... peanut butter is fine") with no new tool calls, so that only shows the correction was still in the chat, not that it was stored usefully.

**Why:** after `/new` the chat is gone, so the only context is `SYSTEM_PROMPT`, which says "The user is Sam, who has... a peanut allergy". The coach has no reason to look anything up when the prompt already answers the question, so it doesn't call `recall_preferences` (it is a tool the model chooses to use). Even if it had recalled, the store holds both the old "peanut allergy" entry and the new "no allergy" entry, and nothing deletes or supersedes the old one, so a search for "peanut butter" could return both and the model would have to pick. I could not see which source the allergy came from in the trace, so this is my explanation, not a proven cause.

**To fix (not done):** inject the user's stored preferences into every turn instead of hard-coding them in the system prompt (the README's "deterministic recall" augmentation), and remove Sam's constraints from `SYSTEM_PROMPT` and the exercise and nutrition specialist prompts. User preferences don't belong in the system prompt: it overrides the real ones, which is dangerous for something as serious as a peanut allergy. I stopped testing food prompts on the tester here, since each wrong answer gives a real person allergy-emergency advice they don't need.
