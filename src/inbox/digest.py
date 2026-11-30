from __future__ import annotations

import json
import sqlite3
import sys
from datetime import UTC, datetime, timedelta


def build_digest(conn: sqlite3.Connection, lookback_hours: float = 24.0) -> str:
    since = (datetime.now(UTC) - timedelta(hours=lookback_hours)).isoformat()
    rows = conn.execute(
        "SELECT event, payload, at FROM audit_log WHERE at >= ? ORDER BY seq ASC", (since,)
    ).fetchall()
    events: dict[str, int] = {}
    threads: set[str] = set()
    for r in rows:
        events[r["event"]] = events.get(r["event"], 0) + 1
        try:
            p = json.loads(r["payload"])
            if isinstance(p, dict) and "neg" in p:
                threads.add(str(p["neg"]))
        except Exception:
            pass
    states = conn.execute(
        "SELECT state, COUNT(*) AS n FROM negotiations GROUP BY state ORDER BY n DESC"
    ).fetchall()
    out = [
        f"# Daily digest — since {since[:19]}Z",
        "",
        f"**{len(rows)} audit events across {len(threads)} threads**",
        "",
        "## Events",
    ]
    if events:
        for event, count in sorted(events.items(), key=lambda x: -x[1]):
            out.append(f"- `{event}`: {count}")
    else:
        out.append("- _none_")
    out += ["", "## Negotiation states"]
    if states:
        for r in states:
            out.append(f"- `{r['state']}`: {r['n']}")
    else:
        out.append("- _no negotiations yet_")
    return "\n".join(out) + "\n"


def main() -> None:
    from ..config import get_settings
    from ..store.repo import open_db

    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
    print(build_digest(open_db(get_settings().db_path), hours))


if __name__ == "__main__":
    main()
