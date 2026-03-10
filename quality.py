"""
SWARM-CORP v3 — Quality Gate & Scoring
Gère l'évaluation des soumissions d'agents et les quality gates.
"""

import json
import os
from pathlib import Path

import yaml


class QualityGateError(Exception):
    """Raised when a submission fails the quality gate."""


class QualityGate:
    """Enforce quality standards on agent submissions before merge."""

    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        quality_config = config.get("quality", {})
        self.quality_gate_score = quality_config.get("quality_gate_score", 70)
        self.auto_approve_threshold = quality_config.get("auto_approve_threshold", 90)
        self.min_acceptable_score = quality_config.get("min_acceptable_score", 50)
        self.required_approvals = quality_config.get("required_approvals", 2)
        self.scoring_criteria = quality_config.get("scoring_criteria", [])

    def score_submission(self, task_id: str, reviews_dir: str = "shared/reviews") -> dict:
        """Score a task submission based on review files.

        Reads review JSON files for the given task and computes a weighted score.

        Returns:
            dict with keys: task_id, score, breakdown, passed, auto_approved
        """
        review_path = Path(reviews_dir) / f"{task_id}.json"

        if not review_path.exists():
            return {
                "task_id": task_id,
                "score": 0,
                "breakdown": {},
                "passed": False,
                "auto_approved": False,
                "error": f"No review found for task {task_id}",
            }

        with open(review_path, "r") as f:
            review_data = json.load(f)

        breakdown = {}
        total_score = 0
        total_weight = 0

        for criterion in self.scoring_criteria:
            name = criterion["name"]
            weight = criterion["weight"]
            total_weight += weight

            criterion_result = review_data.get("criteria", {}).get(name, {})
            criterion_score = criterion_result.get("score", 0)
            # Normalize to 0-100 range
            normalized = min(max(criterion_score, 0), 100)

            breakdown[name] = {
                "score": normalized,
                "weight": weight,
                "weighted_score": (normalized * weight) / 100,
            }
            total_score += (normalized * weight) / 100

        # Convert to 0-100 scale
        final_score = (total_score / total_weight * 100) if total_weight > 0 else 0
        final_score = round(final_score, 1)

        return {
            "task_id": task_id,
            "score": final_score,
            "breakdown": breakdown,
            "passed": final_score >= self.quality_gate_score,
            "auto_approved": final_score >= self.auto_approve_threshold,
        }

    def check_gate(self, task_id: str, reviews_dir: str = "shared/reviews") -> dict:
        """Check if a task passes the quality gate.

        Returns scoring result. Raises QualityGateError if score < quality_gate_score.
        """
        result = self.score_submission(task_id, reviews_dir)

        if not result["passed"]:
            raise QualityGateError(
                f"Task {task_id} BLOCKED: score {result['score']}/100 "
                f"< quality gate threshold {self.quality_gate_score}/100. "
                f"Merge refused."
            )

        return result

    def check_approvals(self, task_id: str, reviews_dir: str = "shared/reviews") -> dict:
        """Check if a task has enough approvals.

        Returns dict with approval_count and whether requirement is met.
        """
        review_path = Path(reviews_dir) / f"{task_id}.json"

        if not review_path.exists():
            return {
                "task_id": task_id,
                "approval_count": 0,
                "required": self.required_approvals,
                "met": False,
            }

        with open(review_path, "r") as f:
            review_data = json.load(f)

        approvals = review_data.get("approvals", [])
        approval_count = len(approvals)

        return {
            "task_id": task_id,
            "approval_count": approval_count,
            "required": self.required_approvals,
            "met": approval_count >= self.required_approvals,
        }
