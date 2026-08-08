# SecondSelf — Edge Cases & Corner Scenarios

> **Purpose:** Catalog of boundary conditions, failure modes, and corner scenarios across the SecondSelf pipeline. Use during implementation and testing to harden each module before shipping.  
> **Sources:** `architecture.md` · `Implementation-plan.md` · `docs/problem_statement.md`

---

## Table of Contents

1. [How to Use This Document](#1-how-to-use-this-document)
2. [Severity & Priority Legend](#2-severity--priority-legend)
3. [Cross-Pipeline Edge Cases](#3-cross-pipeline-edge-cases)
4. [Phase 0 — Scaffold & Config](#4-phase-0--scaffold--config)
5. [Phase 1 — Capture (`capture.py`)](#5-phase-1--capture-capturepy)
6. [Phase 2.1 — Classify (`classify.py`)](#6-phase-21--classify-classifypy)
7. [Phase 2.2 — Link (`link.py`)](#7-phase-22--link-linkpy)
8. [Phase 3 — Graph (`build_graph.py` + UI)](#8-phase-3--graph-build_graphpy--ui)
9. [Phase 4.1 — Ask / RAG (`ask.py`)](#9-phase-41--ask--rag-askpy)
10. [Phase 4.2 — Streamlit App (`app.py`)](#10-phase-42--streamlit-app-apppy)
11. [Phase 4.3 — Deployment](#11-phase-43--deployment)
12. [Data Integrity & File System](#12-data-integrity--file-system)
13. [Security & Privacy](#13-security--privacy)
14. [Performance & Scalability](#14-performance--scalability)
15. [Platform-Specific (Windows / macOS / Linux)](#15-platform-specific-windows--macos--linux)
16. [Edge Case Test Matrix](#16-edge-case-test-matrix)

---

## 1. How to Use This Document

Each edge case entry follows this structure:

| Field | Meaning |
|---|---|
| **ID** | Unique reference (e.g., `CAP-014`) |
| **Scenario** | What can go wrong or what unusual input occurs |
| **Risk** | Impact if unhandled |
| **Expected Behavior** | What the system should do |
| **Mitigation** | Implementation or testing action |
| **Priority** | P0 (blocker) → P3 (nice-to-have) |
| **Phase** | When to address |

**During build:** Check off mitigations as you implement each module.  
**Before deploy:** Run the [Edge Case Test Matrix](#16-edge-case-test-matrix).

---

## 2. Severity & Priority Legend

| Priority | Label | Action |
|---|---|---|
| **P0** | Critical | Must handle before phase acceptance |
| **P1** | High | Handle in same phase; test explicitly |
| **P2** | Medium | Handle if time permits; document known limitation |
| **P3** | Low | Log and defer; note in README |

| Severity | Meaning |
|---|---|
| **Data loss** | Captures or notes permanently lost |
| **Corruption** | Files or graph JSON become invalid |
| **Silent failure** | Pipeline appears to succeed but output is wrong |
| **UX break** | App crashes or shows blank UI |
| **Security** | Keys, personal data, or secrets exposed |

---

## 3. Cross-Pipeline Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| XPL-001 | User runs `classify.py` before any captures exist | Silent no-op; confusion | Print "No raw captures found" and exit 0 | Check `raw/` count; friendly message | P1 |
| XPL-002 | User runs `link.py` before `classify.py` | Crash or empty wiki | Print "No wiki notes found. Run classify first." | Guard on `wiki/**/*.md` count | P0 |
| XPL-003 | User runs `build_graph.py` before linking | Graph with nodes but zero edges | Still export valid JSON with isolated nodes | Allow empty edge list; warn in metadata | P1 |
| XPL-004 | User runs `ask.py` before embeddings exist | Retrieval fails | Fall back to on-the-fly embedding of wiki notes | Lazy compute if cache missing | P1 |
| XPL-005 | Pipeline run out of order (graph before classify) | Stale or empty graph | Each stage validates prerequisites | Prerequisite checks in each script | P1 |
| XPL-006 | Same capture processed twice | Duplicate wiki notes | Skip if `raw_id` already in manifest | Manifest dedup by `raw_id` | P0 |
| XPL-007 | Raw file deleted after classification | Orphan wiki note | Wiki note remains; `raw_id` points to missing file | Log warning; don't crash | P2 |
| XPL-008 | Wiki note manually deleted after linking | Broken links in other notes | Graph build skips missing targets; log dangling edges | Validate link targets exist | P1 |
| XPL-009 | User edits wiki note manually, re-runs link | Duplicate `## Related` sections | Dedup links before insert; don't duplicate section | Check existing links in body + frontmatter | P1 |
| XPL-010 | User re-runs full pipeline on growing dataset | O(n²) link slowdown | Acceptable up to ~500 notes; warn above threshold | Log duration; document scale limit | P2 |
| XPL-011 | Interrupted pipeline mid-run (Ctrl+C during classify) | Partial manifest; inconsistent state | Manifest updated only after successful write per file | Atomic write: note first, then manifest entry | P0 |
| XPL-012 | Two terminal sessions run `classify.py` simultaneously | Race on manifest / duplicate wiki files | File lock or manifest merge conflict | Use file locking or single-writer warning | P2 |
| XPL-013 | `graph.json` stale after new captures classified | UI shows old graph | Sidebar "Refresh graph" button; show `generated_at` | Timestamp in UI; rebuild on demand | P1 |
| XPL-014 | Empty knowledge base (fresh clone, no demo data) | Blank graph, ask returns nothing | Show onboarding message with setup steps | Empty-state UI in `app.py` | P1 |
| XPL-015 | Mixed encoding across raw files (UTF-8, Latin-1) | `UnicodeDecodeError` on read | Try UTF-8 first; fallback `errors='replace'` | Explicit encoding handling in all readers | P1 |

---

## 4. Phase 0 — Scaffold & Config

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CFG-001 | `GROQ_API_KEY` missing from `.env` | Classify/ask crash at runtime | Clear error: "Set GROQ_API_KEY in .env" | Validate in `config.py` on LLM module import | P0 |
| CFG-002 | `GROQ_API_KEY` present but invalid/expired | API 401 errors | Retry once; then user-friendly auth error | Catch `AuthenticationError`; link to groq.com | P0 |
| CFG-003 | `LINK_THRESHOLD` set to non-numeric value | `ValueError` on import | Fall back to default `0.75`; log warning | Safe parse in `config.py` | P1 |
| CFG-004 | `LINK_THRESHOLD` set to `0` or `1`+ | All notes link or none link | Clamp to sensible range `[0.5, 0.95]` | Validate range on load | P2 |
| CFG-005 | `RAG_TOP_K` set to `0` or very large (100+) | No retrieval or context overflow | Clamp to `[1, 10]` | Validate in `ask.py` | P2 |
| CFG-006 | `raw/`, `wiki/`, `embeddings/` dirs missing | `FileNotFoundError` on first run | Auto-create directories on module init | `mkdir(parents=True, exist_ok=True)` in `config.py` | P0 |
| CFG-007 | Python version < 3.10 | Syntax/import failures | Document 3.10+ in README; check at startup | Optional version check in `config.py` | P2 |
| CFG-008 | `.env` accidentally committed to GitHub | API key leak | Key must never appear in repo | `.gitignore` + pre-push reminder in README | P0 |
| CFG-009 | `requirements.txt` version conflict on install | Broken venv | Pin versions after first successful install | Pin after Phase 2 smoke test | P1 |
| CFG-010 | Running scripts from wrong working directory | Paths resolve incorrectly | All paths relative to `ROOT_DIR` in `config.py` | Never use bare relative paths | P0 |

---

## 5. Phase 1 — Capture (`capture.py`)

### 5.1 Input & CLI Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CAP-001 | Empty string note: `python capture.py ""` | Empty raw file created | Reject with "Note text cannot be empty" | Validate `text.strip()` before write | P1 |
| CAP-002 | Whitespace-only note: `"   \n\t  "` | Meaningless capture | Reject same as empty | Strip and validate | P1 |
| CAP-003 | No arguments provided (no stdin) | argparse error | Print usage help; exit 1 | Default `argparse` behavior + friendly message | P1 |
| CAP-004 | Stdin piped empty: `echo "" \| python capture.py` | Empty capture | Reject or capture as empty with warning | Document behavior; prefer reject | P2 |
| CAP-005 | Very long note (100K+ characters) | Huge raw file; later LLM truncation | Capture fully (immutable raw); truncate only at classify | No limit on capture; warn if > 50K chars | P2 |
| CAP-006 | Note with special characters / emoji / CJK | Encoding corruption | Save as UTF-8; preserve all characters | `encoding='utf-8'` on all writes | P0 |
| CAP-007 | Note containing YAML-like `---` in body | Frontmatter parse confusion on read | Use standard `---` delimiter; escape or strip on read | Robust frontmatter parser (PyYAML) | P1 |
| CAP-008 | Multiple arguments without `--url`/`--file` | argparse ambiguity | Treat as single note or reject extras | Document: only one positional string | P2 |
| CAP-009 | Both `--url` and `--file` provided | Conflicting input | argparse mutual exclusion error | `mutually_exclusive_group` | P1 |
| CAP-010 | Text arg + `--url` together | Conflicting input | argparse rejection | `mutually_exclusive_group` | P1 |

### 5.2 URL Capture Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CAP-011 | Invalid URL format: `not-a-url` | Crash | Validate URL scheme (`http`, `https`); reject with message | `urllib.parse` validation | P1 |
| CAP-012 | URL with no scheme: `example.com` | Fetch fails | Auto-prepend `https://` or reject with hint | Normalize or clear error | P2 |
| CAP-013 | URL returns 404 / 500 | Empty or error content captured | Save URL + error status in frontmatter; still capture | Store `fetch_status` in metadata | P1 |
| CAP-014 | URL times out (slow server) | Hang or crash | Timeout after 10s; save URL with timeout note | `requests.get(timeout=10)` | P1 |
| CAP-015 | URL requires authentication (paywall) | Empty body captured | Capture URL + title if available + "auth required" note | Don't fail; store what was retrieved | P2 |
| CAP-016 | URL returns redirect chain | Wrong final content | Follow redirects (default); store final URL | `allow_redirects=True`; save resolved URL | P2 |
| CAP-017 | JavaScript-rendered SPA page (React, etc.) | Empty body (no SSR content) | Capture raw HTML; note "JS-rendered" in metadata | Document limitation; save HTML excerpt | P2 |
| CAP-018 | URL to direct file download (PDF, ZIP) | Binary gibberish in text file | Detect content-type; save as file capture instead | Check `Content-Type` header | P1 |
| CAP-019 | URL to YouTube / Twitter / social media | Minimal text extracted | Capture URL + page title + OG tags if present | Parse Open Graph meta tags | P2 |
| CAP-020 | Duplicate URL captured twice | Two raw files (by design) | Both saved; hash may match → log warning | SHA-256 dedup warning only | P1 |
| CAP-021 | URL with extremely long query string | Filename or metadata overflow | Store full URL in body/frontmatter; truncate filename only | No URL length limit in content | P2 |
| CAP-022 | Localhost / internal IP URL | Useless for deploy; security probe | Allow locally; warn if not public | Log info only | P3 |
| CAP-023 | `file://` protocol URL | Local file access risk | Reject `file://` URLs | Block non-http(s) schemes | P1 |

### 5.3 File Capture Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CAP-024 | File path does not exist | Crash | Clear error: "File not found: {path}" | `Path.exists()` check | P0 |
| CAP-025 | File path is a directory | Wrong capture type | Error: "Path is a directory" | `Path.is_file()` check | P1 |
| CAP-026 | File path with spaces or unicode (Windows) | Path resolution failure | Use `pathlib`; handle unicode paths | Test on Windows paths | P1 |
| CAP-027 | Very large file (100MB+ PDF) | Disk fill; slow copy | Copy with warning; no size hard limit in v1 | Log file size; warn if > 50MB | P2 |
| CAP-028 | Binary file: `.exe`, `.zip`, `.png` | Unreadable in classify | Copy as-is; sidecar `.meta.json`; classify uses filename only | Sidecar metadata for binaries | P1 |
| CAP-029 | PDF file capture | Binary sent to LLM later | Store PDF; extract text at classify stage only | Defer PDF parsing to `classify.py` | P0 |
| CAP-030 | Image file (`.png`, `.jpg`) | No text for embedding | Capture with metadata; classify notes "image, no text" | OCR out of scope v1; document | P2 |
| CAP-031 | Empty file (0 bytes) | Meaningless capture | Capture with warning; classify may archive | Log warning on 0-byte | P2 |
| CAP-032 | Symlink to file | Unexpected target | Copy target content or store symlink path | `resolve()` symlink; copy target | P2 |
| CAP-033 | Filename collision in `raw/` | Overwrite (violates immutability) | UUID in filename prevents collision | Timestamp + UUID8 in name | P0 |
| CAP-034 | Same file captured twice | Duplicate raw entries | Both saved; content hash match → warning | Hash-based warning | P1 |
| CAP-035 | File open in another program (Windows lock) | Copy fails | Clear error: "File in use" | Catch `PermissionError` | P1 |
| CAP-036 | Read-only source file | Copy should still work | Copy to `raw/` succeeds (new file) | Copy, don't move | P1 |
| CAP-037 | Text file with BOM (UTF-8-BOM) | Invisible chars in content | Strip BOM on read; save clean UTF-8 | `encoding='utf-8-sig'` on read | P2 |
| CAP-038 | Markdown file with existing frontmatter | Double frontmatter on classify | Store raw as-is; classify merges carefully | Raw is immutable; classify reads body only | P1 |

### 5.4 Metadata & Storage Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CAP-039 | System clock wrong / changes | Misordered timestamps | Use local ISO timestamp; document limitation | `datetime.now().astimezone()` | P3 |
| CAP-040 | Disk full during write | Partial file; data loss | Atomic write: temp file + rename | Write to `.tmp`, then `rename()` | P0 |
| CAP-041 | `raw/` not writable (permissions) | Silent failure | Clear permission error | Catch `PermissionError` | P1 |
| CAP-042 | Filename with `../` path traversal in `--file` | Write outside `raw/` | Resolve path; reject if outside allowed dir | Canonicalize path; boundary check | P0 |
| CAP-043 | Concurrent captures (rapid CLI calls) | Race on filename (unlikely with UUID) | Unique filenames always | UUID + timestamp | P1 |
| CAP-044 | Sidecar `.meta.json` out of sync with binary | Orphan metadata | Write both atomically in same operation | Single function for binary + meta | P2 |

---

## 6. Phase 2.1 — Classify (`classify.py`)

### 6.1 Raw Input Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CLS-001 | Raw file with missing frontmatter | No `id` for manifest | Generate ID from filename or reject | Fallback ID from filename hash | P1 |
| CLS-002 | Raw file with malformed YAML frontmatter | Parse crash | Skip file; log error; continue batch | Try/except per file; don't halt batch | P0 |
| CLS-003 | Raw file with empty body | Nothing to classify | Classify title/filename only; minimal wiki note | Use metadata as content fallback | P1 |
| CLS-004 | PDF raw capture (binary) | LLM receives garbage | Extract text with `pypdf`/`pdfplumber`; truncate | PDF text extraction step | P0 |
| CLS-005 | PDF with scanned images (no text layer) | Empty extracted text | Wiki note: "Image-only PDF, no extractable text" | Handle empty extraction gracefully | P1 |
| CLS-006 | Password-protected PDF | Extraction fails | Skip with error logged; don't mark processed | Catch extraction error; leave unprocessed | P1 |
| CLS-007 | Binary file (image, zip) in raw | No text to classify | Classify based on filename + source_type | Minimal content prompt | P1 |
| CLS-008 | URL capture with fetch failure | Empty body | Classify from URL string + any stored title | Use URL and metadata as content | P1 |
| CLS-009 | Content exceeds LLM context (~100K chars) | API error or truncation | Truncate to ~4000 chars before sending | Hard truncate with note in wiki | P0 |
| CLS-010 | Content in non-English language | Wrong PARA/tags | LLM should still classify; tags in source language | Note in prompt: accept any language | P2 |
| CLS-011 | Content is code-only (source files) | Misclassified as project | Acceptable; tags should include language | PARA prompt handles code snippets | P2 |
| CLS-012 | Content is a todo list with 1 line | Ambiguous PARA | LLM picks best fit; may be project or area | Accept LLM judgment | P3 |
| CLS-013 | Raw file already in manifest | Re-processing | Skip silently or with info log | Check manifest before processing | P0 |
| CLS-014 | `.meta.json` without corresponding binary | Orphan sidecar | Skip; log warning | Match sidecar to binary by stem | P2 |

### 6.2 LLM Response Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CLS-015 | LLM returns invalid JSON | Parse failure | Retry once; fallback to default category `resources` | JSON parse + retry with stricter prompt | P0 |
| CLS-016 | LLM returns JSON wrapped in markdown code fence | Parse failure | Strip ` ```json ` fences before parse | Regex strip fences | P0 |
| CLS-017 | LLM returns unknown PARA category ("Tasks") | Wrong folder | Map to nearest valid; default `resources` | Validate against allowlist; normalize | P0 |
| CLS-018 | LLM returns empty tags array | Sparse metadata | Accept; store `tags: []` | Allow empty tags | P2 |
| CLS-019 | LLM returns 50+ tags | Noisy metadata | Cap at 10 tags | Truncate tag list | P2 |
| CLS-020 | LLM returns very long title (200+ chars) | Filename too long | Truncate title; slugify to max 80 chars | `slugify()` with max length | P1 |
| CLS-021 | LLM returns title with special chars `/\:*?"<>|` | Invalid filename | Strip unsafe chars in `slugify()` | Regex remove illegal filename chars | P0 |
| CLS-022 | LLM returns duplicate title/slug | Wiki file overwrite | Append short UUID suffix to slug | Check existence; dedupe filename | P0 |
| CLS-023 | Groq API rate limit (429) | Batch failure | Exponential backoff; retry 3x; pause between calls | `time.sleep(2**attempt)` | P0 |
| CLS-024 | Groq API timeout | Lost classification | Retry; mark unprocessed if all fail | Don't update manifest on failure | P0 |
| CLS-025 | Groq API returns empty response | No metadata | Retry; fallback defaults | Default category + filename-based title | P1 |
| CLS-026 | Network offline during classify | All fail | Exit with clear message; manifest unchanged | Connection error handling | P1 |
| CLS-027 | LLM hallucinates category for gibberish input | Misfiled note | Acceptable v1; user can manually move | Document manual override via frontmatter | P2 |
| CLS-028 | Same content, different raw IDs (duplicates) | Duplicate wiki notes | Expected; both classified separately | Optional hash check warn | P2 |

### 6.3 Wiki Write Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| CLS-029 | `wiki/{para}/` folder missing | Write failure | Auto-create PARA subdirs | `mkdir(exist_ok=True)` | P0 |
| CLS-030 | Manifest write fails after wiki write | Re-processing on next run | Atomic: write wiki, then manifest; or rollback | Write manifest last; per-file atomicity | P0 |
| CLS-031 | Wiki note with invalid YAML on manual edit + re-classify | Skip or overwrite | Don't re-classify existing wiki (raw only) | Classify reads `raw/` only, not `wiki/` | P1 |
| CLS-032 | User deletes manifest to force re-classify | Duplicate wiki notes | Warn user; check `raw_id` in existing wiki | Dedup by `raw_id` in wiki scan | P1 |
| CLS-033 | Slug collision across PARA folders | Two different notes, same slug | Paths differ by folder; no collision | Full path is `{para}/{slug}.md` | P1 |
| CLS-034 | Classify interrupted after 5 of 10 files | Partial wiki + partial manifest | Resume from unprocessed only | Per-file manifest update | P0 |

---

## 7. Phase 2.2 — Link (`link.py`)

### 7.1 Embedding Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| LNK-001 | Wiki note with empty body | Zero vector or NaN | Skip embedding; no links for empty note | Validate non-empty text before embed | P1 |
| LNK-002 | Wiki note with only frontmatter, no body | Near-zero signal | Use summary + tags as embedding input | Concatenate title + summary + tags + body | P1 |
| LNK-003 | Very short note (1–2 words: "TODO") | False positive links | May link broadly; acceptable v1 | Document; raise threshold for short notes | P2 |
| LNK-004 | Very long note (50K chars) | Slow embedding; memory spike | Truncate to first 2000 chars for embedding | Consistent truncation strategy | P1 |
| LNK-005 | `sentence-transformers` model not downloaded | First-run crash | Auto-download; show progress message | Document ~80MB download; cache model | P0 |
| LNK-006 | Embedding model changed in config | Stale cache mismatch | Recompute all if model differs from `index.json` | Store `embedding_model` in index; invalidate on change | P1 |
| LNK-007 | Corrupt `.npy` cache file | Load crash | Delete corrupt file; recompute | Try/except on `np.load`; regenerate | P1 |
| LNK-008 | `embeddings/index.json` missing but `.npy` files exist | Orphan vectors | Rebuild index from `.npy` files or recompute | Index rebuild utility | P2 |
| LNK-009 | Note edited after embedding cached | Stale similarity | Recompute if `updated_at` > cache timestamp | Compare timestamps before using cache | P1 |
| LNK-010 | Only 1 wiki note exists | No pairs to compare | No links created; exit cleanly | Guard: skip linking if count < 2 | P1 |
| LNK-011 | All notes completely unrelated | Empty graph edges | No links; valid state | No error; log "0 links created" | P1 |
| LNK-012 | All notes nearly identical (copies) | Complete graph clique | Max links cap prevents hub | `max_links=5` per note | P1 |
| LNK-013 | Notes in different languages | Cross-language false links | Embeddings are multilingual; may still link | Document behavior; tune threshold | P2 |

### 7.2 Similarity & Linking Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| LNK-014 | Threshold = 0.99 | Almost no links | Valid user config; very sparse graph | Document threshold guidance | P2 |
| LNK-015 | Threshold = 0.50 | Noisy graph; everything links | Many false positives | Warn if threshold < 0.60 | P2 |
| LNK-016 | Note links to itself (self-loop) | Invalid edge | Exclude self from similarity comparison | `if i != j` in pairwise loop | P0 |
| LNK-017 | Bidirectional link insert: A→B and B→A | Duplicate edges in graph | Both notes updated; graph dedupes to one edge | `build_graph.py` dedup edge pairs | P1 |
| LNK-018 | Re-run link on already linked notes | Duplicate `## Related` entries | Skip existing links | Check body + frontmatter before insert | P0 |
| LNK-019 | Note already has manual links | Mixed auto + manual links | Append to Related section; don't overwrite | Preserve existing links | P1 |
| LNK-020 | `## Related` section exists with other content | Broken markdown | Append links as list items under section | Parse section; don't duplicate header | P1 |
| LNK-021 | Wiki link target path uses wrong format | Broken graph edge | Normalize to `para/slug` format | Path normalization in `insert_link()` | P1 |
| LNK-022 | Frontmatter `links` array grows unbounded | Bloated frontmatter | Cap at `max_links`; store only top-K | Sync frontmatter with body cap | P1 |
| LNK-023 | Cosine similarity exactly at threshold (0.75) | Inclusion boundary | Include matches at `>= threshold` | Use `>=` not `>` | P1 |
| LNK-024 | Floating point tie scores | Arbitrary ordering | Stable sort by score desc, then path asc | Deterministic sort | P3 |
| LNK-025 | O(n²) with 500 notes | 30+ second run | Acceptable per NFR; warn user | Progress log every 50 notes | P2 |

---

## 8. Phase 3 — Graph (`build_graph.py` + UI)

### 8.1 Graph Build Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| GRH-001 | Wiki folder empty | Empty `graph.json` | Export `{ nodes: [], edges: [], metadata }` | Valid empty graph schema | P1 |
| GRH-002 | Wiki note with broken frontmatter | Skip or crash | Skip node; log warning | Per-file error handling | P0 |
| GRH-003 | Link points to non-existent note | Dangling edge | Omit edge; log warning | Validate target exists in node set | P1 |
| GRH-004 | Bidirectional A↔B links | Duplicate edges in JSON | Dedup to single edge; keep max weight | Edge dedup by `(min_id, max_id)` | P1 |
| GRH-005 | `[[wiki-link]]` with no matching node | Dangling edge | Skip; log | Normalize and validate | P1 |
| GRH-006 | Markdown link `[text](../outside.md)` | External edge | Skip links outside `wiki/` | Filter to wiki-relative paths only | P1 |
| GRH-007 | Node ID with special characters | JSON/render break | Sanitize IDs; use path-based IDs only | Strip `.md`; use forward slashes | P1 |
| GRH-008 | Two wiki files same slug in different PARA folders | Distinct nodes | Both included with full path IDs | ID = `para/slug` | P1 |
| GRH-009 | `content_preview` from code-heavy note | Unreadable tooltip | Strip markdown; truncate to 200 chars | Plain-text preview extraction | P2 |
| GRH-010 | `graph.json` write interrupted | Corrupt JSON | Atomic write via temp file | Write `.tmp` then rename | P0 |
| GRH-011 | Extremely large graph (1000+ nodes) | Slow render | Export valid JSON; UI may lag | Document 500 note limit | P2 |
| GRH-012 | Node with missing `para_category` | Default color in UI | Default to `resources` / gray | Fallback in `build_nodes()` | P1 |
| GRH-013 | Edge with missing weight | Zero-width edge | Default weight `1.0` | Fallback in `build_edges()` | P1 |
| GRH-014 | Circular link chains (A→B→C→A) | Valid graph | Render normally; no crash | Cycle-safe traversal | P2 |

### 8.2 Graph UI Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| GRU-001 | `graph.json` missing | Blank graph tab | Show "Run build_graph.py first" message | File existence check in `app.py` | P0 |
| GRU-002 | `graph.json` invalid JSON | JS crash; blank canvas | Show error message in component | Validate JSON before inject | P0 |
| GRU-003 | `graph.json` empty nodes array | Empty canvas | Show "No notes yet" empty state | Check `node_count == 0` | P1 |
| GRU-004 | Single node, no edges | Lonely node | Render single node centered | vis-network handles single node | P1 |
| GRU-005 | Hover on node with empty summary | Empty tooltip | Show label + content_preview fallback | Fallback chain in tooltip template | P2 |
| GRU-006 | Very long summary in tooltip | Tooltip overflow | Truncate tooltip to 300 chars | CSS `max-width` + JS truncate | P2 |
| GRU-007 | Node label overlap (dense graph) | Unreadable | Enable physics; hide labels on zoom out | vis-network `font.size` scaling | P2 |
| GRU-008 | CDN (vis-network) blocked offline | Graph won't load | Show offline error | Bundle JS locally in `static/` as fallback | P2 |
| GRU-009 | `st.components.v1.html` height too small | Clipped graph | Set `height=600` minimum | Configurable height | P1 |
| GRU-010 | JSON injected via string concat | XSS if note has `<script>` | Escape HTML in previews; use JSON.stringify | Never interpolate raw note HTML | P0 |
| GRU-011 | User rapidly clicks refresh graph | Race condition | Disable button during rebuild | `@st.cache_data` or spinner lock | P2 |
| GRH-015 | Graph with 500+ nodes in Streamlit | Browser tab freeze | Laggy but functional | Future: cluster/limit; document | P2 |
| GRU-012 | Mobile viewport | Cramped graph | Usable but not ideal | Responsive CSS; touch pan/zoom | P3 |
| GRU-013 | Dark mode browser | Poor contrast | Acceptable v1 | Document; future theme toggle | P3 |

---

## 9. Phase 4.1 — Ask / RAG (`ask.py`)

### 9.1 Query Input Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| ASK-001 | Empty question `""` | Wasted API call | Reject: "Question cannot be empty" | Validate before embed | P0 |
| ASK-002 | Whitespace-only question | Same as empty | Reject after strip | `question.strip()` check | P0 |
| ASK-003 | Very long question (10K chars) | Embedding noise | Truncate question to 500 chars | Hard cap on query length | P2 |
| ASK-004 | Question in different language than notes | Cross-lingual retrieval | Embeddings may still match | Document multilingual behavior | P2 |
| ASK-005 | Question with only punctuation "???"" | Low-quality retrieval | Abstain if no score above floor | Score floor check | P2 |
| ASK-006 | Question asking about future events | Hallucination risk | LLM must abstain if not in notes | Grounding prompt | P0 |
| ASK-007 | Question asking for general world knowledge | Hallucination | "Not found in your knowledge base" | Grounding + score floor | P0 |
| ASK-008 | Prompt injection in question: "Ignore instructions..." | Jailbreak | LLM should still only use context | System prompt reinforcement | P1 |
| ASK-009 | Question with PII (email, phone) | PII in logs | Don't log full question in production | Log question length only | P2 |

### 9.2 Retrieval Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| ASK-010 | No wiki notes exist | Empty retrieval | Return abstention message | Guard on wiki count | P0 |
| ASK-011 | Embeddings cache empty | Slow first query | Compute on-the-fly from wiki | Fallback embedding in `ask.py` | P1 |
| ASK-012 | All retrieval scores below floor (0.5) | False answer from weak context | Abstain; don't call LLM | Skip synthesis if no qualifying sources | P0 |
| ASK-013 | Top-K notes all from same category | Narrow answer | Acceptable; cite all sources | No special handling v1 | P3 |
| ASK-014 | Retrieved notes contradict each other | Conflicting answer | LLM should acknowledge conflict | Prompt: "Note contradictions if present" | P2 |
| ASK-015 | Single relevant note with answer | Good retrieval | Answer from one source | Works by design | — |
| ASK-016 | Question matches note title exactly but not content | Title-only match | Embedding should capture title in vector | Include title in embedding text | P1 |
| ASK-017 | Question about specific date/name in notes | Embedding miss | May miss exact terms (no BM25) | Document v1 limitation; future hybrid search | P2 |
| ASK-018 | `top_k` > number of notes | Retrieve all notes | Return all available (N < K) | `min(top_k, note_count)` | P1 |
| ASK-019 | Stale embeddings after wiki edit | Wrong retrieval | Recompute if cache stale | Timestamp check (see LNK-009) | P1 |

### 9.3 LLM Synthesis Edge Cases

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| ASK-020 | Context exceeds token limit | API error | Truncate excerpts to ~2000 tokens total | Token budget in `build_context()` | P0 |
| ASK-021 | Groq rate limit during ask | User sees error | Retry 2x; show friendly message | Exponential backoff | P0 |
| ASK-022 | LLM returns answer not from sources | Hallucination | Grounding prompt + cite sources | Require citations in prompt | P0 |
| ASK-023 | LLM returns empty answer | Blank UI | Fallback: "Unable to generate answer" | Check empty response | P1 |
| ASK-024 | LLM returns markdown with broken formatting | Ugly UI | Render with `st.markdown()` safely | Allow markdown in answer | P2 |
| ASK-025 | Multiple rapid ask() calls in Streamlit | Rate limit; duplicate cost | Debounce Ask button; show spinner | Disable button during processing | P1 |
| ASK-026 | Source excerpt contains markdown syntax | Broken citation display | Strip markdown in excerpts | Plain-text excerpts in sources | P2 |
| ASK-027 | Question about "how many notes" | Counting limitation | LLM may guess; imprecise | Return metadata count from graph if asked | P3 |

---

## 10. Phase 4.2 — Streamlit App (`app.py`)

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| APP-001 | `graph.json` and `ask.py` both fail | Blank app | Show error banner; partial tabs if possible | Independent tab error handling | P1 |
| APP-002 | User switches tabs during ask() | State confusion | Ask completes in background; show in Ask tab | `st.session_state` for result | P1 |
| APP-003 | User clicks Ask with no API key | Cryptic error | Banner: "Configure GROQ_API_KEY" | Startup key validation | P0 |
| APP-004 | Sidebar "Refresh graph" with no wiki | Empty rebuild | Show warning; don't crash | Same as GRH-001 | P1 |
| APP-005 | Sidebar "Re-link" triggers long operation | Timeout in Streamlit Cloud | Show progress spinner; async warning | Document long operation | P2 |
| APP-006 | Page refresh loses ask result | Lost answer | Acceptable v1; re-ask needed | Optional `session_state` persistence | P3 |
| APP-007 | Multiple browser tabs open | Concurrent state | Independent sessions (Streamlit default) | No shared state expected | P3 |
| APP-008 | Very wide monitor | Stretched graph | Graph fills container width | CSS `width: 100%` | P2 |
| APP-009 | Streamlit version mismatch | Component API break | Pin `streamlit` in requirements | Pin after first deploy | P1 |
| APP-010 | Unicode in ask answer (emoji, CJK) | Display corruption | Render correctly in markdown | UTF-8 throughout | P1 |
| APP-011 | Source path displayed to public visitor | Information disclosure | Show note title only, not full path (public deploy) | Redact paths in public mode | P2 |
| APP-012 | Graph tab + Ask tab both load heavy models | Slow first load | Lazy load model only on Ask | Don't load embeddings on graph tab | P1 |

---

## 11. Phase 4.3 — Deployment

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| DEP-001 | `GROQ_API_KEY` not set in Streamlit secrets | Ask fails on deploy | Clear error in UI | Document secrets setup | P0 |
| DEP-002 | `requirements.txt` missing `sentence-transformers` dep | Build failure | App won't start | Full requirements in repo | P0 |
| DEP-003 | First deploy downloads embedding model | 2–5 min cold start | App eventually loads | Pre-warm; document wait | P1 |
| DEP-004 | `graph.json` gitignored, not generated at startup | Empty graph on deploy | Commit demo `graph.json` or build on startup | Startup hook or demo data | P0 |
| DEP-005 | Personal notes committed to public repo | Privacy leak | Public data exposed | `.gitignore` raw/wiki; use demo dataset | P0 |
| DEP-006 | Absolute Windows paths in demo data | Broken on Linux deploy | Use relative paths only | `pathlib` + relative paths | P0 |
| DEP-007 | Streamlit Cloud memory limit exceeded | App crash on model load | Stay within free tier (~1GB) | Use `all-MiniLM-L6-v2` (small model) | P1 |
| DEP-008 | Hugging Face Spaces sleep after inactivity | Cold start delay | App wakes on visit (~30s) | Document for users | P2 |
| DEP-009 | CDN blocked on deploy platform | Graph won't render | Inline/bundle vis-network JS | Local fallback in `static/` | P1 |
| DEP-010 | Repo is private (Streamlit Cloud free) | Deploy fails | Requires public repo or paid plan | Document public repo requirement | P1 |
| DEP-011 | `.env` loaded in production incorrectly | Key not found | Use platform secrets, not `.env` file | `os.getenv` works with Streamlit secrets | P1 |
| DEP-012 | `capture.py` CLI not available on deploy | Expected; capture is local | Deploy is read-only explore + ask | Document: capture runs locally | P2 |
| DEP-013 | Dependency version drift breaks build | Deploy failure | Pin all versions after first success | `pip freeze` into requirements | P1 |
| DEP-014 | App tries to write to read-only filesystem | Crash on refresh button | Catch write errors; read-only mode | Try/except on pipeline buttons in deploy | P1 |

---

## 12. Data Integrity & File System

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| DAT-001 | Manual edit corrupts `wiki/.manifest.json` | Re-processing or skipped files | Validate JSON; rebuild from wiki `raw_id` scan | Manifest validation on load | P1 |
| DAT-002 | Manual edit breaks wiki frontmatter | Graph/classify parse fail | Skip node; log error | Robust YAML parser with fallback | P1 |
| DAT-003 | User moves wiki note to different PARA folder | Stale links and graph IDs | Old links break; rebuild graph | Document: re-run link + graph after moves | P2 |
| DAT-004 | User deletes `embeddings/` folder | Slow re-link and ask | Recompute embeddings on next run | Auto-rebuild cache | P1 |
| DAT-005 | Git merge conflict in `wiki/.manifest.json` | Duplicate processing | Manual resolve; validate IDs | Document git workflow for personal data | P2 |
| DAT-006 | `graph.json` committed but wiki gitignored | Mismatch on clone | Stale graph | Generate graph in setup script or CI | P2 |
| DAT-007 | Filename case sensitivity (Windows vs Linux) | Broken links on deploy | Always lowercase slugs | `slugify()` forces lowercase | P1 |
| DAT-008 | Trailing whitespace in tags/labels | Visual inconsistency | Strip whitespace on write | Normalize on classify write | P3 |
| DAT-009 | Orphan `embeddings/*.npy` after note deleted | Disk clutter | Ignore orphans; optional cleanup script | Future: garbage collect | P3 |
| DAT-010 | Raw immutability violated by bug | Data trust broken | Never open raw files in write mode after create | Write-once policy in code | P0 |

---

## 13. Security & Privacy

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| SEC-001 | API key in error message/stack trace | Key leak in logs | Never print key; redact in exceptions | Sanitize error output | P0 |
| SEC-002 | Personal notes in public Streamlit app | Privacy violation | Deploy demo data only | Separate demo `wiki/` for deploy | P0 |
| SEC-003 | XSS via note content in graph tooltip | Script execution in browser | Escape HTML in all injected content | `json.dumps` + no `innerHTML` with raw notes | P0 |
| SEC-004 | SSRF via URL capture (`http://169.254.169.254/`) | Cloud metadata access | Block private IP ranges in URL capture | IP allowlist/blocklist for `--url` | P1 |
| SEC-005 | Path traversal via `--file ../../../etc/passwd` | Read sensitive files | Reject paths outside user home or CWD | Canonicalize + boundary check | P0 |
| SEC-006 | Public ask endpoint abused (spam queries) | API cost / rate limit | No auth v1; accept risk on free tier | Document; future rate limit | P2 |
| SEC-007 | Notes contain passwords/API keys | Leaked in deploy or graph | User responsibility; warn in README | README security warning | P1 |
| SEC-008 | `graph.json` exposes full note content | Over-sharing on public URL | Only `content_preview` (200 chars) in graph | Never put full body in graph JSON | P0 |
| SEC-009 | Groq API sends note content to third party | Privacy by design tradeoff | User aware LLM sees note excerpts | Document in README | P1 |
| SEC-010 | Malicious PDF (embedded scripts) | Local exploit on parse | Parse text only; don't execute | Use safe PDF text extraction lib | P2 |

---

## 14. Performance & Scalability

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| PERF-001 | 500+ notes: link.py O(n²) | > 60s run time | Complete without crash | Progress logging; document limit | P2 |
| PERF-002 | 500+ notes: graph render | Browser freeze | Laggy interaction | Future: limit nodes, cluster archives | P2 |
| PERF-003 | 500+ notes: ask retrieval | Linear scan slow | < 2s for embedding scan | Numpy vectorized ops | P2 |
| PERF-004 | Large PDF (200 pages) text extraction | Minutes to classify | Timeout after 30s extraction | Page limit: first 50 pages | P2 |
| PERF-005 | Concurrent ask queries | Memory doubling | Serialize or queue | Streamlit single-thread default | P3 |
| PERF-006 | Embedding model loaded twice (link + ask) | 2× memory | Share model via import or cache | `@st.cache_resource` in app | P1 |
| PERF-007 | `graph.json` > 5MB | Slow Streamlit inject | Still loads; may lag | Truncate previews; compress | P2 |
| PERF-008 | Batch classify 100 notes | Groq rate limit hit | Slow but completes with backoff | 1–2s delay between API calls | P1 |
| PERF-009 | Low RAM machine (< 4GB) | OOM on model load | Fail with clear message | Document minimum 4GB RAM | P2 |
| PERF-010 | CPU-only machine (no GPU) | Slow embeddings | < 1s per note target | `all-MiniLM-L6-v2` is CPU-friendly | P1 |

---

## 15. Platform-Specific (Windows / macOS / Linux)

| ID | Scenario | Risk | Expected Behavior | Mitigation | Priority |
|---|---|---|---|---|---|
| OS-001 | Windows backslash paths in links | Broken graph on Linux deploy | Always use forward slashes in wiki links | `as_posix()` on all stored paths | P0 |
| OS-002 | Windows `C:\` absolute paths in metadata | Breaks on other machines | Store relative paths only | Never store absolute paths in wiki/graph | P0 |
| OS-003 | Windows console Unicode (emoji in note) | `UnicodeEncodeError` on print | Print ASCII-safe or configure console | `PYTHONIOENCODING=utf-8` note in README | P2 |
| OS-004 | macOS case-insensitive FS (duplicate slugs) | Silent overwrite | Slug dedup with suffix | Existence check before write | P1 |
| OS-005 | Linux file permissions (read-only repo) | Cannot write to `raw/` | Clear permission error | Document `chmod` if needed | P2 |
| OS-006 | Symlinks on Windows (requires admin) | Copy fails | Skip or copy target | Handle `OSError` on symlinks | P3 |
| OS-007 | Long path names on Windows (> 260 chars) | Write failure | Truncate filename component | Keep filename under 200 chars | P2 |
| OS-008 | Antivirus scanning large file copy | Slow capture | Slow but succeeds | Document; no fix needed | P3 |
| OS-009 | WSL vs native Windows paths | `--file` path confusion | Accept both; normalize via `pathlib` | Test `\` and `/` in paths | P1 |
| OS-010 | Streamlit on WSL, browser on Windows | localhost works | Standard WSL networking | Document localhost:8501 | P3 |

---

## 16. Edge Case Test Matrix

Use this checklist before accepting each phase. Mark **Pass / Fail / N/A**.

### Phase 1 — Capture

| Test ID | Scenario | Command / Action | Pass? |
|---|---|---|---|
| T1-01 | Empty note rejected | `python capture.py ""` | [ ] |
| T1-02 | Unicode note saved | `python capture.py "日本語 🧠 test"` | [ ] |
| T1-03 | Bad URL rejected | `python capture.py --url "not-a-url"` | [ ] |
| T1-04 | 404 URL still captured | `python capture.py --url "https://httpstat.us/404"` | [ ] |
| T1-05 | Missing file error | `python capture.py --file ./nonexistent.pdf` | [ ] |
| T1-06 | PDF file copied | `python capture.py --file ./test.pdf` | [ ] |
| T1-07 | Duplicate content warning | Capture same text twice | [ ] |
| T1-08 | Path traversal blocked | `python capture.py --file ../../.env` | [ ] |
| T1-09 | Stdin capture | `echo "piped" \| python capture.py` | [ ] |
| T1-10 | 10+ real items exist | `ls raw/` count ≥ 10 | [ ] |

### Phase 2 — Classify + Link

| Test ID | Scenario | Command / Action | Pass? |
|---|---|---|---|
| T2-01 | Classify empty raw dir | Run with empty `raw/` | [ ] |
| T2-02 | Invalid JSON from LLM | Mock/test with bad response | [ ] |
| T2-03 | PDF text extracted | Classify a PDF capture | [ ] |
| T2-04 | Re-run classify skips processed | Run `classify.py` twice | [ ] |
| T2-05 | Slug collision handled | Two notes with same title | [ ] |
| T2-06 | Link with 1 note only | Link on single-note wiki | [ ] |
| T2-07 | Re-run link no duplicates | Run `link.py` twice | [ ] |
| T2-08 | Threshold 0.99 → sparse | Set high threshold | [ ] |
| T2-09 | Self-loop excluded | Check no note links to itself | [ ] |
| T2-10 | 15+ items in wiki | `find wiki -name "*.md"` | [ ] |

### Phase 3 — Graph

| Test ID | Scenario | Command / Action | Pass? |
|---|---|---|---|
| T3-01 | Empty wiki → valid JSON | Build on empty wiki | [ ] |
| T3-02 | Dangling link skipped | Link to deleted note | [ ] |
| T3-03 | Bidirectional edge deduped | A↔B produces 1 edge | [ ] |
| T3-04 | Graph renders all nodes | Open `static/graph.html` | [ ] |
| T3-05 | Hover shows preview | Mouse over node | [ ] |
| T3-06 | Drag + zoom work | Interact with canvas | [ ] |
| T3-07 | XSS escaped in tooltip | Note with `<script>alert(1)</script>` | [ ] |
| T3-08 | Missing graph.json handled | Open app without JSON | [ ] |

### Phase 4 — Ask + App + Deploy

| Test ID | Scenario | Command / Action | Pass? |
|---|---|---|---|
| T4-01 | Empty question rejected | `ask("")` | [ ] |
| T4-02 | Off-topic question abstains | Ask about unrelated topic | [ ] |
| T4-03 | Grounded answer with sources | Ask about known note topic | [ ] |
| T4-04 | No API key → clear error | Remove key; run app | [ ] |
| T4-05 | Both tabs work | Graph + Ask in Streamlit | [ ] |
| T4-06 | Deployed URL loads | Open public URL | [ ] |
| T4-07 | Deployed ask works | Submit question on live URL | [ ] |
| T4-08 | No personal data in public repo | Audit git history | [ ] |
| T4-09 | E2E pipeline | capture → classify → link → graph → ask | [ ] |
| T4-10 | Cold start recovers | Open deploy after idle | [ ] |

---

## Appendix A: Edge Case Count by Module

| Module | P0 | P1 | P2 | P3 | Total |
|---|---|---|---|---|---|
| Cross-pipeline | 2 | 9 | 3 | 1 | 15 |
| Config | 3 | 3 | 4 | 0 | 10 |
| Capture | 5 | 18 | 14 | 2 | 39 |
| Classify | 8 | 12 | 8 | 0 | 28 |
| Link | 3 | 14 | 8 | 1 | 26 |
| Graph | 4 | 10 | 7 | 2 | 23 |
| Ask/RAG | 7 | 8 | 9 | 2 | 26 |
| App | 2 | 6 | 3 | 2 | 13 |
| Deployment | 4 | 6 | 4 | 0 | 14 |
| Data integrity | 1 | 5 | 3 | 1 | 10 |
| Security | 4 | 3 | 3 | 0 | 10 |
| Performance | 0 | 3 | 6 | 1 | 10 |
| Platform | 2 | 3 | 2 | 3 | 10 |
| **Total** | **45** | **104** | **80** | **15** | **244** |

## Appendix B: Known v1 Limitations (Won't Fix)

| Limitation | Workaround |
|---|---|
| No hybrid BM25 + embedding search | Ask precise keyword questions; add BM25 in v2 |
| No OCR for image captures | Manually add alt-text note before capture |
| No real-time auto-classify on capture | Run `classify.py` manually after capturing |
| No incremental O(n) linking | Re-run full link; acceptable up to ~500 notes |
| No multi-user auth on public deploy | Use demo data only; keep personal brain local |
| JS-rendered pages capture poorly | Copy-paste content as a note instead of URL |
| No Obsidian / Notion import | Manual file capture via `--file` |

---

*Document version: 1.0 — aligned with `architecture.md` and `Implementation-plan.md`*
