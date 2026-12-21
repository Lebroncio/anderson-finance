# Anderson Finance

Controle financeiro pessoal: você registra receitas, despesas e investimentos e vê o mês num dashboard com gráficos. No plano premium, ganha um relatório com dicas gerado por IA (ChatGPT).

Fiz o projeto acompanhando o **Finance.ai** do Full Stack Club e depois revisei o código com foco em segurança. A auditoria encontrou 6 falhas no código do curso e corrigi todas. Também atualizei as bibliotecas, que tinham falhas críticas conhecidas. Cada correção tem um teste de ataque que prova o antes e o depois.

🌐 **Teste agora:** https://anderson-finance-lake.vercel.app (crie uma conta com e-mail ou Google; no celular, use "Instalar app" no Chrome)

![Dashboard](docs/02-dashboard.png)

## Funcionalidades

- Login com Clerk (e-mail, Google etc.)
- Cadastro, edição e exclusão de transações (despesa, depósito, investimento), com categoria e forma de pagamento
- Dashboard do mês: saldo, totais, gráfico por tipo, gastos por categoria e últimas transações
- Plano grátis com até 10 transações por mês; plano premium com transações ilimitadas e relatório de IA
- Assinatura pelo Stripe (modo teste), com webhook que libera o plano
- Layout adaptado para celular (o do curso era só para computador) e instalável como app

## Tecnologias

Next.js 15 (App Router, Server Actions) · React 19 · TypeScript · Prisma + PostgreSQL · Clerk · Stripe · OpenAI · Tailwind CSS + shadcn/ui · Zod · Recharts

## Auditoria de segurança

Testei o código do curso como um atacante faria: chamei as server actions direto, sem passar pela tela, com o cookie de outro usuário, campos a mais e valores fora do esperado. O script está em [`tests/ataques.py`](tests/ataques.py). Os resultados completos estão em [`tests/resultado-antes.txt`](tests/resultado-antes.txt) e [`tests/resultado-depois.txt`](tests/resultado-depois.txt).

| # | Ataque | Código do curso | Depois da correção | Como corrigi |
|---|--------|-----------------|--------------------|--------------|
| 1 | Apagar a transação de outra pessoa, sem nem estar logado | **Vulnerável** | Bloqueado | A action exige login e apaga com `where { id, userId }` |
| 2 | Editar a transação de outra pessoa pelo id (ela passava a ser do atacante) | **Vulnerável** | Bloqueado | Atualização só com `where { id, userId }`; id inexistente vira erro |
| 3 | Passar do limite de 10 transações do plano grátis chamando a action direto | **Vulnerável** | Bloqueado | O limite é conferido no servidor, não só no botão |
| 4 | Mandar campos extras (`createdAt` no passado) para escapar da contagem do mês | **Vulnerável** | Bloqueado | Zod com `.strict()`, e o banco só recebe os dados validados |
| 5 | Relatório de IA levando transações **de todos os usuários** para a OpenAI | **Vulnerável** | Bloqueado | Consulta filtrada pelo usuário logado |
| 6 | Gerar relatório de IA sem plano premium | Bloqueado | Bloqueado | (já estava certo) |
| 7 | Webhook do Stripe com assinatura falsa liberando premium | Bloqueado (mas o servidor quebrava com erro 500) | Bloqueado com 400 | Erro de assinatura tratado; 503 se o Stripe não estiver configurado |
| 8 | Valor gigante que estoura o `Decimal(10,2)` do banco | **Vulnerável** (erro do banco) | Bloqueado | Limites de valor, nome e data na validação |

Também corrigi:

- **Bibliotecas desatualizadas:** o curso usa Next.js 14.2.15, que tem falhas críticas e altas publicadas (execução remota de código no otimizador de imagens, SSRF, negação de serviço em Server Actions). Atualizei para Next.js 15.5.31, React 19 e Clerk 6, e rodei `npm audit fix`. Ficaram 0 críticas. As altas restantes estão em ferramentas de build (Prisma CLI, postcss) ou no Zod com listas enormes, que o app não usa.
- **Cabeçalhos de segurança:** X-Frame-Options, nosniff, HSTS, Referrer-Policy e Permissions-Policy, e o `X-Powered-By` foi removido.
- **Plano lido no servidor:** a tela de assinatura passou a receber o plano do servidor em vez de confiar no navegador.

### Bugs de funcionamento encontrados no caminho

- O dashboard e o relatório tinham o **ano fixo em 2024**: em qualquer outro ano a tela ficava vazia.
- O fim do mês era sempre o **dia 31**, o que gera data inválida em abril, junho, setembro e novembro.
- **Editar transação não funcionava**: a data chegava como texto no formulário ("Expected date, received string").
- Meses do filtro em inglês e um placeholder sobrando ("Select a verified email...").

## Testes

| Teste | O que faz |
|-------|-----------|
| `tests/ataques.py` | Os 8 ataques da tabela acima; imprime VULNERÁVEL ou BLOQUEADO |
| `tests/e2e_telas.py` | Playwright: login, dashboard, relatório de IA, criar, editar e apagar transação pela tela, assinatura; salva os prints em `docs/` |
| `tests/fake_openai.py` | Servidor falso da OpenAI que grava o prompt recebido, usado no ataque 5 |

**Modo de teste do login.** O ambiente onde testei não alcança os servidores do Clerk. Por isso, os testes usam `tests/clerk-mock/`, que troca o Clerk por um login falso baseado num cookie. Ele só entra no build com `CLERK_MOCK=1`, e o `next.config.mjs` recusa essa variável em deploy (Vercel). Em produção, o app usa o Clerk de verdade.

```bash
# banco local e build de teste
CLERK_MOCK=1 npx next build
python3 tests/fake_openai.py 4010 &
CLERK_MOCK=1 OPENAI_API_KEY=sk-teste OPENAI_BASE_URL=http://127.0.0.1:4010/v1 \
  STRIPE_SECRET_KEY=sk_test_local STRIPE_WEBHOOK_SECRET=whsec_teste_local \
  npx next start -p 3002 > /tmp/finance.log &
python3 tests/ataques.py
python3 tests/e2e_telas.py
```

## Como rodar

1. `npm install`
2. Copie `.env.example` para `.env` e preencha o banco e as chaves do Clerk. OpenAI e Stripe são opcionais: sem a chave da OpenAI, o relatório mostra um texto de exemplo.
3. `npx prisma migrate deploy`
4. `npm run dev` e abra http://localhost:3000

## Telas

| Login | Nova transação |
|-------|----------------|
| ![Login](docs/01-login.png) | ![Nova transação](docs/04-nova-transacao.png) |

| Transações | Relatório de IA |
|------------|-----------------|
| ![Transações](docs/05-transacoes.png) | ![Relatório IA](docs/03-relatorio-ia.png) |

| Assinatura |
|------------|
| ![Assinatura](docs/06-assinatura.png) |

## Créditos

Projeto base: **Finance.ai**, dos Projetos na Prática do [Full Stack Club](https://www.fullstackclub.com.br/), com Felipe Rocha. Os commits "Aula N" trazem o código das aulas. A adaptação, a auditoria de segurança, as correções e os testes são meus.

Anderson Nunes Fernandes · [github.com/Lebroncio](https://github.com/Lebroncio)
