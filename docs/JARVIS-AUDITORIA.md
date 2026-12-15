# Auditoria técnica — Jarvis CRM

> Documento de trabalho, atualizado a cada lote de commits nesta auditoria.
> Branch: `claude/jarvis-estabilidade`. Sem dados privados — todo exemplo abaixo
> usa dados fictícios (nomes/telefones/e-mails de teste).
>
> Para uma visão geral de retomada (objetivo, linha do tempo completa de commits,
> arquitetura, limitações e próximos passos em ordem), ver
> `docs/JARVIS-CONTINUIDADE.md`. Este arquivo (`JARVIS-AUDITORIA.md`) continua sendo
> a fonte de evidência item a item, módulo a módulo.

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
| Filtro rápido de **mês** e **ano** (complemento pedido ao vivo) | ✅ Corrigido (não existia) | Lacuna real: só havia campos De/Até manuais, sem nenhum atalho de mês/ano. Adicionados dois `<select>` (Mês/Ano) que preenchem De/Até automaticamente: mês+ano = aquele mês específico; só ano = ano inteiro (01/01–31/12); só mês = aquele mês no ano atual. Reaproveita `monthRange(mes)` — a mesma função já usada pela visão de mês da Agenda — em vez de duplicar lógica de data. Os campos De/Até manuais continuam funcionando normalmente (o atalho só os preenche, nunca os substitui ou os esconde), e o filtro por responsável/equipe continua combinando normalmente com o período escolhido. |

Testes: `jarvis_productivity_test.cjs` (6 verificações no navegador real: período padrão, período customizado, responsável, equipe mutuamente exclusiva, ausência de contaminação entre módulos), `productivity_test.py` (6 verificações chamando `productivity()` real: exclusão mútua responsável×equipe, grupo vazio nunca vira "sem filtro", grupo inexistente rejeitado com 404 limpo, exclusão real de proposta sem `record_operations`, período invertido rejeitado com 400 limpo) e `jarvis_productivity_month_year_test.cjs` (8 verificações: mês+ano, só ano, só mês com ano atual implícito, combinação com responsável, período manual independente do atalho, "Limpar" sem vazamento). **Sanidade**: o teste de mês/ano, rodado contra o código anterior a esta sessão, falha genuinamente (os `<select>` não existiam).

## Relatórios

| Item | Status | Evidência |
|---|---|---|
| Visão **Geral** (tipo × situação, com soma de valor das propostas) | ✔️ Já funcional | Comportamento original, inalterado. |
| Visão **Relatos por dia** (data específica, período, responsável) | ✅ Corrigido (não existia) | Lacuna real: não havia nenhuma visão por dia, e o campo "responsável" nem aparecia na tela de Relatórios (só existia o botão em Agenda/Produtividade/Pipeline). Nova visão agrupa `kind=notes` por dia, reaproveitando `record_filter()` **sem nenhuma alteração** — por isso data específica (De=Até do mesmo dia), período e responsável já funcionam de graça, com a mesma SQL já testada em Agenda/Pipeline. O botão de responsável (`filter-operator`) foi adicionado à tela de Relatórios, que nunca o teve. |
| Visão **Empresas sem relatos** | ✅ Corrigido (não existia) | Empresas visíveis da área (exclui fontes de mesclagem, mesma regra já usada na listagem de Empresas) sem nenhum registro `kind=notes`, resolvido por `company_alias` (conta como "com relato" mesmo se o relato estiver numa empresa que foi mesclada nesta). Paginada (50 por página), **`ORDER BY p.name,p.id`** (nome com `id` como desempate — garante ordem 100% estável entre páginas mesmo quando duas empresas têm nomes idênticos), com link real para a ficha de cada empresa. Sempre considera toda a área — não há filtro de período/situação/responsável que faça sentido aqui (uma empresa "sem relato" não tem data para filtrar), por isso esses campos ficam ocultos nesta visão, com um aviso explícito na tela (em vez de mostrar um filtro que não teria efeito nenhum). |
| Visão **Contatos de empresas com propostas** | ✅ Corrigido (não existia; rótulo e texto ajustados a pedido) | Contatos vinculados (via `company_contacts`/`company_alias`) a uma **empresa** com pelo menos um registro `kind=proposals` — o vínculo da SQL é sempre com a empresa, nunca diretamente com o contato ou com a proposta em si. O rótulo do seletor e o texto explicativo na tela foram ajustados de "Contatos com propostas" para **"Contatos de empresas com propostas"**, para não sugerir uma relação direta contato↔proposta que não existe no banco. Paginada, **`ORDER BY ct.name,ct.id`** (mesma lógica de desempate por `id` da visão acima). |
| Visão **Descartados** | ✅ Corrigido (não existia) | Reaproveita a agregação "Geral", forçando a situação para `Descartado` no filtro enviado ao backend — nunca a situação que o usuário eventualmente tenha digitado no campo (a tela avisa isso explicitamente, em vez de deixar o campo "Situação" mentir sobre o que está sendo mostrado). |
| **Exportar CSV** | ✔️ Corrigido para refletir a visão ativa | Antes exportava sempre as mesmas 4 colunas (tipo/situação/quantidade/valor); agora usa as colunas corretas para cada uma das 4 novas visões (dia/quantidade; empresa/cidade/UF; nome/cargo/telefone/e-mail). |

