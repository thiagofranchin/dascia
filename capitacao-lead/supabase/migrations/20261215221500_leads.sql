-- Leads do formulário de captação, com rate limiting atômico no Postgres.
--
-- Segurança:
--   * public.leads tem RLS ativo e nenhuma policy: anon e authenticated não leem nem gravam.
--   * A única forma de gravar é public.submit_lead(), executável só pela service_role
--     (usada pela edge function submit-lead).
--   * O IP nunca é salvo em texto puro, só como sha256(ip || pepper).

-- Schema privado: não é exposto pela API REST
create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

-- Pepper aleatório para o hash do IP (linha única)
create table private.config (
  id boolean primary key default true check (id),
  ip_pepper bytea not null default extensions.gen_random_bytes(32)
);
insert into private.config default values;

-- Contadores por janela fixa de tempo
create table private.rate_limits (
  bucket text not null,
  window_start timestamptz not null,
  count integer not null default 1,
  primary key (bucket, window_start)
);
create index rate_limits_window_start_idx on private.rate_limits (window_start);

create table public.leads (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  nome text not null check (char_length(nome) between 2 and 100),
  email text not null check (
    char_length(email) <= 254
    and email ~* '^[^\s@.]+(\.[^\s@.]+)*@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$'
  ),
  -- Só dígitos: DDD (11–99) + 8 ou 9 dígitos
  telefone text not null check (telefone ~ '^[1-9][1-9][0-9]{8,9}$'),
  utm_source text check (char_length(utm_source) <= 255),
  utm_medium text check (char_length(utm_medium) <= 255),
  utm_campaign text check (char_length(utm_campaign) <= 255),
  utm_term text check (char_length(utm_term) <= 255),
  utm_content text check (char_length(utm_content) <= 255),
  gclid text check (char_length(gclid) <= 255),
  fbclid text check (char_length(fbclid) <= 255),
  landing_page text check (char_length(landing_page) <= 2048),
  referrer text check (char_length(referrer) <= 2048),
  user_agent text check (char_length(user_agent) <= 512),
  ip_hash text not null
);
create index leads_created_at_idx on public.leads (created_at desc);

alter table public.leads enable row level security;
alter table public.leads force row level security;
-- Sem policies de propósito. Revoga também os grants padrão, como defesa em profundidade.
revoke all on table public.leads from anon, authenticated;

-- Incrementa o contador de um bucket de forma atômica e retorna o novo valor
create function private.rate_limit_hit(p_bucket text, p_window_start timestamptz)
returns integer
language sql
set search_path = ''
as $$
  insert into private.rate_limits as r (bucket, window_start)
  values (p_bucket, p_window_start)
  on conflict (bucket, window_start) do update set count = r.count + 1
  returning r.count;
$$;
revoke all on function private.rate_limit_hit(text, timestamptz) from public, anon, authenticated;

create function public.submit_lead(
  p_nome text,
  p_email text,
  p_telefone text,
  p_ip text,
  p_utm_source text default null,
  p_utm_medium text default null,
  p_utm_campaign text default null,
  p_utm_term text default null,
  p_utm_content text default null,
  p_gclid text default null,
  p_fbclid text default null,
  p_landing_page text default null,
  p_referrer text default null,
  p_user_agent text default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  -- Limites: ajuste aqui
  c_ip_por_hora constant integer := 5;
  c_ip_por_dia constant integer := 20;
  c_global_por_hora constant integer := 300;

  v_now timestamptz := now();
  v_hora timestamptz := date_trunc('hour', v_now);
  v_dia timestamptz := date_trunc('day', v_now);
  v_ip_hash text;
begin
  select encode(
           extensions.digest(convert_to(coalesce(nullif(p_ip, ''), 'desconhecido'), 'UTF8') || c.ip_pepper, 'sha256'),
           'hex')
    into v_ip_hash
    from private.config c;

  if private.rate_limit_hit('ip_hora:' || v_ip_hash, v_hora) > c_ip_por_hora then
    return jsonb_build_object('status', 'rate_limited',
      'retry_after', ceil(extract(epoch from (v_hora + interval '1 hour' - v_now))));
  end if;

  if private.rate_limit_hit('ip_dia:' || v_ip_hash, v_dia) > c_ip_por_dia then
    return jsonb_build_object('status', 'rate_limited',
      'retry_after', ceil(extract(epoch from (v_dia + interval '1 day' - v_now))));
  end if;

  if private.rate_limit_hit('global_hora', v_hora) > c_global_por_hora then
    return jsonb_build_object('status', 'rate_limited',
      'retry_after', ceil(extract(epoch from (v_hora + interval '1 hour' - v_now))));
  end if;

  begin
    insert into public.leads (
      nome, email, telefone,
      utm_source, utm_medium, utm_campaign, utm_term, utm_content, gclid, fbclid,
      landing_page, referrer, user_agent, ip_hash
    ) values (
      p_nome, lower(p_email), p_telefone,
      p_utm_source, p_utm_medium, p_utm_campaign, p_utm_term, p_utm_content, p_gclid, p_fbclid,
      p_landing_page, p_referrer, p_user_agent, v_ip_hash
    );
  exception
    when check_violation or not_null_violation then
      return jsonb_build_object('status', 'invalid');
  end;

  -- Limpeza das janelas antigas
  delete from private.rate_limits where window_start < v_now - interval '2 days';

  return jsonb_build_object('status', 'ok');
end;
$$;

revoke all on function public.submit_lead(text, text, text, text, text, text, text, text, text, text, text, text, text, text)
  from public, anon, authenticated;
grant execute on function public.submit_lead(text, text, text, text, text, text, text, text, text, text, text, text, text, text)
  to service_role;
