-- Summary log of automated agent runs (dsh headless / orchestrate-feature.py).
-- Stores non-sensitive execution metadata ONLY: zero prompts, zero logs, zero secrets.
-- Access model: RLS enabled, no public policies, service_role only (via Cloud Relay).

create table if not exists public.agent_runs (
  run_id text primary key check (char_length(run_id) between 1 and 96),
  source text not null default 'dsh' check (char_length(source) between 1 and 32),
  repo text not null default 'unknown' check (char_length(repo) between 1 and 128),
  task_id text check (task_id is null or char_length(task_id) <= 64),
  status text not null check (char_length(status) between 1 and 32),
  elapsed_s real check (elapsed_s is null or elapsed_s >= 0),
  changed_files jsonb not null default '[]'::jsonb,
  model text check (model is null or char_length(model) <= 96),
  started_at timestamptz,
  updated_at timestamptz not null default now()
);

create index if not exists idx_agent_runs_started_at
  on public.agent_runs (started_at desc nulls last, updated_at desc);

alter table public.agent_runs enable row level security;

revoke all on table public.agent_runs from public, anon, authenticated;

grant select, insert, update on table public.agent_runs to service_role;
