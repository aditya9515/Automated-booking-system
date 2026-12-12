#!/usr/bin/env bash

# Docker may source this script on Windows mounts without executable permissions.
# Keep shell options local so sourcing does not change the image entrypoint.
(
    set -euo pipefail

    : "${POSTGRES_USER:?POSTGRES_USER is required}"
    : "${BOOKING_DB_PASSWORD:?BOOKING_DB_PASSWORD is required}"
    : "${BOOKING_TEST_DB_PASSWORD:?BOOKING_TEST_DB_PASSWORD is required}"

    psql --no-psqlrc --set=ON_ERROR_STOP=1 --set=VERBOSITY=terse \
        --username "$POSTGRES_USER" --dbname postgres <<'SQL'
-- Keep password-bearing statements out of server logs, including error statements.
SET log_statement = 'none';
SET log_min_error_statement = 'panic';

\getenv booking_password BOOKING_DB_PASSWORD
\getenv booking_test_password BOOKING_TEST_DB_PASSWORD

CREATE ROLE booking_user LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION
    PASSWORD :'booking_password';
CREATE ROLE booking_test_user LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION
    PASSWORD :'booking_test_password';

CREATE DATABASE booking OWNER booking_user;
CREATE DATABASE booking_test OWNER booking_test_user;

REVOKE ALL ON DATABASE booking FROM PUBLIC;
REVOKE ALL ON DATABASE booking_test FROM PUBLIC;
SQL
)
