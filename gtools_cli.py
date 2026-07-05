#!/usr/bin/env python3
"""
gtools — internal pentest/ops toolkit.

Usage:
    gtools recon nmap-scan 10.0.0.5
    gtools recon smb-enum 10.0.0.5
    gtools configure git-auth
    gtools sync clone git@github.com:you/tools.git ~/repos/tools
    gtools bootstrap              # fresh-install, runs everything in order
    gtools --help
"""

import subprocess
import sys
from pathlib import Path

# Allow running this file directly (python3 gtools_cli.py) by ensuring the
# project root is on the path, so `from commands import ...` / `from lib
# import ...` work regardless of the caller's current directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import typer

from commands import recon, configure, sync
from lib import shell
from lib.menu import main_menu

app = typer.Typer(help="Internal pentest/ops toolkit")
app.add_typer(recon.app, name="recon")
app.add_typer(configure.app, name="configure")
app.add_typer(sync.app, name="sync")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """Running `gtools` with no subcommand launches the interactive menu."""
    if ctx.invoked_subcommand is None:
        main_menu()


@app.command()
def bootstrap(
    dry_run: bool = typer.Option(False, "--dry-run"),
    skip_workstation: bool = typer.Option(False, "--skip-workstation"),
    skip_dotfiles: bool = typer.Option(False, "--skip-dotfiles"),
    skip_wallpaper: bool = typer.Option(False, "--skip-wallpaper"),
    skip_git_auth: bool = typer.Option(False, "--skip-git-auth"),
):
    """
    Run the full fresh-install setup in one go, in a safe order:

    1. workstation  — installs kitty, fonts, sets default shell
    2. dotfiles     — symlinks configs into place (order-independent,
                       but run after workstation so paths like
                       ~/.config/kitty already make sense to inspect)
    3. wallpaper    — sets the desktop background
    4. git-auth     — generates SSH key, configures git identity
                       (run last since it's interactive — pauses for
                       you to add the key to GitHub)

    Each step is just `gtools configure <step>` under the hood, so you
    can also run any one individually if bootstrap fails partway through.
    """
    base = shell.gtools_invocation()
    steps = []

    if not skip_workstation:
        steps.append(("workstation", base + ["configure", "workstation"]))
    if not skip_dotfiles:
        steps.append(("dotfiles", base + ["configure", "dotfiles"]))
    if not skip_wallpaper:
        steps.append(("wallpaper", base + ["configure", "wallpaper"]))
    if not skip_git_auth:
        steps.append(("git-auth", base + ["configure", "git-auth"]))

    for name, cmd in steps:
        if dry_run:
            cmd = cmd + ["--dry-run"]
        shell.logger.info(f"\n=== bootstrap: {name} ===")
        result = subprocess.run(cmd)
        if result.returncode != 0:
            shell.logger.error(f"[!] Step '{name}' failed (exit {result.returncode}). Stopping bootstrap.")
            shell.logger.error(f"    Fix the issue, then resume with: gtools configure {name}")
            raise typer.Exit(result.returncode)

    shell.logger.info("\n[+] Bootstrap complete.")


def cli():
    """Console-script entry point (used by pyproject.toml / pipx)."""
    app()


if __name__ == "__main__":
    cli()
