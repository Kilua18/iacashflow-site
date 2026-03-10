"""
SWARM-CORP v3 — Shared Utilities
Fonctions utilitaires partagées entre les modules.
"""

import fcntl
import json
from contextlib import contextmanager
from pathlib import Path

import yaml


def flatten_agents(config_path: str = "config.yaml") -> list:
    """Flatten agent hierarchy from config into a flat list.

    Single source of truth — used by engine, agents, and dashboard.
    (G6 fix: was duplicated 3x across modules)
    """
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    agents = []
    departments = config.get("agents", {}).get("departments", {})
    for dept_name, dept_agents in departments.items():
        for agent in dept_agents:
            agent_copy = dict(agent)
            agent_copy["department"] = dept_name
            agents.append(agent_copy)
    return agents


@contextmanager
def locked_file_write(file_path: str | Path, data: dict):
    """Write JSON with exclusive file locking to prevent race conditions.

    G8 fix: prevents concurrent writes from corrupting shared JSON files.
    Uses fcntl.LOCK_EX for exclusive locking on the write path.
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "w") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            json.dump(data, f, indent=2)
            f.flush()
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


@contextmanager
def locked_file_read(file_path: str | Path) -> dict:
    """Read JSON with shared file locking to prevent reading partial writes.

    G8 fix: prevents reading corrupted data during concurrent operations.
    """
    file_path = Path(file_path)

    with open(file_path, "r") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_SH)
        try:
            data = json.load(f)
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    yield data
