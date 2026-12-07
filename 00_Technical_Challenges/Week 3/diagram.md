# Harness diagram: one request through the four pillars

```mermaid
flowchart TD
    U["User turn<br/>'Start my 30-day challenge'"] --> CLI["CLI: __main__.py<br/>agent.invoke(messages)"]

    subgraph MW["Middleware: runs before EVERY model call"]
        SK["SkillsMiddleware<br/>lists /skills/ (own read-only backend)"]
        SUM["② SummarizationMiddleware<br/>only if over 20000 tokens: archive + summarize<br/>WORKER model"]
        CE["② ContextEditingMiddleware<br/>only if over 24000 tokens: clear old tool output, keep 3<br/>(never clears task results)"]
        SK --> SUM --> CE
    end

    CLI --> SK
    SK -.->|"/skills/ via CompositeBackend"| WS
    CE --> COORD["Coordinator<br/>COORDINATOR model<br/>reads SYSTEM_PROMPT"]

    COORD --> RECALL["④ recall_preferences<br/>semantic search ('sam','preference')"]
    RECALL <--> STORE[("InMemoryStore<br/>+ cohere embeddings<br/>STEP 4 CHANGE: swap for SqliteStore")]
    COORD --> REM["④ remember_preference<br/>save new durable facts"]
    REM --> STORE

    COORD --> LS["② ls /plan/<br/>check for an existing plan"]
    COORD --> TODO["① write_todos<br/>checklist in agent state"]

    COORD --> TASK["③ task tool"]
    TASK --> EX["exercise_specialist<br/>WORKER model, own context<br/>knee-safe plan"]
    TASK --> NU["nutrition_specialist<br/>WORKER model, own context<br/>peanut-free meals"]
    TASK --> SL["sleep_specialist<br/>WORKER model, own context<br/>wind-down routine"]
    EX & NU & SL --> TOOLS["search_guide + Tavily"]
    EX & NU & SL -->|"only the final answer returns"| COORD

    COORD --> WF["② write_file<br/>/plan/30_day_plan.md"]
    WF --> WS[("workspace/ sandbox<br/>virtual_mode=True<br/>/plan /checkins /reports")]
    LS --> WS

    COORD --> TODO2["① write_todos<br/>mark items completed"]
    TODO2 --> REPLY["Reply + list of files written"]
    REPLY --> TRACE["CLI prints reply + trace line"]

    NOTE["Note: COORDINATOR and WORKER are both claude-haiku-5-5<br/>(one model on my proxy, so the cost tiering is collapsed)"]
```

**Legend:** ① planning · ② context management · ③ delegation · ④ memory
