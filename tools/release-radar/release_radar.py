"""Read-only status report for recent GitHub Actions runs on public repositories."""

import argparse
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

DEFAULTS = (
    "austugal/lantern:main",
    "austugal/opera-cloud-community-skill:main",
    "austugal/crosscheck:main",
)


def target(value):
    repo, sep, branch = value.partition(":")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", repo):
        raise argparse.ArgumentTypeError("use OWNER/REPO or OWNER/REPO:BRANCH")
    if repo.split("/")[1] in (".", "..") or (sep and not branch.strip()):
        raise argparse.ArgumentTypeError("give a repository name and a nonempty branch")
    return repo, branch or "main"


def get_runs(repo, branch):
    query = urlencode({"branch": branch, "per_page": 50})
    url = f"https://api.github.com/repos/{quote(repo, safe='/')}/actions/runs?{query}"
    request = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "Austugal-Release-Radar/1.0",
    })
    with urlopen(request, timeout=8) as response:
        payload = json.load(response)
    if not isinstance(payload.get("workflow_runs"), list):
        raise ValueError("unexpected GitHub response")
    return payload["workflow_runs"]


def summarize(runs):
    """Keep the newest run by creation time for each workflow on this branch."""
    newest = {}
    for run in sorted(runs, key=lambda row: (row["created_at"], row["id"]), reverse=True):
        if run["workflow_id"] not in newest:
            status = run["status"]
            newest[run["workflow_id"]] = {
                "workflow": run["name"],
                "status": (run.get("conclusion") or status) if status == "completed" else status,
                "created_at": run["created_at"],
                "sha": run["head_sha"][:7],
                "url": run["html_url"],
            }
    return list(newest.values())


def report_for(repo, branch):
    report = {"repo": repo, "branch": branch, "workflows": []}
    try:
        report["workflows"] = summarize(get_runs(repo, branch))
    except HTTPError as exc:
        hint = " (API rate limit)" if exc.code in (403, 429) and exc.headers.get("X-RateLimit-Remaining") == "0" else ""
        report["error"] = f"GitHub returned HTTP {exc.code}{hint}"
    except (OSError, URLError, ValueError, KeyError, TypeError) as exc:
        report["error"] = f"Could not read runs: {exc}"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repos", nargs="*", type=target, metavar="OWNER/REPO[:BRANCH]")
    parser.add_argument("--json", action="store_true", help="output JSON for another dashboard")
    args = parser.parse_args()
    reports = [report_for(*item) for item in (args.repos or tuple(map(target, DEFAULTS)))]
    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        for report in reports:
            print(f"{report['repo']} ({report['branch']})")
            if "error" in report:
                print(f"  {report['error']}")
            elif not report["workflows"]:
                print("  No workflow runs returned for this branch.")
            for run in report["workflows"]:
                print(f"  {run['status']:14} {run['workflow']} | {run['sha']} | {run['created_at']}")
                print(f"  {run['url']}")
    return int(any("error" in report for report in reports))


if __name__ == "__main__":
    raise SystemExit(main())
