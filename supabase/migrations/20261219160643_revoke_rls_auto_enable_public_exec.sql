-- Harden auto-created RLS event trigger function against direct RPC execution.
revoke execute on function public.rls_auto_enable() from public, anon, authenticated;
