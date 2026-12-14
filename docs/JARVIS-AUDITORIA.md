# Auditoria técnica — Jarvis CRM

> Documento de trabalho, atualizado a cada lote de commits nesta auditoria.
> Branch: `claude/jarvis-estabilidade`. Sem dados privados — todo exemplo abaixo
> usa dados fictícios (nomes/telefones/e-mails de teste).

Legenda de status:
- ✅ **Corrigido** — lacuna real comprovada e corrigida nesta auditoria, com teste.
- ✔️ **Já funcional** — comprovado com teste real nesta auditoria; nenhuma mudança de código.
- 🔎 **Em verificação** — auditoria desta sessão ainda não concluída.

---

## Agenda (kind=`tasks`)

| Item | Status | Evidência |
|---|---|---|
| Atalho **Atrasos**, limitado a 30 dias | ✅ Corrigido | Backend (`dashboard()`, contagem do cartão "Tarefas atrasadas") e os dois atalhos do frontend (toolbar da Agenda e "Ver lista" do Dashboard) nunca tinham limite inferior — mostravam/contavam atraso desde sempre. Corrigido para `from = hoje − 30 dias`. Testes: `agenda_late_30d_test.py` (chama `record_filter()`/`dashboard()` reais contra tarefas de 5/29/60 dias atrás — confirma que a de 60 dias é excluída) e `jarvis_agenda_late_30d_test.cjs` (clique real no botão, confere o `from` enviado). |
| Atalho **Hoje** | ✔️ Já funcional | `from=to=hoje`. Confirmado sem regressão pelo mesmo teste Playwright acima. |
| Atalho **Futuros** | ✔️ Já funcional | `from=amanhã`, sem limite superior (intencional — não há pedido de teto para futuros). Confirmado sem regressão. |
| **Definir período** (De/Até) | ✔️ Já funcional | Campos de data do formulário genérico de filtro (`recordFilterFields()`), reaproveitado por Agenda/Propostas/Produtividade/Pipeline. Testado ao vivo: digitar um período customizado e buscar envia exatamente o intervalo digitado. |
| Filtro por **responsável** | ✔️ Já funcional | Modal "Filtrar por responsável" (`filter-operator`), reaproveitado nas mesmas telas. Testado ao vivo: escolher um responsável e, em seguida, clicar em "Atrasos" **mantém** o responsável escolhido (o atalho não zera o filtro). |
| Edição/gravação de uma tarefa | ✔️ Já funcional | `editRecord()`/`form()` — ao salvar, fecha o modal e recarrega a lista **preservando** `recordFilters`/modo de agenda/offset (nenhum deles é resetado no caminho de salvar). |
| Mudança de situação (Concluir/Reabrir/Arquivar) | ✔️ Já funcional | Mesmo padrão acima — PATCH + `render()` preservando o filtro ativo. |
| Paginação | ✔️ Já funcional | Ver seção "Paginação e autocomplete" abaixo (lote anterior, `acc2d03`) — `navigatePage()`/formulário "Ir para página" só reatribuem `offset`. |
| Retorno (voltar) | ✔️ Já funcional | O detalhe de tarefa é um **modal** sobre a própria lista (nunca navega para outra página) — fechar o modal não perde filtro/posição porque a lista nunca foi substituída. |

---

## Empresa — ordem da ficha

| Item | Status | Evidência |
|---|---|---|
| Ordem: **ficha, endereço, dados cadastrais, relatos, contatos** | ✔️ Já funcional | `detail()` monta exatamente nessa ordem: "Ficha da empresa" → "Endereço" → "Dados cadastrais" (essas três num único bloco `profile`) → "Relatos e atendimentos desta área" (histórico) → "Contatos vinculados" (vínculos), inserido por último. Comprovado lendo os `<div class="section-title">` reais do DOM renderizado (`jarvis_company_order_test.cjs`), não por inspeção visual. |

---

## Busca, autocomplete, paginação e Telefone 2 (lotes anteriores, antes de `acc2d03`)

Já corrigidos/comprovados em lotes anteriores desta mesma auditoria, mantidos aqui por completude:

| Item | Status | Commit |
|---|---|---|
| Busca de contato por empresa vinculada (nome/razão social) | ✅ Corrigido | `d6468ff` |
| Busca por telefone com formatação diferente da digitada | ✅ Corrigido (com correção de falso positivo) | `d6468ff` → `c77ec80` |
| Edição de Telefone 2 sem apagar o restante do payload do contato | ✅ Corrigido (não existia) | `dda8890` |
| Autocomplete respeitando o filtro "Sem empresa vinculada" | ✅ Corrigido | `acc2d03` |
| Paginação (Próxima/Anterior/Ir para página) preservando o filtro ativo | ✔️ Já funcional | — (verificado em `acc2d03`) |

---

## Propostas (kind=`proposals`)

