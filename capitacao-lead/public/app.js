function emailValido(valor) {
  return /^[^\s@.]+(\.[^\s@.]+)*@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$/i.test(valor);
}

function somenteDigitos(valor) {
  // Remove o código do país quando o número é colado ou preenchido com +55
  return valor.replace(/^\s*\+55/, '').replace(/\D/g, '').slice(0, 11);
}

function mascararTelefone(valor) {
  const d = somenteDigitos(valor);
  if (!d) return '';
  if (d.length <= 2) return `(${d}`;

  const ddd = d.slice(0, 2);
  const numero = d.slice(2);
  if (numero.length <= 4) return `(${ddd}) ${numero}`;

  // Fixo: 4+4 dígitos; celular: 5+4 dígitos
  const corte = d.length === 11 ? 5 : 4;
  return `(${ddd}) ${numero.slice(0, corte)}-${numero.slice(corte)}`;
}

// Mesma regra do servidor: letras (com acento), espaço, apóstrofo, hífen e ponto, começando por letra
function nomeValido(valor) {
  const limpo = valor.normalize('NFC').trim().replace(/\s+/g, ' ');
  return limpo.length >= 2 && /^\p{L}[\p{L} '’.-]*$/u.test(limpo);
}

const nome = document.querySelector('[name="nome"]');
const email = document.querySelector('[name="email"]');
const telefone = document.querySelector('[name="telefone"]');

nome.addEventListener('input', () => {
  const invalido = nome.value && !nomeValido(nome.value);
  nome.setCustomValidity(invalido ? 'Use apenas letras, espaços, apóstrofo, hífen ou ponto' : '');
});

email.addEventListener('input', () => {
  const invalido = email.value && !emailValido(email.value);
  email.setCustomValidity(invalido ? 'Informe um email válido, como nome@exemplo.com' : '');
});

telefone.addEventListener('input', () => {
  // Guarda quantos dígitos há antes do cursor para reposicioná-lo após a máscara
  let restantes = telefone.value.slice(0, telefone.selectionStart).replace(/\D/g, '').length;
  const noFim = telefone.selectionStart === telefone.value.length;

  telefone.value = mascararTelefone(telefone.value);

  if (!noFim) {
    let posicao = 0;
    while (posicao < telefone.value.length && restantes > 0) {
      if (/\d/.test(telefone.value[posicao])) restantes--;
      posicao++;
    }
    telefone.setSelectionRange(posicao, posicao);
  }

  const incompleto = telefone.value && somenteDigitos(telefone.value).length < 10;
  telefone.setCustomValidity(incompleto ? 'Informe o DDD e o número completo' : '');
});

// --- Envio para o Supabase, com rastreamento de UTMs ---

const ENDPOINT = 'https://dnuuyjrhksikriasgrls.supabase.co/functions/v1/submit-lead';
const CAMPOS_RASTREIO = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'gclid', 'fbclid'];
const CHAVE_RASTREIO = 'capitacao-lead:rastreio';
const carregadoEm = Date.now();

// Guarda as UTMs da primeira página da sessão, para não perdê-las se a página recarregar sem a query string
function obterRastreio() {
  try {
    const salvo = sessionStorage.getItem(CHAVE_RASTREIO);
    if (salvo) return JSON.parse(salvo);
  } catch (_) {}

  const params = new URLSearchParams(location.search);
  const rastreio = { landing_page: location.href, referrer: document.referrer || null };
  for (const campo of CAMPOS_RASTREIO) {
    rastreio[campo] = params.get(campo);
  }

  try {
    sessionStorage.setItem(CHAVE_RASTREIO, JSON.stringify(rastreio));
  } catch (_) {}
  return rastreio;
}

const rastreio = obterRastreio();
const form = document.querySelector('form');
const botao = form.querySelector('button');
const status = form.querySelector('.status');

function mostrarStatus(texto, tipo) {
  status.textContent = texto;
  status.className = `status ${tipo}`;
}

form.addEventListener('submit', async (evento) => {
  evento.preventDefault();
  mostrarStatus('', '');

  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }

  botao.disabled = true;
  botao.textContent = 'Enviando…';

  try {
    const resposta = await fetch(ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        nome: form.nome.value,
        email: form.email.value,
        telefone: form.telefone.value,
        website: form.website.value,
        elapsed_ms: Date.now() - carregadoEm,
        tracking: rastreio,
      }),
    });

    if (resposta.ok) {
      form.reset();
      mostrarStatus('Recebemos seus dados. Obrigado!', 'sucesso');
    } else if (resposta.status === 429) {
      mostrarStatus('Muitas tentativas seguidas. Tente novamente mais tarde.', 'falha');
    } else if (resposta.status === 400) {
      mostrarStatus('Confira os dados informados e tente novamente.', 'falha');
    } else {
      mostrarStatus('Não foi possível enviar agora. Tente novamente em instantes.', 'falha');
    }
  } catch (_) {
    mostrarStatus('Sem conexão. Verifique sua internet e tente novamente.', 'falha');
  } finally {
    botao.disabled = false;
    botao.textContent = 'Enviar';
  }
});
