"""Step 7 - The 13 analysis queries, parsed from ``sql/queries.sql``.

Keeping the SQL in one ``.sql`` file means the notebook, the Streamlit app and
anyone using a MySQL client all run exactly the same statements.
"""
import re
import sys
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.config import SQL_DIR

_HEADER = re.compile(r"^--\s*(Q\d+)\.\s*(.+)$")

SECTIONS = {
    **{f"Q{i}": "literacy_rates" for i in (1, 2, 3)},
    **{f"Q{i}": "illiteracy_population" for i in (4, 5, 6)},
    **{f"Q{i}": "gdp_schooling" for i in (7, 8, 9)},
    **{f"Q{i}": "Join queries" for i in (10, 11, 12, 13)},
}


@dataclass
class Query:
    qid: str
    title: str
    sql: str

    @property
    def section(self) -> str:
        return SECTIONS.get(self.qid, "Other")

    @property
    def label(self) -> str:
        return f"{self.qid}. {self.title}"


def load_queries(path: Path = SQL_DIR / "queries.sql") -> list[Query]:
    queries: list[Query] = []
    current: Query | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _HEADER.match(line.strip())
        if m:
            current = Query(m.group(1), m.group(2).strip(), "")
            queries.append(current)
        elif current is not None and not line.strip().startswith("--"):
            current.sql += line + "\n"
    for q in queries:
        q.sql = q.sql.strip()
    return queries


QUERIES = load_queries()

if __name__ == "__main__":
    for q in QUERIES:
        print(f"[{q.section}] {q.label}")
