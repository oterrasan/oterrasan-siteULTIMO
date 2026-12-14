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

## Propostas, Produtividade, Relatórios, Chamados, Histórico, Contatos, Empresa (demais campos)

🔎 Em verificação nesta sessão — este documento será atualizado a cada lote com o resultado real de cada módulo (corrigido / já funcional / lacuna aberta).

---

## Metodologia

- Toda correção é feita e comprovada por **teste real executando o código de produção**:
  - Backend: chamando os métodos reais de `api/crm.py` (`entities()`, `records()`, `contact_link()`, `dashboard()` etc.) contra um cursor SQL falso em memória — nunca uma reimplementação da lógica.
  - Frontend: Playwright real, num harness local servindo `crm/app.js`/`crm/index.html` sem nenhuma rede real (todas as chamadas `/api/crm` são interceptadas e respondidas por mocks com dados fictícios).
- Nenhuma correção é aplicada sem antes comprovar a lacuna com um teste que falha no código anterior e passa depois da correção (ou, quando o comportamento já está correto, um teste que comprova isso e permanece como regressão).
- Dados fictícios em todos os testes (nomes como "Maria Souza"/"Alfa Ltda", e-mails `@a.com`, telefones de exemplo). Nenhum dado real de produção foi acessado nesta auditoria.
- Não há acesso a produção/credenciais nesta sessão; toda verificação é local (código real + dados sintéticos).
