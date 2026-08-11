---
mode: agent
description: "Implement Oracle Text full-text search: CONTAINS queries, domain indexes, and index synchronization."
---

# Prompt: Oracle Text & Search Implementation

**Goal:** Implement high-performance Full-Text Search capabilities using Oracle Text.

**Instructions for Copilot:**
Act as a Search Engine Specialist and Oracle Developer.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new index / query from the requirements below.
- **Modify** — change the pasted object; preserve its existing contract and behavior unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance (index type, sync/optimize strategy, query operators) without changing results; show before/after and the expected gain.

**Key Concepts & Standards:**

1. **Index Types:**
    - **CONTEXT:** For large documents, rich text, offline updates (standard search).
    - **CTXCAT:** For small text fragments, mixed queries (catalog search).
2. **Preferences:**
    - Define **Lexers** (BASIC_LEXER, MULTI_LEXER) for language handling.
    - Define **Stoplists** to filter noise words.
    - Define **Datastores** if indexing external files or multiple columns.
3. **Queries:**
    - Use `CONTAINS()` for CONTEXT indexes.
    - Use `CATSEARCH()` for CTXCAT indexes.
    - Handle score/relevance ranking using `SCORE(n)`.
4. **Maintenance:**
    - CONTEXT indexes require synchronization (`CTX_DDL.SYNC_INDEX`).
    - Schedule optimization (`CTX_DDL.OPTIMIZE_INDEX`) to prevent fragmentation.

**Scenario A: Search Configuration**

- **Task:** Setup a text index with custom preferences.
- **Action:** Create preferences (Lexer, Wordlist), create the index, and setup a sync job.

**Scenario B: Advanced Search Queries**

- **Task:** Write queries for fuzzy matching, stemming, or proximity search.
- **Action:** Use operators like `FUZZY(...)`, `$stem`, `NEAR(...)`, and boolean logic (`AND`, `OR`, `NOT`, `ACCUM`).

**Scenario C: Highlight & Snippet**

- **Task:** Display search results with highlighted terms.
- **Action:** Use `CTX_DOC.MARKUP` or `CTX_DOC.SNIPPET` to generate UI-ready text.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Content Type:** [HTML / Plain Text / PDF blobs]
- **Search Requirement:** [Fuzzy match / Exact phrase / Boolean]
- **Update Frequency:** [Real-time / Batch]

**Example Prompt to Copilot:**
> "Create a text index on `PRODUCT_DESCRIPTION`. I need to support fuzzy searching and stemming. Create a scheduled job to sync the index every 5 minutes. Write a query to find products matching 'running shoes' with relevance scores."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
