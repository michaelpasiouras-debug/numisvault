-- CoinBids: Premium waitlist + anonymous daily page counts.
-- RLS is enabled with NO policies: only the backend (direct Postgres
-- connection) can read/write. Emails are never exposed through the public
-- Supabase API.

create table if not exists premium_waitlist (
  id            bigserial primary key,
  email         text not null,
  email_lower   text not null unique,
  role          text,                 -- collector | dealer | other
  price_choice  text,                 -- e.g. "3_month", "5_month", "30_year", "no"
  features      text[] not null default '{}',
  note          text,
  removal_token text not null unique, -- self-service removal link
  consent_at    timestamptz not null,
  created_at    timestamptz not null default now()
);
alter table premium_waitlist enable row level security;

create table if not exists site_daily_visits (
  day     date not null,
  path    text not null,
  views   integer not null default 0,
  uniques integer not null default 0,  -- distinct visitors per process per day (no cookies, no stored IPs)
  primary key (day, path)
);
alter table site_daily_visits enable row level security;
