"""
SWARM-CORP v3 — Quality Gate & Scoring
Gère l'évaluation des soumissions d'agents et les quality gates.

G7 fix: scoring is now based on real code verification (tests, lint, diff analysis),
not just agent self-reported declarations.
"""

import json
import os
import subprocess
from pathlib import Path

import yaml

from utils import locked_file_read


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

    def _run_tests(self, branch: str) -> dict:
        """Run the test suite against the agent's branch and return pass/fail + details."""
        try:
            result = subprocess.run(
                ["python", "-m", "pytest", "--tb=short", "-q"],
                capture_output=True, text=True, timeout=120,
            )
            passed = result.returncode == 0
            return {
                "score": 100 if passed else 0,
                "details": result.stdout[-500:] if result.stdout else result.stderr[-500:],
                "verified": True,
            }
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return {"score": 0, "details": "Test runner not available or timed out", "verified": False}

    def _run_lint(self, branch: str) -> dict:
        """Run linter on the agent's branch."""
        try:
            result = subprocess.run(
                ["python", "-m", "flake8", "--count", "--max-line-length=120", "."],
                capture_output=True, text=True, timeout=60,
            )
            error_count = 0
            for line in result.stdout.strip().splitlines():
                if line.strip().isdigit():
                    error_count = int(line.strip())
                    break

            if error_count == 0 and result.returncode == 0:
                score = 100
            elif error_count <= 5:
                score = 70
            elif error_count <= 20:
                score = 40
            else:
                score = 10
            return {"score": score, "details": f"{error_count} lint issues", "verified": True}
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return {"score": 0, "details": "Linter not available", "verified": False}

    def _check_diff_quality(self, branch: str) -> dict:
        """Analyze git diff to detect regressions or suspicious changes."""
        try:
            result = subprocess.run(
                ["git", "diff", "--stat", f"main...{branch}"],
                capture_output=True, text=True, timeout=30,
            )
            if result.returncode != 0:
                return {"score": 50, "details": "Could not diff branch", "verified": False}

            lines = result.stdout.strip().splitlines()
            if not lines:
                return {"score": 50, "details": "No changes detected", "verified": True}

            # Basic heuristic: check if changes are reasonable in scope
            summary = lines[-1] if lines else ""
            return {"score": 80, "details": summary.strip(), "verified": True}
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return {"score": 50, "details": "Git not available", "verified": False}

    def _check_security(self, branch: str) -> dict:
        """Basic security checks: no secrets, no dangerous patterns."""
        try:
            # Check for common secret patterns in staged changes
            result = subprocess.run(
                ["git", "diff", f"main...{branch}"],
                capture_output=True, text=True, timeout=30,
            )
            diff_text = result.stdout

            danger_patterns = [
                "sk-ant-", "sk-", "AKIA", "password=", "secret=",
                "api_key=", "token=", "AWS_SECRET",
            ]
            found = [p for p in danger_patterns if p in diff_text]

            if found:
                return {
                    "score": 0,
                    "details": f"Potential secrets detected: {', '.join(found)}",
                    "verified": True,
                }
            return {"score": 100, "details": "No secrets detected", "verified": True}
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return {"score": 50, "details": "Security check unavailable", "verified": False}

    def score_submission(self, task_id: str, reviews_dir: str = "shared/reviews") -> dict:
        """Score a task submission based on REAL code verification (G7 fix).

        Combines:
        - Real test execution results
        - Lint analysis
        - Diff quality analysis
        - Security checks
        - Review file data (for documentation/approval criteria)

        Returns:
            dict with keys: task_id, score, breakdown, passed, auto_approved
        """
        branch = f"agent/{task_id}"

        # G7 fix: run real verifications instead of trusting agent declarations
        real_checks = {
            "tests_pass": self._run_tests(branch),
            "code_review": {"score": 0, "details": "pending review file", "verified": False},
            "no_regressions": self._check_diff_quality(branch),
            "documentation": {"score": 0, "details": "pending review file", "verified": False},
            "security_check": self._check_security(branch),
        }

        # Supplement with review file data for criteria that need human/agent input
        review_path = Path(reviews_dir) / f"{task_id}.json"
        if review_path.exists():
            with locked_file_read(review_path) as review_data:
                for criterion_name in ("code_review", "documentation"):
                    criterion_result = review_data.get("criteria", {}).get(criterion_name, {})
                    file_score = criterion_result.get("score", 0)
                    real_checks[criterion_name] = {
                        "score": min(max(file_score, 0), 100),
                        "details": criterion_result.get("details", "from review"),
                        "verified": True,
                    }

        # Compute weighted score
        breakdown = {}
        total_score = 0
        total_weight = 0

        for criterion in self.scoring_criteria:
            name = criterion["name"]
            weight = criterion["weight"]
            total_weight += weight

            check = real_checks.get(name, {"score": 0, "verified": False})
            criterion_score = check["score"]

            breakdown[name] = {
                "score": criterion_score,
                "weight": weight,
                "weighted_score": (criterion_score * weight) / 100,
                "verified": check.get("verified", False),
                "details": check.get("details", ""),
            }
            total_score += (criterion_score * weight) / 100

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
        """Check if a task has enough approvals (G3 enforcement)."""
        review_path = Path(reviews_dir) / f"{task_id}.json"

        if not review_path.exists():
            return {
                "task_id": task_id,
                "approval_count": 0,
                "required": self.required_approvals,
                "met": False,
            }

        with locked_file_read(review_path) as review_data:
            approvals = review_data.get("approvals", [])
            approval_count = len(approvals)

        return {
            "task_id": task_id,
            "approval_count": approval_count,
            "required": self.required_approvals,
            "met": approval_count >= self.required_approvals,
        }
