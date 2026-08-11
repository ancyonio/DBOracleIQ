# Validating the AWR parser against your own reports

**This is the one gap in the diagnostics toolchain that cannot be closed from
inside the repository.**

The test suite runs against synthetic fixtures — AWR-shaped HTML and text
written by hand. Those fixtures prove the *logic* is correct: DB Time ranking,
idle exclusion, per-execution normalisation, the validity gate, redaction,
`SQL_ID` correlation. They cannot prove the parser survives what a particular
Oracle installation actually emits, because table summaries, column headers and
anchor names drift between 11g, 12c, 19c, 21c and 23ai, and between HTML and
text.

A `12c`-flavoured drift fixture (`awr_12c_drift.html`) is included precisely to
exercise that risk, and it found four real bugs when it was introduced. But one
synthetic variant is not the same as your database's output.

Ten minutes with a real report closes this. Here is the procedure.

---

## Step 1 — generate a report you already trust

```sql
@?/rdbms/admin/awrrpt.sql      -- single instance (choose HTML, then repeat for text)
@?/rdbms/admin/awrgrpt.sql     -- RAC: global report
```

Pick a window you have already looked at by eye, so you know what the numbers
should be.

## Step 2 — anonymise it

The report contains host names, DB and instance names, schema and object names,
and literal values inside SQL text. Before it goes anywhere:

```bash
cd tools
python -m oracle_diag analyze /path/to/awrrpt.html --format json --out redacted.json
```

The pipeline redacts by default and logs what it removed. For a fixture you
intend to commit, hand-edit the HTML as well — replace the DB name, host name
and any identifying SQL literals. Treat an AWR report as production data until
you have personally confirmed otherwise.

## Step 3 — see exactly what the parser extracted

```bash
python -m oracle_diag conformance /path/to/awrrpt.html
```

This prints an extraction manifest: every section it looked for and whether it
was found, and every key value **next to the raw cell it came from**. For
example:

| Metric | Parsed | Raw cell |
|---|---:|---|
| DB Time(s): | 3.6 | `3.6` |
| Logical read (blocks): | 412880.5 | `412,880.5` |

Read it against the report on screen. You are checking three things:

1. **Are any sections reported NOT FOUND that are visibly present?** That is a
   heading or `summary`-attribute wording this parser has not seen. It is the
   most likely failure and the easiest to fix.
2. **Does every parsed number match the report?** Watch for thousands
   separators, `K`/`M` suffixes, and units (`10.92ms` vs `10.92`).
3. **Is `Elapsed`, `DB Time` and `Average Active Sessions` right?** Everything
   downstream is ranked against DB Time, so an error here poisons every finding.

## Step 4 — record the expectation so it never silently drifts

```bash
python -m oracle_diag conformance /path/to/awrrpt.html --write-expect expect.json
```

Open `expect.json`. It is deliberately small — around 30 values — because an
expectation file nobody checks proves nothing. Verify each value against the
report, correct anything wrong, and commit it next to the anonymised report.

Then wire it into CI:

```bash
python -m oracle_diag conformance fixtures/awr_19c_prod.html --expect fixtures/expect_19c.json
# exit 0 = parser still agrees with the report; exit 1 = drift, with a diff
```

## Step 5 — report anything wrong

If a value is wrong or a section is missed, that is a parser bug for your Oracle
version. What is needed to fix it:

- the Oracle release,
- the section name as it appears in your report,
- the `summary="..."` attribute of the table (HTML) or the heading line (text),
- the column headers,
- one example row.

Section matching is keyword-based against anchor + heading + `summary`, and
column matching is keyword-based against header fragments, so a fix is normally
one added keyword rather than a rewrite.

---

## What this does and does not establish

**Establishes:** that the parser reads your Oracle version's report format
correctly, and that it will keep doing so as the toolchain changes.

**Does not establish:** that the analysis is right for your workload. The
validity gate, DB Time ranking and correlation logic are covered by the test
suite; whether a given recommendation suits your system remains a DBA judgement.
That is what the risk classification and human-approval requirements are for.

## Current status

| Format | Fixture | Source | Validated against a real report |
|---|---|---|---|
| AWR HTML 19c | `awr_19c_billing.html` | synthetic | **No** |
| AWR text 19c | `awr_19c_billing.txt` | synthetic | **No** |
| AWR HTML 12c | `awr_12c_drift.html` | synthetic (drift variant) | **No** |
| AWR Global (RAC) | `awrgrpt_rac.html` | synthetic | **No** |
| ASH HTML | `ashrpt_billing.html` | synthetic | **No** |
| ADDM text | `addmrpt_billing.txt` | synthetic | **No** |
| Statspack text | `spreport_legacy.txt` | synthetic | **No** |
| `DISPLAY_CURSOR` | `xplan_allstats.txt` | synthetic | **No** |

Until a row in that table says yes, the parser is **logic-verified but not
field-verified**, and the readiness assessment reflects that.
