"""Deterministic Oracle diagnostics toolchain (AWR / ASH / ADDM).

Design rule that governs every module here: **numbers are parsed, never
recalled.** The LLM never sees a raw AWR report; it sees a compact, redacted,
already-ranked metric pack produced by this package. Anything this package
could not extract is reported as "Not present in the supplied AWR report."
rather than inferred.

Entry point: ``python -m oracle_diag --help``
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
