# Project History: Process Pinboard Knowledge Graph

## Overview

This project creates a knowledge graph visualization from Pinboard bookmarks. The graph shows concepts as nodes with relationships as edges, and links back to source bookmarks with pithy quotes.

---

## Session 1: RAG Pipeline Setup (Jan 14-15, 2026)

**Objective**: Set up the data pipeline to download, vectorize, and query bookmarks.

**Work completed**:
- Created `download.py` to fetch bookmark HTML content
- Built `vectorise.py` to chunk and embed content into LanceDB
- Set up MCP server (`server.py`) for semantic search
- **Result**: 3,844 bookmarks successfully downloaded and vectorized

---

## Session 2: Knowledge Graph Visualization (Jan 20, 2026)

### Phase 1: Initial Graph + Bookmark Links

**Objective**: Create D3.js visualization and link nodes to source bookmarks.

**Work completed**:
- D3.js force-directed graph visualization
- Claude-generated taxonomy with 156 nodes and semantic relationships
- Created `generate_bookmarks_mapping.py` to link nodes → bookmarks with quotes
- Added "Related Bookmarks" section to Node Details panel
- **Result**: 747 bookmark references across 156 nodes (12.5% coverage)

**User feedback**: *"156 nodes don't successfully cover the wide range of topics in 3,844 pages"*

### Phase 2: Improving Node Coverage

**Attempted approaches**:

| Approach | Tool | Result |
|----------|------|--------|
| Increase bookmarks/node | `MAX_BOOKMARKS=15` | Better coverage but same nodes |
| spaCy + KeyBERT + REBEL | Local extraction | Ran overnight, produced 500 nodes, 5,453 edges |

**User feedback on auto-extracted graph**: *"Not a great dataset. Some misclassified nodes. The pithy quotes have disappeared. The categories are less rich."*

**Key insight**: Claude's human-like understanding created *meaningful* categories. Automated tools extract *text patterns* without understanding.

### Phase 3: Local LLM Evaluation

**Objective**: Find a free alternative to Claude for entity/relationship extraction.

**Options explored**:
- **spaCy NER**: Fast but noisy (classified "Benchmark" as PERSON)
- **KeyBERT**: Good keywords but no relationships
- **REBEL**: Good for news articles, failed on product pages
- **Qwen2.5-7B via MLX**: Tested on 3 Gaza articles

**Qwen2.5-7B Benchmark** (3 articles, 2,626 words):
- Time: 392.1s total, 130.7s/doc
- Quality: Good entity/relationship extraction
- **Projected for full corpus**: ~139 hours (6 days!)

**User feedback**: *"Is there a Mac framework to exploit M-series processors in a GPU-like manner?"*  
→ Explained MPS (Metal Performance Shaders) for Apple Silicon acceleration

### Phase 4: Gemini API Integration

**Objective**: Use Gemini API for faster extraction with Claude-quality results.

**Setup journey**:
1. User has Google One AI Pro subscription → does NOT include API access
2. Created API key in AI Studio → hit free tier limits (0 requests)
3. Set up billing in Google Cloud → key mismatch issue
4. Created new key with billing → **SUCCESS**

**Gemini 2.0 Flash Benchmark** (same 3 articles):
- Time: 21.0s total, 7.0s/doc
- **18.7x faster than Qwen2.5-7B local**
- Quality: Excellent, ~110 semantic relationships per article

**User feedback**: *"Can you chunk the processing so we do ~1 hour runs and keep full output for later reduction?"*

---

## Current State (Jan 21, 2026)

### Files Created

| File | Purpose |
|------|---------|
| `src/download.py` | Fetch bookmark HTML |
| `src/vectorise.py` | Embed into LanceDB |
| `src/server.py` | MCP server for queries |
| `src/generate_bookmarks_mapping.py` | Link nodes to bookmarks with quotes |
| `src/test_extraction.py` | Test spaCy/KeyBERT/REBEL |
| `src/extract_knowledge_graph.py` | Overnight local extraction (deprecated) |
| `src/extract_gemini_chunked.py` | **Active** - Chunked Gemini extraction |
| `visualization/` | D3.js graph app |

### Active Process

