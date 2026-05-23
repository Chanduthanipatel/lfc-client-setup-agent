import subprocess
from pathlib import Path

REPO_NAMES = [
    "ui-mdl.smartmcs.io",
    "api-mdl.smartmcs.io",
    "api-client.smartmcs.io",
    "api-workorder.smartmcs.io",
    "api-analytics-cf.smartmcs.io",
    "ui-client.smartmcs.io",
    "wo-events-notifications",
    "api-issue",
]


def find_repos(search_path: str = None) -> dict:
    base = search_path or str(Path.home())
    found = {}
    not_found = []

    for repo in REPO_NAMES:
        try:
            result = subprocess.run(
                ["find", base, "-type", "d", "-name", repo, "-maxdepth", "7"],
                capture_output=True, text=True, timeout=30
            )
            paths = [p for p in result.stdout.strip().splitlines() if p]
            if paths:
                found[repo] = paths[0]
            else:
                not_found.append(repo)
        except subprocess.TimeoutExpired:
            not_found.append(repo)

    return {"found": found, "not_found": not_found}


def get_branches(repo_path: str) -> list:
    result = subprocess.run(
        ["git", "branch", "-a"],
        capture_output=True, text=True, cwd=repo_path
    )
    branches = []
    for line in result.stdout.strip().splitlines():
        branch = line.strip().lstrip("* ").strip()
        if branch:
            branches.append(branch)
    return branches


def create_branch(repo_path: str, source_branch: str, new_branch: str) -> dict:
    subprocess.run(["git", "fetch", "--all"], capture_output=True, cwd=repo_path)

    checkout = subprocess.run(
        ["git", "checkout", source_branch],
        capture_output=True, text=True, cwd=repo_path
    )
    if checkout.returncode != 0:
        return {"success": False, "message": checkout.stderr.strip()}

    create = subprocess.run(
        ["git", "checkout", "-b", new_branch],
        capture_output=True, text=True, cwd=repo_path
    )
    if create.returncode == 0:
        return {"success": True, "message": f"Branch '{new_branch}' created from '{source_branch}'"}
    return {"success": False, "message": create.stderr.strip()}


def push_branch(repo_path: str, branch: str) -> dict:
    result = subprocess.run(
        ["git", "push", "--set-upstream", "origin", branch],
        capture_output=True, text=True, cwd=repo_path
    )
    if result.returncode == 0:
        return {"success": True, "message": f"Branch '{branch}' pushed to origin"}
    return {"success": False, "message": (result.stderr or result.stdout).strip()}