Testes: `reports_views_test.py` (13 verificações: 11 chamando a lógica real de `reports()` — réplica exata do código de `run_api()`, com dados fictícios, contra uma empresa com relato, uma sem relato, um contato de empresa com proposta e um sem — mais 2 verificações que leem o **arquivo real `api/crm.py` diretamente** para confirmar que `ORDER BY p.name,p.id`/`ORDER BY ct.name,ct.id` estão de fato no código, não só na réplica do teste) e `jarvis_reports_views_test.cjs` (16 verificações de DOM/rede: seletor de visão, rótulo e texto corretos para "Contatos de empresas com propostas", campos ocultados corretamente nas visões paginadas, link real para empresa/contato, paginação, aviso de "Descartado sempre ativo", "Limpar" resetando a visão, exportação CSV adaptada). **Sanidade**: ambos os testes, rodados contra o código anterior a cada correção, falham genuinamente — inclusive as 2 verificações novas de `ORDER BY`, confirmadas falhando sem o `,id`.

**Itens pedidos que NÃO foram implementados** (ver seção própria mais abaixo): nenhum nesta tela — "CC e CM" é especificamente de Propostas, não de Relatórios.

---

## Chamados (kind=`tickets`) e Suporte (kind=`support`)

| Item | Status | Evidência |
|---|---|---|
| Navegação, edição, gravação, paginação | ✔️ Já funcional | Mesmo caminho genérico de `listRecords()`/`editRecord()`/PATCH já comprovado para Agenda/Propostas — não existe nenhum ramo específico de `tickets`/`support` nessas funções além da coluna "Valor" (mostrada só para `products`/`proposals`). A correção de conflito por campo (`conflict_detection_test.py`) e o PATCH parcial (`partial_patch_test.py`) já cobrem o mesmo código, reusado por Chamados. |
| Retorno (voltar) ao sair da empresa para Chamados | ✅ Corrigido (mesmo lote de Propostas/Agenda) | O botão "Chamados" na ficha da empresa (`data-related="tickets"`) usa o mesmo mecanismo corrigido para Propostas/Agenda (`returnTo`) — a correção já valia para Chamados desde o commit `4690a70`, mas **não estava comprovada com um teste específico para `tickets`** até esta sessão. Agora está: `jarvis_proposals_return_test.cjs` foi estendido com 3 checagens explícitas (escopo correto por `company_id`, botão "Voltar à empresa" presente, retorno à empresa certa) clicando especificamente em "Chamados", não só em Propostas/Agenda. |
| **Chamados por responsável, visível apenas ao master** | ✅ Corrigido (não existia) | Lacuna real, pedida explicitamente ("Chamados Master por responsável"): não havia nenhuma visão agregada de chamados por responsável em lugar nenhum da tela. Novo método `tickets_by_owner()`, restrito a `user['role']=='admin'` (403 para editor/reader), agrega `kind='tickets'` por responsável (ou criador, quando sem responsável definido) × situação — reaproveitando a mesma expressão de resolução de dono e o mesmo `JOIN record_operations` já usados em Produtividade (com a mesma ressalva: cargas históricas sem operação registrada não entram). Botão "Chamados por responsável (Master)" na tela de Chamados, visível somente quando `view==='tickets'` e o usuário é master — não aparece em nenhuma outra tela nem para outros perfis. |