**Completed**: `extract_gemini_chunked.py` - chunk 0
- **Bookmarks processed**: 450 (1 failed/skipped)
- **Time**: 63.6 minutes
- **Cost**: $0.11
- **Quality Verification**: Excellent. Relationships are semantic (e.g., `NISSAN -> COLLECTS -> CREEPY CATEGORIES OF DATA`), and entities include pithy quotes.

### Phase 2: Production Run (In Progress)
- [x] Run remaining chunks (started background process `PID 94313`)
  - **Status**: 100% Complete (3844/3844 processed)
  - **Total Progress**: 68 raw JSON chunks generated
  - **Final Cost**: ~$0.88
- [x] Process full dataset (`process_gemini_output.py`)
- [x] Generate graph files with semantic relationships and bookmark mappings
- [x] Update visualization

## Session 3: Semantic Refinement (Jan 22, 2026)

### Phase 1: Hybrid Semantic Categorization
**Objective**: Group nodes into meaningful semantic categories.
**Work completed**: Applied Louvain community detection and Gemini labeling to identify 329 distinct communities (e.g., "3D Printing", "Spanish Verbs").

### Phase 2: Ontology DAG & Explorer Overlay
**Objective**: Aggregate granular communities into a navigable hierarchy.
**Work completed**: Created a 3-level ontology (Disciplines -> Themes -> Communities) and implemented the "Ontology Explorer" glassmorphism overlay for cross-filtering and zooming.

---

## Session 4: Quality & Scaling (Jan 23, 2026)

### Phase 1: Extraction Quality Refinement
**Objective**: Address "Dangling Leaf" and noise issues.
**Work completed**: Updated prompt for atomic entities, added 8 predicate classes, and implemented a post-processing `BLACKLIST` and `MAP` (e.g., "Britain" -> "UK").

### Phase 2: Scaling with Concurrency
**Objective**: Re-extract all 3,844 bookmarks.
**Results**: Processed entire library in **26.6 minutes** using 10 parallel workers. Total cost: **$0.78**.

### Phase 3: Node Provenance Discussion
**User Prompt**: *"I see a node that seems to have a strange title given the URL it has in the node panel, is there a procedure to review how that node title came about?"*

**Response (Audit Procedure)**:
1. **Normalization Check**: Inspect the `id` and `variants` in the consolidation script to see if a noisy name "won" the label.
2. **Chunk Review**: Locate the specific JSON chunk in `extraction_output_refined/` to see the raw LLM output.
3. **Source Inspection**: Use the URL's MD5 hash to find the source HTML in `rag_data` and verify the `trafilatura` text extraction.
4. **Quote Validation**: Check the pithy quote in the info panel to see if the LLM hallucinated the context or misread an ad unit/sidebar.

### Phase 4: Paywall Filtering & The "Ripple Effect"
**Discussion**: What happens to nodes and bookmarks when a paywall is identified?

**The Logic**:
1.  **Orphaned Nodes**: If a node (like "Subscription") and its associated entities are *exclusively* linked to paywalled URLs and are now in the `BLACKLIST`, the node is purged entirely from the graph.
2.  **Shared Nodes**: If a valid node (like "TM Lewin") is linked to both unpaywalled and paywalled content, the node remains. The paywalled bookmark stays linked to it (as titles/metadata may still be valid), but the "ghost" entities (noise) are filtered out.
3.  **Outcome**: We preserve the reach (bookmark links) without the clutter (paywall boilerplate).

### Phase 5: Node Analytics & The Long Tail
**Discussion**: How are nodes selected for display, and what happens to the rest?

**Selection Criteria**:
*   **Current Metric**: Frequency (Top N=500). Nodes are ranked by how many unique bookmarks they appear in.
*   **The Bias**: This favors general concepts (e.g., "UK", "Software") over specific, high-value technical entities that may only appear once.

**The "Long Tail" Stats (3,476 Documents)**:
*   **Unique Normalized Entities**: 1,195
*   **Displayed Nodes**: 500 (41.8%)
*   **Hidden Nodes**: 695 (58.2%)
*   **Connectivity**: ~75% of the total entity set has at least one relationship; only ~25% are truly isolated. This means ~450+ connected nodes are currently invisible.

