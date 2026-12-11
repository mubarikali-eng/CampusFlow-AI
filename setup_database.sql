-- =====================================================================
-- CampusFlow AI - Supabase database setup
-- Run ONCE in your Supabase project:  SQL Editor -> New query -> paste -> Run
--
-- What it does
--   * Creates two tables: occupancy_reports and student_feedback.
--   * Enforces valid values inside the database itself (0-96 seats, no
--     future observations, allowed periods, ratings 1-5, text limits).
--   * The DATABASE sets the submission time (students cannot fake it) and
--     calculates occupancy % and available seats from the seat count.
--   * New reports always start as 'pending' or 'flagged' (never 'approved').
--   * Simple flood protection (too many submissions in 10 minutes -> refused).
--   * Row Level Security ON, and the public (anon / publishable) key gets NO
--     access at all. Only the server-side secret key can read or write.
--   * Rows cannot be deleted through the API (moderation uses 'status').
--
-- Safe to run again: it will not delete existing data.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Occupancy reports from students
-- ---------------------------------------------------------------------
create table if not exists public.occupancy_reports (
  id               bigint generated always as identity primary key,
  observed_at      timestamptz not null,                -- when the student looked
  submitted_at     timestamptz not null default now(),  -- when it was saved (set by DB)
  academic_period  text not null
                   check (academic_period in ('Normal university day','Examination period','Weekend')),
  day_of_week      smallint not null check (day_of_week between 0 and 6),  -- Monday = 0
  is_weekend       boolean not null,
  is_exam          boolean not null,
  occupied_seats   integer not null check (occupied_seats between 0 and 96),
  occupancy_pct    numeric(4,1) not null check (occupancy_pct between 0 and 100),
  available_seats  integer not null check (available_seats between 0 and 96),
  input_method     text not null check (input_method in ('seat_count','percentage')),
  predicted_seats  integer check (predicted_seats between 0 and 96),     -- AI value shown at the time
  comment          text not null default '' check (char_length(comment) <= 300),
  status           text not null default 'pending'
                   check (status in ('pending','approved','flagged','rejected')),
  flag_reason      text not null default '' check (char_length(flag_reason) <= 300),
  reviewed_at      timestamptz
);

create index if not exists occupancy_reports_observed_idx  on public.occupancy_reports (observed_at desc);
create index if not exists occupancy_reports_submitted_idx on public.occupancy_reports (submitted_at desc);

-- ---------------------------------------------------------------------
-- 2. Anonymous student feedback
-- ---------------------------------------------------------------------
create table if not exists public.student_feedback (
  id                   bigint generated always as identity primary key,
  submitted_at         timestamptz not null default now(),
  ease_of_use          smallint not null check (ease_of_use between 1 and 5),
  usefulness           smallint not null check (usefulness between 1 and 5),
  prediction_accuracy  smallint check (prediction_accuracy between 1 and 5),  -- NULL = not applicable
  design_satisfaction  smallint not null check (design_satisfaction between 1 and 5),
  overall_rating       smallint not null check (overall_rating between 1 and 5),
  regular_use          text not null check (regular_use in ('Yes','Maybe','No')),
  improvements         text not null default '' check (char_length(improvements) <= 1000),
  status               text not null default 'visible' check (status in ('visible','hidden'))
);

create index if not exists student_feedback_submitted_idx on public.student_feedback (submitted_at desc);

-- ---------------------------------------------------------------------
-- 3. Server-side rules (triggers)
-- ---------------------------------------------------------------------
create or replace function public.campusflow_before_report_insert()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  local_dow smallint;
  recent    integer;
begin
  new.submitted_at := now();

  if new.observed_at > now() + interval '2 minutes' then
    raise exception 'Observation time cannot be in the future';
  end if;
  if new.observed_at < now() - interval '7 days' then
    raise exception 'Observation is older than 7 days';
  end if;

  -- Day of week in Istanbul time, Monday = 0
  local_dow := (extract(isodow from (new.observed_at at time zone 'Europe/Istanbul'))::int - 1);
  new.day_of_week := local_dow;
  new.is_weekend  := local_dow >= 5;
  new.is_exam     := new.academic_period = 'Examination period';

  if new.academic_period = 'Weekend' and not new.is_weekend then
    raise exception 'Weekend period selected for a weekday';
  end if;
  if new.academic_period = 'Normal university day' and new.is_weekend then
    raise exception 'Normal university day selected for a weekend';
  end if;

  -- Calculated by the database, never trusted from the client
  new.occupancy_pct   := round(new.occupied_seats * 100.0 / 96, 1);
  new.available_seats := 96 - new.occupied_seats;

  -- New reports are never automatically approved
  if new.status not in ('pending','flagged') then
    new.status := 'pending';
  end if;
  new.reviewed_at := null;

  -- Flood protection: max 60 reports from everyone in 10 minutes
  select count(*) into recent from public.occupancy_reports
   where submitted_at > now() - interval '10 minutes';
  if recent >= 60 then
    raise exception 'Too many reports right now, please try again later';
  end if;

  return new;
end;
$$;

create or replace function public.campusflow_before_feedback_insert()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
  recent integer;
begin
  new.submitted_at := now();
  new.status := 'visible';

  -- Flood protection: max 150 feedback responses in 10 minutes
  select count(*) into recent from public.student_feedback
   where submitted_at > now() - interval '10 minutes';
  if recent >= 150 then
    raise exception 'Too many responses right now, please try again later';
  end if;

  return new;
end;
$$;

-- Keep the original submission time and observation fixed during moderation
create or replace function public.campusflow_protect_update()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.id := old.id;
  new.submitted_at := old.submitted_at;
  return new;
end;
$$;

drop trigger if exists campusflow_report_insert   on public.occupancy_reports;
drop trigger if exists campusflow_report_update   on public.occupancy_reports;
drop trigger if exists campusflow_feedback_insert on public.student_feedback;
drop trigger if exists campusflow_feedback_update on public.student_feedback;

create trigger campusflow_report_insert   before insert on public.occupancy_reports
  for each row execute function public.campusflow_before_report_insert();
create trigger campusflow_report_update   before update on public.occupancy_reports
  for each row execute function public.campusflow_protect_update();
create trigger campusflow_feedback_insert before insert on public.student_feedback
  for each row execute function public.campusflow_before_feedback_insert();
create trigger campusflow_feedback_update before update on public.student_feedback
  for each row execute function public.campusflow_protect_update();

-- ---------------------------------------------------------------------
-- 4. Access control
-- ---------------------------------------------------------------------
alter table public.occupancy_reports enable row level security;
alter table public.student_feedback  enable row level security;
-- (No RLS policies are created on purpose: anon/authenticated users get nothing.)

revoke all on public.occupancy_reports, public.student_feedback from public, anon, authenticated;
revoke all on function public.campusflow_before_report_insert()   from public, anon, authenticated;
revoke all on function public.campusflow_before_feedback_insert() from public, anon, authenticated;
revoke all on function public.campusflow_protect_update()         from public, anon, authenticated;

-- The app's server-side secret key uses the service_role:
-- it may read, add and update (moderate) rows, but not delete them.
grant usage on schema public to service_role;
grant select, insert, update on public.occupancy_reports, public.student_feedback to service_role;
revoke delete, truncate on public.occupancy_reports, public.student_feedback from service_role;

-- Done. Check: Table Editor should show both tables with a "RLS enabled" label.
