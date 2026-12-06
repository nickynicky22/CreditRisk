"""LOT 5B — journal d'audit non modifiable, chaîné et exportable.

Chaque entrée contient l'empreinte de la précédente (chaînage SHA-256) et une
empreinte canonique propre. Une commande de vérification d'intégrité permet de
détecter toute altération. L'export SIEM se fait en JSON (fichier) ou syslog.
"""

from __future__ import annotations

import hashlib
import json
import logging
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditLog

logger = logging.getLogger("creditrisk.audit")
GENESIS_HASH = "0" * 64


def _json_safe(obj):
    return json.loads(json.dumps(obj, default=str, sort_keys=True))


def _canonical_payload(entry: dict[str, Any]) -> str:
    return json.dumps(entry, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))


def compute_entry_hash(entry: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_payload(entry).encode("utf-8")).hexdigest()


def _canon_dt(value) -> str | None:
    if value is None:
        return None
    try:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        value = value.astimezone(timezone.utc)
        # format stable (microsecondes conservées) pour hash et vérification
        return value.strftime("%Y-%m-%dT%H:%M:%S.%f+00:00")
    except Exception:
        return str(value)


def _canon_uuid(value) -> str | None:
    if value is None:
        return None
    return str(value)


def _entry_fields(row: AuditLog) -> dict[str, Any]:
    return {
        "chain_sequence": int(row.chain_sequence) if row.chain_sequence is not None else None,
        "prev_hash": row.prev_hash,
        "table_name": row.table_name,
        "record_id": _canon_uuid(row.record_id),
        "action": row.action,
        "performed_by": _canon_uuid(row.performed_by),
        "old_values": _json_safe(row.old_values) if row.old_values is not None else None,
        "new_values": _json_safe(row.new_values) if row.new_values is not None else None,
        "performed_at": _canon_dt(row.performed_at),
    }


def _dialect_name(db: Session) -> str:
    try:
        bind = db.get_bind()
        return (bind.dialect.name or "").lower() if bind is not None else ""
    except Exception:
        return ""


def _next_chain(db: Session) -> tuple[int, str]:
    """Retourne (sequence, prev_hash) en verrouillant la tête de chaîne.

    Les lectures spéculatives sont enfermées dans un point de sauvegarde : si
    la séquence manque ou si le verrou échoue, seule la sonde est annulée. Sans
    cela, PostgreSQL invalide toute la transaction et l'appelant (par exemple
    une connexion) perd ses écritures déjà faites.
    """
    dialect = _dialect_name(db)
    if dialect == "postgresql":
        try:
            with db.begin_nested():
                last = db.execute(
                    text(
                        "SELECT chain_sequence, entry_hash FROM audit_logs "
                        "WHERE chain_sequence IS NOT NULL "
                        "ORDER BY chain_sequence DESC LIMIT 1 FOR UPDATE"
                    )
                ).first()
                seq = int(db.execute(text("SELECT nextval('audit_logs_chain_seq')")).scalar())
            if last is not None:
                return seq, str(last[1] or GENESIS_HASH)
            return seq, GENESIS_HASH
        except Exception:
            logger.warning("audit_chain_sequence_unavailable", exc_info=False)
        # Repli applicatif, lui aussi protégé par un point de sauvegarde.
        try:
            with db.begin_nested():
                last = db.execute(
                    text(
                        "SELECT chain_sequence, entry_hash FROM audit_logs "
                        "WHERE chain_sequence IS NOT NULL "
                        "ORDER BY chain_sequence DESC LIMIT 1"
                    )
                ).first()
            if last is not None:
                return int(last[0]) + 1, str(last[1] or GENESIS_HASH)
        except Exception:
            logger.warning("audit_chain_head_unavailable", exc_info=False)
        return 1, GENESIS_HASH

    # Fallback (tests/création locale) : calcul applicatif.
    last = (
        db.query(AuditLog)
        .filter(AuditLog.chain_sequence.isnot(None))
        .order_by(AuditLog.chain_sequence.desc())
        .first()
    )
    if last is None:
        return 1, GENESIS_HASH
    return int(last.chain_sequence) + 1, str(last.entry_hash or GENESIS_HASH)


