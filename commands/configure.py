"""
Configure subcommand: SSH/git auth setup, workstation app installs,
dotfile symlinking, and wallpaper.

Split into separate commands (unlike the original connect_git function,
which did everything at once) so you can re-run any one independently —
e.g. re-installing kitty shouldn't require regenerating your SSH key.
"""

from datetime import datetime
from pathlib import Path

import typer

from lib import shell
from lib.config import config

app = typer.Typer(help="Machine setup: SSH/git auth, workstation tools, dotfiles, wallpaper")

REPO_ROOT = Path(__file__).resolve().parent.parent
DOTFILES_DIR = REPO_ROOT / "dotfiles"
ASSETS_DIR = REPO_ROOT / "assets"


@app.command("git-auth")
def git_auth(
    email: str = typer.Option(config["git"]["email"] or None, prompt="Git email"),
    name: str = typer.Option(config["git"]["name"] or None, prompt="Git username"),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """Generate an SSH key and configure git identity."""
    key_path = Path.home() / ".ssh" / "id_ed25519"

    if key_path.exists():
        shell.logger.info(f"[*] SSH key already exists at {key_path}, skipping keygen.")
    else:
        shell.run(["ssh-keygen", "-t", "ed25519", "-C", email, "-f", str(key_path)], dry_run=dry_run)

    shell.run(["git", "config", "--global", "user.name", name], dry_run=dry_run)
    shell.run(["git", "config", "--global", "user.email", email], dry_run=dry_run)

    pub_key = key_path.with_suffix(".pub")
    if pub_key.exists():
        print("\nAdd this public key to GitHub (Settings > SSH and GPG keys):\n")
        print(pub_key.read_text())
        typer.prompt("Press Enter once it's added", default="", show_default=False)


@app.command("workstation")
def workstation(
    dry_run: bool = typer.Option(False, "--dry-run"),
    skip_shell_change: bool = typer.Option(False, "--skip-shell-change", help="Don't chsh to zsh"),
):
    """Install workstation tools: kitty terminal, fonts, zsh as default shell."""
    shell.run(["sudo", "apt", "install", "-y", "fonts-3270"], dry_run=dry_run)

    shell.logger.info("[*] Installing kitty terminal...")
    shell.run(
        ["sh", "-c", "curl -L https://sw.kovidgoyal.net/kitty/installer.sh | sh /dev/stdin"],
        dry_run=dry_run,
    )

    apps_dir = Path.home() / ".local" / "share" / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)

    bin_dir = Path.home() / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)

    kitty_app = Path.home() / ".local" / "kitty.app"
    if not dry_run and kitty_app.exists():
        for binary in ["kitty", "kitten"]:
            src = kitty_app / "bin" / binary
            dst = bin_dir / binary
            if src.exists():
                dst.unlink(missing_ok=True)
                dst.symlink_to(src)

        for desktop_file in ["kitty.desktop", "kitty-open.desktop"]:
            src = kitty_app / "share" / "applications" / desktop_file
            if src.exists():
                shell.run(["cp", str(src), str(apps_dir / desktop_file)], dry_run=dry_run)

        icon_path = kitty_app / "share" / "icons" / "hicolor" / "256x256" / "apps" / "kitty.png"
        for f in apps_dir.glob("kitty*.desktop"):
            shell.run(["sed", "-i", f"s|Icon=kitty|Icon={icon_path}|g", str(f)], dry_run=dry_run)
            shell.run(["sed", "-i", f"s|Exec=kitty|Exec={kitty_app / 'bin' / 'kitty'}|g", str(f)], dry_run=dry_run)

        xdg_config = Path.home() / ".config"
        xdg_config.mkdir(exist_ok=True)
        (xdg_config / "xdg-terminals.list").write_text("kitty.desktop\n")

    if not skip_shell_change:
        result = shell.run(["which", "zsh"], dry_run=dry_run, capture=True, check=False)
        if result and result.stdout.strip():
            shell.run(["chsh", "-s", result.stdout.strip()], dry_run=dry_run)
        else:
            shell.logger.info("[!] zsh not found — install it first or pass --skip-shell-change.")


