#!/usr/bin/env bash
# Runs the database tests and the browser tests against a throwaway local Postgres.
# Needs: postgres server on $PGHOST/$PGPORT (default /tmp/pg:5433), python3 with psycopg and playwright.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PGHOST=${PGHOST:-/tmp/pg}; PGPORT=${PGPORT:-5433}; DB=${DB:-lockin_test}; PORT=${PORT:-8790}
P="psql -h $PGHOST -p $PGPORT -U postgres -v ON_ERROR_STOP=1 -q"
$P -c "drop database if exists $DB" -c "create database $DB"
$P -d $DB -c "create schema if not exists extensions; do \$\$ begin create role anon; exception when others then null; end \$\$; do \$\$ begin create role authenticated; exception when others then null; end \$\$; do \$\$ begin create role service_role; exception when others then null; end \$\$;"
# Stand-in for Supabase Storage so invites.sql applies as it does on Supabase.
$P -d $DB -c "create schema if not exists storage; create table if not exists storage.buckets (id text primary key, name text, public boolean, file_size_limit bigint, allowed_mime_types text[]);"
for f in schema.sql invites.sql; do
  $P -d $DB -f "$ROOT/supabase/$f"
  $P -d $DB -f "$ROOT/supabase/$f"   # must be safe to apply twice
done
echo "schema.sql and invites.sql each applied twice: OK"
node "$ROOT/tests/quick_test.js" | tail -1
python3 "$ROOT/tests/db_test.py" "host=$PGHOST port=$PGPORT dbname=$DB user=postgres"
WEB=$(mktemp -d); cp -r "$ROOT/web/." "$WEB/"
sed -i -E "s#SUPABASE_URL: \"[^\"]*\"#SUPABASE_URL: \"http://127.0.0.1:$PORT\"#; s#SUPABASE_ANON_KEY: \"[^\"]*\"#SUPABASE_ANON_KEY: \"local-test\"#" "$WEB/config.js"
python3 "$ROOT/tests/local_api.py" $PORT "$WEB" "host=$PGHOST port=$PGPORT dbname=$DB user=postgres" & SRV=$!
trap 'kill $SRV 2>/dev/null; rm -rf "$WEB"' EXIT
sleep 1
python3 "$ROOT/tests/e2e_guest.py" "http://127.0.0.1:$PORT/"
python3 "$ROOT/tests/e2e_invite.py" "http://127.0.0.1:$PORT/"
