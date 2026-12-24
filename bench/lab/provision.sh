#!/usr/bin/env bash
# Provision the disposable benchmark host (Ubuntu 24.04). Run as root; safe to run again.
# Everything here is throwaway: PostgreSQL trades durability for speed on purpose.
set -euo pipefail

ODOO_SHA="e6bf5aaf2f92b537b85dfbb8e5ad49e4493215ea"
FIELD_SERVICE_SHA="a51d15eb0a87e988869fd7278ac9688bd6b878a2"
LAB=/opt/lab
LOGS=$LAB/logs
export DEBIAN_FRONTEND=noninteractive

mkdir -p "$LAB/src" "$LOGS"
# odoo grades and may see everything; solver is the account the AI works with.
id odoo >/dev/null 2>&1 || useradd --create-home --shell /bin/bash odoo
id solver >/dev/null 2>&1 || useradd --create-home --shell /bin/bash solver
chown -R odoo:odoo "$LAB"

fetch_pinned() { # folder, url, revision
    local dir=$LAB/src/$1
    [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null)" = "$3" ] && return 0
    git init -q "$dir"
    git -C "$dir" remote add origin "$2" 2>/dev/null || true
    git -C "$dir" fetch -q --depth 1 origin "$3"
    git -C "$dir" checkout -q --detach FETCH_HEAD
}

fetch_repo() { # name: full history, tasks start from the parent of a real fix
    local dir=$LAB/src/$1
    if [ -d "$dir/.git" ]; then git -C "$dir" fetch -q origin; else
        git clone -q --no-checkout "https://github.com/grojof/$1.git" "$dir"; fi
}

install_packages() {
    apt-get update -qq
    apt-get install -y -qq --no-install-recommends \
        postgresql postgresql-client git curl ca-certificates jq \
        build-essential python3-dev python3-venv libpq-dev libldap2-dev libsasl2-dev \
        libxml2-dev libxslt1-dev libjpeg-dev zlib1g-dev libffi-dev
}

declare -A jobs
run() { local name=$1; shift; ( set -e; "$@" ) >"$LOGS/$name.log" 2>&1 & jobs[$name]=$!; }
wait_all() {
    local failed=0 name
    for name in "${!jobs[@]}"; do
        if wait "${jobs[$name]}"; then echo "ok    $name"; else echo "FAIL  $name"; tail -n 15 "$LOGS/$name.log"; failed=1; fi
    done
    jobs=()
    return $failed
}

git config --system --add safe.directory '*'
run packages install_packages
run odoo fetch_pinned odoo https://github.com/odoo/odoo.git "$ODOO_SHA"
run field-service fetch_pinned field-service https://github.com/OCA/field-service.git "$FIELD_SERVICE_SHA"
run helpdesk fetch_repo helpdesk
run brand fetch_repo brand
wait_all

[ -x /usr/local/bin/uv ] || curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin INSTALLER_NO_MODIFY_PATH=1 sh >"$LOGS/uv.log" 2>&1

venv() {
    [ -x "$LAB/venv/bin/python" ] || uv venv -q --python /usr/bin/python3.12 "$LAB/venv"
    uv pip install -q --python "$LAB/venv/bin/python" -r "$LAB/src/odoo/requirements.txt" setuptools wheel
    # Migration scripts of OCA modules use it without declaring it.
    uv pip install -q --python "$LAB/venv/bin/python" openupgradelib==3.13.7
    uv pip install -q --python "$LAB/venv/bin/python" --no-build-isolation -e "$LAB/src/odoo"
}
database() {
    cat > /etc/postgresql/16/main/conf.d/lab.conf <<'CONF'
# Throwaway databases only: a crash may lose them.
fsync = off
synchronous_commit = off
full_page_writes = off
shared_buffers = 1GB
max_connections = 200
CONF
    service postgresql restart
    local role
    for role in odoo solver; do
        runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='$role'" | grep -q 1 \
            || runuser -u postgres -- createuser --createdb "$role"
    done
}
claude_code() {
    [ -x /home/solver/.local/bin/claude ] && return 0
    runuser -u solver -- bash -o pipefail -c 'cd && curl -fsSL https://claude.ai/install.sh | bash'
}
run venv venv
run database database
run claude claude_code
wait_all
chown -R odoo:odoo "$LAB"
# The history of the task repositories holds the solutions, and the gradings the hidden tests.
mkdir -p "$LAB"/{work,grading,data,solve}
chown odoo:odoo "$LAB"/{work,grading,data}
chown solver:solver "$LAB/solve"
chmod 700 "$LAB"/src/{helpdesk,brand} "$LAB"/{work,grading,data,logs}

cat > /etc/wsl.conf <<CONF
[boot]
systemd=true
[user]
default=odoo
[automount]
# Not /mnt: Claude Code looks for Windows policies in /mnt/c and stops when it may not read them.
root=/win/
options="uid=$(id -u odoo),gid=$(id -g odoo),umask=077"
[interop]
appendWindowsPath=false
CONF

runuser -u odoo -- "$LAB/venv/bin/odoo" --version
runuser -u odoo -- psql -d postgres -tAc 'SHOW server_version'
echo "odoo $(git -C "$LAB/src/odoo" rev-parse --short=12 HEAD)"
