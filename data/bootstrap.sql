-- Create project database roles

CREATE ROLE copilot_admin
    WITH LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOINHERIT
    NOREPLICATION
    NOBYPASSRLS;

CREATE ROLE copilot_reader
    WITH LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOINHERIT
    NOREPLICATION
    NOBYPASSRLS;

-- Set passwords interactively

\password copilot_admin
\password copilot_reader

-- Create a dedicated project database

CREATE DATABASE sales_copilot
    OWNER copilot_admin;

-- Restrict default database access

REVOKE ALL ON DATABASE sales_copilot
    FROM PUBLIC;

GRANT CONNECT ON DATABASE sales_copilot
    TO copilot_reader;

-- Connect to the new database

\connect sales_copilot

-- Restrict the public schema

REVOKE ALL ON SCHEMA public
    FROM PUBLIC;

-- Create the analytics schema

CREATE SCHEMA analytics
    AUTHORIZATION copilot_admin;

REVOKE ALL ON SCHEMA analytics
    FROM PUBLIC;

GRANT USAGE ON SCHEMA analytics
    TO copilot_reader;

-- Configure reader session defaults

ALTER ROLE copilot_reader
    IN DATABASE sales_copilot
    SET default_transaction_read_only = on;

ALTER ROLE copilot_reader
    IN DATABASE sales_copilot
    SET statement_timeout = '5s';

ALTER ROLE copilot_reader
    IN DATABASE sales_copilot
    SET search_path = pg_catalog, analytics;