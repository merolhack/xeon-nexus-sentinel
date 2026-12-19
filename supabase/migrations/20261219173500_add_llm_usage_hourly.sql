-- Hourly aggregated LLM usage metrics from LiteLLM (custom_callbacks.py -> ai_usage_collector.py -> Cloud Relay).
-- Stores numeric aggregates ONLY: zero prompts, zero completions, zero secrets.
-- Access model: RLS enabled, no public policies, service_role only (via Cloud Relay).

create table if not exists public.llm_usage_hourly (
  hour_bucket timestamptz not null,
  alias text not null check (char_length(alias) between 1 and 96),
  requests integer not null default 0 check (requests >= 0),
  ok_count integer not null default 0 check (ok_count >= 0),
  error_count integer not null default 0 check (error_count >= 0),
  count_429 integer not null default 0 check (count_429 >= 0),
  prompt_tokens bigint not null default 0 check (prompt_tokens >= 0),
  cached_tokens bigint not null default 0 check (cached_tokens >= 0),
  completion_tokens bigint not null default 0 check (completion_tokens >= 0),
  p50_latency_ms integer not null default 0 check (p50_latency_ms >= 0),
  p95_latency_ms integer not null default 0 check (p95_latency_ms >= 0),
  updated_at timestamptz not null default now(),
  primary key (hour_bucket, alias)
);

create index if not exists idx_llm_usage_hourly_alias_hour
  on public.llm_usage_hourly (alias, hour_bucket desc);

alter table public.llm_usage_hourly enable row level security;

revoke all on table public.llm_usage_hourly from public, anon, authenticated;

grant select, insert, update on table public.llm_usage_hourly to service_role;