def _export_entry(row: AuditLog) -> None:
    mode = (getattr(settings, "audit_export_mode", "json") or "json").strip().lower()
    if mode in ("none", "off", "disabled", ""):
        return
    payload = {
        "event": "audit_log",
        **_entry_fields(row),
        "id": int(row.id) if row.id is not None else None,
        "entry_hash": row.entry_hash,
    }
    line = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    if mode == "json":
        try:
            path = Path(getattr(settings, "audit_export_json_path", "logs/audit_export.jsonl"))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:
            logger.warning("audit_export_json_failed", exc_info=False)
        return
    if mode == "syslog":
        try:
            host = getattr(settings, "audit_syslog_host", "127.0.0.1")
            port = int(getattr(settings, "audit_syslog_port", 514) or 514)
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.sendto((line + "\n").encode("utf-8"), (host, port))
            finally:
                sock.close()
        except Exception:
            logger.warning("audit_export_syslog_failed", exc_info=False)


def write_audit_log(
    db: Session,
    table_name: str,
    record_id: UUID,
    action: str,
    performed_by: UUID | None,
    new_values: dict | None = None,
    old_values: dict | None = None,
    request_id: str | None = None,
) -> AuditLog | None:
    """Écrit une ligne de piste d'audit chaînée.

    `request_id` est conservé sous `_request_id` dans new_values pour compatibilité.
    """
    payload = dict(new_values) if new_values else None
    if request_id:
        payload = {**(payload or {}), "_request_id": request_id}
    safe_new = _json_safe(payload) if payload else None
    safe_old = _json_safe(old_values) if old_values else None

    row = AuditLog(
        table_name=table_name,
        record_id=record_id,
        action=action,
        performed_by=performed_by,
        new_values=safe_new,
        old_values=safe_old,
    )

    try:
        seq, prev_hash = _next_chain(db)
    except Exception:
        logger.warning("audit_chain_unavailable", exc_info=False)
        db.add(row)
        try:
            db.flush()
        except Exception:
            return None
        return row

    row.chain_sequence = seq
    row.prev_hash = prev_hash
    row.performed_at = datetime.now(timezone.utc)
    row.entry_hash = compute_entry_hash(_entry_fields(row))
    db.add(row)
    try:
        db.flush()
    except Exception:
        logger.warning("audit_chain_write_failed", exc_info=False)
        try:
            db.rollback()
        except Exception:
            pass
        row.chain_sequence = None
        row.prev_hash = None
        row.entry_hash = None
        db.add(row)
        try:
            db.flush()
        except Exception:
            return None
        return row
    _export_entry(row)
    return row


def verify_audit_chain(db: Session, limit: int | None = None) -> dict[str, Any]:
    """Vérifie l'intégrité du chaînage. Retourne un rapport détaillé."""
    query = (
        db.query(AuditLog)
        .filter(AuditLog.chain_sequence.isnot(None))
        .order_by(AuditLog.chain_sequence.asc())
    )
    if limit:
        query = query.limit(int(limit))
    rows = query.all()
    checked = 0
    prev_hash = GENESIS_HASH
    prev_seq = 0
    for row in rows:
        checked += 1
        seq = int(row.chain_sequence)
        if seq != prev_seq + 1:
            return {
                "ok": False,
                "checked": checked,
                "broken_at_sequence": seq,
                "broken_at_id": int(row.id),
                "reason": f"sequence_gap (attendu {prev_seq + 1}, trouvé {seq})",
            }
        if (row.prev_hash or "") != prev_hash:
            return {
                "ok": False,
                "checked": checked,
                "broken_at_sequence": seq,
                "broken_at_id": int(row.id),
                "reason": "prev_hash_mismatch",
            }
        expected = compute_entry_hash(_entry_fields(row))
        if (row.entry_hash or "") != expected:
            return {
                "ok": False,
                "checked": checked,
                "broken_at_sequence": seq,
                "broken_at_id": int(row.id),
                "reason": "entry_hash_mismatch",
            }
        prev_hash = row.entry_hash or ""
        prev_seq = seq
    return {"ok": True, "checked": checked, "broken_at_sequence": None, "reason": None}


def retention_cutoff() -> datetime:
    years = max(1, int(getattr(settings, "audit_retention_years", 5) or 5))
    return datetime.now(timezone.utc) - timedelta(days=365 * years)


def export_audit_jsonl(db: Session, output_path: str, limit: int | None = None) -> int:
    query = db.query(AuditLog).order_by(AuditLog.id.asc())
    if limit:
        query = query.limit(int(limit))
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as fh:
        for row in query.yield_per(500):
            payload = {"event": "audit_log", "id": int(row.id), **_entry_fields(row), "entry_hash": row.entry_hash}
            fh.write(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str) + "\n")
            count += 1
    return count
