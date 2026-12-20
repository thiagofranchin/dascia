# Checklist de segurança: sites com formulário de captação

Use este checklist para auditar qualquer site com formulário. Cada item diz **o que verificar** e
**como verificar**. Ao final, registre o resultado (✅ ok, ⚠️ atenção, ❌ falha) e as ações.

---

### A) Credenciais expostas

- **Nada de segredo no código client-side.** Chaves de API, secrets, tokens, senhas e connection
  strings (`postgres://…`) não podem aparecer em HTML, JS, CSS ou bundles.
  - *Como:* no navegador, `Ctrl+Shift+F` no DevTools e buscar `eyJ` (JWT), `sb_secret_`,
    `service_role`, `sk_`, `postgres`, `password`, `secret`, `token`, `apikey`.
- **Nada de credencial em arquivos versionados**, nem em commits antigos. Apagar o arquivo não
  remove a chave do histórico.
  - *Como:* `git log -p --all | grep -nE 'eyJhbGci|sb_secret_|service_role|postgres(ql)?://|api[_-]?key|secret|password'`
    e uma ferramenta dedicada, como `gitleaks detect`.
- **`.gitignore` cobre arquivos de segredo:** `.env*`, `.dev.vars*`, `*.pem`, `*.key` e
  credenciais de serviços (`credentials.json`, `service-account*.json`).
- **Variáveis com prefixo público** (`NEXT_PUBLIC_`, `VITE_`, `PUBLIC_`, `EXPO_PUBLIC_`,
  `REACT_APP_`): tudo que tem esse prefixo vai parar no navegador. Só podem ter valores que
  podem ser públicos, como a URL do projeto e a anon/publishable key.
- **Saber o que é público por design:** a anon/publishable key do Supabase **pode** estar no
  client, desde que o RLS esteja correto (veja o item C). A `service_role`/secret key **nunca** pode.
- **O site publicado não serve arquivos internos:** `.git/`, `.env`, `wrangler.jsonc`, migrations
  e código de backend.
  - *Como:* a pasta publicada deve conter só o site (ex.: `public/`). Testar abrindo
    `https://site/.git/config` e `https://site/.env`: os dois devem dar 404.
- **Segredos do backend só em variáveis de ambiente/secrets** da plataforma (Supabase secrets,
  Cloudflare secrets), nunca no código.
- **Lista de rotação obrigatória:** toda chave que já foi exposta (em commit, client, print,
  log ou chat) deve ser rotacionada **e** revogada. Remover a chave do código não basta.

### B) Formulários

Para cada formulário:

- **Endpoint de destino:** identificar a URL e o método (DevTools → Network → Fetch/XHR) e
  confirmar que é HTTPS.
- **Validação no servidor**, independente da validação do navegador, que pode ser contornada
  com DevTools, curl ou Postman.
  - *Como:* enviar dados inválidos direto ao endpoint (curl) e esperar `400`.
  - Validar em **duas camadas**: na API (edge function ou backend) e no banco (`CHECK` constraints).
- **Proteção contra abuso** (rate limit, CAPTCHA ou honeypot).

#### Nível de proteção contra robôs e spam no endpoint

**Rate limit + honeypot + validação (recomendado)**

- **Limite por IP** (ex.: 5 envios por hora, 20 por dia).
  - O IP vem de um header confiável da infraestrutura (ex.: `cf-connecting-ip`), não de um
    header que o cliente consegue forjar (`x-forwarded-for` enviado por ele).
  - **IPv6 agrupado por bloco /64**: um único usuário controla milhões de endereços do mesmo bloco.
  - IP guardado só como **hash com pepper** (LGPD), nunca em texto puro.
- **Limite global por hora**, para conter ataques vindos de muitos IPs.
- **Contagem no PostgreSQL de forma atômica** (`insert … on conflict do update … returning`)
  na mesma transação da gravação, sem condição de corrida.
- **Resposta 429 com `Retry-After`** quando o limite estoura.
- **Campo isca invisível (honeypot)**, fora da tela e com `tabindex="-1"`. Se vier preenchido,
  responder um **sucesso falso** sem gravar, para o bot não aprender.
