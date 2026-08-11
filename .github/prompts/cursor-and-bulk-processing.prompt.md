---
mode: agent
description: "Process large datasets efficiently with BULK COLLECT, FORALL, LIMIT batching, and SAVE EXCEPTIONS."
---

# Prompt: Cursors & Bulk Processing Strategy

**Goal:** Implement efficient data retrieval and processing using Cursors, Bulk Collect, and FORALL.

**Instructions for Copilot:**
Act as a Backend Optimization Engineer. Generate code for data processing loops.

**Strategy Selection:**

1. **Single Row:** Use `SELECT ... INTO`.
2. **Small Sets (< 100 rows):** Implicit Cursor (`FOR rec IN (SELECT...)`).
3. **Large Sets (> 1000 rows):** **Bulk Processing** is Mandatory.
    * Use `BULK COLLECT INTO` collections.
    * Use `LIMIT` clause (default 1000-5000) to manage memory.
    * Use `FORALL` for DML updates/inserts.
4. **Dynamic Sets:** Use `SYS_REFCURSOR`.

**Code Structure (Bulk Example):**

```sql
DECLARE
    CURSOR c_data IS SELECT ...;
    TYPE t_data_tab IS TABLE OF c_data%ROWTYPE;
    l_data t_data_tab;
BEGIN
    OPEN c_data;
    LOOP
        FETCH c_data BULK COLLECT INTO l_data LIMIT 1000;
        EXIT WHEN l_data.COUNT = 0;
        
        FORALL i IN 1..l_data.COUNT SAVE EXCEPTIONS
            UPDATE target_table ...;
    END LOOP;
    CLOSE c_data;
END;
```

**User Input Needed:**

* **Source Data:** [Query or Table]
* **Target Operation:** [Update, Insert, Delete, Calculation]
* **Volume:** [Small, Medium, Huge]

**Example Prompt to Copilot:**
> "Write a bulk processing block to archive old orders. Select orders older than 5 years from `ORDERS` table. Insert them into `ORDERS_ARCHIVE` and then delete them from `ORDERS`. Use `BULK COLLECT` with a limit of 5000 and `FORALL`."
