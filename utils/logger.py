import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

AUDIT_LOG_PATH = Path("data/audit.log")


def setup_logger(name: str = "pipeline") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(
        logging.Formatter(
            "[%(asctime)s] %(levelname)-8s %(message)s", datefmt="%H:%M:%S"
        )
    )
    logger.addHandler(console)
    return logger


def audit(stage: str, row_id: str, action: str, detail: str = "", level: str = "INFO"):
    """Append a JSON-lines entry to the audit log."""
    AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "row_id": row_id,
        "action": action,
        "detail": detail,
        "level": level,
    }
    with open(AUDIT_LOG_PATH, "a") as f:
        f.write(json.dumps(entry) + "\n")
    try:
        from dashboard.event_bus import bus

        bus.emit({"type": "audit_event", "ts": entry["ts"], "data": entry})
    except ImportError:
        pass
