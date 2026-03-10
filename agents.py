"""
SWARM-CORP v3 — Agent Manager
Gère l'assignation des agents, les prompts par rôle et le lancement.
Inclut G5 fix: timeout + retry/recovery si un agent crash.
"""

import json
import os
import subprocess
import time
from pathlib import Path

import yaml

from utils import flatten_agents


class AgentError(Exception):
    """Raised when an agent fails and cannot be recovered."""


class AgentManager:
    """Manages agent assignment, prompts, and execution with recovery."""

    # G5 fix: configurable retry/timeout
    DEFAULT_TIMEOUT_SECONDS = 300  # 5 min per agent task
    MAX_RETRIES = 2
    RETRY_BACKOFF_BASE = 5  # seconds

    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        self.agents_config = config.get("agents", {})
        self.scaling = self.agents_config.get("scaling", "STANDARD")
        self.prompts_dir = Path(config.get("paths", {}).get("prompts", "prompts"))

        # G4 fix: API key from env var, not config
        self.api_key_env = "ANTHROPIC_API_KEY"
        if not os.environ.get(self.api_key_env):
            print(f"WARNING: {self.api_key_env} not set in environment.")

    def get_available_agents(self) -> list:
        """Get agents available for the current scaling level."""
        # G6 fix: use shared flatten_agents()
        all_agents = flatten_agents(self.config_path)

        scaling_limits = {
            "STARTER": {"eng-lead", "eng-backend", "qa-lead"},
            "STANDARD": {"eng-lead", "eng-backend", "eng-frontend", "qa-lead", "sec-auditor"},
            "FULL": {a["id"] for a in all_agents},
        }

        allowed = scaling_limits.get(self.scaling, scaling_limits["STANDARD"])
        return [a for a in all_agents if a["id"] in allowed]

    def smart_assign(self, task: dict) -> dict | None:
        """Assign the best available agent for a task based on requirements."""
        available = self.get_available_agents()
        task_dept = task.get("department", "engineering")
        task_level = task.get("required_level", "mid")

        # Prefer agents from the same department
        dept_agents = [a for a in available if a["department"] == task_dept]
        if dept_agents:
            if task_level == "senior":
                seniors = [a for a in dept_agents if a.get("level") == "senior"]
                if seniors:
                    return seniors[0]
            return dept_agents[0]

        return available[0] if available else None

    def get_prompt(self, agent_id: str, task: dict) -> str:
        """Load and format the prompt for a given agent and task."""
        prompt_file = self.prompts_dir / f"{agent_id}.md"
        if prompt_file.exists():
            template = prompt_file.read_text()
        else:
            template = "Complete the following task:\n{task_description}"

        return template.replace("{task_description}", task.get("description", ""))

    def run_claude_command(
        self, agent_id: str, prompt: str, branch: str = None,
        timeout: int = None, retries: int = None,
    ) -> dict:
        """Launch a Claude Code instance with timeout and retry recovery (G5 fix).

        If the agent crashes or times out:
        1. Retries up to MAX_RETRIES times with exponential backoff
        2. If all retries fail, marks the task as failed for reassignment
        """
        timeout = timeout or self.DEFAULT_TIMEOUT_SECONDS
        retries = retries or self.MAX_RETRIES

        cmd = ["claude", "--api-key-env", self.api_key_env, "-p", prompt]
        if branch:
            cmd.extend(["--branch", branch])

        last_error = None

        for attempt in range(1, retries + 1):
            print(f"[{agent_id}] Attempt {attempt}/{retries} on branch {branch or 'current'}...")

            try:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )

                if result.returncode == 0:
                    print(f"[{agent_id}] Completed successfully.")
                    return {
                        "agent_id": agent_id,
                        "status": "completed",
                        "branch": branch,
                        "output": result.stdout,
                    }

                last_error = f"exit code {result.returncode}: {result.stderr}"
                print(f"[{agent_id}] Failed: {last_error}")

            except subprocess.TimeoutExpired:
                last_error = f"timed out after {timeout}s"
                print(f"[{agent_id}] {last_error}")

            except OSError as e:
                last_error = str(e)
                print(f"[{agent_id}] OS error: {last_error}")

            # Exponential backoff before retry
            if attempt < retries:
                wait = self.RETRY_BACKOFF_BASE * (2 ** (attempt - 1))
                print(f"[{agent_id}] Retrying in {wait}s...")
                time.sleep(wait)

        # All retries exhausted
        print(f"[{agent_id}] FAILED after {retries} attempts. Marking for reassignment.")
        return {
            "agent_id": agent_id,
            "status": "failed",
            "branch": branch,
            "error": last_error,
            "needs_reassignment": True,
        }

    def reassign_failed_task(self, task: dict, failed_agent_id: str) -> dict | None:
        """Reassign a failed task to a different agent (G5 fix).

        Picks another available agent from the same department, excluding the failed one.
        """
        available = self.get_available_agents()
        candidates = [a for a in available if a["id"] != failed_agent_id]

        task_dept = task.get("department", "engineering")
        dept_candidates = [a for a in candidates if a["department"] == task_dept]

        new_agent = dept_candidates[0] if dept_candidates else (candidates[0] if candidates else None)

        if new_agent:
            print(f"Reassigning task {task['id']} from {failed_agent_id} to {new_agent['id']}")
            return new_agent

        print(f"No available agent to reassign task {task['id']}")
        return None