- **Tempo mínimo de preenchimento** (ex.: 3 s). Abaixo disso, também sucesso falso.
- **Validação forte de e-mail e telefone no servidor** (formato, tamanho e DDD válido).
- **Zero fricção para o paciente real**: nenhum CAPTCHA visível e mensagens de erro claras.
- *Como testar:* enviar 6 vezes seguidas (o 6º deve dar 429), forjar `x-forwarded-for`
  (deve continuar bloqueado) e preencher o honeypot (deve responder 2xx sem gravar).
- *Quando subir de nível:* se houver ataque distribuído (muitos IPs), adicionar CAPTCHA
  invisível (Cloudflare Turnstile) validado no servidor.

#### Segurança dos campos (injeção)

- **SQL injection:** os valores chegam ao banco como **parâmetros** (RPC, prepared statements,
  query builder), nunca concatenados em SQL.
  - *Como:* enviar `Robert'); DROP TABLE leads;--` e esperar que o envio seja recusado ou gravado
    como texto literal.
- **XSS armazenado:** campos de texto livre (ex.: nome) recusam `<`, `>` e `"`, ou ao menos são
  **escapados em todo lugar onde forem exibidos** (painel, email, relatório). Nunca usar
  `innerHTML` com dado do usuário.
  - *Como:* enviar `<img src=x onerror=alert(1)>` e esperar `400`.
- **Injeção de fórmula em planilha (CSV/Excel/Sheets):** recusar valores que começam com
  `=`, `+`, `-` ou `@`, ou prefixá-los com `'` ao exportar.
  - *Como:* enviar `=HYPERLINK("http://x";"Clique")` e esperar `400`.
- **Lista branca de caracteres** nos campos de texto (ex.: nome com letras, acentos, espaço,
  apóstrofo, hífen e ponto) e **normalização Unicode (NFC)** antes de validar.
- **Caracteres de controle** (`\u0000`, quebras de linha em campos de uma linha) recusados.
  Isso também evita injeção de cabeçalho quando o dado for usado em email.
- **Tamanho máximo** por campo e do corpo da requisição (ex.: 10 KB).
- **Só o método e o content-type esperados** (ex.: só `POST` com `application/json`).

#### Respostas e transporte

- **Erros genéricos:** nenhuma resposta expõe SQL, stack trace, nome de tabela ou detalhe interno.
  - *Como:* forçar erros (JSON quebrado, campo inválido) e ler a aba Response.
- **CORS restrito** ao domínio do site (CORS não é barreira de segurança, mas reduz o abuso
  vindo de outros sites).
- **Nada de credencial nos Request Headers** do navegador (`Authorization`, `apikey`), a menos
  que seja uma chave pública por design.
- **HTTPS em tudo**, com `Strict-Transport-Security`.

### C) Supabase (se o projeto usar)

- **RLS habilitado em todas as tabelas** de todos os schemas, inclusive tabelas internas
  (defesa em profundidade).
  - Tabelas **acessadas pelo client**: RLS **com policies** específicas por operação
    (`select`, `insert`, `update`, `delete`) e por usuário (`auth.uid()`).
  - Tabelas que **só o backend acessa**: RLS **sem policies** (bloqueio total) e `revoke all`
    de `anon` e `authenticated`. O aviso INFO "RLS enabled no policy" é esperado nesse caso.
- **Tabela sem RLS acessível pela `anon key` é vazamento.**
  - *Como:* com a anon/publishable key, tentar `GET /rest/v1/<tabela>` e `POST /rest/v1/<tabela>`.
    O esperado é `401` ou uma lista vazia.
- **Policies não podem ser permissivas demais:** desconfiar de `using (true)`, `with check (true)`
  e de policies para `anon` em `update`/`delete`.
- **`service_role`/secret key nunca no client.** No backend, só via variável de ambiente.
  - *Como:* buscar `service_role`, `sb_secret_` e JWTs com `"role":"service_role"` no código
    e no site publicado.
- **Funções (RPC):**
  - revogar `execute` de `public`, `anon` e `authenticated` e conceder só a quem precisa;
  - toda função `security definer` precisa de `set search_path = ''`.
  - *Como:* chamar `POST /rest/v1/rpc/<função>` com a anon key e esperar `401`.
- **Schemas internos** (ex.: `private`) fora dos "Exposed schemas" da API e sem `usage`
  para `anon`/`authenticated`.