@app.command("dotfiles")
def dotfiles(
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """
    Symlink every file under dotfiles/ into the matching path under $HOME.

    dotfiles/.zshrc                    -> ~/.zshrc
    dotfiles/.config/kitty/kitty.conf  -> ~/.config/kitty/kitty.conf

    Existing real files at the destination are backed up (renamed to
    <name>.bak-<timestamp>) before the symlink is created — never
    silently overwritten. Already-correct symlinks are left alone.
    """
    if not DOTFILES_DIR.exists():
        shell.logger.info(f"[!] No dotfiles/ directory found at {DOTFILES_DIR}.")
        raise typer.Exit(1)

    files = [f for f in DOTFILES_DIR.rglob("*") if f.is_file() and f.name != "README.md"]

    if not files:
        shell.logger.info("[!] dotfiles/ is empty — nothing to link.")
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for src in files:
        rel_path = src.relative_to(DOTFILES_DIR)
        dst = Path.home() / rel_path

        if dst.is_symlink() and dst.resolve() == src.resolve():
            shell.logger.info(f"[*] Already linked: {dst}")
            continue

        if dry_run:
            shell.logger.info(f"[DRY-RUN] Would link {dst} -> {src}")
            continue

        dst.parent.mkdir(parents=True, exist_ok=True)

        if dst.exists() or dst.is_symlink():
            backup = dst.with_name(f"{dst.name}.bak-{timestamp}")
            dst.rename(backup)
            shell.logger.info(f"[*] Backed up existing {dst} -> {backup}")

        dst.symlink_to(src)
        shell.logger.info(f"[+] Linked {dst} -> {src}")


@app.command("wallpaper")
def wallpaper(
    image: str = typer.Argument(
        None,
        help="Path to the wallpaper image. Defaults to config.yaml's wallpaper.path, "
             "or the single image found in assets/ if there's exactly one.",
    ),
    dry_run: bool = typer.Option(False, "--dry-run"),
):
    """Set the desktop wallpaper (XFCE, via xfconf-query)."""
    if image is None:
        image = config.get("wallpaper", {}).get("path")

    if image is None:
        candidates = [
            f for f in ASSETS_DIR.glob("*")
            if f.suffix.lower() in {".jpg", ".jpeg", ".png"}
        ] if ASSETS_DIR.exists() else []
        if len(candidates) == 1:
            image = str(candidates[0])
        elif len(candidates) > 1:
            shell.logger.info("[!] Multiple images in assets/ — specify one:")
            for c in candidates:
                shell.logger.info(f"    {c}")
            raise typer.Exit(1)
        else:
            shell.logger.info("[!] No image given, none set in config.yaml, and none found in assets/.")
            raise typer.Exit(1)

    image_path = Path(image).expanduser().resolve()
    if not image_path.exists():
        shell.logger.error(f"[!] Image not found: {image_path}")
        raise typer.Exit(1)

    result = shell.run(
        ["xfconf-query", "-c", "xfce4-desktop", "-l"],
        dry_run=dry_run, capture=True, check=False,
    )
    if not result:
        return  # dry-run already logged what would happen

    properties = [
        line.strip() for line in result.stdout.splitlines()
        if line.strip().endswith("last-image")
    ]

    if not properties:
        shell.logger.info("[!] No xfce4-desktop 'last-image' properties found — "
                           "is XFCE's desktop manager running?")
        raise typer.Exit(1)

    for prop in properties:
        shell.run(
            ["xfconf-query", "-c", "xfce4-desktop", "-p", prop, "-s", str(image_path)],
            dry_run=dry_run,
        )

    shell.logger.info(f"[+] Wallpaper set to {image_path} on {len(properties)} monitor/workspace propert(y/ies).")
