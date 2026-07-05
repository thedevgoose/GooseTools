"""
Interactive menu shown when `gtools` is run with no arguments — same
spirit as the original bash script's numbered menu, but each choice
just re-invokes the real `gtools <subcommand>` under the hood, so the
menu and the direct CLI commands never drift out of sync with each other.
"""

import subprocess

from lib.shell import gtools_invocation

LOGO = r"""
  ░██████
 ░██   ░██
░██         ░███████   ░███████   ░███████   ░███████
░██  █████ ░██    ░██ ░██    ░██ ░██        ░██    ░██
░██     ██ ░██    ░██ ░██    ░██  ░███████  ░█████████
 ░██  ░███ ░██    ░██ ░██    ░██        ░██ ░██
  ░█████░█  ░███████   ░███████   ░███████   ░███████

░██████████                      ░██
    ░██                          ░██
    ░██     ░███████   ░███████  ░██  ░███████
    ░██    ░██    ░██ ░██    ░██ ░██ ░██
    ░██    ░██    ░██ ░██    ░██ ░██  ░███████
    ░██    ░██    ░██ ░██    ░██ ░██        ░██
    ░██     ░███████   ░███████  ░██  ░███████
"""

MENU_OPTIONS = {
    "1": ("Run NMAP scan", "recon nmap-scan"),
    "2": ("Enumerate SMB (enum4linux/smbclient)", "recon smb-enum"),
    "3": ("Gobuster scan", "recon gobuster-scan"),
    "4": ("Set up git/SSH auth", "configure git-auth"),
    "5": ("Set up workstation (kitty, fonts, shell)", "configure workstation"),
    "6": ("Symlink dotfiles into place", "configure dotfiles"),
    "7": ("Set desktop wallpaper", "configure wallpaper"),
    "8": ("Sync: clone/pull repos + move files", "sync all"),
    "9": ("Bootstrap everything (fresh install, recommended order)", "bootstrap"),
    "q": ("Quit", None),
}


def _gtools_cmd() -> list[str]:
    return gtools_invocation()


def main_menu():
    print(LOGO)
    while True:
        print("\n1) Run NMAP scan")
        print("2) Enumerate SMB (enum4linux/smbclient)")
        print("3) Gobuster scan")
        print("4) Set up git/SSH auth")
        print("5) Set up workstation (kitty, fonts, shell)")
        print("6) Symlink dotfiles into place")
        print("7) Set desktop wallpaper")
        print("8) Sync: clone/pull repos + move files")
        print("9) Bootstrap everything (fresh install, recommended order)")
        print("q) Quit")

        choice = input("\nChoose an option: ").strip().lower()

        if choice == "q":
            break

        if choice not in MENU_OPTIONS:
            print("[!] Not a valid option.")
            continue

        label, subcommand = MENU_OPTIONS[choice]
        cmd = _gtools_cmd() + subcommand.split()

        if choice == "1":
            target = input("Target IP/hostname: ").strip()
            args = input("NMAP args [default: -sV -sC -T4]: ").strip()
            cmd += [target]
            if args:
                cmd += ["--args", args]
        elif choice == "2":
            target = input("Target IP/hostname: ").strip()
            cmd += [target]
        elif choice == "3":
            target = input("Target URL: ").strip()
            cmd += [target]
        # 4-9 need no extra input here — they prompt for their own details.

        subprocess.run(cmd)


if __name__ == "__main__":
    main_menu()