**Proposed Display Strategies**:
1.  **Search-to-Zoom (Dynamic Injection)**: If a search query matches a hidden node, the UI dynamically injects it and its neighbors into the force-directed graph.
2.  **Category Deep-Dives**: Use the Ontology Explorer to load *all* nodes belonging to a specific cluster (e.g., "3D Printing") regardless of their global frequency rank.
3.  **PageRank (Semantic Importance)**: Rank nodes by "Centrality" (number of connections) rather than just mention frequency to surface high-density info.
4.  **Hierarchy Explorer**: Navigate from "General" parents down into "Specific" children (Zoom-in model).

### Phase 6: Ontology Coverage & Multi-categorical Nodes
**Discussion**: Is it possible for a node to be in different categories?
**The Finding**: **Yes**. Approximately **16% (195 of 1,195)** of normalized entities in your library are multi-categorical. For example:
*   **"Javascript"**: Appears in *Web Technologies*, *Web Development*, and *Code Archiving*.
*   **"London"**: Appears in *Location*, *Music Performance*, and *Platform usage*.

**Ontology Distribution (In-Graph vs. Hidden)**:

| Discipline | Theme | In Graph | Out of Graph | Total |
| :--- | :--- | :---: | :---: | :---: |
| Business & Technology | Digital Media & Communication | 7 | 0 | 7 |
| Business & Technology | Security & Privacy | 3 | 5 | 8 |
| People & Relationships | Personal Networks | 12 | 0 | 12 |
| Personal Interests & Culture | Food & Drink | 11 | 0 | 11 |
| Personal Interests & Culture | Music & Audio | 0 | 13 | 13 |
| Politics & Society | Geopolitics & International Relations | 459 | 591 | 1050 |
| Politics & Society | Political Systems & Ideologies | 4 | 1 | 5 |
| Technology & Engineering | Measurement & Precision | 8 | 0 | 8 |
| Technology & Engineering | Web Development & Architecture | 41 | 84 | 125 |

### Phase 7: The "Structural Lag": Rebuild Complete
**Discussion**: I guess that there are themes which don't appear in the ontology browser?
**The Finding**: **Yes, there was a structural lag.** I identified that themes were being correctly extracted by the LLM (5,900+ unique labels found in raw data) but were filtered out during the consolidation phase.

**The Fix**:
1.  **Fixed `process_gemini_output.py`**: Updated the script to correctly extract themes from both JSON and Markdown Gemini outputs.
2.  **Expanded Coverage**: Increased the active semantic categories from **22** to **110**.
3.  **Ontology Rebuild**: Regenerated the hierarchical tree using Gemini 2.0 Flash to cluster the 110 categories into an 8-discipline hierarchy.

**New Hierarchical Stats (Level 1 Categories)**:
*   **Technology & Engineering**: Web Development, RESTful APIs, Security, etc.
*   **Legal & Policy**: Copyright, Terms of Service, Privacy.
*   **Content Creation & Media**: YouTube, Music, Photography.
*   **Culinary Arts**: Chili Crisp, Techniques.
*   **Emergency Services**: Firefighting Technology.
*   **Business & Industry**: Real Estate, Job Market.

**Result**: Themes like *"Fire Truck Types"*, *"Chili Crisp Styles"*, and *"Cybercrime vs Cyberwar"* are now first-class citizens in the UI.

---

## Final Key Learnings
1. **Standardized Predicates** are essential for semantic connectivity.
2. **Gemini 2.0 Flash concurrency** makes bulk re-processing trivial.

---

## Session 5: Semantic Scrubbing & Full-Library Run (Jan 24-25, 2026)

**Motivation**: Resolve "Web Slop" (utility nodes like Login, GDPR) and generic categories (Legal & Policy) to surface specific, high-value subject matter (e.g., Amadeal Milling machines).

**Work completed**:
- **Gatekeeper Pruning**: Pre-extraction filtering of 404s, login pages, and site maintenance.
- **Boilerplate Recognition**: Intelligent text scrubbing to strip navigation menus and legal footers.
- **Semantic Anchoring**: Instruction-based tuning to prioritize Page Title/Meta-Data as the primary extraction context.
- **Node Blacklist**: Strict suppression of container-site names in favor of subject-matter entities.

**Stats**:
- **Total Library**: 3,844 bookmarks
- **Excluded/Pruned**: 251 (6.5% noise reduction)
- **Final Resolution**: 2,000 nodes (Full Library coverage)
- **Cost**: $0.74 total

