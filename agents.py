"""
SWARM-CORP v3 — Agent Manager
Gère l'assignation des agents, les prompts par rôle et le lancement.
"""

import json
import subprocess
from pathlib import Path

import yaml


class AgentManager:
    """Manages agent assignment, prompts, and execution."""

    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        self.agents_config = config.get("agents", {})
        self.scaling = self.agents_config.get("scaling", "STANDARD")
        self.prompts_dir = Path(config.get("paths", {}).get("prompts", "prompts"))

    def _flatten_agents(self) -> list:
        """Flatten agent hierarchy from config into a flat list."""
        agents = []
        departments = self.agents_config.get("departments", {})
        for dept_name, dept_agents in departments.items():
            for agent in dept_agents:
                agent_copy = dict(agent)
                agent_copy["department"] = dept_name
                agents.append(agent_copy)
        return agents

    def get_available_agents(self) -> list:
        """Get agents available for the current scaling level."""
        all_agents = self._flatten_agents()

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
            # Prefer senior for senior-required tasks
            if task_level == "senior":
                seniors = [a for a in dept_agents if a.get("level") == "senior"]
                if seniors:
                    return seniors[0]
            return dept_agents[0]

        # Fallback to any available agent
        return available[0] if available else None

    def get_prompt(self, agent_id: str, task: dict) -> str:
        """Load and format the prompt for a given agent and task."""
        prompt_file = self.prompts_dir / f"{agent_id}.md"
        if prompt_file.exists():
            template = prompt_file.read_text()
        else:
            template = "Complete the following task:\n{task_description}"

        return template.replace("{task_description}", task.get("description", ""))

    def run_claude_command(self, agent_id: str, prompt: str, branch: str = None) -> dict:
        """Launch a Claude Code instance for the given agent.

        Note: In production, this runs claude CLI. For safety, this is a stub.
        """
        print(f"[{agent_id}] Launching Claude Code on branch {branch or 'current'}...")
        return {
            "agent_id": agent_id,
            "status": "launched",
            "branch": branch,
        }
