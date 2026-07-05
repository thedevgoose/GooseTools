"""
Recon subcommand: nmap, enum4linux, smbclient, gobuster.

Each command can be run independently. nmap-scan saves its output to
results/ so smb-enum can pick it up later without needing everything
run in one session (this fixes the $NMAP_OUTPUT-only-in-memory issue
from the original bash script).
"""

import re
import subprocess
from pathlib import Path

import typer

from lib import shell
from lib.config import config

app = typer.Typer(help="Recon: nmap, enum4linux, smbclient, gobuster")


@app.command("nmap-scan")
def nmap_scan(
    target: str = typer.Argument(..., help="Target IP or hostname"),
    args: str = typer.Option(
        config["nmap"]["default_args"], "--args", "-a",
        help="Nmap arguments, e.g. '-sV -sC -p- -T4'"
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print the command without running it"),
):
    """Run an nmap scan and save the output for later steps (e.g. smb-enum)."""
    cmd = ["nmap"] + args.split() + [target]
    result = shell.run(cmd, dry_run=dry_run, capture=True)

    if result:
        print(result.stdout)
        shell.save_result(target, result.stdout)


@app.command("smb-enum")
def smb_enum(
    target: str = typer.Argument(..., help="Target IP or hostname"),
    force: bool = typer.Option(False, "--force", help="Run enum4linux even if SMB ports weren't detected"),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """Run enum4linux + smbclient if SMB ports (139/445) were seen open in the last nmap scan."""
    nmap_file = shell.latest_result(target)

    smb_detected = force
    if nmap_file and not force:
        output = nmap_file.read_text()
        smb_detected = bool(re.search(r"^(139|445)/tcp\s+open", output, re.MULTILINE))
        if not smb_detected:
            shell.logger.info(f"[*] No open SMB ports found in {nmap_file.name}. Use --force to run anyway.")
            return
    elif not nmap_file and not force:
        shell.logger.info("[!] No saved nmap scan found for this target. Run nmap-scan first, or pass --force.")
        raise typer.Exit(1)

    shell.logger.info("[+] SMB port detected (or --force used). Running enum4linux...")
    shell.run(["enum4linux", "-a", target], dry_run=dry_run)

    shell.logger.info("[+] Listing SMB shares with smbclient...")
    shell.run(["smbclient", "-L", target, "-N"], dry_run=dry_run, check=False)


@app.command("gobuster-scan")
def gobuster_scan(
    target: str = typer.Argument(..., help="Target URL, e.g. http://10.0.0.5"),
    wordlist: str = typer.Option(None, "--wordlist", "-w", help="Path to wordlist"),
    mode: str = typer.Option("dir", "--mode", "-m", help="Gobuster mode: dir, dns, vhost, etc."),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """Directory/file brute force with gobuster."""
    if not wordlist:
        wl_dir = Path(config["wordlists"]["directory"])
        if wl_dir.exists():
            print(f"Available wordlists in {wl_dir}:")
            for wl in sorted(wl_dir.rglob("*.txt")):
                print(f"  {wl}")
        wordlist = typer.prompt("Wordlist path", default=config["wordlists"]["default"])

    shell.run(["gobuster", mode, "-u", target, "-w", wordlist], dry_run=dry_run)


@app.command("full")
def full_recon(
    target: str = typer.Argument(..., help="Target IP or hostname"),
    args: str = typer.Option(config["nmap"]["default_args"], "--args", "-a"),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """Convenience command: run nmap-scan, then smb-enum automatically if SMB is open."""
    nmap_scan(target=target, args=args, dry_run=dry_run)
    smb_enum(target=target, force=False, dry_run=dry_run)
