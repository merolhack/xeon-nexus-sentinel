-- Initial telemetry aggregates schema for xeon-nexus-sentinel
-- Designed for Supabase Free tier (500 MB DB): stores daily/hourly rollups only.
-- Access model: RLS enabled, no public policies, service_role only (via Cloud Relay).

create table if not exists public.container_traffic_daily (
  day date not null,
  device text not null check (char_length(device) between 1 and 64),
  container text not null check (char_length(container) between 1 and 64),
  status text not null check (char_length(status) between 1 and 32),
  rx_bytes_today bigint not null default 0 check (rx_bytes_today >= 0),
  tx_bytes_today bigint not null default 0 check (tx_bytes_today >= 0),
  rx_bytes_total bigint not null default 0 check (rx_bytes_total >= 0),
  tx_bytes_total bigint not null default 0 check (tx_bytes_total >= 0),
  samples_count integer not null default 1 check (samples_count >= 0),
  first_seen_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (day, device, container)
);

create index if not exists idx_container_traffic_daily_device_day
  on public.container_traffic_daily (device, day desc);

create table if not exists public.server_telemetry_hourly (
  hour_bucket timestamptz not null,
  node_name text not null check (char_length(node_name) between 1 and 64),
  samples_count integer not null default 1 check (samples_count >= 0),
  cpu_avg real check (cpu_avg is null or (cpu_avg >= 0 and cpu_avg <= 100)),
  cpu_max real check (cpu_max is null or (cpu_max >= 0 and cpu_max <= 100)),
  mem_percent_avg real check (mem_percent_avg is null or (mem_percent_avg >= 0 and mem_percent_avg <= 100)),
  mem_percent_max real check (mem_percent_max is null or (mem_percent_max >= 0 and mem_percent_max <= 100)),
  temp_max_c real,
  ai_active_samples integer not null default 0 check (ai_active_samples >= 0),
  mining_active_samples integer not null default 0 check (mining_active_samples >= 0),
  mining_hashrate_avg real not null default 0 check (mining_hashrate_avg >= 0),
  updated_at timestamptz not null default now(),
  primary key (hour_bucket, node_name)
);

create index if not exists idx_server_telemetry_hourly_node_hour
  on public.server_telemetry_hourly (node_name, hour_bucket desc);

alter table public.container_traffic_daily enable row level security;
alter table public.server_telemetry_hourly enable row level security;

revoke all on table public.container_traffic_daily from public, anon, authenticated;
revoke all on table public.server_telemetry_hourly from public, anon, authenticated;

grant select, insert, update on table public.container_traffic_daily to service_role;
grant select, insert, update on table public.server_telemetry_hourly to service_role;
