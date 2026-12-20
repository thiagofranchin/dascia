-- Reforços de segurança:
--   1. RLS também nas tabelas privadas (defesa em profundidade, caso o schema seja exposto por engano)
--   2. Rate limit por bloco /64 em IPv6: quem tem IPv6 controla milhões de endereços do mesmo bloco

alter table private.config enable row level security;
alter table private.config force row level security;
alter table private.rate_limits enable row level security;
alter table private.rate_limits force row level security;

-- Normaliza o IP para a chave do rate limit: IPv4 inteiro, IPv6 pelo bloco /64
create function private.ip_bucket(p_ip text)
returns text
language plpgsql
immutable
set search_path = ''
as $$
declare
  v_ip inet;
begin
  begin
    v_ip := trim(p_ip)::inet;
  exception
    when others then
      return 'desconhecido';
  end;

  if family(v_ip) = 6 then
    return network(set_masklen(v_ip, 64))::text;
  end if;
  return host(v_ip);
end;
$$;
revoke all on function private.ip_bucket(text) from public, anon, authenticated;

create or replace function public.submit_lead(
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
           extensions.digest(convert_to(private.ip_bucket(p_ip), 'UTF8') || c.ip_pepper, 'sha256'),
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

-- create or replace mantém os grants, mas reafirma por segurança
revoke all on function public.submit_lead(text, text, text, text, text, text, text, text, text, text, text, text, text, text)
  from public, anon, authenticated;
grant execute on function public.submit_lead(text, text, text, text, text, text, text, text, text, text, text, text, text, text)
  to service_role;
