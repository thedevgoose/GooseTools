# dotfiles

Drop your pre-built config files in here, mirroring where they belong
relative to your home directory. `gtools configure dotfiles` walks this
folder and symlinks each file into place at the matching path under `$HOME`.

Examples:

    dotfiles/.zshrc                          ->  ~/.zshrc
    dotfiles/.config/kitty/kitty.conf        ->  ~/.config/kitty/kitty.conf
    dotfiles/.config/nvim/init.vim           ->  ~/.config/nvim/init.vim
    dotfiles/.gitconfig                      ->  ~/.gitconfig

So: whatever you'd normally find at `~/.zshrc`, put it at `dotfiles/.zshrc`
in this repo instead. The command creates any missing parent directories
under `$HOME` automatically.

If a real file already exists at the destination (not already a symlink
back to this repo), it gets renamed to `<file>.bak-<timestamp>` before the
symlink is created — nothing is ever silently overwritten.

This is a placeholder file so the folder isn't empty in git — delete it
once you've added your real dotfiles, or leave it, it's harmless.
