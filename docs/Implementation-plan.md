# SecondSelf — Phase-Wise Implementation Plan

> **Purpose:** A step-by-step build guide for implementing SecondSelf over 4 weeks.  
> **Sources:** `docs/problem_statement.md` · `architecture.md`  
> **Rule:** Each phase ships on **real data** (your own notes). Each phase's output is the next phase's input.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Phase 0 — Project Scaffold](#phase-0--project-scaffold)
3. [Phase 1 — The Archivist (Week 1)](#phase-1--the-archivist-week-1)
4. [Phase 2 — The Librarian (Week 2)](#phase-2--the-librarian-week-2)
5. [Phase 3 — The Cartographer (Week 3)](#phase-3--the-cartographer-week-3)
6. [Phase 4 — The Oracle (Week 4)](#phase-4--the-oracle-week-4)
7. [Phase 5 — Final Integration & Delivery](#phase-5--final-integration--delivery)
8. [Dependency Graph](#dependency-graph)
9. [Command Reference](#command-reference)
10. [Testing Strategy](#testing-strategy)
11. [Troubleshooting Guide](#troubleshooting-guide)
12. [Master Checklist](#master-checklist)

---

## 1. Overview

### 1.1 What You Are Building

```
Capture → Classify (PARA) → Link (embeddings) → Graph (visualize) → Ask (RAG) → Deploy
```

| Phase | Codename | Duration | Primary Output |
|---|---|---|---|
| 0 | Scaffold | Day 1 | Repo structure, deps, config |
| 1 | The Archivist | Week 1 | `capture.py` + 10+ items in `raw/` |
| 2 | The Librarian | Week 2 | `classify.py` + `link.py` + organized `wiki/` |
| 3 | The Cartographer | Week 3 | `build_graph.py` + interactive graph |
| 4 | The Oracle | Week 4 | `ask.py` + `app.py` + public URL |
| 5 | Integration | End of Week 4 | README, GitHub, E2E verified |

### 1.2 Implementation Principles

1. **Ship each phase before moving on** — Do not start Week 2 until Week 1 acceptance criteria pass.
2. **Real data only** — Capture your actual scattered notes, bookmarks, and files; never use lorem ipsum.
3. **One module at a time** — Each script is independently runnable and testable.
4. **Files as source of truth** — No database; markdown + JSON only.
5. **Minimal viable first** — Get it working, then polish visuals and edge cases.

---

## Phase 0 — Project Scaffold

**Goal:** Create the repository skeleton so Week 1 can start immediately.  
**Estimated time:** 2–4 hours  
**Badge:** — (foundation, not graded)

### 0.1 Tasks

| # | Task | File / Action | Done |
|---|---|---|---|
| 0.1 | Create directory structure | See layout below | [ ] |
| 0.2 | Add `requirements.txt` | Pin core dependencies | [ ] |
| 0.3 | Add `.gitignore` | Exclude `.env`, `__pycache__`, personal data | [ ] |
| 0.4 | Add `.env.example` | Document `GROQ_API_KEY` placeholder | [ ] |
| 0.5 | Add `config.py` | Centralize env vars (used from Week 2+) | [ ] |
| 0.6 | Create virtual environment | `python -m venv .venv` | [ ] |
| 0.7 | Install dependencies | `pip install -r requirements.txt` | [ ] |
| 0.8 | Verify Python version | 3.10+ required | [ ] |

### 0.2 Directory Layout to Create

```
second-self/
├── raw/
│   └── .gitkeep
├── wiki/
│   ├── projects/
│   │   └── .gitkeep
│   ├── areas/
│   │   └── .gitkeep
│   ├── resources/
│   │   └── .gitkeep
│   └── archives/
│       └── .gitkeep
├── embeddings/
│   └── .gitkeep
├── static/
│   └── .gitkeep
├── docs/
│   └── problem_statement.md        # already exists
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── architecture.md                 # already exists
└── Implementation-plan.md          # this file
```

### 0.3 `requirements.txt` (Phase 0 version)

Start minimal for Week 1; add ML/LLM deps before Week 2:

```
# Week 1
pyyaml>=6.0
requests>=2.31.0
beautifulsoup4>=4.12.0
python-dotenv>=1.0.0

# Week 2+
groq>=0.4.0
sentence-transformers>=2.2.0
numpy>=1.24.0
scikit-learn>=1.3.0

# Week 4
streamlit>=1.30.0
```

> Install Week 1 deps first. Run `pip install groq sentence-transformers ...` at the start of Week 2.

### 0.4 `config.py` Skeleton

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).parent
RAW_DIR = ROOT_DIR / "raw"
WIKI_DIR = ROOT_DIR / "wiki"
EMBEDDINGS_DIR = ROOT_DIR / "embeddings"
GRAPH_PATH = ROOT_DIR / "graph.json"

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama3-8b-8192")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
LINK_THRESHOLD = float(os.getenv("LINK_THRESHOLD", "0.75"))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "5"))
```

### 0.5 Exit Criteria (Phase 0)

- [ ] All directories exist with `.gitkeep` files
- [ ] `python -c "import config"` runs without error
- [ ] Virtual environment active and deps installed
- [ ] `.env.example` committed; `.env` in `.gitignore`

---

## Phase 1 — The Archivist (Week 1)

**Goal:** One command captures any note, link, or file into `raw/` with timestamp + unique ID.  
**Deliverable:** Ship the Capture Pipeline  
**Badge:** 🏅 The Archivist  
**Estimated time:** 1 week

### 1.1 Problem Being Solved

Ideas, links, and files are scattered. You need a single ingestion point that never loses anything.

### 1.2 Sub-Phases

```
1.2a  Core utilities (ID, timestamp, hashing)
1.2b  Note capture (text / stdin)
1.2c  URL capture (fetch + store)
1.2d  File capture (copy + sidecar metadata)
1.2e  CLI interface (argparse)
1.2f  Real-data capture sprint (10+ items)
```

### 1.3 Task Breakdown

#### 1.2a — Core Utilities

| # | Task | Details | Done |
|---|---|---|---|
| 1.1 | `generate_id()` | Return `uuid4()` string | [ ] |
| 1.2 | `generate_filename(id, ext)` | Format: `YYYYMMDD_HHMMSS_{uuid8}.{ext}` | [ ] |
| 1.3 | `compute_hash(content)` | SHA-256 hex digest for dedup warnings | [ ] |
| 1.4 | `write_frontmatter(meta, body)` | YAML frontmatter + body for text files | [ ] |

**File:** `capture.py` (start here)

#### 1.2b — Note Capture

| # | Task | Details | Done |
|---|---|---|---|
| 1.5 | `capture_note(text)` | Write to `raw/` with frontmatter | [ ] |
| 1.6 | Support stdin | `python capture.py` reads piped input | [ ] |
| 1.7 | Support positional arg | `python capture.py "my note"` | [ ] |

**Frontmatter fields (required):**
```yaml
id: "<uuid>"
captured_at: "<ISO-8601 timestamp>"
source_type: note
content_hash: "sha256:<hex>"
```

#### 1.2c — URL Capture

| # | Task | Details | Done |
|---|---|---|---|
| 1.8 | `capture_url(url)` | Fetch page with `requests` | [ ] |
| 1.9 | Extract title | Parse `<title>` with BeautifulSoup | [ ] |
| 1.10 | Store URL + excerpt | Save as `.md` or `.url` with frontmatter | [ ] |
| 1.11 | `--url` CLI flag | `python capture.py --url "https://..."` | [ ] |

**Frontmatter additions for links:**
```yaml
source_type: link
url: "https://..."
```

#### 1.2d — File Capture

| # | Task | Details | Done |
|---|---|---|---|
| 1.12 | `capture_file(path)` | Copy file into `raw/`, preserve extension | [ ] |
| 1.13 | Sidecar `.meta.json` | For binaries: store metadata separately | [ ] |
| 1.14 | `--file` CLI flag | `python capture.py --file ./doc.pdf` | [ ] |
| 1.15 | Handle text files | Inline frontmatter for `.md`, `.txt` | [ ] |

**Frontmatter additions for files:**
```yaml
source_type: file
original_filename: "document.pdf"
```

#### 1.2e — CLI Interface

| # | Task | Details | Done |
|---|---|---|---|
| 1.16 | `argparse` setup | Mutually exclusive: text, `--url`, `--file` | [ ] |
| 1.17 | Return capture ID | Print ID to stdout on success | [ ] |
| 1.18 | Error handling | Clear messages for missing file, bad URL | [ ] |
| 1.19 | Public API | `capture(text=, url=, file_path=) -> str` | [ ] |

#### 1.2f — Real-Data Capture Sprint

Capture **at least 10 real items** from your life. Suggested mix:

| Type | Count | Examples |
|---|---|---|
| Notes | 4+ | Meeting thoughts, ideas, todos, journal snippets |
| Links | 3+ | Articles you saved but never read, docs, tutorials |
| Files | 3+ | PDF, markdown export, screenshot, old doc |

**Commands to run:**
```bash
python capture.py "I want to build a self-organizing knowledge brain"
python capture.py --url "https://fortelabs.com/blog/para/"
python capture.py --file "C:/Users/.../meeting-notes.md"
```

### 1.4 Testing (Phase 1)

| Test | Command / Check | Expected |
|---|---|---|
| Text capture | `python capture.py "test note"` | File in `raw/` with `.txt` or `.md` |
| URL capture | `python capture.py --url "https://example.com"` | File with `url` in frontmatter |
| File capture | `python capture.py --file ./some.pdf` | Copied file + metadata |
| Timestamp present | Open any raw file | `captured_at` field exists |
| Unique ID present | Open any raw file | `id` field is UUID format |
| No duplicates lost | Capture same text twice | Both saved; warning logged if hash matches |
| Count check | `ls raw/` | ≥ 10 files (excluding `.gitkeep`) |

### 1.5 Acceptance Criteria

- [ ] `raw/` and `wiki/` folder structure exists
- [ ] One command captures a note, a link, AND a file
- [ ] Every capture has a timestamp + unique ID
- [ ] 10+ real items captured (not test data)

### 1.6 Phase 1 Output

```
raw/
├── 20260709_143022_a3f8b2c1.txt
├── 20260709_143055_d4e9c3a2.md      # URL capture
├── 20260709_143110_f5a0d4b3.pdf     # File copy
└── ... (10+ total)
```

**Do not proceed to Phase 2 until all acceptance criteria are checked.**

---

## Phase 2 — The Librarian (Week 2)

**Goal:** AI classifies raw captures into PARA-organized wiki notes and auto-links related ones.  
**Deliverable:** Ship the Self-Organizing Wiki  
**Badge:** 🏅 The Librarian  
**Estimated time:** 1 week  
**Prerequisite:** Phase 1 complete (10+ items in `raw/`)

### 2.1 Sub-Phases

```
2.1a  Groq API setup + config
2.1b  classify.py — PARA classification
2.1c  link.py — embeddings + auto-linking
2.1d  Pipeline integration + real-data run (15+ items)
```

---

### 2.2 Phase 2.1 — Auto-Classify (The Sorting Hat)

**File:** `classify.py`

#### Tasks

| # | Task | Details | Done |
|---|---|---|---|
| 2.1 | Get Groq API key | Sign up at groq.com; add to `.env` | [ ] |
| 2.2 | `load_raw_captures()` | List files in `raw/` not in manifest | [ ] |
| 2.3 | `read_raw_capture(path)` | Parse frontmatter + body | [ ] |
| 2.4 | `classify_capture(content)` | Groq API → JSON response | [ ] |
| 2.5 | Design LLM prompt | PARA system prompt with examples | [ ] |
| 2.6 | Parse LLM JSON | Extract category, tags, summary, title | [ ] |
| 2.7 | `slugify(title)` | Safe filename: lowercase, hyphens | [ ] |
| 2.8 | `write_wiki_note(meta, content)` | Write to `wiki/{para}/{slug}.md` | [ ] |
| 2.9 | `wiki/.manifest.json` | Track `processed_raw_ids` | [ ] |
| 2.10 | `classify_all()` | Process all unprocessed captures | [ ] |
| 2.11 | Truncate long content | Max ~4000 chars before sending to LLM | [ ] |
| 2.12 | Retry on API failure | Exponential backoff (3 attempts) | [ ] |

#### LLM Prompt Template

```
System:
You are a knowledge organizer. Classify captures using the PARA method:
- projects: active efforts with a deadline
- areas: ongoing responsibilities
- resources: reference material for future use
- archives: inactive/completed items

Return ONLY valid JSON:
{
  "category": "projects|areas|resources|archives",
  "title": "Short descriptive title",
  "tags": ["tag1", "tag2"],
  "summary": "One sentence summary"
}

User:
Classify this capture:
---
{content}
---
```

#### Wiki Note Output Format

```yaml
---
id: "<same uuid as raw>"
raw_id: "<raw capture id>"
para_category: projects
tags: [python, rag]
summary: "One-line summary"
created_at: "<ISO timestamp>"
links: []
---
{original content, cleaned}
```

#### Testing (2.1)

| Test | Command | Expected |
|---|---|---|
| Single classify | `python classify.py --one raw/20260709_....txt` | Wiki file in correct PARA folder |
| Batch classify | `python classify.py` | All raw items processed |
| Manifest updated | Check `wiki/.manifest.json` | All raw IDs listed |
| PARA folders populated | `ls wiki/projects wiki/areas ...` | Notes distributed across categories |
| Tags + summary present | Open any wiki note | Frontmatter complete |

---

### 2.3 Phase 2.2 — Auto-Link (Connect the Dots)

**File:** `link.py`

#### Tasks

| # | Task | Details | Done |
|---|---|---|---|
| 2.13 | Install sentence-transformers | `pip install sentence-transformers` | [ ] |
| 2.14 | `load_embedding_model()` | Lazy-load `all-MiniLM-L6-v2` | [ ] |
| 2.15 | `compute_embedding(text)` | Return numpy vector | [ ] |
| 2.16 | Cache to `embeddings/` | Save `{note_id}.npy` + `index.json` | [ ] |
| 2.17 | `cosine_similarity(a, b)` | Use sklearn or numpy | [ ] |
| 2.18 | `find_related_notes(note, all, threshold)` | Return matches above 0.75 | [ ] |
| 2.19 | `insert_link(note, target, weight)` | Add `## Related` section + markdown link | [ ] |
| 2.20 | Bidirectional links | Link both notes to each other | [ ] |
| 2.21 | Dedup links | Skip if link already exists | [ ] |
| 2.22 | Max links cap | Limit to 5 links per note | [ ] |
| 2.23 | Update frontmatter `links` | Store paths + weights for graph build | [ ] |
| 2.24 | `link_all(threshold=0.75)` | Full pipeline entry point | [ ] |

#### Link Insertion Format

```markdown
## Related
- [[resources/rag-patterns]] (similarity: 0.82)
- [[projects/secondself-mvp]] (similarity: 0.79)
```

#### Threshold Tuning

| Symptom | Action |
|---|---|
| Graph too sparse (few edges) | Lower threshold to `0.65` |
| Too many noisy links | Raise threshold to `0.80` |
| Hub nodes (one note links to everything) | Reduce `max_links` to 3 |

#### Testing (2.2)

| Test | Command | Expected |
|---|---|---|
| Embedding cache | Run `link.py`; check `embeddings/` | `.npy` files created |
| Links inserted | Open wiki notes | `## Related` section present |
| Bidirectional | Note A links B | Note B links A |
| Threshold respected | Check similarity values | All ≥ threshold |
| Graph-ready metadata | Frontmatter `links` array | Paths + weights stored |

---

### 2.4 Phase 2 Integration Run

**Capture 5+ more items** (total pipeline input ≥ 15), then run:

```bash
# 1. Capture new items
python capture.py "new idea about embeddings"
python capture.py --url "https://..."

# 2. Classify all
python classify.py

# 3. Link all
python link.py
```

### 2.5 Acceptance Criteria

- [ ] Any raw capture → category + tags + summary automatically
- [ ] PARA categorization working
- [ ] Embeddings computed per note
- [ ] Related notes auto-linked (no manual tagging)
- [ ] Runs on 15+ real items → organized `wiki/`

### 2.6 Phase 2 Output

```
wiki/
├── projects/
│   └── secondself-mvp.md
├── areas/
│   └── productivity.md
├── resources/
│   └── para-method.md
├── archives/
│   └── old-notes.md
└── .manifest.json

embeddings/
├── <note-id>.npy
└── index.json
```

---

## Phase 3 — The Cartographer (Week 3)

**Goal:** Convert the linked wiki into an interactive, force-directed knowledge graph.  
**Deliverable:** Ship the Living Brain  
**Badge:** 🏅 The Cartographer  
**Estimated time:** 1 week  
**Prerequisite:** Phase 2 complete (15+ linked wiki notes)

### 3.1 Sub-Phases

```
3.1a  build_graph.py — nodes + edges → graph.json
3.1b  static/graph.html — vis-network renderer
3.1c  Standalone graph test (browser)
3.1d  (Optional) Early Streamlit graph tab preview
```

---

### 3.2 Phase 3.1 — Graph Data Model

**File:** `build_graph.py`

#### Tasks

| # | Task | Details | Done |
|---|---|---|---|
| 3.1 | `parse_wiki_notes()` | Walk `wiki/`, load frontmatter + body | [ ] |
| 3.2 | `extract_links(note)` | Parse frontmatter links + `[[wiki-links]]` | [ ] |
| 3.3 | `build_nodes(notes)` | One node per `.md` file | [ ] |
| 3.4 | `build_edges(notes)` | One edge per link; include weight | [ ] |
| 3.5 | Node ID convention | `projects/secondself-mvp` (no extension) | [ ] |
| 3.6 | `content_preview` | First 200 chars of body | [ ] |
| 3.7 | `export_graph()` | Write `graph.json` | [ ] |
| 3.8 | Metadata block | `node_count`, `edge_count`, `generated_at` | [ ] |
| 3.9 | `build_graph()` public API | Returns dict + writes file | [ ] |

#### Node Schema

```json
{
  "id": "projects/secondself-mvp",
  "label": "SecondSelf MVP",
  "para_category": "projects",
  "tags": ["python", "rag"],
  "summary": "...",
  "content_preview": "...",
  "full_path": "wiki/projects/secondself-mvp.md"
}
```

#### Edge Schema

```json
{
  "source": "projects/secondself-mvp",
  "target": "resources/rag-patterns",
  "weight": 0.82,
  "type": "semantic_similarity"
}
```

#### Testing (3.1)

| Test | Command | Expected |
|---|---|---|
| Graph build | `python build_graph.py` | `graph.json` created |
| Node count | Check metadata | Matches wiki `.md` file count |
| Edge count | Check metadata | Matches link count (÷ 2 if bidirectional deduped) |
| Valid JSON | `python -m json.tool graph.json` | No parse errors |
| Preview content | Inspect a node | `content_preview` populated |

---

### 3.3 Phase 3.2 — Interactive Graph

**File:** `static/graph.html` (or inline HTML in `app.py` later)

#### Tasks

| # | Task | Details | Done |
|---|---|---|---|
| 3.10 | Choose library | vis-network (recommended) or Cytoscape.js | [ ] |
| 3.11 | Load graph JSON | Fetch or inline-inject `graph.json` data | [ ] |
| 3.12 | Force-directed layout | Physics simulation enabled | [ ] |
| 3.13 | Node colors by PARA | Projects=blue, Areas=green, Resources=amber, Archives=gray | [ ] |
| 3.14 | Node size by degree | More connections = larger node | [ ] |
| 3.15 | Edge thickness by weight | Higher similarity = thicker edge | [ ] |
| 3.16 | Hover tooltip | Show summary + content preview | [ ] |
| 3.17 | Drag to reposition | Node dragging works | [ ] |
| 3.18 | Zoom + pan | Scroll zoom + background drag | [ ] |
| 3.19 | "Alive" effect | Subtle pulse animation on high-degree nodes | [ ] |
| 3.20 | `render_graph_html(data)` helper | Python function for Streamlit injection | [ ] |

#### PARA Color Map

| Category | Hex |
|---|---|
| projects | `#4A90D9` |
| areas | `#50C878` |
| resources | `#F5A623` |
| archives | `#9B9B9B` |

#### Standalone Test

Open `static/graph.html` in a browser with `graph.json` loaded. Verify interactions before wiring into Streamlit.

#### Testing (3.2)

| Test | Action | Expected |
|---|---|---|
| Renders nodes | Open graph in browser | All wiki notes visible |
| Renders edges | Look for connections | Links shown between related notes |
| Hover | Mouse over node | Tooltip with summary + preview |
| Drag | Click + drag node | Node moves, physics responds |
| Zoom | Scroll wheel | Graph scales in/out |
| Real data | — | Graph built from your notes, not dummy data |

### 3.4 Acceptance Criteria

- [ ] Script builds nodes + edges from notes and exports clean JSON
- [ ] Interactive force-directed graph renders from that JSON
- [ ] Hover reveals note content
- [ ] Drag + zoom work
- [ ] Built from your real notes, not dummy data

### 3.5 Phase 3 Output

```
graph.json          # Generated graph data
static/
└── graph.html      # Standalone interactive renderer
```

---

## Phase 4 — The Oracle (Week 4)

**Goal:** Natural-language Q&A over your knowledge + unified Streamlit app deployed publicly.  
**Deliverable:** Ship SecondSelf  
**Badge:** 🏅 The Oracle  
**Estimated time:** 1 week  
**Prerequisite:** Phase 3 complete (working graph from real notes)

### 4.1 Sub-Phases

```
4.1a  ask.py — RAG retrieval + LLM synthesis
4.1b  app.py — Streamlit UI (graph + ask tabs)
4.1c  Deployment to Streamlit Cloud / HF Spaces
4.1d  End-to-end verification on public URL
```

---

### 4.2 Phase 4.1 — Ask Your Brain (RAG)

**File:** `ask.py`

#### Tasks

| # | Task | Details | Done |
|---|---|---|---|
| 4.1 | `embed_query(question)` | Reuse embedding model from `link.py` | [ ] |
| 4.2 | `load_all_embeddings()` | Read from `embeddings/` cache | [ ] |
| 4.3 | `retrieve_notes(query_vec, top_k=5)` | Cosine similarity ranking | [ ] |
| 4.4 | Score floor | Reject matches below 0.5 similarity | [ ] |
| 4.5 | `build_context(notes)` | Format excerpts for LLM (~2000 tokens) | [ ] |
| 4.6 | `synthesize_answer(question, context)` | Groq API call | [ ] |
| 4.7 | Grounding prompt | "Answer ONLY from provided notes" | [ ] |
| 4.8 | Abstention prompt | "Say you don't know if context insufficient" | [ ] |
| 4.9 | Source citations | Return source paths + scores + excerpts | [ ] |
| 4.10 | `ask(question)` public API | Orchestrate full pipeline | [ ] |
| 4.11 | `@st.cache_resource` for model | Avoid reload on every Streamlit query | [ ] |

#### `ask()` Return Shape

```python
{
    "answer": "Based on your notes about PARA...",
    "sources": [
        {
            "path": "wiki/resources/para-method.md",
            "score": 0.89,
            "excerpt": "PARA stands for Projects, Areas..."
        }
    ],
    "model": "llama3-8b-8192"
}
```

#### Test Questions (use your real notes)

Write 5+ questions you can verify answers for:

```
"What projects am I working on?"
"What resources do I have about productivity?"
"Summarize what I know about RAG"
"What links did I save about PARA?"
```

#### Testing (4.1)

| Test | Command | Expected |
|---|---|---|
| Basic ask | `python ask.py "What projects am I working on?"` | Coherent answer from your notes |
| Sources returned | Check output | ≥ 1 source with score |
| Grounded answer | Ask about something NOT in notes | "I don't have enough information..." |
| Latency | Time a query | < 10 seconds |
| Citations | Read answer | References actual note titles |

---

### 4.3 Phase 4.2 — Streamlit App

**File:** `app.py`

#### Tasks

| # | Task | Details | Done |
|---|---|---|---|
| 4.12 | App skeleton | `streamlit run app.py` starts | [ ] |
| 4.13 | Page config | Title: "SecondSelf", icon: 🧠 | [ ] |
| 4.14 | Tab: Knowledge Graph | Embed `static/graph.html` via `st.components.v1.html` | [ ] |
| 4.15 | Tab: Ask Your Brain | Text input + Ask button | [ ] |
| 4.16 | Display answer | `st.markdown()` for response | [ ] |
| 4.17 | Display sources | Expandable `st.expander()` per source | [ ] |
| 4.18 | Sidebar stats | Node count, edge count, last updated | [ ] |
| 4.19 | Sidebar: Refresh graph | Button → re-run `build_graph.py` | [ ] |
| 4.20 | Loading states | `st.spinner()` during ask() | [ ] |
| 4.21 | Error handling | Graceful message if `graph.json` missing | [ ] |
| 4.22 | (Stretch) Click node → show note | Sidebar detail panel | [ ] |

#### App Layout

```
┌─────────────────────────────────────────────┐
│  🧠 SecondSelf                    [Sidebar] │
├─────────────────────────────────────────────┤
│  [Knowledge Graph]  [Ask Your Brain]        │
├─────────────────────────────────────────────┤
│                                             │
│  Tab content here                           │
│                                             │
└─────────────────────────────────────────────┘
```

#### Testing (4.2 — Local)

| Test | Command | Expected |
|---|---|---|
| App starts | `streamlit run app.py` | Browser opens at localhost:8501 |
| Graph tab | Click "Knowledge Graph" | Interactive graph renders |
| Ask tab | Type question + click Ask | Answer + sources appear |
| Both tabs work | Switch between tabs | No crashes |
| Sidebar stats | Check sidebar | Correct node/edge counts |

---

### 4.4 Phase 4.3 — Deployment

#### Pre-Deploy Checklist

| # | Item | Done |
|---|---|---|
| 4.23 | `requirements.txt` complete and pinned | [ ] |
| 4.24 | `.env.example` documents all secrets | [ ] |
| 4.25 | `GROQ_API_KEY` ready for platform secrets | [ ] |
| 4.26 | Demo/sample data for public repo | [ ] |
| 4.27 | No personal data committed | [ ] |
| 4.28 | `graph.json` generated or committed (demo) | [ ] |
| 4.29 | App runs without local-only paths | [ ] |

#### Deployment Steps (Streamlit Community Cloud)

| Step | Action |
|---|---|
| 1 | Push repo to public GitHub |
| 2 | Go to [share.streamlit.io](https://share.streamlit.io) |
| 3 | Connect GitHub repo |
| 4 | Set main file: `app.py` |
| 5 | Add secret: `GROQ_API_KEY` |
| 6 | Deploy → get public URL |
| 7 | Open URL → verify graph + ask |

#### Alternative: Hugging Face Spaces

| Step | Action |
|---|---|
| 1 | Create new Space → Streamlit SDK |
| 2 | Push code to Space repo |
| 3 | Add `GROQ_API_KEY` in Space secrets |
| 4 | Wait for build → get public URL |

#### Testing (4.3 — Deployed)

| Test | Action | Expected |
|---|---|---|
| Public URL loads | Open deployed URL | App renders without error |
| Graph works | Hover + drag + zoom | Interactive on public URL |
| Ask works | Submit a question | Answer from demo/your notes |
| Cold start | First load after idle | App recovers (may take 30s) |
| Mobile view | Open on phone browser | Usable layout |

### 4.5 Acceptance Criteria

- [ ] `ask()` returns answers synthesized from your own notes (retrieval + LLM)
- [ ] One Streamlit app contains both the graph and the search bar
- [ ] Deployed live with a public URL
- [ ] Full pipeline works end to end in the deployed app

---

## Phase 5 — Final Integration & Delivery

**Goal:** Polish, document, and verify the complete system.  
**Estimated time:** 2–3 days at end of Week 4

### 5.1 Tasks

| # | Task | File | Done |
|---|---|---|---|
| 5.1 | Write README | `README.md` | [ ] |
| 5.2 | Setup instructions | venv, deps, `.env`, Groq key | [ ] |
| 5.3 | Usage guide | Capture → classify → link → graph → ask | [ ] |
| 5.4 | Deploy instructions | Streamlit Cloud / HF Spaces steps | [ ] |
| 5.5 | Demo data or setup script | Sample captures for new users | [ ] |
| 5.6 | E2E verification | Full pipeline on fresh clone | [ ] |
| 5.7 | Public GitHub repo | Push with clean history | [ ] |
| 5.8 | Live URL in README | Link to deployed app | [ ] |
| 5.9 | Architecture link | Reference `architecture.md` | [ ] |

### 5.2 End-to-End Verification Script

Run this on a clean environment to confirm everything works:

```bash
# 1. Setup
python -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env  # add your GROQ_API_KEY

# 2. Capture
python capture.py "E2E test note for SecondSelf"
python capture.py --url "https://example.com"

# 3. Classify
python classify.py

# 4. Link
python link.py

# 5. Graph
python build_graph.py

# 6. Ask
python ask.py "What do my notes contain?"

# 7. App
streamlit run app.py

# 8. Deployed app
# Open public URL → graph + ask both work
```

### 5.3 Final Deliverables

- [ ] Public GitHub repo with clean README + setup instructions
- [ ] Live deployed URL — interactive graph + ask-your-brain search, both working
- [ ] End-to-end flow verified: capture → classify → link → graph → ask
- [ ] All 4 weekly milestones complete

---

## Dependency Graph

```
Phase 0 (Scaffold)
    │
    ▼
Phase 1: capture.py ──► raw/
    │
    ▼
Phase 2.1: classify.py ──► wiki/{para}/
    │
    ▼
Phase 2.2: link.py ──► wiki/ (linked) + embeddings/
    │
    ▼
Phase 3.1: build_graph.py ──► graph.json
    │
    ▼
Phase 3.2: static/graph.html (interactive)
    │
    ├──────────────────┐
    ▼                  ▼
Phase 4.1: ask.py   Phase 4.2: app.py
    │                  │
    └────────┬─────────┘
             ▼
Phase 4.3: Deploy ──► Public URL
             │
             ▼
Phase 5: README + E2E + GitHub
```

### Module Dependency Matrix

| Module | Depends On | Produces |
|---|---|---|
| `config.py` | — | Paths, env vars |
| `capture.py` | `config.py` | Files in `raw/` |
| `classify.py` | `raw/`, Groq API | Files in `wiki/` |
| `link.py` | `wiki/`, sentence-transformers | Linked `wiki/`, `embeddings/` |
| `build_graph.py` | `wiki/` | `graph.json` |
| `ask.py` | `wiki/`, `embeddings/`, Groq API | Answer dict |
| `app.py` | `graph.json`, `ask.py` | Web UI |

---

## Command Reference

### Daily Workflow (after full build)

```bash
# Capture something new
python capture.py "new thought"
python capture.py --url "https://interesting-article.com"
python capture.py --file ./document.pdf

# Process pipeline
python classify.py          # raw → wiki
python link.py              # auto-link wiki notes
python build_graph.py       # wiki → graph.json

# Explore
streamlit run app.py        # local UI
python ask.py "your question here"  # CLI ask
```

### Per-Phase Commands

| Phase | Primary Commands |
|---|---|
| 0 | `pip install -r requirements.txt` |
| 1 | `python capture.py "note"` / `--url` / `--file` |
| 2 | `python classify.py` → `python link.py` |
| 3 | `python build_graph.py` → open `static/graph.html` |
| 4 | `streamlit run app.py` → deploy |
| 5 | E2E script above |

---

## Testing Strategy

### Test Data Policy

| Phase | Data Rule |
|---|---|
| 1 | ≥ 10 real captures (your notes, links, files) |
| 2 | ≥ 15 real items through full classify + link |
| 3 | Graph from your real wiki (no dummy nodes) |
| 4 | Ask questions you know the answers to |
| 5 | E2E on fresh clone with demo/sample data |

### Per-Module Smoke Tests

| Module | Quick Test |
|---|---|
| `capture.py` | Capture 1 note; verify file + frontmatter |
| `classify.py` | Classify 1 raw file; verify wiki output |
| `link.py` | Run on 3+ notes; verify `## Related` section |
| `build_graph.py` | Verify `graph.json` node/edge counts |
| `ask.py` | Ask 1 known question; verify sources |
| `app.py` | Both tabs load without error |

### Regression Checklist (before deploy)

- [ ] New capture → classify → appears in correct PARA folder
- [ ] Link pipeline does not duplicate existing links
- [ ] Graph rebuilds after new notes added
- [ ] Ask returns grounded answers with sources
- [ ] Deployed app matches local behavior

---

## Troubleshooting Guide

| Problem | Likely Cause | Fix |
|---|---|---|
| `GROQ_API_KEY` error | Missing or invalid key | Check `.env`; verify at groq.com |
| Empty `wiki/` after classify | Manifest thinks all processed | Delete `wiki/.manifest.json`; re-run |
| No links created | Threshold too high | Lower `LINK_THRESHOLD` to 0.65 |
| Too many noisy links | Threshold too low | Raise to 0.80; reduce `max_links` |
| `graph.json` empty | No wiki notes or links | Run classify + link first |
| Graph does not render | JSON not loaded in HTML | Check fetch path; inline JSON for Streamlit |
| Slow first ask() | Embedding model downloading | Wait for download; use `@st.cache_resource` |
| Streamlit graph blank | CORS or path issue | Inline `graph.json` into HTML component |
| Deployed app crashes | Missing secret or dep | Check platform logs; verify `requirements.txt` |
| PDF capture fails classify | Binary content sent to LLM | Extract text only; truncate before classify |

---

## Master Checklist

### Phase 0 — Scaffold
- [ ] Directory structure created
- [ ] `requirements.txt` + `.gitignore` + `.env.example`
- [ ] `config.py` working
- [ ] Virtual environment set up

### Phase 1 — The Archivist 🏅
- [ ] `capture.py` handles note, URL, and file
- [ ] Timestamp + unique ID on every capture
- [ ] 10+ real items in `raw/`

### Phase 2 — The Librarian 🏅
- [ ] `classify.py` — PARA + tags + summary
- [ ] `link.py` — embeddings + auto-links
- [ ] 15+ real items in organized `wiki/`

### Phase 3 — The Cartographer 🏅
- [ ] `build_graph.py` exports `graph.json`
- [ ] Interactive graph with hover, drag, zoom
- [ ] Built from real notes

### Phase 4 — The Oracle 🏅
- [ ] `ask()` — RAG over your notes
- [ ] `app.py` — graph + ask in one Streamlit app
- [ ] Deployed with public URL

### Phase 5 — Final Delivery
- [ ] README with setup + usage + deploy instructions
- [ ] Public GitHub repo
- [ ] E2E verified: capture → classify → link → graph → ask
- [ ] Live URL working

---

## Suggested Weekly Schedule

| Day | Phase | Focus |
|---|---|---|
| Mon | 0 + 1 start | Scaffold + `capture.py` core utilities |
| Tue | 1 | URL + file capture + CLI |
| Wed | 1 | Real-data capture sprint (10+ items) |
| Thu | 1 | Polish + Phase 1 acceptance |
| Fri | 2 start | Groq setup + `classify.py` |
| Mon | 2 | `classify.py` complete + test |
| Tue | 2 | `link.py` embeddings |
| Wed | 2 | `link.py` linking + threshold tuning |
| Thu | 2 | 15+ items through full pipeline |
| Fri | 2 | Phase 2 acceptance |
| Mon | 3 | `build_graph.py` |
| Tue | 3 | `static/graph.html` + vis-network |
| Wed | 3 | Hover, drag, zoom, colors |
| Thu | 3 | Phase 3 acceptance |
| Fri | 4 start | `ask.py` RAG pipeline |
| Mon | 4 | `ask.py` testing with real questions |
| Tue | 4 | `app.py` Streamlit UI |
| Wed | 4 | Deploy to Streamlit Cloud |
| Thu | 4 | E2E on deployed URL |
| Fri | 5 | README + GitHub + final delivery |

---

*Document version: 1.0 — aligned with `architecture.md` and `docs/problem_statement.md`*
