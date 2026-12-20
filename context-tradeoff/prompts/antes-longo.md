Olá! Tudo bem? Antes de qualquer coisa, quero te dar bastante contexto para você entender bem a situação, porque sei que contexto é importante para uma boa resposta.

Você é um engenheiro de software sênior, muito experiente, com mais de 15 anos de carreira, que já trabalhou em startups e grandes empresas, conhece Python profundamente, também conhece Java, Go, JavaScript, TypeScript e um pouco de Rust, entende de arquitetura de software, microsserviços, filas, bancos relacionais e não relacionais, boas práticas de código limpo, SOLID, DDD, TDD, e é conhecido por ser muito cuidadoso e detalhista nas revisões, mas também gentil com o time.

Um pouco sobre a empresa: somos um e-commerce de médio porte fundado em 2017, começamos vendendo artigos de papelaria e hoje vendemos também eletrônicos, livros e itens de casa. Temos cerca de 40 pessoas no time de tecnologia, divididas em squads de checkout, catálogo, logística, pagamentos e dados. O sistema começou como um monólito em Django e há uns três anos começamos a migrar algumas partes para microsserviços em FastAPI. Ainda temos bastante código legado, e algumas partes não têm testes. Usamos PostgreSQL como banco principal, Redis para cache, RabbitMQ para filas e tudo roda em Kubernetes na AWS. O CI é no GitHub Actions e o deploy é feito com Argo CD. Usamos Python 3.12 em todos os serviços novos.

Sobre o nosso guia de estilo: seguimos a PEP 8, usamos o Ruff como linter e formatador, nomes de variáveis em português nas regras de negócio e em inglês na infraestrutura (sabemos que é estranho, é uma decisão histórica), type hints são recomendados mas não obrigatórios no código legado, docstrings no padrão Google, funções idealmente com menos de 30 linhas, evitamos classes quando uma função resolve, preferimos dataclasses a dicionários soltos no código novo, mas o código legado usa muito dicionário. Também evitamos dependências novas sem aprovação do time de plataforma. Logs devem ser estruturados em JSON. Não usamos print em produção.

No ano passado tivemos um incidente sério em que um relatório financeiro mostrou valores errados por causa de um arredondamento com float, e desde então o time de dados pede que os cálculos de dinheiro sejam revisados com mais cuidado. Também tivemos um problema de performance numa Black Friday por causa de uma consulta N+1 no catálogo, mas isso já foi resolvido. O time de pagamentos está migrando de gateway, e o time de logística está integrando uma nova transportadora, então o momento é de bastante mudança.

O que eu preciso de você, na verdade, é o seguinte: aponte os 3 bugs mais graves da função abaixo e proponha a correção de cada um.

```python
def processar_pedidos(pedidos, desconto_padrao=[]):
    total = 0
    for i in range(1, len(pedidos)):
        p = pedidos[i]
        if p["status"] == "pago":
            total += p["valor"] * (1 - p.get("desconto", 0) / 100)
    media = total / len(pedidos)
    return {"total": total, "media": media}
```

Essa função é usada no painel do cliente para mostrar quanto ele já gastou e o valor médio dos pedidos pagos. O campo desconto é um percentual de 0 a 100 e nem todo pedido tem desconto. Quem escreveu essa função já saiu da empresa.

Algumas outras coisas que talvez sejam úteis: o painel do cliente foi redesenhado em 2023 pelo time de produto, com base em pesquisas com usuários que mostraram que as pessoas queriam ver o histórico de compras com mais facilidade. O front-end é em React com Next.js e consome uma API REST. Estamos avaliando migrar para GraphQL, mas ainda não decidimos. O time de dados também usa essa função em um job noturno que gera relatórios para o financeiro, e esse job roda às 3h da manhã num CronJob do Kubernetes.

Sobre o processo de revisão: normalmente cada PR precisa de duas aprovações, uma de alguém do squad e outra de alguém de fora. Gostamos de comentários construtivos, que expliquem o porquê e não apenas o quê. Se possível, sugira testes também, porque queremos aumentar a cobertura, que hoje está em torno de 58% no monólito e 81% nos microsserviços. Usamos pytest e o factory_boy para criar dados de teste. A meta da empresa para o ano que vem é chegar a 75% no monólito.

Sobre o formato da resposta, pode ser bem detalhado, gostamos de explicações completas. Mas ao mesmo tempo o pessoal do time não tem muito tempo para ler textos longos, então tente ser objetivo. Use markdown se achar melhor. Se quiser, pode comentar também sobre legibilidade, nomes de variáveis, performance, segurança e qualquer outra coisa que achar relevante, porque toda melhoria é bem-vinda.

Por fim, lembre que o time é formado por pessoas com níveis diferentes de experiência, desde estagiários até especialistas, então tente usar uma linguagem acessível, mas sem perder a precisão técnica. Nosso valor como time é "aprender juntos", então o tom deve ser de colaboração. Também estamos com uma iniciativa de documentação interna no Notion, então se a explicação puder ser reaproveitada lá, melhor ainda. Obrigado desde já pela ajuda, fico no aguardo!
