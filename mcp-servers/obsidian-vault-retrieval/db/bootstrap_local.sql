-- One-time bootstrap for an existing Postgres instance (local, or
-- reachable elsewhere on your network) to hold the vault embedding
-- index.
--
-- Creates the `vault` role/database and installs the pgvector extension.
-- Must be run as a superuser — pgvector's extension isn't marked
-- "trusted", so CREATE EXTENSION needs elevated privileges even though
-- the `vault` role itself doesn't need them afterward.
--
--   psql -U postgres -v vault_password=<choose-one> -f db/bootstrap_local.sql
--
-- Safe to re-run: skips role/database creation if they already exist.

\if :{?vault_password}
\else
  \echo 'Usage: psql -U postgres -v vault_password=<choose-one> -f db/bootstrap_local.sql'
  \quit
\endif

SELECT format('CREATE ROLE vault LOGIN PASSWORD %L', :'vault_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vault')
\gexec

SELECT 'CREATE DATABASE vault OWNER vault'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'vault')
\gexec

\c vault
CREATE EXTENSION IF NOT EXISTS vector;