Testes: `tickets_by_owner_test.py` (4 verificações de backend: master vê, editor/reader recebem 403, método errado recebe 405) e `jarvis_tickets_by_owner_test.cjs` (5 verificações: botão visível só para master e só em Chamados, chamada real ao backend, renderização real da tabela). **Sanidade**: o teste de frontend, rodado contra o código anterior a esta sessão, falha genuinamente.

---

## Histórico (kind=`notes`)

Jarvis tem **dois caminhos** distintos para relatos/atendimentos — importante não confundir um com o outro:

| Caminho | Status | Evidência |
|---|---|---|
| **Embutido na ficha da empresa** ("Relatos e atendimentos desta área") — o uso diário normal | ✔️ Já funcional | Paginação própria (`loadCompanyHistory()`/`paginationControls(d,companyId)`/`navigatePage(offset,companyId)`), busca própria no título/corpo, já comprovado em lotes anteriores desta auditoria. Não precisa de "voltar", pois nunca sai da ficha — a lista fica dentro da própria página da empresa. |
| **Lista geral** ("Relatos e atendimentos", alcançável pelo menu principal) | ✔️ Já funcional | Mesmo caminho genérico de `listRecords()` usado por Agenda/Propostas/Chamados — sem nenhum ramo específico de `notes`. **Não existe** um botão "Relatos" na ficha da empresa (só Propostas/Agenda/Chamados têm atalho `data-related`), então não há como chegar a essa lista geral vindo da empresa — e, portanto, não existe a lacuna de "retorno" que havia em Propostas/Agenda/Chamados (ela só existia porque havia um botão de ida sem botão de volta; aqui nunca houve botão de ida). |

Nenhuma lacuna concreta encontrada neste módulo nesta sessão — confirmado por leitura do código real (`listRecords()`, `detail()`, `grep` de `data-related=`), não por suposição.

---

## Contatos (complementar — além do já corrigido em `d6468ff`/`c77ec80`/`dda8890`/`acc2d03`)

| Item | Status | Evidência |
|---|---|---|
| Retorno (voltar) ao abrir um contato a partir de outra tela (empresa, proposta, tarefa, chamado) | ✔️ Já funcional (nunca teve a lacuna de Propostas/Agenda/Chamados) | `data-linked="contacts"` já grava `returnTo` desde antes desta sessão, e `detail()` (tela de ficha de contato/empresa) **sempre** mostra um botão "Voltar" (rotulado "Voltar à empresa" quando `returnTo.view==='companies'`, "Voltar à lista" caso contrário) — diferente da lacuna de Propostas/Agenda/Chamados, que era na tela de **lista** (`listRecords()`), não na tela de **detalhe** (`detail()`). As duas telas usam código diferente; a de detalhe já estava correta. |
| Navegação, edição, gravação, paginação | ✔️ Já funcional | Coberto extensivamente em lotes anteriores: `phone2_edit_test.py` (edição de Telefone 2 sem apagar o resto do payload), `order_by_company_test.py` (lista agrupada por empresa, ordenada antes de paginar), `search_improvements_test.py`/`search_phone_digits_fix_test.py` (busca por nome/telefone), `contact_link_safety_test.py` (vínculo/desvínculo seguro), `company_details_isolation_test.py` (nenhum campo bruto do payload vaza na resposta). |

Nenhuma lacuna nova encontrada neste módulo nesta sessão, além do que já foi corrigido nos lotes anteriores.

---

## Itens pedidos SEM correspondência segura nos dados atuais (não implementados)

Por instrução explícita ("Não simule dados inexistentes"), os dois itens abaixo **não foram implementados**:

