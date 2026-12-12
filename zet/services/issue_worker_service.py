"""Deterministic issue selection and fenced checkpoints; Codex does the coding."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
from uuid import uuid4

from zet.services.github_client import TaskServiceError
from zet.services.issue_workflow_labels import WORKFLOW_LABELS


def labels(issue):
    return {item["name"] for item in issue.get("labels", [])}


def timestamp(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return 0


class IssueWorkerService:
    def __init__(self, github, store, usage, trusted_users=("Joebok",)):
        self.github, self.store, self.usage = github, store, usage
        self.trusted = {user.casefold() for user in trusted_users}

    def transition(self, number, state, *, plan_ready=False):
        issue = self.github.repo_api(f"/issues/{number}")
        if issue.get("state") == "closed":
            raise TaskServiceError("This issue is closed; active work labels cannot be applied.", 409)
        desired = sorted((labels(issue) - WORKFLOW_LABELS) | {state} | ({"plan-ready"} if plan_ready else set()))
        self.github.repo_api(f"/issues/{number}/labels", method="PUT", payload={"labels": desired})

    def reconcile(self, issue_number=None, *, confirm_stopped=False):
        """Retain merged delivery history without taking or reviving ownership."""
        if issue_number is not None:
            if not confirm_stopped:
                raise TaskServiceError("Targeted reconciliation requires confirmation that the old worker stopped.", 422)
            return self.reconcile_closed_claim(issue_number)
        completed = []
        with self.store.transaction() as db:
            active = self.store.read(db, "worker", self.github.repository)
            records = list(db.execute("SELECT key,payload FROM records WHERE scope='issue-work'"))
            for key, payload in records:
                claim = json.loads(payload)
                if claim.get("repository") != self.github.repository or claim.get("state") != "needs-review" or not claim.get("pr_number"):
                    continue
                pr = self.github.repo_api(f"/pulls/{claim['pr_number']}")
                if not pr.get("merged_at"):
                    continue
                validation = claim.get("validation", {})
                if (pr.get("head", {}).get("ref") != claim["branch"] or not validation.get("passed")
                        or pr.get("head", {}).get("sha") != validation.get("revision")):
                    raise TaskServiceError("Merged PR differs from the validated retained delivery; inspect before reconciliation.", 409)
                claim.update(state="completed", merged_at=pr["merged_at"], updated_at=time.time())
                self.store.write(db, "issue-work", key, claim)
                if active and active.get("token") == claim["token"]:
                    self.store.write(db, "worker", self.github.repository, claim)
                    self.store.write(db, "status", "worker", {"checked_at": time.time(), "state": "completed", "error": None})
                completed.append(claim["issue_number"])
        return {"state": "reconciled" if completed else "unchanged", "completed": completed}

    def reconcile_closed_claim(self, issue_number):
        """Retire a stopped worker claim only when its validated PR closed the issue."""
        key = f"{self.github.repository}#{issue_number}"
        with self.store.transaction() as db:
            active = self.store.read(db, "worker", self.github.repository)
            history = self.store.read(db, "issue-work", key)
            if not active or not history or active.get("token") != history.get("token"):
                raise TaskServiceError("The active claim and issue history do not identify the same delivery.", 409)
            if active.get("issue_number") != issue_number or history.get("issue_number") != issue_number:
                raise TaskServiceError("The retained claim does not match the selected issue.", 409)
            if active.get("state") == "completed" and history.get("state") == "completed":
                return {"state": "unchanged", "completed": [issue_number]}
            if active.get("state") != "in-progress" or history.get("state") != "in-progress":
                raise TaskServiceError("Only a matching interrupted in-progress claim can be reconciled.", 409)
            if active != history:
                raise TaskServiceError("The active claim differs from its retained issue history.", 409)
            pr_number = active.get("pr_number")
            validation = active.get("validation", {})
            if not pr_number or not validation.get("passed") or not validation.get("revision"):
                raise TaskServiceError("The retained claim has no successful revision validation and PR.", 409)

            issue = self.github.repo_api(f"/issues/{issue_number}")
            pr = self.github.repo_api(f"/pulls/{pr_number}")
            if issue.get("state") != "closed":
                raise TaskServiceError("The selected issue is still open.", 409)
            if (not pr.get("merged_at") or pr.get("base", {}).get("ref") != "main"
                    or pr.get("head", {}).get("ref") != active.get("branch")
                    or pr.get("head", {}).get("sha") != validation["revision"]):
                raise TaskServiceError("The merged PR does not match the validated retained delivery.", 409)

            active.update(state="completed", merged_at=pr["merged_at"], updated_at=time.time())
            self.store.write(db, "worker", self.github.repository, active)
            self.store.write(db, "issue-work", key, active)
            self.store.write(db, "status", "worker", {"checked_at": time.time(), "state": "completed", "error": None})
        return {"state": "reconciled", "completed": [issue_number]}

    def claim(self, worktree):
        self.reconcile()
        now = time.time()
        self.store.put("status", "worker", {"checked_at": now, "state": "checking", "error": None})
        quota = self.usage.refresh()
        if not quota["allowed"]:
            self.store.put("status", "worker", {"checked_at": now, "state": "usage-wait", "error": quota.get("error")})
            return {"state": "usage-wait", "usage": quota}
        with self.store.transaction() as db:
            active = self.store.read(db, "worker", self.github.repository)
            if active and active.get("state") == "in-progress":
                return {"state": "busy", "claim": active, "stale": now - active["updated_at"] > 3600}
            issues, pulls = self.github.issues(), self.github.pulls()
            claims = {key: value for key, payload in db.execute("SELECT key,payload FROM records WHERE scope='issue-work'")
                      for value in [json.loads(payload)]}
            def previous(number):
                return claims.get(f"{self.github.repository}#{number}")
            def associated(issue):
                pattern = rf"(?i)(?:closes|fixes|resolves)\s+(?:{re.escape(self.github.repository)}#|#){issue['number']}\b"
                return [pr for pr in pulls if re.match(rf"codex/issue-{issue['number']}(?:-|$)", pr["head"]["ref"]) or re.search(pattern, pr.get("body") or "")]
            candidates = []
            for issue in issues:
                number, state = issue["number"], labels(issue)
                old = previous(number)
                if old and old.get("state") == "completed":
                    continue
                linked = associated(issue)
                if "in-progress" in state:
                    if old and old.get("state") == "usage-wait":
                        candidates.append((0, issue, old, "resume"))
                        continue
                    return {"state": "attention", "reason": f"Issue #{number} has an unresolved claim. Inspect its work before recovery."}
                if old and "needs-input" in state:
                    comments = self.github.repo_api(f"/issues/{number}/comments?per_page=100", paginate=True)
                    answers = [comment for comment in comments if comment["user"]["login"].casefold() in self.trusted
                               and "<!-- zet-worker-checkpoint -->" not in (comment.get("body") or "")
                               and (comment.get("id", 0) > old["question_comment_id"] if old.get("question_comment_id") else timestamp(comment["created_at"]) > old["updated_at"])]
                    if answers:
                        candidates.append((0, issue, old, "resume"))
                    continue
                if old and "needs-review" in state and linked:
                    reviews = self.github.repo_api(f"/pulls/{linked[0]['number']}/reviews?per_page=100", paginate=True)
                    if any(review["state"] == "CHANGES_REQUESTED" and review["user"]["login"].casefold() in self.trusted
                           and timestamp(review.get("submitted_at")) > old["updated_at"] for review in reviews):
                        candidates.append((0, issue, old, "review-feedback"))
                    continue
                if "codex-ready" not in state or issue.get("assignees") or linked:
                    continue
                dependencies = self.github.repo_api(f"/issues/{number}/dependencies/blocked_by?per_page=100", paginate=True)
                if any(item.get("state") == "open" for item in dependencies):
                    continue
                if old:
                    candidates.append((0, issue, old, "resume"))
                    continue
                refs = self.github.repo_api(f"/git/matching-refs/heads/codex/issue-{number}")
                if any(re.match(rf"refs/heads/codex/issue-{number}(?:-|$)", ref["ref"]) for ref in refs):
                    continue
                priorities = [int(item[9:]) for item in state if re.fullmatch(r"priority:\d+", item)]
                candidates.append((1 + min(priorities, default=1000), issue, None, "new"))
            if not candidates:
                self.store.write(db, "status", "worker", {"checked_at": now, "state": "idle", "error": None})
                return {"state": "idle"}
            _, issue, old, mode = min(candidates, key=lambda item: (item[0], item[1]["created_at"]))
            slug = re.sub(r"[^a-z0-9]+", "-", issue["title"].lower()).strip("-")[:50] or "task"
            claim = {"token": uuid4().hex, "repository": self.github.repository, "issue_number": issue["number"],
                     "branch": old["branch"] if old else f"codex/issue-{issue['number']}-{slug}",
                     "worktree": old["worktree"] if old else str(worktree), "mode": mode,
                     "state": "in-progress", "updated_at": now}
            self.store.write(db, "worker", self.github.repository, claim)
            self.store.write(db, "issue-work", f"{self.github.repository}#{issue['number']}", claim)
            db.commit()  # A failed label update leaves a visible fenced claim, never a second worker.
            self.transition(issue["number"], "in-progress")
            return {"state": "claimed", "claim": claim, "issue": issue}

    def checkpoint(self, token, state, message="", pr_number=None, *, plan_ready=False):
        if state not in {"in-progress", "needs-input", "needs-review", "stopped", "usage-wait"}:
            raise TaskServiceError("Unsupported worker checkpoint.", 422)
        if plan_ready and (state != "needs-input" or not message.strip()):
            raise TaskServiceError("Plan-ready requires needs-input and a message containing the plan and approval request.", 422)
        with self.store.transaction() as db:
            claim = self.store.read(db, "worker", self.github.repository)
            if not claim or claim["token"] != token:
                raise TaskServiceError("This worker no longer owns the issue claim.", 409)
            if claim.get("state") == "completed":
                raise TaskServiceError("This issue delivery is already completed; its claim cannot be resumed.", 409)
            if state == "needs-review":
                validation = claim.get("validation", {})
                revision = subprocess.run(["git", "-C", claim["worktree"], "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
                dirty = subprocess.run(["git", "-C", claim["worktree"], "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
                if not validation.get("passed") or validation.get("revision") != revision or dirty:
                    raise TaskServiceError("Commit the scoped change and run the worker validation command at this revision before delivery.", 409)
                if not pr_number:
                    raise TaskServiceError("A validated ready PR number is required.", 422)
                pr = self.github.repo_api(f"/pulls/{pr_number}")
                if pr.get("draft") or pr["head"]["ref"] != claim["branch"] or pr["head"].get("sha") != revision or pr.get("state") != "open":
                    raise TaskServiceError("The PR must be ready, open and on the claimed issue branch.", 409)
            if message and state not in {"in-progress", "usage-wait"}:
                comment = self.github.repo_api(f"/issues/{claim['issue_number']}/comments", method="POST", payload={"body": "<!-- zet-worker-checkpoint -->\n\n" + message})
                if state == "needs-input" and comment.get("id"):
                    claim["question_comment_id"] = comment["id"]
            if state in WORKFLOW_LABELS:
                self.transition(claim["issue_number"], state, plan_ready=plan_ready)
            claim.update(state=state, updated_at=time.time(), pr_number=pr_number or claim.get("pr_number"))
            self.store.write(db, "worker", self.github.repository, claim)
            self.store.write(db, "issue-work", f"{self.github.repository}#{claim['issue_number']}", claim)
            self.store.write(db, "status", "worker", {"checked_at": time.time(), "state": state, "error": message if state == "stopped" else None})
            return claim

    def validate(self, token):
        from zet.scripts.deploy_release import test_lock
        claim = self.store.get("worker", self.github.repository)
        if not claim or claim["token"] != token or claim["state"] != "in-progress":
            raise TaskServiceError("Validation requires the current active claim.", 409)
        root = Path(claim["worktree"])
        self.checkpoint(token, "in-progress")
        command = ["cmd.exe", "/d", "/c", "npm.cmd run test:e2e"] if os.name == "nt" else ["npm", "run", "test:e2e"]
        env = os.environ.copy()
        env.setdefault("npm_config_cache", str(root / "test-results" / "npm-cache"))
        env.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(root / "test-results" / "playwright-browsers"))
        python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if python.exists():
            subprocess.run([str(python), "-c", "import sys; assert sys.version_info.major == 3"], check=True, timeout=10)
            env["ZET_TEST_PYTHON"] = str(python)
        log = root / "test-results" / "issue-worker-validation.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with test_lock(self.store.root):
            # A descendant can retain a captured pipe after its parent times out.
            # Write directly to a durable log and stop only this owned process tree.
            with log.open("w", encoding="utf-8") as output:
                process = subprocess.Popen(command, cwd=root, env=env, stdout=output, stderr=subprocess.STDOUT,
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), start_new_session=os.name != "nt")
                try:
                    returncode = process.wait(timeout=600)
                except subprocess.TimeoutExpired:
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                                       stdout=output, stderr=subprocess.STDOUT, timeout=20,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    else:
                        os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=20)
                    output.write("\nApproved baseline timed out; its process tree was stopped.\n")
                    returncode = 124
        diff = subprocess.run(["git", "diff", "--check"], cwd=root, capture_output=True, text=True)
        revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        with log.open("a", encoding="utf-8") as output:
            output.write(diff.stdout + diff.stderr)
        validation = {"passed": returncode == 0 and diff.returncode == 0, "revision": revision,
                      "command": "npm run test:e2e; git diff --check", "checked_at": time.time(), "log": str(log)}
        with self.store.transaction() as db:
            current = self.store.read(db, "worker", self.github.repository)
            if not current or current["token"] != token:
                raise TaskServiceError("The validation result belongs to a superseded claim.", 409)
            current.update(validation=validation, updated_at=time.time())
            self.store.write(db, "worker", self.github.repository, current)
            self.store.write(db, "issue-work", f"{self.github.repository}#{claim['issue_number']}", current)
        return validation

    def recover(self, token):
        # Explicit operator action only; a timer never takes ownership from a possibly live agent.
        with self.store.transaction() as db:
            claim = self.store.read(db, "worker", self.github.repository)
            if not claim or claim["token"] != token:
                raise TaskServiceError("Recovery token does not match the retained claim.", 409)
            if claim.get("state") == "completed":
                raise TaskServiceError("A completed delivery cannot be recovered.", 409)
            comments = self.github.repo_api(f"/issues/{claim['issue_number']}/comments?per_page=100", paginate=True)
            self.transition(claim["issue_number"], "needs-input")
            claim.update(state="needs-input", updated_at=time.time(),
                         question_comment_id=max((comment.get("id", 0) for comment in comments), default=0))
            self.store.write(db, "worker", self.github.repository, claim)
            self.store.write(db, "issue-work", f"{self.github.repository}#{claim['issue_number']}", claim)
            return claim
