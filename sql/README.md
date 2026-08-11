# SQL validation fixtures

Self-contained SQL that CI runs against a live **Oracle Database 23ai Free**
container (see `.github/workflows/oracle-validation.yml`). These fixtures are the
executable counterpart to the code examples in [`AGENTS.md`](../AGENTS.md): they
prove the documented patterns actually compile and behave as claimed.

## Layout

| Path | Purpose |
|------|---------|
| `validation/*.sql` | Compile + behavior checks. Each script sets `WHENEVER SQLERROR EXIT FAILURE`, so any error fails the build. `00_smoke.sql` creates its own tables, builds a fast-refresh MV, and asserts `REFRESH_FAST_AFTER_INSERT = 'T'` via `DBMS_MVIEW.EXPLAIN_MVIEW`. |
| `tests/` *(optional)* | utPLSQL test packages. If present, CI installs utPLSQL and runs `ut.run()`. |

## Running locally

```bash
docker run -d --name oracle -p 1521:1521 \
  -e ORACLE_PASSWORD=oracle -e APP_USER=plsql -e APP_USER_PASSWORD=plsql \
  gvenzl/oracle-free:23-slim
# wait until the container is healthy, then:
docker cp sql oracle:/tmp/sql
docker exec -i oracle sqlplus -S plsql/plsql@localhost/FREEPDB1 @/tmp/sql/validation/00_smoke.sql
```

## Adding a fixture

Create a new `validation/NN_name.sql` that is **self-contained** (creates and
drops its own objects) and fails loudly on any error. Keep the illustrative
snippets in `AGENTS.md` in sync with what the fixtures prove.
