# gtools

Internal pentest/ops CLI toolkit, built for repeatedly bootstrapping fresh
Linux installs. One entrypoint, three subcommands so far (`recon`,
`configure`, `sync`), structured so adding a new one later is just a new
file in `commands/` plus one line in `gtools_cli.py`.

## Fresh-install setup (the normal path)

After wiping and reinstalling, clone this repo and run the installer:

```bash
git clone git@github.com:you/gtools.git
cd gtools
chmod +x install.sh
./install.sh
```

This installs `gtools` globally via `pipx` — no manual venv activation
needed afterward. From then on, from *any* directory, in *any* terminal:

```bash
gtools
```

or, because why not:

```bash
honk
```

(`honk` is just an alias for the same command — see `pyproject.toml` if
you ever want to rename or add more.)

runs with no arguments and drops you into the interactive menu (same idea
as the old bash script's numbered menu), or run the whole fresh-install
setup in one shot:

```bash
gtools bootstrap
```

This runs, in order: `configure workstation` (kitty, fonts, shell) ->
`configure dotfiles` (symlinks your configs into place) -> `configure
wallpaper` -> `configure git-auth` (interactive, run last). If any step
fails, bootstrap stops and tells you which `gtools configure <step>` to
re-run once you've fixed it — you don't have to start over.

Or run subcommands individually:

```bash
gtools recon nmap-scan 10.0.0.5 --args "-sV -sC -p-"
gtools recon smb-enum 10.0.0.5
gtools recon full 10.0.0.5          # nmap then auto smb-enum if SMB is open
gtools recon gobuster-scan http://10.0.0.5

gtools configure git-auth
gtools configure workstation
gtools configure dotfiles       # symlink dotfiles/ into place under $HOME
gtools configure wallpaper      # set XFCE wallpaper from assets/ or config.yaml

gtools sync clone git@github.com:you/tools.git ~/repos/tools
gtools sync pull ~/repos/tools
gtools sync move ~/repos/tools/payloads ~/engagements/current/payloads
gtools sync all                       # runs everything defined in config.yaml
```

## Dotfiles

Put pre-built config files in `dotfiles/`, mirroring their real location
relative to `$HOME`:

```
dotfiles/.zshrc                    ->  ~/.zshrc
dotfiles/.config/kitty/kitty.conf  ->  ~/.config/kitty/kitty.conf
```

`gtools configure dotfiles` symlinks each one into place. Because they're
symlinks (not copies), editing `~/.zshrc` later actually edits the file in
this repo — commit and push to keep the change. Anything already sitting
at the destination gets backed up (`<file>.bak-<timestamp>`) before the
symlink is created, so nothing is ever silently overwritten.

## Wallpaper

Drop an image in `assets/` (auto-detected if it's the only one there), or
set `wallpaper.path` in `config.yaml`. `gtools configure wallpaper` sets it
via `xfconf-query` (XFCE). If you switch desktop environments later, that
one command is the only thing that'd need updating.

## Local dev setup (without installing globally)

If you're actively editing the code and don't want to reinstall via pipx
every time:

```bash
cd gtools
python3 -m venv venv
source venv/bin/activate
pip install typer pyyaml
python3 gtools_cli.py --help
python3 gtools_cli.py            # menu mode
```

Every command supports `--dry-run` to print what would run without executing it.

## Config

## Config

`config.yaml.example` is the committed template (placeholder values,
safe to push to GitHub). Your real `config.yaml` — git identity, wordlist
paths, nmap flags, repos for `sync all` — is gitignored and stays local
only. `install.sh` creates it from the template automatically on first
run if it doesn't already exist, and never overwrites one that's already
there. Edit `config.yaml` (not the `.example` one) with your real values.

Nothing here is required either way — if a value's missing, the tool
falls back to a built-in default.

## Logs & results

- `logs/gtools.log` — every command that ran, with timestamps (audit trail).
- `results/<target>_<timestamp>.txt` — raw nmap output per scan, so `smb-enum`
  can reuse the last scan without needing everything run in one session.

## Adding a new subcommand

1. Create `commands/newthing.py`:
   ```python
   import typer
   app = typer.Typer(help="What this does")

   @app.command()
   def do_thing():
       ...
   ```
2. In `gtools_cli.py`, add:
   ```python
   from commands import newthing
   app.add_typer(newthing.app, name="newthing")
   ```
3. Add it to the menu in `lib/menu.py` if you want it selectable there too.
4. If you already ran `install.sh` once, re-run `pipx install --force .`
   (or just `./install.sh` again) to pick up the change globally.

## Re-syncing after a fresh wipe

This is the whole point of the project — the loop is meant to be:

```bash
git clone git@github.com:you/gtools.git && cd gtools && ./install.sh
```

and you're back to a working toolkit. `config.yaml.example` (committed)
brings back your structure; you'll need to re-enter real values into the
freshly generated `config.yaml` each time (or keep a copy of your real
one somewhere outside git, like a password manager note, and drop it in
after cloning — since it's gitignored on purpose).
