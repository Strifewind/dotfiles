# dotfiles

Shell, Emacs, tmux and git configuration, managed with [chezmoi](https://www.chezmoi.io/).

Each machine picks a **profile** the first time it is set up:

| profile | gets |
|---|---|
| `server` | everything, tmux auto-attach on by default, an Emacs systemd user unit |
| `workstation` | everything except tmux |
| `general` | everything except the Emacs unit; tmux auto-attach asked at setup |

## Install (no root needed)

```sh
sh -c "$(curl -fsLS get.chezmoi.io)" -- -b "$HOME/.local/bin"
~/.local/bin/chezmoi init https://github.com/Strifewind/dotfiles.git
~/.local/bin/chezmoi diff      # read before applying
~/.local/bin/chezmoi apply
```

Anything machine-specific goes in `~/.bashrc.d/99-local.sh`, which chezmoi never touches.
After install, `dots help` lists the day-to-day commands.

### Server Emacs service

The server profile asks for `emacs_build`: select `snap` for `/snap/bin/emacs`
or `debian` for `/usr/bin/emacs` (including Debian's `emacs-nox`). This selects
the executable in the managed user service; it does not install Emacs or enable
or start the service. Existing configurations without `emacs_build` retain the
Snap path.

To select Debian on an already enrolled server, add `emacs_build = "debian"` to
the `[data]` section of its chezmoi config. Review `chezmoi diff` before applying.
Check the executable and user service separately, and plan any service restart:
changing the unit does not replace an already running daemon. Review host-specific
and private overlay settings separately before applying either repo.

To test the service templates locally with chezmoi and Python 3 installed:

```sh
python3 -m unittest discover -s tools/tests -p 'test_emacs_service.py'
```

These are template-rendering tests, not a live systemd or Emacs test.

## This repo is public

`.githooks/leakcheck` runs on every commit (pre-commit and commit-msg) and in CI. It
blocks private addresses, internal hostnames, email addresses and commits made with
anything but the identity in `.git-public-identity`. Personal material belongs in a
separate private repository, not here. An optional `historyEmail` in that file permits
one additional exact email address in existing history; new commits still require the
primary identity.
