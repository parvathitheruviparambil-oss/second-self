# SecondSelf — System Architecture

> **Vision:** A self-organizing knowledge brain — not a notes app, not a chatbot. Capture anything, let AI classify and link it, explore it as a living graph, and ask questions answered from your own accumulated knowledge.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [System Context](#2-system-context)
3. [High-Level Architecture](#3-high-level-architecture)
4. [Data Architecture](#4-data-architecture)
5. [Component Design](#5-component-design)
6. [Pipeline & Data Flow](#6-pipeline--data-flow)
7. [Technology Stack](#7-technology-stack)
8. [Repository Structure](#8-repository-structure)
9. [Module Interfaces](#9-module-interfaces)
10. [Graph & UI Architecture](#10-graph--ui-architecture)
11. [RAG / Ask Architecture](#11-rag--ask-architecture)
12. [Deployment Architecture](#12-deployment-architecture)
13. [Configuration & Environment](#13-configuration--environment)
14. [Non-Functional Requirements](#14-non-functional-requirements)
15. [Milestone Mapping (4-Week Build)](#15-milestone-mapping-4-week-build)
16. [Risks & Mitigations](#16-risks--mitigations)
17. [Future Extensions](#17-future-extensions)

---

## 1. Executive Summary

SecondSelf is an end-to-end personal knowledge system with five core capabilities:

| Capability | Description |
|---|---|
| **Capture** | One command ingests notes, URLs, and files into a canonical raw store |
| **Classify** | LLM assigns PARA category, tags, and summary automatically |
| **Link** | Embedding similarity auto-connects related notes in the wiki |
| **Visualize** | Force-directed interactive graph of the knowledge network |
| **Answer** | Retrieval-augmented generation (RAG) over personal notes via plain-English questions |

All capabilities converge in a single **Streamlit** web application deployed to a public URL.

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   CAPTURE   │ ──► │  CLASSIFY    │ ──► │    LINK     │ ──► │    GRAPH     │ ──► │    ASK      │
│  (raw/)     │     │  (PARA+tags) │     │ (embeddings)│     │ (visualize)  │     │   (RAG)     │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────────┘     └─────────────┘
       │                    │                    │                    │                    │
       └────────────────────┴────────────────────┴────────────────────┴────────────────────┘
                                          wiki/ + graph.json
```

---

## 2. System Context

### 2.1 Problem Being Solved

Traditional note-taking fails at **retrieval**. Information is captured but never resurfaced. Knowledge does not compound because:

- Manual organization (folders, tags) is abandoned under volume
- Relationships between ideas are invisible
- Search returns documents, not synthesized answers

### 2.2 Users & Actors

| Actor | Role |
|---|---|
| **Owner (you)** | Captures knowledge, runs pipelines locally, deploys the app |
| **Visitor (public)** | Opens the deployed URL to explore the graph and ask questions |
| **Groq LLM API** | Classifies captures and synthesizes answers (external) |
| **sentence-transformers** | Computes local embeddings (no external API) |

### 2.3 System Boundaries

**In scope:**
- File-based storage (`raw/`, `wiki/`)
- CLI capture + batch processing scripts
- Interactive graph in browser
- RAG Q&A over wiki content
- Public deployment via Streamlit Cloud / Hugging Face Spaces

**Out of scope (v1):**
- Multi-user authentication
- Real-time collaborative editing
- Mobile-native apps
- Paid / proprietary vector databases

---

## 3. High-Level Architecture

SecondSelf follows a **pipeline + presentation** architecture. Processing is modular Python scripts; presentation is a thin Streamlit shell over exported artifacts.

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                    PRESENTATION LAYER                  │
                    │  app.py (Streamlit)                                    │
                    │    ├── Graph tab (vis-network / Cytoscape.js)          │
                    │    └── Ask tab (search bar → ask())                    │
                    └──────────────────────────┬──────────────────────────────┘
                                               │ reads
                    ┌──────────────────────────▼──────────────────────────────┐
                    │                    INTELLIGENCE LAYER                    │
                    │  ask.py          — RAG retrieval + LLM synthesis         │
                    │  classify.py     — PARA classification via Groq/Llama    │
                    │  link.py         — embeddings + similarity linking       │
                    │  build_graph.py  — wiki → nodes/edges JSON               │
                    └──────────────────────────┬──────────────────────────────┘
                                               │ reads/writes
                    ┌──────────────────────────▼──────────────────────────────┐
                    │                    INGESTION LAYER                       │
                    │  capture.py      — CLI capture → raw/                    │
                    └──────────────────────────┬──────────────────────────────┘
                                               │ writes
                    ┌──────────────────────────▼──────────────────────────────┐
                    │                    DATA LAYER (file system)              │
                    │  raw/            — immutable captures (timestamp + ID)   │
                    │  wiki/           — organized, linked markdown notes      │
                    │  graph.json      — exported graph for visualization      │
                    │  embeddings/     — (optional) cached vectors per note    │
                    └─────────────────────────────────────────────────────────┘
```

### 3.1 Architectural Principles

1. **Files as source of truth** — No database in v1; markdown + JSON keeps the system simple, portable, and git-friendly.
2. **Immutable raw, mutable wiki** — Raw captures are never edited; organization happens in `wiki/`.
3. **Batch over real-time** — Classification and linking run as pipelines (triggered manually or on schedule), not on every keystroke.
4. **Local embeddings, cloud LLM** — Embeddings stay free and offline; only classification and answer synthesis hit an API.
5. **Export for visualization** — Graph UI reads a pre-built `graph.json`, decoupling render from wiki parsing.

---

## 4. Data Architecture

### 4.1 Raw Capture Format

Each item in `raw/` is a self-contained file named with a unique ID and timestamp.

**Filename convention:**
```
raw/{YYYYMMDD_HHMMSS}_{uuid8}.{ext}
```

**Examples:**
- `raw/20260709_143022_a3f8b2c1.txt` — plain note
- `raw/20260709_143055_d4e9c3a2.url` — bookmark
- `raw/20260709_143110_f5a0d4b3.pdf` — file copy

**Metadata header (YAML frontmatter in text files, sidecar `.meta.json` for binaries):**

```yaml
---
id: "a3f8b2c1-4e5f-6789-abcd-ef0123456789"
captured_at: "2026-07-09T14:30:22+05:30"
source_type: note | link | file
original_filename: "meeting-notes.md"   # files only
url: "https://example.com/article"      # links only
content_hash: "sha256:abc123..."
---
```

**Body:** Raw content (text, fetched HTML excerpt, or reference path for copied files).

### 4.2 Wiki Note Format

Organized notes live in `wiki/` under PARA subdirectories:

```
wiki/
├── projects/
│   └── secondself-mvp.md
├── areas/
│   └── health-fitness.md
├── resources/
│   └── rag-patterns.md
└── archives/
    └── old-job-notes.md
```

**Wiki note frontmatter:**

```yaml
---
id: "a3f8b2c1-..."
raw_id: "a3f8b2c1-..."           # link back to raw capture
para_category: projects          # projects | areas | resources | archives
tags: [python, rag, streamlit]
summary: "One-line summary from LLM"
created_at: "2026-07-09T14:35:00+05:30"
updated_at: "2026-07-09T15:10:00+05:30"
links:                           # auto-generated backlinks
  - "resources/rag-patterns.md"
  - "projects/secondself-mvp.md"
embedding_model: "all-MiniLM-L6-v2"
---
```

**Body:** Cleaned content with inline `[[wiki-link]]` or markdown links inserted by `link.py`.

### 4.3 Graph JSON Schema

`graph.json` is the contract between `build_graph.py` and the frontend.

```json
{
  "metadata": {
    "generated_at": "2026-07-09T16:00:00Z",
    "node_count": 42,
    "edge_count": 87
  },
  "nodes": [
    {
      "id": "projects/secondself-mvp",
      "label": "SecondSelf MVP",
      "para_category": "projects",
      "tags": ["python", "rag"],
      "summary": "Building a self-organizing knowledge brain",
      "content_preview": "First 200 chars of note body...",
      "full_path": "wiki/projects/secondself-mvp.md"
    }
  ],
  "edges": [
    {
      "source": "projects/secondself-mvp",
      "target": "resources/rag-patterns",
      "weight": 0.82,
      "type": "semantic_similarity"
    }
  ]
}
```

### 4.4 Embeddings Cache (Optional)

To avoid recomputing embeddings on every link/ask operation:

```
embeddings/
└── {note_id}.npy          # numpy vector
└── index.json             # { note_id: path, model, dim, updated_at }
```

---

## 5. Component Design

### 5.1 `capture.py` — The Archivist (Week 1)

**Responsibility:** Accept arbitrary input and persist to `raw/` with guaranteed identity and timestamp.

| Input Type | Behavior |
|---|---|
| Plain text / stdin | Save as `.txt` with frontmatter |
| URL | Fetch title + excerpt (optional), save as `.url` or `.md` |
| File path | Copy file into `raw/`, preserve extension, write sidecar metadata |

**CLI interface:**
```bash
python capture.py "Remember to review PARA method"
python capture.py --url "https://example.com/article"
python capture.py --file ./document.pdf
python capture.py --file ./notes.md --tags manual-tag   # optional override
```

**Key functions:**

| Function | Purpose |
|---|---|
| `generate_id()` | UUID4 |
| `generate_filename(id, ext)` | Timestamp + short UUID |
| `capture_note(text)` | Write text capture |
| `capture_url(url)` | Fetch and store link |
| `capture_file(path)` | Copy binary/text file |
| `main()` | argparse CLI entry |

**Design decisions:**
- Use `pathlib` for cross-platform paths
- SHA-256 hash of content for deduplication detection (log warning, still capture)
- Never mutate existing raw files

---

### 5.2 `classify.py` — The Librarian: Sorting Hat (Week 2.1)

**Responsibility:** Transform raw captures into organized wiki notes with PARA category, tags, and summary.

**Flow:**
```
raw/{file} → read content → LLM prompt → parse JSON response → write wiki/{para}/{slug}.md
```

**LLM prompt structure:**
```
System: You are a knowledge organizer using the PARA method...
User: Classify this capture:
---
{content}
---
Return JSON: { "category": "...", "tags": [...], "summary": "...", "title": "..." }
```

**PARA categories:**

| Category | Meaning | Example |
|---|---|---|
| **Projects** | Active efforts with a deadline | "Build SecondSelf MVP" |
| **Areas** | Ongoing responsibilities | "Health", "Finances" |
| **Resources** | Reference material for future use | "RAG architecture patterns" |
| **Archives** | Inactive items from the other three | "Completed course notes" |

**Key functions:**

| Function | Purpose |
|---|---|
| `load_raw_captures()` | List unprocessed raw files |
| `classify_capture(content)` | Call Groq API, return structured metadata |
| `slugify(title)` | Safe filename from title |
| `write_wiki_note(metadata, content)` | Create markdown in correct PARA folder |
| `mark_processed(raw_id)` | Track processed state (`.processed` flag or manifest) |

**Processing manifest (`wiki/.manifest.json`):**
```json
{
  "processed_raw_ids": ["a3f8b2c1-...", "d4e9c3a2-..."]
}
```

---

### 5.3 `link.py` — The Librarian: Connect the Dots (Week 2.2)

**Responsibility:** Compute embeddings and auto-insert links between semantically related wiki notes.

**Algorithm:**
```
FOR each note in wiki/:
    1. Compute embedding vector (sentence-transformers)
    2. Compare cosine similarity against all other note embeddings
    3. IF similarity >= THRESHOLD (e.g., 0.75):
         a. Insert markdown link in both notes (bidirectional)
         b. Record edge for future graph build
    4. Cache embedding to embeddings/
```

**Key functions:**

| Function | Purpose |
|---|---|
| `load_embedding_model()` | Lazy-load `all-MiniLM-L6-v2` |
| `compute_embedding(text)` | Returns numpy vector |
| `cosine_similarity(a, b)` | Similarity score |
| `find_related_notes(note, all_notes, threshold)` | Returns list of matches |
| `insert_link(note_path, target_path)` | Append `[[link]]` to note body |
| `run_linking_pipeline(threshold=0.75)` | Process all wiki notes |

**Link insertion strategy:**
- Append a `## Related` section at the bottom if not present
- Avoid duplicate links (check before insert)
- Store `weight` in frontmatter `links` array for graph edge weights

**Threshold tuning:**
- Start at `0.75` for precision
- Lower to `0.65` if graph is too sparse
- Cap max links per note (e.g., 5) to prevent hub nodes

---

### 5.4 `build_graph.py` — The Cartographer: Data Model (Week 3.1)

**Responsibility:** Parse all wiki notes and their relationships into a portable `graph.json`.

**Parsing rules:**
- **Nodes:** One per `.md` file in `wiki/`
- **Edges:** From frontmatter `links` array + inline `[[wiki-links]]` + markdown `[text](path)` links
- **Edge weight:** From similarity score stored during linking; default `1.0` for manual links

**Key functions:**

| Function | Purpose |
|---|---|
| `parse_wiki_notes()` | Walk `wiki/`, extract frontmatter + body |
| `extract_links(note)` | Regex + frontmatter links |
| `build_nodes(notes)` | Node list with metadata |
| `build_edges(notes)` | Edge list with weights |
| `export_graph(nodes, edges, path)` | Write `graph.json` |

**Node ID convention:** Relative path without extension, e.g., `projects/secondself-mvp`.

---

### 5.5 `ask.py` — The Oracle: RAG Q&A (Week 4.1)

**Responsibility:** Answer natural-language questions using retrieval over wiki notes + LLM synthesis.

**RAG pipeline:**
```
Question
   │
   ▼
Embed question (sentence-transformers)
   │
   ▼
Retrieve top-K similar notes (cosine similarity over cached embeddings)
   │
   ▼
Build context prompt with retrieved note excerpts
   │
   ▼
LLM synthesizes answer (Groq / Llama 3)
   │
   ▼
Return { answer, sources[], confidence }
```

**Key functions:**

| Function | Purpose |
|---|---|
| `embed_query(question)` | Vector for question |
| `retrieve_notes(query_vec, top_k=5)` | Rank wiki notes by similarity |
| `build_context(notes)` | Format excerpts for LLM |
| `synthesize_answer(question, context)` | Groq API call |
| `ask(question)` | **Public API** — orchestrates full pipeline |

**`ask()` return type:**
```python
{
    "answer": "Based on your notes, ...",
    "sources": [
        {"path": "wiki/projects/secondself-mvp.md", "score": 0.89, "excerpt": "..."},
        {"path": "wiki/resources/rag-patterns.md", "score": 0.81, "excerpt": "..."}
    ],
    "model": "llama3-8b-8192"
}
```

**Prompt guardrails:**
- Instruct LLM to answer **only** from provided context
- Return "I don't have enough information in your notes" when retrieval scores are below a floor
- Always cite source note titles in the answer

---

### 5.6 `app.py` — The Oracle: Streamlit UI (Week 4.2)

**Responsibility:** Unified web interface combining graph visualization and ask-anything search.

**Layout:**
```
┌──────────────────────────────────────────────────────────────┐
│  🧠 SecondSelf                                    [sidebar] │
├──────────────────────────────────────────────────────────────┤
│  Tab: Knowledge Graph  │  Tab: Ask Your Brain               │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  [Graph View]                                                │
│    - vis-network canvas (full width)                         │
│    - hover tooltip: summary + preview                        │
│    - drag, zoom, pan                                         │
│    - node color by PARA category                             │
│                                                              │
│  [Ask View]                                                  │
│    - st.text_input("Ask anything...")                        │
│    - st.button("Ask")                                        │
│    - Answer markdown block                                   │
│    - Expandable source citations                             │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

**Sidebar controls:**
- Refresh graph (re-run `build_graph.py`)
- Link threshold slider (re-run `link.py`)
- Stats: node count, edge count, last updated

---

## 6. Pipeline & Data Flow

### 6.1 End-to-End Flow

```mermaid
sequenceDiagram
    participant User
    participant Capture as capture.py
    participant Raw as raw/
    participant Classify as classify.py
    participant Link as link.py
    participant Wiki as wiki/
    participant Graph as build_graph.py
    participant JSON as graph.json
    participant Ask as ask.py
    participant App as app.py (Streamlit)

    User->>Capture: note / URL / file
    Capture->>Raw: save with ID + timestamp

    User->>Classify: run pipeline
    Classify->>Raw: read unprocessed
    Classify->>Classify: Groq LLM (PARA + tags + summary)
    Classify->>Wiki: write organized .md

    User->>Link: run pipeline
    Link->>Wiki: read all notes
    Link->>Link: compute embeddings, find similarities
    Link->>Wiki: insert cross-links

    User->>Graph: run pipeline
    Graph->>Wiki: parse notes + links
    Graph->>JSON: export nodes + edges

    User->>App: open browser
    App->>JSON: load graph data
    App->>Ask: user question
    Ask->>Wiki: retrieve relevant notes
    Ask->>Ask: LLM synthesis
    Ask->>App: answer + sources
```

### 6.2 Processing Triggers

| Stage | Trigger | Frequency |
|---|---|---|
| Capture | Manual CLI | Anytime |
| Classify | Manual script or Streamlit button | After new captures |
| Link | Manual script or Streamlit button | After classification |
| Graph build | Manual script or Streamlit button | After linking |
| Ask | On-demand in UI | Real-time per question |

### 6.3 State Transitions

```
[NEW CAPTURE] → raw/ (status: unprocessed)
      ↓ classify.py
[CLASSIFIED]  → wiki/{para}/*.md (status: in wiki, no links)
      ↓ link.py
[LINKED]      → wiki notes with cross-references
      ↓ build_graph.py
[GRAPHABLE]   → graph.json ready for visualization
      ↓ ask.py / app.py
[QUERYABLE]   → RAG answers available
```

---

## 7. Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| Language | Python 3.10+ | Ecosystem for ML, LLM, and Streamlit |
| Capture CLI | `argparse`, `pathlib`, `hashlib` | Stdlib, zero deps |
| LLM | Groq API + Llama 3 | Free tier, fast inference |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) | Local, free, good quality |
| Vector ops | `numpy`, `scikit-learn` (cosine similarity) | Lightweight |
| Wiki format | Markdown + YAML frontmatter | Human-readable, git-friendly |
| Graph export | JSON | Universal, easy for JS to consume |
| Graph UI | `vis-network` or `Cytoscape.js` via `streamlit-components` / `st.components.v1.html` | Mature force-directed layouts |
| Web app | Streamlit | Rapid full-stack Python UI |
| Deployment | Streamlit Community Cloud / Hugging Face Spaces | Free public URL |
| HTTP (URL capture) | `requests` + `beautifulsoup4` | Fetch link titles/excerpts |
| Config | `.env` + `python-dotenv` | API keys outside repo |

### 7.1 `requirements.txt` (planned)

```
streamlit>=1.30.0
groq>=0.4.0
sentence-transformers>=2.2.0
numpy>=1.24.0
scikit-learn>=1.3.0
python-dotenv>=1.0.0
pyyaml>=6.0
requests>=2.31.0
beautifulsoup4>=4.12.0
```

---

## 8. Repository Structure

```
second-self/
├── raw/                      # Immutable captures (gitkeep, user data)
├── wiki/                     # Organized, linked markdown notes
│   ├── projects/
│   ├── areas/
│   ├── resources/
│   ├── archives/
│   └── .manifest.json        # Processed raw ID tracker
├── embeddings/               # Cached embedding vectors (optional)
│   └── index.json
├── docs/
│   └── problem_statement.md
├── static/                   # JS/CSS for graph component (if needed)
│   └── graph.html
├── capture.py                # Week 1: CLI capture
├── classify.py               # Week 2: PARA classification
├── link.py                   # Week 2: Embeddings + auto-linking
├── build_graph.py            # Week 3: wiki → graph.json
├── graph.json                # Week 3: exported graph (generated)
├── ask.py                    # Week 4: RAG Q&A
├── app.py                    # Week 4: Streamlit UI
├── requirements.txt
├── .env.example              # GROQ_API_KEY=...
├── .gitignore
├── architecture.md           # This document
└── README.md
```

### 8.1 `.gitignore` essentials

```
.env
__pycache__/
*.pyc
embeddings/*.npy
raw/*
!raw/.gitkeep
wiki/*
!wiki/.gitkeep
!wiki/projects/.gitkeep
graph.json
```

> **Note:** For the public repo deliverable, include sample/demo data or documented setup steps so visitors can reproduce the pipeline without your personal notes.

---

## 9. Module Interfaces

### 9.1 Public Python API

```python
# capture.py
def capture(text: str = None, url: str = None, file_path: str = None) -> str:
    """Returns capture ID."""

# classify.py
def classify_all() -> list[str]:
    """Process all unclassified raw captures. Returns list of wiki paths created."""

def classify_one(raw_path: str) -> str:
    """Classify a single raw capture. Returns wiki path."""

# link.py
def link_all(threshold: float = 0.75, max_links: int = 5) -> int:
    """Link all wiki notes. Returns number of edges created."""

# build_graph.py
def build_graph(output_path: str = "graph.json") -> dict:
    """Build and export graph. Returns graph dict."""

# ask.py
def ask(question: str, top_k: int = 5) -> dict:
    """RAG Q&A. Returns { answer, sources, model }."""
```

### 9.2 Inter-Module Dependencies

```
capture.py     → (none)
classify.py    → raw/, Groq API
link.py        → wiki/, sentence-transformers, embeddings/
build_graph.py → wiki/
ask.py         → wiki/, embeddings/, Groq API
app.py         → graph.json, ask.py, (optionally) build_graph.py, link.py
```

---

## 10. Graph & UI Architecture

### 10.1 Graph Rendering Strategy

Streamlit does not natively render force-directed graphs. Use **`st.components.v1.html`** to embed a self-contained HTML page that loads `vis-network` from CDN.

**Data injection:**
```python
import streamlit as st
import json

graph_data = json.load(open("graph.json"))
html = render_graph_html(graph_data)  # template with injected JSON
st.components.v1.html(html, height=600, scrolling=True)
```

### 10.2 Visual Encoding

| Visual Property | Mapping |
|---|---|
| Node color | PARA category (4 colors) |
| Node size | Number of connections (degree) |
| Edge thickness | Similarity weight |
| Node label | Note title / slug |
| Hover tooltip | Summary + content preview |
| Animation | Subtle pulse on high-degree nodes ("alive" brain) |

### 10.3 PARA Color Palette (suggested)

| Category | Color |
|---|---|
| Projects | `#4A90D9` (blue) |
| Areas | `#50C878` (green) |
| Resources | `#F5A623` (amber) |
| Archives | `#9B9B9B` (gray) |

### 10.4 Interaction Model

| Action | Result |
|---|---|
| Hover node | Tooltip with summary + preview |
| Click node | Sidebar/detail panel with full note (stretch goal) |
| Drag node | Reposition (physics simulation) |
| Scroll | Zoom in/out |
| Drag background | Pan canvas |

---

## 11. RAG / Ask Architecture

### 11.1 Retrieval Strategy

**v1: Pure embedding retrieval (no BM25 hybrid)**

1. Embed the user question
2. Score all wiki notes by cosine similarity
3. Take top-K (default 5) above minimum score floor (e.g., 0.5)
4. Concatenate note excerpts (max ~3000 tokens) into LLM context

### 11.2 Context Window Budget

| Component | Token Budget |
|---|---|
| System prompt | ~200 tokens |
| Retrieved note excerpts (5 × ~400) | ~2000 tokens |
| User question | ~100 tokens |
| Answer generation | ~500 tokens |

### 11.3 Answer Quality Controls

- **Source grounding:** Prompt requires citations from retrieved notes
- **Abstention:** If no note scores above floor, return explicit "not found in your knowledge base"
- **Source display:** UI shows expandable list of source notes with relevance scores
- **No hallucination prompt:** "Answer ONLY using the provided notes. If insufficient, say so."

### 11.4 Future: Hybrid Retrieval

Combine embedding similarity + keyword BM25 for better recall on exact terms (names, dates, URLs).

---

## 12. Deployment Architecture

### 12.1 Target Platforms

| Platform | Pros | Considerations |
|---|---|---|
| **Streamlit Community Cloud** | Native Streamlit support, free tier | Requires public GitHub repo |
| **Hugging Face Spaces** | Free, Docker or Streamlit SDK | Slightly more setup |

### 12.2 Deployment Topology

```
GitHub Repo (public)
       │
       ▼
Streamlit Cloud / HF Spaces
       │
       ├── clone repo
       ├── pip install -r requirements.txt
       ├── inject secrets (GROQ_API_KEY)
       └── streamlit run app.py
              │
              ▼
       Public URL (e.g., https://secondself.streamlit.app)
```

### 12.3 Deployment Checklist

- [ ] `requirements.txt` pinned to working versions
- [ ] `.env.example` documents required secrets
- [ ] `GROQ_API_KEY` set in platform secrets manager
- [ ] `graph.json` committed or generated at startup
- [ ] Demo/sample wiki data for visitors without personal notes
- [ ] `README.md` with setup, capture, and deploy instructions
- [ ] App loads without local-only paths

### 12.4 Cold Start Considerations

- `sentence-transformers` model download (~80MB) on first run — cache in deployment
- Pre-build `graph.json` and commit sample data to avoid empty graph on first load
- Lazy-load embedding model in `ask.py` with `@st.cache_resource`

---

## 13. Configuration & Environment

### 13.1 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Yes | Groq API authentication |
| `GROQ_MODEL` | No | Default: `llama3-8b-8192` |
| `EMBEDDING_MODEL` | No | Default: `all-MiniLM-L6-v2` |
| `LINK_THRESHOLD` | No | Default: `0.75` |
| `RAG_TOP_K` | No | Default: `5` |

### 13.2 Config Module (recommended)

Centralize in `config.py`:

```python
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama3-8b-8192")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
LINK_THRESHOLD = float(os.getenv("LINK_THRESHOLD", "0.75"))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "5"))
```

---

## 14. Non-Functional Requirements

| Requirement | Target |
|---|---|
| **Capture latency** | < 1s for text; < 5s for URL fetch |
| **Classification** | < 3s per note (Groq API) |
| **Embedding** | < 1s per note (local CPU) |
| **Graph build** | < 5s for 100 notes |
| **Ask latency** | < 10s end-to-end (retrieve + LLM) |
| **Scalability (v1)** | Up to ~500 notes on laptop hardware |
| **Portability** | Runs on Windows, macOS, Linux |
| **Cost** | $0 — free tier APIs and local embeddings |

---

## 15. Milestone Mapping (4-Week Build)

| Week | Codename | Components | Deliverable | Acceptance Gate |
|---|---|---|---|---|
| **1** | The Archivist | `capture.py`, `raw/`, `wiki/` scaffold | Capture pipeline | 10+ real captures with ID + timestamp |
| **2** | The Librarian | `classify.py`, `link.py`, `wiki/` PARA tree | Self-organizing wiki | 15+ items classified, embedded, linked |
| **3** | The Cartographer | `build_graph.py`, `graph.json`, graph UI | Living brain visualization | Interactive graph from real notes |
| **4** | The Oracle | `ask.py`, `app.py`, deployment | SecondSelf public product | RAG answers + deployed URL |

### 15.1 Build Order

```
1. Scaffold repo + requirements.txt + .gitignore
2. capture.py → populate raw/ with real data
3. classify.py → PARA pipeline → populate wiki/
4. link.py → embeddings + auto-links
5. build_graph.py → graph.json
6. Graph HTML component (vis-network)
7. ask.py → RAG function
8. app.py → Streamlit (graph + ask tabs)
9. Deploy → Streamlit Cloud / HF Spaces
10. README + GitHub push
```

---

## 16. Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Groq API rate limits | Classification/ask failures | Batch processing with retry + exponential backoff |
| Poor PARA classification | Misfiled notes | Include examples in prompt; allow manual override in frontmatter |
| Too many/few auto-links | Noisy or sparse graph | Tunable threshold; max links per note cap |
| Large PDF captures | LLM context overflow | Extract text only; truncate to max chars before classify |
| Streamlit graph performance | Laggy UI with 500+ nodes | Limit displayed nodes; cluster archives |
| Embedding model download | Slow cold start | `st.cache_resource`; pre-bake in deployment |
| Personal data in public deploy | Privacy leak | Use demo dataset for public URL; `.gitignore` personal raw/wiki |

---

## 17. Future Extensions

| Extension | Description |
|---|---|
| **Hybrid search** | BM25 + embeddings for better retrieval |
| **Incremental linking** | Only compare new notes vs. existing (not full O(n²) scan) |
| **Web clipper** | Browser extension → `capture.py` API endpoint |
| **SQLite / ChromaDB** | Scale beyond file-based storage |
| **Auth layer** | Multi-user with private knowledge bases |
| **Obsidian sync** | Import/export compatibility with Obsidian vaults |
| **Scheduled pipelines** | Cron / GitHub Actions to auto-classify new captures |
| **Voice capture** | Whisper transcription → capture pipeline |
| **Graph clustering** | Community detection to surface knowledge domains |

---

## Appendix A: PARA Framework Reference

| Category | Definition | Lifecycle |
|---|---|---|
| **Projects** | Short-term efforts with a goal and deadline | Move to Archives when complete |
| **Areas** | Long-term responsibilities to maintain | Ongoing |
| **Resources** | Topics of interest for future reference | Move to Archives when no longer relevant |
| **Archives** | Inactive items from the other three categories | Permanent storage |

## Appendix B: Glossary

| Term | Definition |
|---|---|
| **Capture** | Raw ingestion of a note, link, or file into `raw/` |
| **PARA** | Projects, Areas, Resources, Archives — organizational framework |
| **Wiki note** | A classified, enriched markdown file in `wiki/` |
| **Embedding** | Dense vector representation of text for similarity comparison |
| **RAG** | Retrieval-Augmented Generation — LLM answers grounded in retrieved documents |
| **Graph edge** | A link between two notes (semantic or explicit) |
| **SecondSelf** | The complete deployed product — your externalized, self-organizing brain |

---

*Document version: 1.0 — aligned with `docs/problem_statement.md`*
