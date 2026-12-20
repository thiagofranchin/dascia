# Captação de Leads

Formulário de contato (nome, e-mail e telefone) que salva os leads no Supabase, com foco em segurança.

🔗 **Site no ar:** [capitacao-lead.thiago-franchin.workers.dev](https://capitacao-lead.thiago-franchin.workers.dev/)

## Como funciona

1. O site estático (`public/`) é publicado na **Cloudflare Workers**.
2. Ao enviar, o formulário chama a edge function `submit-lead` no **Supabase**, junto com as UTMs da URL.
3. A função valida os dados, bloqueia bots e grava o lead na tabela `leads`.

## Estrutura

| Caminho | O que é |
|---|---|
| `public/` | Site: HTML, CSS, JS e cabeçalhos de segurança (`_headers`) |
| `supabase/functions/submit-lead/` | Edge function que recebe o formulário |
| `supabase/migrations/` | Tabela `leads`, rate limit e regras de segurança (SQL) |
| `docs/checklist-seguranca.md` | Checklist para auditar sites com formulário |
| `wrangler.jsonc` | Configuração de deploy na Cloudflare |

## Segurança

- Só o domínio do site pode chamar a função (CORS).
- Honeypot e tempo mínimo de preenchimento contra bots.
- Rate limit por IP e global.
- A tabela tem RLS ativo: só a função grava, nada é lido pelo navegador.
- Nenhuma chave secreta fica no código. As chaves vêm das variáveis de ambiente do Supabase.

## Deploy

```bash
# Banco e função
supabase db push
supabase functions deploy submit-lead --no-verify-jwt  # o formulário é público, sem login

# Site
npx wrangler deploy
```
