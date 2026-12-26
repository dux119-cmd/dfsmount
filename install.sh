#!/usr/bin/env bash
# One-shot installer for dfsmount. Clones the repo into a self-contained
# checkout under $HOME, links `dfsmount` onto PATH, fetches the dwarfs
# binaries, drops a starter config into ~/.config, and installs the user
# service. Re-run to update an existing checkout.
set -euo pipefail

REPO_URL="https://github.com/dux119-cmd/dfsmount.git"
INSTALL_DIR="${DFSMOUNT_INSTALL_DIR:-$HOME/.local/share/dfsmount}"
CONFIG_PATH="$HOME/.config/dfsmount.yaml"

repo_git() {
    git -C "$INSTALL_DIR" -c user.name=dfsmount -c user.email=dfsmount@localhost "$@"
}

# Fetch and reset rather than pull, so rewritten upstream history, local
# edits or a detached HEAD can't block an update.
update_checkout() {
    local current latest
    repo_git remote set-url origin "$REPO_URL"
    repo_git fetch --depth 1 origin HEAD
    current="$(repo_git rev-parse HEAD)"
    latest="$(repo_git rev-parse FETCH_HEAD)"

    if [ -n "$(repo_git status --porcelain --untracked-files=no)" ]; then
        repo_git stash push --quiet
        echo "dfsmount: local edits saved (see: git -C $INSTALL_DIR stash list)"
    fi

    if [ "$current" = "$latest" ]; then
        echo "dfsmount: already up to date (${current:0:7})"
        return
    fi

    repo_git update-ref refs/dfsmount/previous "$current"
    repo_git reset --hard --quiet "$latest"
    echo "dfsmount: updated ${current:0:7} -> ${latest:0:7}"
}

if [ -d "$INSTALL_DIR/.git" ]; then
    echo "dfsmount: checking for updates in $INSTALL_DIR"
    update_checkout
else
    echo "dfsmount: cloning to $INSTALL_DIR"
    git clone --depth 1 "$REPO_URL" "$INSTALL_DIR"
fi

python3 -c 'import yaml' 2>/dev/null || python3 -m pip install --user pyyaml

"$INSTALL_DIR/dfsmount" install-bin
"$INSTALL_DIR/dfsmount" fetch-binaries

mkdir -p "$(dirname "$CONFIG_PATH")"
if [ ! -f "$CONFIG_PATH" ]; then
    cp "$INSTALL_DIR/config.example.yaml" "$CONFIG_PATH"
    echo "dfsmount: wrote starter config to $CONFIG_PATH"
fi

"$INSTALL_DIR/dfsmount" service-regenerate
# clear a previous crash loop, which would otherwise block the restart
systemctl --user reset-failed dfsmount.service 2>/dev/null || true
"$INSTALL_DIR/dfsmount" service-install
# "enable --now" leaves a running service on the old code.
systemctl --user restart dfsmount.service

cat <<EOF

dfsmount installed to $INSTALL_DIR
Edit $CONFIG_PATH and adjust archives_dir / working_dir / target_mount_dir
for your setup - the running service picks up changes automatically.
EOF