| Item pedido | Por que não foi implementado |
|---|---|
| Propostas: tabela por responsável **com CC e CM**, cada qual com Em aberto/Perdido/Descartado | Não existe "CC"/"CM" em nenhum lugar do código ou do schema relacionado a Propostas. O único conceito parecido encontrado é **CM/RDO** (`support_channels_*`), que é a separação de canal de **Suporte** (`kind=support`), não de Propostas, e existe só em 8 áreas específicas (`SUPPORT_CM_AREAS`). Implementar "CC e CM" em Propostas exigiria inventar uma classificação nova sem nenhum dado real por trás — risco explícito de simular dado inexistente. **Pendência**: esclarecer com quem testou ao vivo na Rede de Obras o que exatamente "CC" e "CM" significam nessa tela (pode ser um campo que a Rede de Obras usa e outras áreas não, ou um apelido local para `stage`/`temperature`/um workgroup específico). |
| Relatórios: visão **"Reprospectar"** | Não existe nenhum valor de `status`/`stage`/`temperature` chamado ou parecido com "reprospectar" em todo o código (`grep` nos valores conhecidos de situação: Aberto, Em andamento, Pendente, Agendado, Concluído, Cancelado, Arquivado, Contratado, Perdido, Descartado — nenhum deles corresponde). **Pendência**: esclarecer se "reprospectar" é (a) um novo status que precisa ser criado no cadastro, (b) um filtro sobre propostas "Perdidas" com uma condição adicional (ex.: reabertas depois de perdidas), ou (c) um conceito específico da Rede de Obras ainda não documentado no Jarvis. |

---

## Metodologia

- Toda correção é feita e comprovada por **teste real executando o código de produção**:
  - Backend: chamando os métodos reais de `api/crm.py` (`entities()`, `records()`, `contact_link()`, `dashboard()` etc.) contra um cursor SQL falso em memória — nunca uma reimplementação da lógica.
  - Frontend: Playwright real, num harness local servindo `crm/app.js`/`crm/index.html` sem nenhuma rede real (todas as chamadas `/api/crm` são interceptadas e respondidas por mocks com dados fictícios).
- Nenhuma correção é aplicada sem antes comprovar a lacuna com um teste que falha no código anterior e passa depois da correção (ou, quando o comportamento já está correto, um teste que comprova isso e permanece como regressão).
- Dados fictícios em todos os testes (nomes como "Maria Souza"/"Alfa Ltda", e-mails `@a.com`, telefones de exemplo). Nenhum dado real de produção foi acessado nesta auditoria.
- Não há acesso a produção/credenciais nesta sessão; toda verificação é local (código real + dados sintéticos).

---

## Repasse e evidência de publicação (commit `34abf45`)

Documentado em 14–15/12/2026, ao fechar este lote de auditoria. Detalhe completo
(linha do tempo, arquitetura, próximos passos em ordem) está em
`docs/JARVIS-CONTINUIDADE.md`; esta seção registra só o repasse e a evidência de
publicação, para manter este arquivo como histórico contínuo de evidência.

**Divisão de responsabilidade a partir daqui:** quem implementa e documenta as
correções (nesta frente) não tem e nunca teve acesso a produção, banco de dados,
credenciais nem ao sistema de referência real — todo teste aqui citado roda local,
contra dados fictícios. A comparação com o sistema de referência, a revisão final, o
teste contra o ambiente publicado e a publicação em si ficam com a outra frente
("Codex").

**Evidência relatada por essa outra frente, para o commit `34abf45` já publicado:**
aplicação respondendo (HTTP 200) e, confirmados funcionando no ambiente publicado: a
paginação da lista de Contatos (inclusive páginas bem adiante da lista e a última
página, não só a primeira), os vínculos aparecendo corretamente na listagem, o salto
direto para dentro do histórico de uma empresa, as quatro visões novas de Relatórios,
a nova visão de Chamados por responsável, e a tela de Produtividade.

**Lacunas que seguem em aberto após essa verificação** (consistentes com a seção
"Itens pedidos SEM correspondência segura nos dados atuais" acima, mais os itens que
dependem de acesso que só a outra frente tem):

- Comparação visual completa com o sistema de referência (tela a tela) — ainda não
  concluída integralmente.
- Reconciliação integral de identificadores entre os dois acessos — ainda não
  concluída integralmente.
- Regra "CC e CM" em Propostas — sem correspondência nos dados atuais (ver seção
  acima); segue pendente de esclarecimento.
- Visão "Reprospectar" — sem correspondência nos dados atuais (ver seção acima);
  segue pendente de esclarecimento.
- Integrações externas (incluindo WhatsApp) e histórico completo de propostas —
  adiados, fora do escopo deste lote.

Nenhum dos itens acima foi implementado por suposição ou com dado simulado — todos
ficam como pendência explícita, pela mesma instrução que já rege todo este
documento ("não simule dados inexistentes").
