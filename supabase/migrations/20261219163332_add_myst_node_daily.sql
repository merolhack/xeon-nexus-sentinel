-- Daily rollup table for MystNodes (TequilAPI metrics without exposing identity addresses).
create table if not exists public.myst_node_daily (
  day date not null,
  device text not null check (char_length(device) between 1 and 64),
  status text not null check (char_length(status) between 1 and 32),
  version text check (version is null or char_length(version) <= 32),
  uptime_s bigint not null default 0 check (uptime_s >= 0),
  monitoring_status text check (monitoring_status is null or char_length(monitoring_status) <= 32),
  services_running integer not null default 0 check (services_running >= 0),
  services_total integer not null default 0 check (services_total >= 0),
  earnings_total_myst numeric(14, 6),
  earnings_claimable_myst numeric(14, 6),
  earnings_30d_myst numeric(14, 6),
  sessions_count_30d integer,
  bytes_received_30d bigint,
  bytes_sent_30d bigint,
  updated_at timestamptz not null default now(),
  primary key (day, device)
);

create index if not exists idx_myst_node_daily_device_day
  on public.myst_node_daily (device, day desc);

alter table public.myst_node_daily enable row level security;
revoke all on table public.myst_node_daily from public, anon, authenticated;
grant select, insert, update on table public.myst_node_daily to service_role;
