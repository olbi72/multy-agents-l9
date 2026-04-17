Ось скорочена і більш “gitHub-style” версія `README.md`.

````md
# Multi-Agent Research System with ACP, MCP and HITL

A multi-agent research system that uses separate planning, research, and critique agents, orchestrated by a supervisor and protected by Human-in-the-Loop approval before saving the final report.

## Overview

This project implements a research workflow with the following stages:

```text
Plan → Research → Critique → Save Report
````

The system is built around:

* **ACP** for agent-to-agent interaction
* **MCP** for tool access
* **Supervisor** for orchestration
* **HITL** for manual approval before file saving
* **Hybrid retrieval** for local knowledge-base search

## Architecture

The project contains four main parts:

### 1. ACP Server

Registers three agents:

* `planner`
* `researcher`
* `critic`

These agents are exposed through ACP and are called by the supervisor.

### 2. MCP Services

#### SearchMCP

Provides tools for:

* web search
* URL reading
* local knowledge-base search

#### ReportMCP

Provides tools for:

* saving final reports
* inspecting the output directory

### 3. Supervisor

Coordinates the full workflow:

* calls Planner
* calls Researcher
* calls Critic
* repeats revision rounds when needed
* enforces a hard limit on critique checks
* sends the final report to HITL approval
* saves the file only after approval

### 4. CLI Interface

`main.py` runs an interactive terminal session where the user can:

* enter a research request
* inspect save actions
* approve / edit / reject saving

---

## Workflow

```text
User
  ↓
Supervisor
  ↓
Planner
  ↓
Researcher
  ↓
Critic
  ├─ APPROVE → save_report → HITL → file saved
  └─ REVISE  → Researcher → Critic → ...
```

If Critic keeps returning `REVISE`, the supervisor does **not** loop forever.
It stops after a fixed number of critique checks and sends the latest research draft to human approval.

---

## Features

* Multi-agent research workflow
* ACP-based agent communication
* MCP-based tool access
* Human approval before saving reports
* Local knowledge-base search
* Web research support
* Hybrid retrieval:

  * FAISS semantic search
  * BM25 lexical search
  * reranking with CrossEncoder
* Structured outputs for planning and critique
* Deterministic supervisor with hard loop control

---

## Project Structure

```text
multy-agents_L9/
├── acp_server.py
├── acp_utils.py
├── config.py
├── critic.py
├── ingest.py
├── main.py
├── mcp_utils.py
├── planner.py
├── report_mcp.py
├── requirements.txt
├── research.py
├── retriever.py
├── schemas.py
├── search_mcp.py
├── supervisor.py
├── tools.py
├── data/
├── vector_store/
└── output/
```

---

## Main Components

### `acp_server.py`

Runs the ACP server and registers:

* planner
* researcher
* critic

### `planner.py`

Creates a structured research plan:

* goal
* search queries
* sources to use
* expected output format

### `research.py`

Executes the actual research using:

* web search
* URL reading
* local knowledge-base search

### `critic.py`

Evaluates research quality and returns:

* `APPROVE`
* `REVISE`

### `supervisor.py`

Controls the end-to-end process and enforces:

* critique loop limit
* final HITL approval before saving

### `search_mcp.py`

Runs SearchMCP and exposes:

* `web_search`
* `read_url`
* `knowledge_search`

### `report_mcp.py`

Runs ReportMCP and exposes:

* `save_report`

### `ingest.py`

Builds the local vector store from files in `data/`.

### `retriever.py`

Implements hybrid retrieval:

* semantic search
* BM25
* reranking

### `main.py`

Interactive REPL interface for the full system.

---

## Requirements

Install dependencies from `requirements.txt`.

Main libraries used:

* `langchain`
* `langgraph`
* `langchain-openai`
* `fastmcp`
* `acp-sdk`
* `ddgs`
* `trafilatura`
* `httpx`
* `faiss-cpu`
* `sentence-transformers`
* `rank-bm25`
* `pydantic`
* `pydantic-settings`

---

## Setup

Create a `.env` file with at least your OpenAI API key:

```env
api_key=your_openai_api_key
```

Optional settings are already defined in `config.py`, including:

* model names
* ports
* retrieval settings
* directories

---

## Build Local Knowledge Base

Put your documents into the `data/` folder, then run:

```bash
python ingest.py
```

This will create:

* `vector_store/`
* `vector_store/chunks.json`

Supported document types:

* PDF
* TXT
* MD

---

## How to Run

This project uses multiple local processes. Start them in separate terminals.

### 1. Start SearchMCP

```bash
python search_mcp.py
```

### 2. Start ReportMCP

```bash
python report_mcp.py
```

### 3. Start ACP Server

```bash
python acp_server.py
```

### 4. Start the CLI

```bash
python main.py
```

---

## Example Usage

User request:

```text
What will the USD to EUR exchange rate be in 2026?
```

The system will:

1. create a research plan
2. run research
3. critique the findings
4. optionally revise the research
5. prepare a final report
6. pause before saving
7. ask the user to:

   * approve
   * edit
   * reject

If approved, the report is saved to the `output/` folder.

---

## HITL Behavior

Before saving, the system interrupts execution and shows the pending save action.

The user can choose:

* `approve` — save the report
* `edit` — modify the content before saving
* `reject` — cancel saving

This ensures that no report is written automatically without human approval.

---

## Current Behavior

The current implementation successfully:

* runs the full multi-agent workflow
* performs research and critique rounds
* prevents infinite revise loops
* shows HITL approval before saving
* saves approved reports into `output/`

---

## Limitations

* requires multiple local processes to run simultaneously
* depends on the quality of external search results
* local knowledge base must be pre-ingested
* uses local file saving instead of a database
* current interface is terminal-based

---

## Future Improvements

Possible next steps:

* add a web UI
* replace in-memory state with persistent storage
* add automated tests for supervisor workflow
* support richer report metadata
* improve source verification logic in Critic
* use absolute paths for all storage directories

---

## Summary

This project demonstrates a practical multi-agent architecture where:

* ACP manages agent communication
* MCP manages tool access
* Supervisor controls the workflow
* HITL protects write actions
* local retrieval supports knowledge-based tasks


```
```
