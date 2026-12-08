-- Synthetic demo dataset. Every name, product and number is generated;
-- nothing here is real. Safe to re-run: it drops and recreates the schema.
--
--   createdb demo_shop
--   psql demo_shop -v reader_password=<choose-one> -f db/seed.sql

\if :{?reader_password}
\else
  \echo 'Usage: psql demo_shop -v reader_password=<choose-one> -f db/seed.sql'
  \quit
\endif

DROP SCHEMA IF EXISTS shop CASCADE;
CREATE SCHEMA shop;

CREATE TABLE shop.customers (
    id          integer PRIMARY KEY,
    name        text        NOT NULL,
    region      text        NOT NULL,
    created_at  date        NOT NULL
);

CREATE TABLE shop.products (
    id          integer PRIMARY KEY,
    name        text           NOT NULL,
    category    text           NOT NULL,
    unit_price  numeric(8, 2)  NOT NULL
);

CREATE TABLE shop.orders (
    id           integer PRIMARY KEY,
    customer_id  integer NOT NULL REFERENCES shop.customers (id),
    product_id   integer NOT NULL REFERENCES shop.products (id),
    quantity     integer NOT NULL CHECK (quantity > 0),
    ordered_at   date    NOT NULL
);

INSERT INTO shop.customers
SELECT g,
       'Customer ' || lpad(g::text, 3, '0'),
       (ARRAY['north', 'south', 'east', 'west'])[1 + g % 4],
       DATE '2024-01-01' + (g * 3)
FROM generate_series(1, 50) AS g;

INSERT INTO shop.products
SELECT g,
       'Widget ' || chr(64 + g),
       (ARRAY['tools', 'toys', 'books'])[1 + g % 3],
       (5 + g * 2.5)::numeric(8, 2)
FROM generate_series(1, 12) AS g;

-- Deterministic pseudo-random orders (no random(): the data is identical on every run).
INSERT INTO shop.orders
SELECT g,
       1 + (g * 7) % 50,
       1 + (g * 5) % 12,
       1 + (g * 3) % 4,
       DATE '2025-01-01' + (g % 180)
FROM generate_series(1, 400) AS g;

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcp_reader') THEN
        CREATE ROLE mcp_reader LOGIN;
    END IF;
END
$$;

SELECT format('ALTER ROLE mcp_reader PASSWORD %L', :'reader_password')
\gexec

GRANT USAGE ON SCHEMA shop TO mcp_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA shop TO mcp_reader;
ALTER ROLE mcp_reader SET search_path = shop;