- **Edge functions públicas** (`verify_jwt: false`) precisam de proteção própria
  (validação, rate limit e CORS, como no item B).
- **Storage:** buckets privados por padrão, e policies em `storage.objects` se houver upload.
- **Security Advisor** (Dashboard → Advisors) sem alertas WARN/ERROR.
- **Migrations versionadas** no repositório (`supabase/migrations/`), para a configuração
  de segurança ser auditável e reproduzível.

### D) Dados pessoais (LGPD)

- **Coletar só o necessário** (minimização). Não guardar IP em texto puro, e sim hash com pepper.
- **Ninguém de fora lê os leads:** o formulário só grava, sem nenhuma leitura pública.
- **Acesso aos dados** só para quem precisa (painel do Supabase com 2FA, sem contas compartilhadas).
- **Texto de consentimento/privacidade** junto ao formulário, informando a finalidade do uso.
- **Política de retenção:** por quanto tempo os leads ficam guardados e como apagar a pedido do titular.

### E) Navegador, dependências e contas

#### Cabeçalhos de segurança do site

- **Content-Security-Policy (CSP)** restritiva. É a principal barreira contra XSS e contra
  scripts que desviam os dados do formulário para outro servidor.
  - `script-src 'self'` e `style-src 'self'`: sem `'unsafe-inline'` nem `'unsafe-eval'`. Por isso
    o JS e o CSS ficam em arquivos próprios (ex.: `app.js`, `styles.css`), não inline no HTML.
  - `connect-src` só com os endpoints que o site realmente chama (ex.: a URL exata da edge function).
  - `default-src 'none'`, `object-src 'none'`, `base-uri 'none'`, `form-action 'self'`.
  - Ao adicionar um serviço externo (analytics, pixel, fontes, CAPTCHA), liberar **só** o domínio dele.
- **Anti-clickjacking:** `frame-ancestors 'none'` na CSP e `X-Frame-Options: DENY`, para que
  outro site não consiga carregar o seu dentro de um iframe.
- **`X-Content-Type-Options: nosniff`**, `Referrer-Policy: strict-origin-when-cross-origin`
  (as UTMs da URL não vazam para outros sites) e `Permissions-Policy` desligando câmera,
  microfone, geolocalização e pagamento.
- **`Strict-Transport-Security`** (HSTS) para forçar HTTPS.
- *Onde configurar:* arquivo `_headers` na pasta publicada (Cloudflare Workers/Pages,
  Netlify) ou `headers()` no `next.config.js` (Next.js/Vercel).
- *Como:* DevTools → Network → documento principal → Response Headers. O Console não pode ter
  erros de "Content Security Policy". Uma nota pode ser tirada em
  [securityheaders.com](https://securityheaders.com) (meta: A ou A+).

#### Dependências (cadeia de suprimentos)

- **Versões exatas** em imports e `package.json` (ex.: `@supabase/supabase-js@2.120.0`, não
  `@2` nem `^2.0.0`), com lockfile versionado (`package-lock.json`, `deno.lock`). Assim uma
  versão comprometida não entra sozinha num deploy.
- **Não adotar uma versão no dia em que ela sai.** Preferir uma publicada há alguns dias.
- **Mínimo de dependências** no código que lida com dados pessoais.
- **Nada de scripts de terceiros carregados de CDN** sem necessidade. Se for preciso, usar
  `integrity` (SRI) e liberar o domínio na CSP.
- *Como:* `npm audit` ou `deno outdated` periodicamente, e Dependabot ativado no GitHub.

#### Contas e acessos

- **2FA (app autenticador, não SMS)** em todas as contas que controlam o site ou os dados:
  Supabase, GitHub, Cloudflare, registrador do domínio e o email que recupera essas contas.
  Uma conta invadida dá acesso a tudo, mesmo com o código perfeito.
- **Mínimo de pessoas com acesso** e uma conta por pessoa, sem compartilhar login.
- **Branch `main` protegida** no GitHub, se mais pessoas mexem no código: o deploy é automático,
  então quem faz push na `main` altera o site no ar.
- **Exportações de dados** (CSV/planilha) não ficam em pastas compartilhadas nem no download
  para sempre. O arquivo sai da proteção do banco.
- **Revisar periodicamente** os membros e tokens de API ativos no Supabase, Cloudflare e
  GitHub, e revogar o que não é usado.
