"""
Shared helpers for running external commands consistently across all
subcommands: logging, dry-run support, and consistent error handling.
"""

import logging
import subprocess
import sys
from pathlib import Path
from datetime import datetime

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"

LOG_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# ----------------------------------------------------------------------
# Logging setup — writes to logs/gtools.log AND prints to console.
# ----------------------------------------------------------------------
logger = logging.getLogger("gtools")
logger.setLevel(logging.DEBUG)

if not logger.handlers:
    file_handler = logging.FileHandler(LOG_DIR / "gtools.log")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter("%(message)s"))

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


def run(cmd: list[str], dry_run: bool = False, check: bool = True,
        capture: bool = False, cwd: str | None = None) -> subprocess.CompletedProcess | None:
    """
    Central place all external commands are executed through.

    - Logs exactly what was run and when (audit trail).
    - Supports --dry-run so you can preview commands without executing them.
    - Raises on failure by default (check=True) instead of silently continuing.
    - Optionally captures stdout/stderr instead of streaming to console.
    """
    printable = " ".join(cmd)
    logger.debug(f"COMMAND: {printable}  (cwd={cwd or '.'})")

    if dry_run:
        logger.info(f"[DRY-RUN] {printable}")
        return None

    logger.info(f"[*] Running: {printable}")

    try:
        result = subprocess.run(
            cmd,
            check=check,
            cwd=cwd,
            text=True,
            capture_output=capture,
        )
        if capture:
            logger.debug(f"STDOUT: {result.stdout}")
            if result.stderr:
                logger.debug(f"STDERR: {result.stderr}")
        return result
    except FileNotFoundError:
        logger.error(f"[!] Command not found: {cmd[0]} (is it installed?)")
        raise
    except subprocess.CalledProcessError as e:
        logger.error(f"[!] Command failed (exit {e.returncode}): {printable}")
        raise


def save_result(name: str, content: str) -> Path:
    """Save scan output to results/<name>_<timestamp>.txt and return the path."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = RESULTS_DIR / f"{name}_{timestamp}.txt"
    out_path.write_text(content)
    logger.info(f"[+] Saved results to {out_path}")
    return out_path


def latest_result(name: str) -> Path | None:
    """Find the most recent saved result file matching a given prefix (e.g. an IP)."""
    matches = sorted(RESULTS_DIR.glob(f"{name}_*.txt"), reverse=True)
    return matches[0] if matches else None


def gtools_invocation() -> list[str]:
    """
    How to re-invoke gtools as a fresh process: prefer the installed
    console script (works after `pipx install .`), fall back to running
    this same interpreter against gtools_cli.py directly (works pre-install).
    Used by both the interactive menu and the `bootstrap` command so a
    step behaves identically whether triggered from the menu, bootstrap,
    or typed directly at the CLI.
    """
    import shutil
    import sys as _sys
    if shutil.which("gtools"):
        return ["gtools"]
    return [_sys.executable, "-m", "gtools_cli"]