| Item | Status | Evidência |
|---|---|---|
| Retorno (voltar) ao sair da empresa para Propostas | ✅ Corrigido | Lacuna real: a partir da ficha de uma empresa, os botões "Propostas"/"Agenda"/"Chamados" (`data-related`) levavam a uma lista filtrada por `company_id`, mas **sem nenhum botão de volta** — se a empresa não tivesse nenhuma proposta (lista vazia), o usuário ficava sem nenhum caminho de volta dentro do app (esta SPA usa `history.replaceState`, então o botão "Voltar" do navegador não funciona como navegação interna). Corrigido: `data-related` agora grava o mesmo `returnTo` já usado entre empresa↔contato, e a lista de registros passa a mostrar "Voltar à empresa" quando há um `returnTo` ativo — reaproveitando a lógica de `data-action="back"` já existente, sem lógica nova de navegação. **Correção aplicada de uma vez para Propostas, Agenda e Chamados**, pois os três saem do mesmo botão/handler. Testes: `jarvis_proposals_return_test.cjs` — confirmado que (a) navegação simples pelo menu nunca mostra o botão por engano, (b) a lista some corretamente filtrada por `company_id`, (c) o botão aparece mesmo com a lista vazia e leva de volta à empresa certa, (d) o mesmo vale para Agenda. **Sanidade**: o mesmo teste, rodado contra o código anterior à correção, falha exatamente no ponto esperado (timeout esperando o botão que não existia) — confirma que a lacuna era real, não suposição. |
| Edição/gravação de uma proposta (`stage`/`temperature`/`probability`/`valor`/produto) | ✔️ Já funcional | Caminho genérico de `editRecord()`/`form()`, com detecção de conflito por campo (inclusive numéricos via `Decimal`, já coberto por `conflict_detection_test.py` de lotes anteriores). Produto/responsável/contato carregados via `loadOperationOptions()`/`loadContactOptions()`, pré-selecionando o valor atual ao editar. |
| Paginação | ✔️ Já funcional | Mesmo mecanismo genérico (`navigatePage()`) já comprovado para Agenda/Contatos — só reatribui `offset`, nunca reseta filtro. |
| Drill-down do Funil comercial (Pipeline → Propostas por classificação) | ✔️ Já funcional | `data-pipeline-row` monta `recordFilters` (status/stage/temperatura) e troca `view='proposals'`; ao navegar pelo menu para Propostas depois, o filtro é corretamente descartado (`data-view` sempre zera `recordFilters`). |

## Produtividade

| Item | Status | Evidência |
|---|---|---|
| Acesso direto pelo menu | ✔️ Já funcional | Sem botão "relacionado" vindo da empresa (não existe esse caminho para Produtividade) — sempre alcançável pelo menu, nunca precisa de "voltar". |
| **Definir período** (De/Até) | ✔️ Já funcional | Backend calcula um período padrão (1º dia do mês até hoje) quando não informado; período customizado é enviado exatamente como digitado. |
| Filtro por **responsável** e por **equipe/grupo**, mutuamente exclusivos | ✔️ Já funcional | Escolher um responsável zera o grupo escolhido e vice-versa — testado nos dois sentidos, inclusive grupo sem nenhum membro (nunca vira "sem filtro" por engano, o que vazaria dados de todo mundo). |
| Sem contaminação de filtro ao trocar de módulo e voltar | ✔️ Já funcional | Ir para outro módulo e voltar para Produtividade pelo menu sempre reseta o filtro (nenhum resíduo de responsável/equipe anterior). |
| Cargas históricas (importação) não aparecem nas tabelas de produtividade | ✔️ Já funcional (comportamento intencional, já avisado na tela) | Proposta/atendimento sem registro de operação (`record_operations`) — típico de importação legada — fica fora das 3 tabelas por `JOIN` interno; a própria tela já avisa isso ao usuário. Comprovado com teste real: uma proposta com operação é contada, uma proposta legada sem operação não aparece nas somas. |

Testes: `jarvis_productivity_test.cjs` (6 verificações no navegador real: período padrão, período customizado, responsável, equipe mutuamente exclusiva, ausência de contaminação entre módulos) e `productivity_test.py` (6 verificações chamando `productivity()` real: exclusão mútua responsável×equipe, grupo vazio nunca vira "sem filtro", grupo inexistente rejeitado com 404 limpo, exclusão real de proposta sem `record_operations`, período invertido rejeitado com 400 limpo). Nenhuma mudança de código foi necessária neste módulo.

## Relatórios, Chamados, Histórico, Contatos, Empresa (demais campos)

🔎 Em verificação nesta sessão — este documento será atualizado a cada lote com o resultado real de cada módulo (corrigido / já funcional / lacuna aberta).

---

## Metodologia

- Toda correção é feita e comprovada por **teste real executando o código de produção**:
  - Backend: chamando os métodos reais de `api/crm.py` (`entities()`, `records()`, `contact_link()`, `dashboard()` etc.) contra um cursor SQL falso em memória — nunca uma reimplementação da lógica.
  - Frontend: Playwright real, num harness local servindo `crm/app.js`/`crm/index.html` sem nenhuma rede real (todas as chamadas `/api/crm` são interceptadas e respondidas por mocks com dados fictícios).
- Nenhuma correção é aplicada sem antes comprovar a lacuna com um teste que falha no código anterior e passa depois da correção (ou, quando o comportamento já está correto, um teste que comprova isso e permanece como regressão).
- Dados fictícios em todos os testes (nomes como "Maria Souza"/"Alfa Ltda", e-mails `@a.com`, telefones de exemplo). Nenhum dado real de produção foi acessado nesta auditoria.
- Não há acesso a produção/credenciais nesta sessão; toda verificação é local (código real + dados sintéticos).
