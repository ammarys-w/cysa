-- Run as each auth role with the following sessions.
-- Logged out: this should return zero.
select count(*) as logged_out_count from public.questions;

-- Set request.jwt.claim.email in Supabase Studio / psql to test one user.
select count(*) as allowlisted_count from public.questions;

-- Verify a non-listed authenticated email has no rows.
select count(*) as unlisted_count from public.questions;

-- Optional progress ownership checks.
select count(*) as own_progress_count from public.progress;
