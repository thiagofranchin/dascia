// Edge function pública que recebe o formulário do site e grava o lead.
//
// Camadas de proteção:
//   1. CORS: só o domínio do site (e localhost para testes)
//   2. Só POST com JSON de até 10 KB
//   3. Honeypot e tempo mínimo de preenchimento: bots recebem um "sucesso" falso
//   4. Validação forte de cada campo
//   5. Rate limit atômico no Postgres (public.submit_lead): por IP/hora, IP/dia e global/hora
//
// A tabela public.leads tem RLS sem policies: só esta função grava, via service role.

// Versão exata: uma atualização da biblioteca nunca entra sozinha num deploy
import { createClient } from "jsr:@supabase/supabase-js@2.120.0";

const ORIGENS_PERMITIDAS = new Set([
  "https://capitacao-lead.thiago-franchin.workers.dev",
]);
const LOCALHOST = /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/;

const TAMANHO_MAXIMO_BYTES = 10 * 1024;
const TEMPO_MINIMO_MS = 3000;

const EMAIL_REGEX =
  /^[^\s@.]+(\.[^\s@.]+)*@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$/i;
const TELEFONE_REGEX = /^[1-9][1-9]\d{8,9}$/;
// Letras (com acento), espaço, apóstrofo, hífen e ponto, começando por letra.
// Bloqueia HTML (< > "), fórmulas de planilha (= + - @ no início) e caracteres de controle.
const NOME_REGEX = /^\p{L}[\p{L} '’.-]*$/u;

const CAMPOS_RASTREIO = [
  "utm_source",
  "utm_medium",
  "utm_campaign",
  "utm_term",
  "utm_content",
  "gclid",
  "fbclid",
] as const;

function chaveServiceRole(): string {
  // Projetos novos expõem as chaves secretas em SUPABASE_SECRET_KEYS; os antigos, na service role
  const secretas = Deno.env.get("SUPABASE_SECRET_KEYS");
  if (secretas) {
    const chave = JSON.parse(secretas)["default"];
    if (chave) return chave;
  }
  return Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
}

const supabase = createClient(Deno.env.get("SUPABASE_URL")!, chaveServiceRole(), {
  auth: { persistSession: false, autoRefreshToken: false },
});

function origemPermitida(origem: string | null): origem is string {
  return !!origem && (ORIGENS_PERMITIDAS.has(origem) || LOCALHOST.test(origem));
}

function cabecalhosCors(origem: string | null): Record<string, string> {
  const base: Record<string, string> = { Vary: "Origin" };
  if (!origemPermitida(origem)) return base;
  return {
    ...base,
    "Access-Control-Allow-Origin": origem,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "content-type",
    "Access-Control-Max-Age": "86400",
  };
}

function responder(
  status: number,
  corpo: Record<string, unknown>,
  origem: string | null,
  extras: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: {
      "Content-Type": "application/json",
      ...cabecalhosCors(origem),
      ...extras,
    },
  });
}

// Texto opcional: aparado, vazio vira null e cortado no tamanho máximo
function texto(valor: unknown, maximo: number): string | null {
  if (typeof valor !== "string") return null;
  const limpo = valor.trim();
  return limpo ? limpo.slice(0, maximo) : null;
}

function ipDoCliente(req: Request): string {
  // cf-connecting-ip é definido pela Cloudflare na frente da Supabase e não pode ser forjado pelo cliente
  return (
    req.headers.get("cf-connecting-ip") ??
    req.headers.get("x-real-ip") ??
    req.headers.get("x-forwarded-for")?.split(",")[0].trim() ??
    ""
  );
}

Deno.serve(async (req) => {
  const origem = req.headers.get("origin");

  if (req.method === "OPTIONS") {
    return new Response(null, {
      status: origemPermitida(origem) ? 204 : 403,
      headers: cabecalhosCors(origem),
    });
  }

  if (req.method !== "POST") {
    return responder(405, { error: "Método não permitido" }, origem, { Allow: "POST, OPTIONS" });
  }

  // Quando o navegador envia Origin, ela precisa estar na lista
  if (origem && !origemPermitida(origem)) {
    return responder(403, { error: "Origem não permitida" }, origem);
  }

  if (!req.headers.get("content-type")?.toLowerCase().startsWith("application/json")) {
    return responder(415, { error: "Envie JSON" }, origem);
  }

  const bruto = await req.text();
  if (new TextEncoder().encode(bruto).length > TAMANHO_MAXIMO_BYTES) {
    return responder(413, { error: "Requisição muito grande" }, origem);
  }

  let dados: Record<string, unknown>;
  try {
    const parsed = JSON.parse(bruto);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error();
    dados = parsed;
  } catch {
    return responder(400, { error: "JSON inválido" }, origem);
  }

  // Honeypot preenchido ou envio rápido demais: finge sucesso e não grava nada
  const honeypot = typeof dados.website === "string" && dados.website.trim() !== "";
  const decorrido = Number(dados.elapsed_ms);
  if (honeypot || !Number.isFinite(decorrido) || decorrido < TEMPO_MINIMO_MS) {
    return responder(201, { ok: true }, origem);
  }

  // NFC junta letra + acento combinante num único caractere (ex.: "a" + "´" vira "á")
  const nome = typeof dados.nome === "string"
    ? dados.nome.normalize("NFC").trim().replace(/\s+/g, " ")
    : "";
  const email = typeof dados.email === "string" ? dados.email.trim().toLowerCase() : "";
  const telefone = typeof dados.telefone === "string"
    ? dados.telefone.replace(/^\s*\+55/, "").replace(/\D/g, "")
    : "";

  const erros: Record<string, string> = {};
  if (nome.length < 2 || nome.length > 100 || !NOME_REGEX.test(nome)) erros.nome = "Nome inválido";
  if (email.length > 254 || !EMAIL_REGEX.test(email)) erros.email = "Email inválido";
  if (!TELEFONE_REGEX.test(telefone)) erros.telefone = "Telefone inválido";
  if (Object.keys(erros).length) {
    return responder(400, { error: "Dados inválidos", campos: erros }, origem);
  }

  const rastreio = (typeof dados.tracking === "object" && dados.tracking) || {};
  const params: Record<string, string | null> = {
    p_nome: nome,
    p_email: email,
    p_telefone: telefone,
    p_ip: ipDoCliente(req),
    p_landing_page: texto((rastreio as Record<string, unknown>).landing_page, 2048),
    p_referrer: texto((rastreio as Record<string, unknown>).referrer, 2048),
    p_user_agent: texto(req.headers.get("user-agent"), 512),
  };
  for (const campo of CAMPOS_RASTREIO) {
    params[`p_${campo}`] = texto((rastreio as Record<string, unknown>)[campo], 255);
  }

  const { data, error } = await supabase.rpc("submit_lead", params);
  if (error) {
    console.error("submit_lead falhou:", error.message);
    return responder(500, { error: "Não foi possível enviar agora. Tente novamente." }, origem);
  }

  switch (data?.status) {
    case "ok":
      return responder(201, { ok: true }, origem);
    case "rate_limited": {
      const espera = String(Math.max(1, Number(data.retry_after) || 60));
      return responder(429, { error: "Muitas tentativas. Tente novamente mais tarde." }, origem, {
        "Retry-After": espera,
      });
    }
    case "invalid":
      return responder(400, { error: "Dados inválidos" }, origem);
    default:
      console.error("Resposta inesperada de submit_lead:", data);
      return responder(500, { error: "Não foi possível enviar agora. Tente novamente." }, origem);
  }
});
