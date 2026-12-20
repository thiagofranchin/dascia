-- Endurece o campo nome contra XSS armazenado e injeção de fórmula em planilhas (CSV/Excel/Sheets).
-- Aceita: letras (com acento), espaço, apóstrofo (' ou ’), hífen e ponto, começando por letra.
-- Recusa: < > " = + @ ( ) dígitos, caracteres de controle e nomes que começam com = + - @.
alter table public.leads
  add constraint leads_nome_caracteres_check
  check (nome ~ '^[[:alpha:]][[:alpha:] ''’.-]*$');
