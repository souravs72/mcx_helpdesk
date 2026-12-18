#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# -ne 2 || ! -x "$1/env/bin/python" || ! -f "$1/sites/assets/assets.json" ]]; then
    printf 'Usage: %s /absolute/path/to/built-frappe-bench activation|intake|lifecycle|sales\n' "$0" >&2
    exit 2
fi
source_bench="$(cd "$1" && pwd)"
phase="$2"
if [[ "$phase" != activation && "$phase" != intake && "$phase" != lifecycle && "$phase" != sales ]]; then
    printf 'Choose activation, intake, lifecycle, or sales.\n' >&2
    exit 2
fi

candidate="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
test_root="$(mktemp -d /tmp/mcx-sow-smoke.XXXXXX)"
python="$source_bench/env/bin/python"
db_pid=
redis_pid=
cleanup() {
    for pid in "$db_pid" "$redis_pid"; do
        if [[ -n "$pid" ]]; then
            kill "$pid" 2>/dev/null || true
            wait "$pid" 2>/dev/null || true
        fi
    done
    printf 'Stopped the isolated services. Logs are in %s/logs\n' "$test_root"
}
trap cleanup EXIT

mkdir -p "$test_root/apps" "$test_root/sites/assets" "$test_root/logs" "$test_root/database"
for app in frappe telephony helpdesk crm; do
    ln -s "$source_bench/apps/$app" "$test_root/apps/$app"
done
for asset in assets.json frappe helpdesk; do
    ln -s "$source_bench/sites/assets/$asset" "$test_root/sites/assets/$asset"
done
ln -s "$candidate" "$test_root/apps/mcx_helpdesk"
ln -s "$source_bench/env" "$test_root/env"
printf '%s\n' frappe telephony helpdesk crm mcx_helpdesk > "$test_root/sites/apps.txt"

redis_port="$("$python" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
printf '{"redis_cache":"redis://127.0.0.1:%s/0","redis_queue":"redis://127.0.0.1:%s/1","mute_emails":1,"pause_scheduler":1,"disable_telemetry":1}\n' "$redis_port" "$redis_port" > "$test_root/sites/common_site_config.json"
redis-server --bind 127.0.0.1 --port "$redis_port" --save '' --appendonly no > "$test_root/logs/redis.log" 2>&1 &
redis_pid=$!

db_socket="$test_root/database.sock"
os_user="$(id -un)"
mariadb-install-db --no-defaults --datadir="$test_root/database" --auth-root-authentication-method=socket --auth-root-socket-user="$os_user" --skip-test-db > "$test_root/logs/mariadb-init.log" 2>&1
mariadbd --no-defaults --datadir="$test_root/database" --socket="$db_socket" --pid-file="$test_root/database.pid" --skip-networking > "$test_root/logs/mariadb.log" 2>&1 &
db_pid=$!
for ((attempt = 0; attempt < 30; attempt++)); do
    if mariadb-admin --no-defaults --protocol=socket --socket="$db_socket" -u"$os_user" ping --silent >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
mariadb-admin --no-defaults --protocol=socket --socket="$db_socket" -u"$os_user" ping

export PYTHONPATH="$candidate"
cd "$test_root/sites"
site=mcx-sow-smoke.localhost
frappe() {
    "$python" -m frappe.utils.bench_helper frappe "$@"
}
run_logged() {
    local logfile="$1"
    shift
    if ! "$@" > "$test_root/logs/$logfile" 2>&1; then
        tr '\r' '\n' < "$test_root/logs/$logfile" | tail -40
        return 1
    fi
}

admin_password="$("$python" -c 'from secrets import token_urlsafe; print(token_urlsafe(24))')"
run_logged site-setup.log frappe new-site "$site" --db-socket "$db_socket" --db-root-username "$os_user" \
    --db-root-password unused-with-socket-authentication --admin-password "$admin_password" --install-app helpdesk
if [[ "$phase" == sales ]]; then
    run_logged crm-install.log frappe --site "$site" install-app crm
fi
"$python" "$candidate/verify/activation_fixture.py" "$site" seed
run_logged install.log frappe --site "$site" install-app mcx_helpdesk
"$python" "$candidate/verify/activation_fixture.py" "$site" check
for run in 1 2; do
    run_logged "migrate-$run.log" frappe --site "$site" migrate
    "$python" "$candidate/verify/activation_fixture.py" "$site" check
done

if [[ "$phase" == intake || "$phase" == lifecycle ]]; then
    "$python" "$candidate/verify/intake_flow.py" "$site"
    "$python" "$candidate/verify/intake_http.py" "$site"
fi

if [[ "$phase" == lifecycle ]]; then
    "$python" "$candidate/verify/reopen_flow.py" "$site"
    "$python" "$candidate/verify/lifecycle_approval_flow.py" "$site"
    "$python" "$candidate/verify/itil_records_flow.py" "$site"
    "$python" "$candidate/verify/sla_alert_flow.py" "$site"
    "$python" "$candidate/verify/child_ticket_flow.py" "$site"
    "$python" "$candidate/verify/escalation_flow.py" "$site"
fi

if [[ "$phase" == sales ]]; then
    "$python" "$candidate/verify/sales_workspace_flow.py" "$site"
    "$python" "$candidate/verify/navigation_flow.py" "$site"
fi
