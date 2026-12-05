import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from app.schemas.models import DecisionLogEntry, DecisionLogResponse

DB_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "syspilot_logs.db")
GENESIS_HASH = "GENESIS_SYSPILOT_SHA256_ROOT"

RFLP_PHASES = ("Requirements", "Functional", "Logical", "Physical")

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS decision_audit (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp   DATETIME NOT NULL,
    rflp_phase  TEXT NOT NULL,
    domain      TEXT NOT NULL DEFAULT 'solar_pv',
    action      TEXT NOT NULL,
    inputs      TEXT NOT NULL,
    outputs     TEXT NOT NULL,
    prev_hash   TEXT NOT NULL DEFAULT '',
    record_hash TEXT NOT NULL DEFAULT ''
)
"""


def _ensure_columns(conn: sqlite3.Connection):
    """Non-destructively migrates legacy v2.0 SQLite tables to include domain and SHA-256 hash chain columns."""
    existing = {row[1] for row in conn.execute("PRAGMA table_info(decision_audit)").fetchall()}
    if "domain" not in existing:
        conn.execute("ALTER TABLE decision_audit ADD COLUMN domain TEXT NOT NULL DEFAULT 'solar_pv'")
    if "prev_hash" not in existing:
        conn.execute("ALTER TABLE decision_audit ADD COLUMN prev_hash TEXT NOT NULL DEFAULT ''")
    if "record_hash" not in existing:
        conn.execute("ALTER TABLE decision_audit ADD COLUMN record_hash TEXT NOT NULL DEFAULT ''")


@contextmanager
def _connect():
    """Open a connection (creating/migrating the DB and table if needed), commit, and close."""
    path = os.path.abspath(DB_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(_CREATE_TABLE_SQL)
        _ensure_columns(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


RFLP_MAP = {
    "Compatibility Analysis": "Physical",
    "Universal Physics Solve": "Physical",
    "First-Principles Physics Law": "Physical",
    "Domain Pack MBSE Evaluation": "Physical",
    "Closed-Loop MBSE V-Model": "Requirements",
    "Enterprise PLM & Modular Scaling": "Physical",
    "Visual MBSE Cockpit Generation": "Logical",
    "MCDA Weight-Stability Audit": "Logical",
    "MCDA Trade-Off": "Logical",
    "Universal TOPSIS/Pareto MCDA": "Logical",
    "System Architecture Synthesis": "Logical",
    "Failure Mode Analysis": "Functional",
    "Universal Margin FMECA": "Functional",
    "Monte Carlo Uncertainty": "Functional",
    "SysML Generation": "Requirements",
    "Executable SysML Verification": "Requirements",
    "Sensitivity Analysis": "Physical",
    "Hallucination Trap Benchmark": "Requirements",
}


def _compute_record_hash(
    prev_hash: str,
    timestamp: str,
    rflp_phase: str,
    domain: str,
    action: str,
    inputs_json: str,
    outputs_json: str,
) -> str:
    payload = f"{prev_hash}|{timestamp}|{rflp_phase}|{domain}|{action}|{inputs_json}|{outputs_json}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_decision(
    action: str,
    inputs: Dict,
    result_summary: str,
    decision_basis: str,
    domain: str = "solar_pv",
    rflp_phase: Optional[str] = None,
):
    """Insert a tamper-evident SHA-256 hash-chained decision into the audit table with RFLP phase tagging."""
    outputs = {"result_summary": result_summary, "decision_basis": decision_basis}
    ts = datetime.now(timezone.utc).isoformat()
    phase = rflp_phase or RFLP_MAP.get(action, "General")
    inputs_str = json.dumps(inputs, sort_keys=True, default=str)
    outputs_str = json.dumps(outputs, sort_keys=True, default=str)

    with _connect() as conn:
        last_row = conn.execute(
            "SELECT record_hash FROM decision_audit ORDER BY id DESC LIMIT 1"
        ).fetchone()
        prev_h = (last_row["record_hash"] if last_row and last_row["record_hash"] else GENESIS_HASH)
        rec_h = _compute_record_hash(prev_h, ts, phase, domain, action, inputs_str, outputs_str)

        conn.execute(
            "INSERT INTO decision_audit (timestamp, rflp_phase, domain, action, inputs, outputs, prev_hash, record_hash) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (ts, phase, domain, action, inputs_str, outputs_str, prev_h, rec_h),
        )


def _row_to_entry(row: sqlite3.Row) -> DecisionLogEntry:
    outputs = json.loads(row["outputs"])
    keys = row.keys()
    return DecisionLogEntry(
        timestamp=row["timestamp"],
        action=row["action"],
        rflp_phase=row["rflp_phase"],
        domain=row["domain"] if "domain" in keys else "solar_pv",
        inputs=json.loads(row["inputs"]),
        result_summary=outputs.get("result_summary", ""),
        decision_basis=outputs.get("decision_basis", ""),
        prev_hash=row["prev_hash"] if "prev_hash" in keys else "",
        record_hash=row["record_hash"] if "record_hash" in keys else "",
    )


def verify_audit_chain(limit: int = 200) -> Dict[str, Any]:
    """Cryptographically verifies the SHA-256 tamper-evident hash chain across logged engineering decisions."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM decision_audit ORDER BY id ASC LIMIT ?", (int(limit),)
        ).fetchall()

    verified_count = 0
    legacy_unhashed_count = 0
    broken_links = []
    expected_prev = GENESIS_HASH

    for row in rows:
        rec_h = row["record_hash"]
        if not rec_h:
            legacy_unhashed_count += 1
            continue

        recomputed = _compute_record_hash(
            row["prev_hash"],
            row["timestamp"],
            row["rflp_phase"],
            row["domain"],
            row["action"],
            row["inputs"],
            row["outputs"],
        )
        chain_ok = (row["prev_hash"] == expected_prev) or (verified_count == 0 and legacy_unhashed_count > 0)
        hash_ok = recomputed == rec_h

        if chain_ok and hash_ok:
            verified_count += 1
            expected_prev = rec_h
        else:
            broken_links.append({
                "id": row["id"],
                "action": row["action"],
                "expected_prev": expected_prev,
                "actual_prev": row["prev_hash"],
                "hash_matches_payload": hash_ok,
            })
            expected_prev = rec_h

    is_intact = len(broken_links) == 0
    return {
        "integrity_verified": is_intact,
        "hash_algorithm": "SHA-256",
        "genesis_anchor": GENESIS_HASH,
        "total_inspected": len(rows),
        "cryptographically_verified_entries": verified_count,
        "legacy_v2_entries": legacy_unhashed_count,
        "head_hash": expected_prev if verified_count > 0 else None,
        "tampered_entries": broken_links,
    }


def query_decision_log(
    rflp_phase: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    limit: int = 50,
) -> DecisionLogResponse:
    """Retrieve logs filtered by RFLP phase and/or timestamp range (ISO 8601 strings)."""
    where, params = [], []
    if rflp_phase:
        where.append("rflp_phase = ?")
        params.append(rflp_phase)
    if since:
        where.append("timestamp >= ?")
        params.append(since)
    if until:
        where.append("timestamp <= ?")
        params.append(until)
    clause = f"WHERE {' AND '.join(where)}" if where else ""

    with _connect() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM decision_audit {clause}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM decision_audit {clause} ORDER BY id DESC LIMIT ?",
            params + [int(limit)],
        ).fetchall()
    return DecisionLogResponse(
        total_entries=total,
        entries=[_row_to_entry(r) for r in reversed(rows)],
    )


def get_decision_log(limit: int = 50) -> DecisionLogResponse:
    """Return the most recent decisions from the audit log."""
    return query_decision_log(limit=limit)


def clear_decision_log():
    """Clear all entries from the decision log."""
    with _connect() as conn:
        conn.execute("DELETE FROM decision_audit")
