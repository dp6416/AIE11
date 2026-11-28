# Diagram: graph and service

```mermaid
flowchart TB
    client["Browser / frontend<br/>(frontend/index.html)"]

    subgraph service["FastAPI service (agent_app)"]
        direction TB
        ask["POST /ask<br/>api.py"]
        validate{"Pydantic validates<br/>AskRequest<br/>(question non-empty, k 1–10)"}
        reject["422 error<br/>(agent never runs)"]
        shape["answer_question<br/>service.py<br/>(pure data-shaping:<br/>parse [source …] headers,<br/>build trace, web URLs)"]

        subgraph graph["LangGraph agent (graph.py)"]
            direction TB
            start((START))
            agent["agent<br/>chat model<br/>bound to guide tool only"]
            cont{"should_continue<br/>tool_calls?"}
            tools["tools<br/>ToolNode(guide only)<br/>search_wellness_knowledge"]
            router{"route_after_tools<br/>top guide score<br/>< 0.45 and web_calls < 1?"}
            web["web node<br/>writes one tavily_search call<br/>web_calls += 1"]
            webtools["web_tools<br/>ToolNode(Tavily only)"]
            finish((END))

            start --> agent
            agent --> cont
            cont -- "AIMessage with tool_calls" --> tools
            cont -- "AIMessage, no tool_calls<br/>(final answer)" --> finish
            tools -- "ToolMessage<br/>[source chunk_id=… score=…]" --> router
            router -- "hit (≥ 0.45),<br/>or web already used" --> agent
            router -- "miss (< 0.45)" --> web
            web -- "AIMessage(tool_calls=[tavily_search])" --> webtools
            webtools -- "ToolMessage (JSON results + URLs)" --> agent
        end

        qdrant[("Qdrant on disk<br/>qdrant_storage_dp/<br/>45 chunks")]
    end

    openai_chat["💲 Chat model API<br/>(company gateway)"]
    openai_embed["💲 Embedding API<br/>(company gateway)"]
    tavily["💲 Tavily web search"]

    client -- "HTTP POST JSON<br/>{question, k}" --> ask
    ask --> validate
    validate -- "invalid" --> reject
    validate -- "AskRequest" --> start
    finish -- "list[BaseMessage]" --> shape
    shape -- "AskResponse<br/>{answer, used_retrieval,<br/>sources, trace}" --> client

    agent -. "messages → AIMessage<br/>(paid: chat)" .-> openai_chat
    tools -. "query text → vector<br/>(paid: embed query)" .-> openai_embed
    tools -- "vector → top-k chunks + scores" --> qdrant
    webtools -. "query → results<br/>(paid: Tavily)" .-> tavily

    classDef step4 fill:#fff3cd,stroke:#d4a017,stroke-width:2px;
    classDef paid fill:#fde2e1,stroke:#c0392b;
    class router,web,webtools step4;
    class openai_chat,openai_embed,tavily paid;
```

**Key**

- 💲 / red: paid calls. The chat model on every `agent` step, the query embedding on every guide search, and Tavily on a guide miss. The corpus itself is embedded once, on first boot (`build_retriever`), and loaded from disk after that.
- Yellow: the Step 4 change, guide-first web routing. `route_after_tools`, the `web` node and the separate `web_tools` node. Before the change, `tools` went straight back to `agent`, and the model had both tools bound.
- Arrow labels are the data types passed along each edge.
- The model is bound only to the guide tool, so the only path to Tavily is through the router. A copied `tavily_search` call sent to `tools` is rejected (`not a valid tool`).
