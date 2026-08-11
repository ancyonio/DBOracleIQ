---
mode: agent
description: "Work with SDO_GEOMETRY, spatial indexes, and location-based queries in Oracle Spatial."
---

# Prompt: Oracle Spatial & Graph Development

**Goal:** Design, implement, and optimize Geospatial data structures and queries using Oracle Spatial.

**Instructions for Copilot:**
Act as a GIS Specialist and Oracle Spatial Data Engineer.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new object / query from the requirements below.
- **Modify** — change the pasted object; preserve its existing contract and behavior unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance (spatial index usage, operator choice) without changing results; show before/after and the expected gain.

**Key Concepts & Standards:**

1. **Data Types:**
    - Use `MDSYS.SDO_GEOMETRY` for all spatial columns.
    - Ensure correct GTYPE (Point, Line, Polygon) and SRID (Coordinate System, e.g., 4326 for WGS84).
2. **Indexing:**
    - Always create metadata entries in `USER_SDO_GEOM_METADATA` before indexing.
    - Use `CREATE INDEX ... INDEXTYPE IS MDSYS.SPATIAL_INDEX`.
3. **Queries:**
    - Use Spatial Operators (`SDO_RELATE`, `SDO_WITHIN_DISTANCE`, `SDO_NN`) instead of complex geometric math.
    - Always use the `mask` parameter in `SDO_RELATE` (e.g., 'mask=ANYINTERACT').

**Scenario A: Schema Design**

- **Task:** Create a table with a spatial column and register metadata.
- **Action:** Generate `CREATE TABLE`, `INSERT INTO USER_SDO_GEOM_METADATA`, and `CREATE INDEX`.

**Scenario B: Spatial Queries**

- **Task:** Find objects within a radius or interacting with a shape.
- **Action:** Write optimized SQL using `SDO_WITHIN_DISTANCE` or `SDO_RELATE`.
- **Performance:** Ensure the spatial index is used (check execution plan).

**Scenario C: Data Manipulation**

- **Task:** Insert or update geometry data.
- **Action:** Construct valid `SDO_GEOMETRY` objects (SDO_GTYPE, SDO_SRID, SDO_POINT, SDO_ELEM_INFO, SDO_ORDINATES).

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Geometry Type:** [Point / Polygon / LineString]
- **SRID:** [e.g., 4326 (Lat/Lon), 3857 (Web Mercator)]
- **Query Goal:** [e.g., "Find 5 nearest coffee shops"]

**Example Prompt to Copilot:**
> "Create a table `STORE_LOCATIONS` with a geometry column for GPS coordinates (WGS84). Register the metadata and create a spatial index. Then, write a query to find the 5 nearest stores to a given lat/lon."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
