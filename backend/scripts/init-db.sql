-- AI Trading Journal Dashboard
-- Database Initialization Script
-- This script is executed automatically by PostgreSQL when the container starts

-- Create the database if it doesn't exist (handled by POSTGRES_DB env var)
-- This script runs after the database is created

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create enum types if they don't exist
DO $$ BEGIN
    CREATE TYPE trade_status AS ENUM ('OPEN', 'CLOSED');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE market_type AS ENUM ('CRYPTO', 'FOREX', 'STOCK', 'COMMODITY');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE trade_direction AS ENUM ('LONG', 'SHORT');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Grant privileges (if running as superuser)
-- These will be applied to the default postgres user
GRANT ALL PRIVILEGES ON DATABASE trading_journal TO postgres;

-- Create test database for running tests (optional)
-- SELECT 'CREATE DATABASE trading_journal_test' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'trading_journal_test')\gexec

-- Log initialization complete
DO $$ BEGIN
    RAISE NOTICE 'Database initialization complete for AI Trading Journal';
END $$;
