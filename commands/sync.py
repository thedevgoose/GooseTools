"""
Sync subcommand: pull repos from git and move specified files/folders
to a destination elsewhere on disk.
"""

import shutil
from pathlib import Path

import typer

from lib import shell
from lib.config import config

app = typer.Typer(help="Pull from git and move files to their destination")


@app.command("pull")
def pull_repo(
    repo_path: str = typer.Argument(..., help="Local path to the git repo"),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """git pull on an existing local repo."""
    shell.run(["git", "pull"], cwd=repo_path, dry_run=dry_run)


@app.command("clone")
def clone_repo(
    url: str = typer.Argument(..., help="Git repo URL (SSH or HTTPS)"),
    destination: str = typer.Argument(..., help="Where to clone it to"),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """Clone a repo if it doesn't already exist locally."""
    dest = Path(destination)
    if dest.exists():
        shell.logger.info(f"[*] {destination} already exists — running pull instead.")
        pull_repo(repo_path=destination, dry_run=dry_run)
        return
    shell.run(["git", "clone", url, str(dest)], dry_run=dry_run)


@app.command("move")
def move_files(
    source: str = typer.Argument(..., help="File or folder to move"),
    destination: str = typer.Argument(..., help="Destination path"),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """Move a file or directory to a new location."""
    src, dst = Path(source), Path(destination)

    if not src.exists():
        shell.logger.error(f"[!] Source does not exist: {src}")
        raise typer.Exit(1)

    if dry_run:
        shell.logger.info(f"[DRY-RUN] Would move {src} -> {dst}")
        return

    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dst))
    shell.logger.info(f"[+] Moved {src} -> {dst}")


@app.command("all")
def sync_all(dry_run: bool = typer.Option(False, "--dry-run")):
    """
    Run through every repo defined in config.yaml under `sync.repos`,
    pulling (or cloning) each one and moving files per its config.

    Example config.yaml entry:

    sync:
      repos:
        - url: git@github.com:you/tools.git
          path: /home/user/repos/tools
          move:
            - from: /home/user/repos/tools/payloads
              to: /home/user/engagements/current/payloads
    """
    repos = config.get("sync", {}).get("repos", [])
    if not repos:
        shell.logger.info("[!] No repos defined in config.yaml under sync.repos.")
        raise typer.Exit(1)

    for repo in repos:
        clone_repo(url=repo["url"], destination=repo["path"], dry_run=dry_run)
        for mv in repo.get("move", []):
            move_files(source=mv["from"], destination=mv["to"], dry_run=dry_run)
