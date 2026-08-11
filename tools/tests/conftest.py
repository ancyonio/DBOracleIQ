import sys
from pathlib import Path

# Make the toolchain importable without installing it, so `pytest` works from
# a clean checkout on a DBA workstation.
TOOLS_ROOT = Path(__file__).resolve().parents[1]
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

FIXTURES = Path(__file__).resolve().parent / "fixtures"
REPO_FIXTURE = FIXTURES / "repo"
#: The repository's own shipped SQL. Several tests hold it to the same
#: standards the toolchain enforces on user code — a solution that fails its
#: own gates has no business enforcing them.
SQL_ROOT = TOOLS_ROOT.parent / "sql"
REPO_ROOT = TOOLS_ROOT.parent
