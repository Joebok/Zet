"""Preview or synchronize the Zet project without loading application/runtime state."""
import argparse
import json
import os
from pathlib import Path
import sys

from zet.services.github_client import GitHubClient
from zet.services.project_board_sync_service import ProjectBoardSyncService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default="Joebok/Zet")
    parser.add_argument("--owner", default="Joebok")
    parser.add_argument("--project-number", type=int, default=1)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--issue", type=int)
    selection.add_argument("--all", action="store_true", help="Bounded one-time/manual repair inventory; excludes archived items.")
    selection.add_argument("--event-file", type=Path)
    parser.add_argument("--apply", action="store_true", help="Write and verify changes. Default is a read-only preview.")
    args = parser.parse_args()
    if args.issue is not None and args.issue < 1:
        parser.error("--issue must be a positive issue number")
    results, failed = [], False
    try:
        if args.event_file:
            event = json.loads(args.event_file.read_text(encoding="utf-8"))
            if event.get("repository", {}).get("full_name") != args.repository or "pull_request" in event.get("issue", {}):
                raise ValueError("The event must describe an issue in the configured repository.")
            args.issue = int(event["issue"]["number"])
        github = GitHubClient(args.repository)
        token = os.environ.get("ZET_PROJECT_TOKEN")
        if os.environ.get("GITHUB_ACTIONS") == "true" and not token:
            raise ValueError("ZET_PROJECT_TOKEN is missing. Configure the project-access Actions secret.")
        project_github = GitHubClient(args.repository, token=token) if token else github
        service = ProjectBoardSyncService(github, project_github, owner=args.owner, number=args.project_number)
        service.discover()
        numbers = sorted(service.inventory()[0]) if args.all else [args.issue]
        for number in numbers:
            try:
                result = service.sync(number, apply=args.apply)
            except Exception as exc:
                failed = True
                result = {"number": number, "error": str(exc)}
            results.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
    except Exception as exc:
        failed = True
        results.append({"error": str(exc)})
        print(json.dumps(results[-1]), flush=True)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as output:
            output.write("## Project board synchronization\n\n")
            output.write("Mode: " + ("apply" if args.apply else "preview") + ".\n\n")
            for result in results:
                # JSON keeps issue content out of Markdown commands/HTML.
                output.write("```json\n" + json.dumps(result, ensure_ascii=False, indent=2) + "\n```\n\n")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
