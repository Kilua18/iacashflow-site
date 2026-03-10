#!/usr/bin/env python3
"""
SWARM-CORP v3 — CLI Principal
Point d'entrée opérateur pour l'orchestration multi-agents.

Usage:
    python swarm.py decompose "Description"
    python swarm.py sprint plan --name "Sprint 1"
    python swarm.py sprint start
    python swarm.py merge [--task TASK_ID | --all]
    python swarm.py dashboard
    python swarm.py review
    python swarm.py evaluate
    python swarm.py sprint close
    python swarm.py hotfix "description"
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

from agents import AgentManager
from engine import SprintManager, TaskEngine
from quality import QualityGate, QualityGateError


def load_config(config_path: str = "config.yaml") -> dict:
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def cmd_decompose(args):
    """Decompose a project description into tasks."""
    print(f"Decomposing: {args.description}")
    engine = TaskEngine()
    # Stub: in production, this calls Claude to decompose
    print("Task decomposition would be performed here.")


def cmd_sprint(args):
    """Manage sprint lifecycle."""
    engine = TaskEngine()
    sprint_mgr = SprintManager(engine)

    if args.sprint_action == "plan":
        name = args.name or "Sprint 1"
        sprint = sprint_mgr.plan_sprint(name)
        print(f"Sprint '{name}' planned with {len(sprint['tasks'])} tasks.")
    elif args.sprint_action == "start":
        name = args.name or "Sprint 1"
        sprint = sprint_mgr.start_sprint(name)
        print(f"Sprint '{name}' started.")
    elif args.sprint_action == "close":
        name = args.name or "Sprint 1"
        sprint = sprint_mgr.close_sprint(name)
        print(f"Sprint '{name}' closed.")


def cmd_merge(args):
    """Merge agent submissions into main — WITH FULL QUALITY ENFORCEMENT.

    Enforcements:
    - G1: quality_gate_score threshold (score must be >= configured minimum)
    - G2: min_acceptable_score warning + auto_approve_threshold bypass
    - G3: required_approvals count must be met (unless auto-approved)
    """
    config = load_config()
    quality_gate = QualityGate()
    engine = TaskEngine()
    reviews_dir = config.get("paths", {}).get("reviews", "shared/reviews")

    # Determine which tasks to merge
    if args.task:
        task_ids = [args.task]
    elif args.all:
        tasks = engine.load_tasks()
        task_ids = [t["id"] for t in tasks if t.get("status") == "submitted"]
    else:
        print("Error: specify --task TASK_ID or --all")
        sys.exit(1)

    if not task_ids:
        print("No tasks to merge.")
        return

    merged = []
    blocked = []

    for task_id in task_ids:
        print(f"\n{'='*60}")
        print(f"Processing task: {task_id}")
        print(f"{'='*60}")

        # --- G1 FIX: ENFORCE QUALITY GATE SCORE ---
        try:
            result = quality_gate.check_gate(task_id, reviews_dir)
        except QualityGateError as e:
            print(f"BLOCKED: {e}")
            blocked.append({"task_id": task_id, "error": str(e)})
            continue

        score = result["score"]
        threshold = quality_gate.quality_gate_score

        # --- G2 FIX: USE min_acceptable_score AND auto_approve_threshold ---
        if score < quality_gate.min_acceptable_score:
            print(
                f"WARNING: score {score}/100 is below min_acceptable_score "
                f"({quality_gate.min_acceptable_score}/100). Review carefully."
            )

        print(f"Score: {score}/100 (threshold: {threshold}/100)")

        if result["auto_approved"]:
            print(f"AUTO-APPROVED (score >= {quality_gate.auto_approve_threshold}) — skipping approval check.")
        else:
            # --- G3 FIX: ENFORCE required_approvals ---
            approval_result = quality_gate.check_approvals(task_id, reviews_dir)
            if not approval_result["met"]:
                msg = (
                    f"Task {task_id} BLOCKED: {approval_result['approval_count']} approvals "
                    f"< required {approval_result['required']}. Merge refused."
                )
                print(f"BLOCKED: {msg}")
                blocked.append({"task_id": task_id, "error": msg})
                continue
            print(
                f"Approvals: {approval_result['approval_count']}/{approval_result['required']} — "
                f"proceeding to merge."
            )

        # Perform the actual git merge
        task_branch = f"agent/{task_id}"
        try:
            subprocess.run(
                ["git", "merge", "--no-ff", task_branch, "-m", f"Merge {task_id} (score: {score}/100)"],
                check=True,
                capture_output=True,
                text=True,
            )
            print(f"Merged {task_id} successfully.")
            merged.append({"task_id": task_id, "score": score})
        except subprocess.CalledProcessError as e:
            print(f"Git merge failed for {task_id}: {e.stderr}")
            blocked.append({"task_id": task_id, "error": f"git merge failed: {e.stderr}"})

    # Summary
    print(f"\n{'='*60}")
    print("MERGE SUMMARY")
    print(f"{'='*60}")
    print(f"Merged:  {len(merged)}")
    print(f"Blocked: {len(blocked)}")

    if blocked:
        print("\nBlocked tasks:")
        for b in blocked:
            print(f"  - {b['task_id']}: {b['error']}")

    if blocked and not merged:
        sys.exit(1)


def cmd_review(args):
    """Pipeline de review."""
    print("Review pipeline would be executed here.")


def cmd_evaluate(args):
    """Score submissions."""
    quality_gate = QualityGate()
    engine = TaskEngine()
    tasks = engine.load_tasks()

    for task in tasks:
        if task.get("status") == "submitted":
            result = quality_gate.score_submission(task["id"])
            status = "PASS" if result["passed"] else "FAIL"
            print(f"[{status}] {task['id']}: {result['score']}/100")


def cmd_dashboard(args):
    """Monitoring live."""
    print("Dashboard would be displayed here.")


def cmd_hotfix(args):
    """Correctif urgent."""
    print(f"Hotfix: {args.description}")


def main():
    parser = argparse.ArgumentParser(
        description="SWARM-CORP v3 — Multi-agent orchestration CLI"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # decompose
    p_decompose = subparsers.add_parser("decompose", help="Decompose project into tasks")
    p_decompose.add_argument("description", help="Project description")
    p_decompose.set_defaults(func=cmd_decompose)

    # sprint
    p_sprint = subparsers.add_parser("sprint", help="Sprint management")
    p_sprint.add_argument("sprint_action", choices=["plan", "start", "close"])
    p_sprint.add_argument("--name", default="Sprint 1", help="Sprint name")
    p_sprint.set_defaults(func=cmd_sprint)

    # merge
    p_merge = subparsers.add_parser("merge", help="Merge agent submissions")
    p_merge.add_argument("--task", help="Specific task ID to merge")
    p_merge.add_argument("--all", action="store_true", help="Merge all submitted tasks")
    p_merge.set_defaults(func=cmd_merge)

    # review
    p_review = subparsers.add_parser("review", help="Run review pipeline")
    p_review.set_defaults(func=cmd_review)

    # evaluate
    p_evaluate = subparsers.add_parser("evaluate", help="Score submissions")
    p_evaluate.set_defaults(func=cmd_evaluate)

    # dashboard
    p_dashboard = subparsers.add_parser("dashboard", help="Live monitoring")
    p_dashboard.set_defaults(func=cmd_dashboard)

    # hotfix
    p_hotfix = subparsers.add_parser("hotfix", help="Urgent fix")
    p_hotfix.add_argument("description", help="Hotfix description")
    p_hotfix.set_defaults(func=cmd_hotfix)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
