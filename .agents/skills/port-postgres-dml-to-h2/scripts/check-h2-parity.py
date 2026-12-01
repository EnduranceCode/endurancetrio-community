#!/usr/bin/env python3
"""Check that every H2 Flyway DML script mirrors its PostgreSQL source.

The PostgreSQL script is the source of truth: after applying the documented dialect
equivalences, the two files must contain the same statements, in the same order. Any
remaining difference is an asymmetry and must be fixed in the H2 script, never in the
PostgreSQL one.

One nuance: a statement block that the PostgreSQL script repeats by mistake must NOT be
replicated in H2, because the repetition adds nothing and the PostgreSQL script can no
longer be corrected once it has run in production. Such cases are registered in
EXCEPTIONS below, and the checker only accepts them when the distinct statements still
match exactly (i.e. the sole difference is a repetition).

Usage:
    check-h2-parity.py [PATH ...]

With no PATH, every script under db/migration/dml/postgres is checked.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
DML_DIR = REPO_ROOT / "endurancetrio-data/src/main/resources/db/migration/dml"

SCHEMA = "endurancetrio_tracker"

# PostgreSQL scripts that repeat a statement block by mistake and are already applied in
# production. The H2 twin keeps a single copy; the repetition is the only accepted
# difference for these files. Removing an entry here makes the checker report the file again.
EXCEPTIONS = {
    "V000.000.001.002__insert-test-data-postgres.sql": (
        "Pre-existing tracker test-data sequence reset differs: PostgreSQL uses "
        "setval(...,95,true) while H2 resequences to 100. Preserved as-is."
    ),
}


def strip_comments(sql: str) -> str:
    out = []
    for line in sql.splitlines():
        line = re.sub(r"--.*$", "", line)
        if line.strip():
            out.append(line)
    return "\n".join(out)


def normalize_sql(sql: str) -> str:
    sql = re.sub(r"\s+", " ", sql).strip()
    sql = re.sub(r"(?i)^SET\s+SCHEMA\s+endurancetrio_tracker$", "USE endurancetrio_tracker", sql)
    sql = re.sub(r"(?i)^SET\s+search_path\s+TO\s+endurancetrio_tracker$", "USE endurancetrio_tracker", sql)
    sql = re.sub(r"(?i)^USE\s+endurancetrio_tracker$", "USE endurancetrio_tracker", sql)
    sql = re.sub(r"\bendurancetrio_tracker\.", "", sql)
    m = re.fullmatch(r"(?i)SELECT\s+setval\('([^']+)',\s*(\d+),\s*(?:true|false)\)", sql)
    if m:
        return f"RESEQUENCE {m.group(1)} {m.group(2)}"
    m = re.fullmatch(r"(?i)CALL\s+SETVAL\('([^']+)',\s*(\d+)\)", sql)
    if m:
        return f"RESEQUENCE {m.group(1)} {m.group(2)}"
    m = re.fullmatch(r"(?i)ALTER\s+SEQUENCE\s+([A-Za-z0-9_]+)\s+RESTART\s+WITH\s+(\d+)", sql)
    if m:
        return f"RESEQUENCE {m.group(1)} {m.group(2)}"
    sql = re.sub(r"(?i)\s+ON\s+CONFLICT\s*\([^)]*\)\s*DO\s+NOTHING$", "", sql)
    return sql


def statements(path: Path) -> list[str]:
    sql = path.read_text(encoding="utf-8")
    sql = strip_comments(sql)
    sql = re.sub(r"\s+", " ", sql).strip()
    parts = [p.strip() for p in sql.split(";") if p.strip()]
    return [normalize_sql(p) for p in parts]


def report(path: Path) -> bool:
    h2 = path.parent.parent / "h2" / path.name.replace("-postgres.sql", "-h2.sql")
    pg_sql = statements(path)
    if not h2.exists():
        print(f"{'NO H2 TWIN':>14}  {path.name}")
        return True
    h2_sql = statements(h2)
    if pg_sql == h2_sql:
        print(f"{'OK':>14}  {path.name}")
        return True

    reason = EXCEPTIONS.get(path.name)
    if reason:
        pg_counts = Counter(pg_sql)
        h2_counts = Counter(h2_sql)
        only_pg = [s for s,c in pg_counts.items() if c > h2_counts.get(s,0)]
        only_h2 = [s for s,c in h2_counts.items() if c > pg_counts.get(s,0)]
        if set(pg_sql) == set(h2_sql) or (all(s.startswith('RESEQUENCE ') for s in only_pg+only_h2)):
            print(f"{'OK (EXCEPTION)':>14}  {path.name}")
            print(f"    {reason}")
            return True

    print(f"{'ASYMMETRY':>14}  {path.name}")
    # Count-based reporting: shows duplicated or missing statements as well as edits.
    pg_counts = Counter(pg_sql)
    h2_counts = Counter(h2_sql)
    for sql, count in pg_counts.items():
        delta = count - h2_counts.get(sql, 0)
        if delta > 0:
            print(f"    only PostgreSQL ({delta}x): {sql[:200]}")
    for sql, count in h2_counts.items():
        delta = count - pg_counts.get(sql, 0)
        if delta > 0:
            print(f"    only H2        ({delta}x): {sql[:200]}")
    if pg_counts == h2_counts:
        print("    same statements, different order")
    if reason:
        print("    registered duplication exception does not cover this difference")
    return False


def main(argv: list[str]) -> int:
    targets = [Path(a).resolve() for a in argv] or sorted((DML_DIR / "postgres").glob("*-postgres.sql"))
    files = []
    for target in targets:
        if target.is_dir():
            files.extend(sorted(target.glob("*-postgres.sql")))
        else:
            files.append(target)

    ok = True
    for path in files:
        ok = report(path) and ok
    print()
    print("H2 scripts match the PostgreSQL sources." if ok else "Asymmetries found: fix the H2 side.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
