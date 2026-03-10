"""
SWARM-CORP v3 — Task Engine
Gère le DAG de tâches, le tri topologique et le SprintManager.
"""

import json
import os
from collections import defaultdict, deque
from pathlib import Path

import yaml


class TaskEngine:
    """Manages task decomposition, DAG ordering, and sprint lifecycle."""

    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        self.paths = config.get("paths", {})
        self.tasks_dir = Path(self.paths.get("tasks", "shared/tasks"))
        self.sprints_dir = Path(self.paths.get("sprints", "shared/sprints"))
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        self.sprints_dir.mkdir(parents=True, exist_ok=True)

    def load_tasks(self) -> list:
        """Load all tasks from the tasks directory."""
        tasks = []
        if not self.tasks_dir.exists():
            return tasks
        for task_file in sorted(self.tasks_dir.glob("*.json")):
            with open(task_file, "r") as f:
                tasks.append(json.load(f))
        return tasks

    def save_task(self, task: dict) -> None:
        """Save a task to the tasks directory."""
        task_id = task["id"]
        task_path = self.tasks_dir / f"{task_id}.json"
        with open(task_path, "w") as f:
            json.dump(task, f, indent=2)

    def topo_sort(self, tasks: list) -> list:
        """Topological sort of tasks based on dependencies."""
        graph = defaultdict(list)
        in_degree = defaultdict(int)
        task_map = {}

        for task in tasks:
            tid = task["id"]
            task_map[tid] = task
            if tid not in in_degree:
                in_degree[tid] = 0
            for dep in task.get("depends_on", []):
                graph[dep].append(tid)
                in_degree[tid] += 1

        queue = deque([t for t in in_degree if in_degree[t] == 0])
        sorted_tasks = []

        while queue:
            tid = queue.popleft()
            if tid in task_map:
                sorted_tasks.append(task_map[tid])
            for neighbor in graph[tid]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return sorted_tasks

    def get_ready_tasks(self, tasks: list) -> list:
        """Get tasks whose dependencies are all completed."""
        completed_ids = {t["id"] for t in tasks if t.get("status") == "completed"}
        ready = []
        for task in tasks:
            if task.get("status") not in ("completed", "in_progress"):
                deps = set(task.get("depends_on", []))
                if deps.issubset(completed_ids):
                    ready.append(task)
        return ready

    def _flatten_agents(self, config_path: str = "config.yaml") -> list:
        """Flatten agent hierarchy from config into a flat list."""
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        agents = []
        departments = config.get("agents", {}).get("departments", {})
        for dept_name, dept_agents in departments.items():
            for agent in dept_agents:
                agent["department"] = dept_name
                agents.append(agent)
        return agents


class SprintManager:
    """Manages sprint lifecycle: plan, start, close."""

    def __init__(self, engine: TaskEngine, config_path: str = "config.yaml"):
        self.engine = engine
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
        self.sprint_config = config.get("sprint", {})
        self.sprints_dir = engine.sprints_dir

    def plan_sprint(self, name: str, task_ids: list = None) -> dict:
        """Plan a new sprint with selected tasks."""
        tasks = self.engine.load_tasks()
        if task_ids:
            sprint_tasks = [t for t in tasks if t["id"] in task_ids]
        else:
            sprint_tasks = self.engine.get_ready_tasks(tasks)

        sprint = {
            "name": name,
            "status": "planned",
            "tasks": [t["id"] for t in sprint_tasks],
            "mode": self.sprint_config.get("execution_mode", "parallel"),
        }

        sprint_path = self.sprints_dir / f"{name.replace(' ', '_').lower()}.json"
        with open(sprint_path, "w") as f:
            json.dump(sprint, f, indent=2)

        return sprint

    def start_sprint(self, sprint_name: str) -> dict:
        """Start a planned sprint."""
        sprint_path = self.sprints_dir / f"{sprint_name.replace(' ', '_').lower()}.json"
        with open(sprint_path, "r") as f:
            sprint = json.load(f)

        sprint["status"] = "in_progress"
        with open(sprint_path, "w") as f:
            json.dump(sprint, f, indent=2)

        return sprint

    def close_sprint(self, sprint_name: str) -> dict:
        """Close a sprint and collect stats."""
        sprint_path = self.sprints_dir / f"{sprint_name.replace(' ', '_').lower()}.json"
        with open(sprint_path, "r") as f:
            sprint = json.load(f)

        sprint["status"] = "closed"
        with open(sprint_path, "w") as f:
            json.dump(sprint, f, indent=2)

        return sprint
