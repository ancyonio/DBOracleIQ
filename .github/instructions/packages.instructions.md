---
applyTo: "**/*.pks,**/*.pkb"
---

# Package Spec & Body Standards

Layered on top of [plsql.instructions.md](plsql.instructions.md) for packages.
Authoritative guidance: [AGENTS.md](../../AGENTS.md) → Package Development.

- Keep the **spec minimal**: expose only the public API (types, constants,
  cursors, subprogram signatures). Document it with the standard header.
- Put implementation, private helpers, and package state in the **body** only.
- One package = **one cohesive responsibility**. Avoid *God packages* (many
  unrelated procedures) and *circular package dependencies*.
- **Declare `AUTHID` explicitly, always.** Choose `CURRENT_USER` (invoker's
  rights) when the caller's privileges should apply, `DEFINER` when the package
  is a controlled API over objects the caller cannot touch directly. Note that
  result-cached units must run with definer's rights. A package that builds
  dynamic SQL and omits `AUTHID` silently defaults to `DEFINER` and will
  execute caller-supplied text with the owner's privileges — the security scan
  flags this (`python -m oracle_diag scan --repo .`).
- Treat package state deliberately: it persists per session. Consider
  `PRAGMA SERIALLY_REUSABLE` trade-offs and initialise state in the body's
  initialization block only when needed.
- Keep the modification history in the spec header current on every change.
- **Changing a spec invalidates every dependent object.** Check what that means
  before you touch it: `python -m oracle_diag graph --repo . --object <PACKAGE>`.
  Adding to the end of the spec is cheap; reordering or changing a signature is
  not.
- Where a package ships both a legacy and an optimised implementation of the
  same rule (as `PKG_BILLING` does), the utPLSQL suite must prove they are
  **equivalent** before the legacy one is retired. A rewrite validated only
  against its own expectations proves nothing.
