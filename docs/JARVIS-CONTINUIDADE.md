# Continuidade — Jarvis CRM

> Documento de retomada. Objetivo: permitir que qualquer pessoa (ou outra sessão de
> IA) continue este trabalho **sem depender desta conversa**, usando só este arquivo,
> `docs/JARVIS-AUDITORIA.md` e o histórico do Git.
>
> Repositório **público**: este arquivo não contém nomes pessoais, volumes de dados,
> credenciais, detalhes de acesso nem qualquer informação sensível. Toda referência a
> dado de teste é fictícia (nomes, e-mails e telefones de exemplo usados nos testes).
>
> Escopo: **somente** `api/crm.py` + `crm/` (a aplicação Jarvis) e os documentos em
> `docs/`. Nenhum outro arquivo do repositório (site institucional, `api/group-news.js`,
> `api/inteligencia.js`, `api/market.js`, `crm-v2/`) foi tocado neste trabalho.
>
> Branch de trabalho: `claude/jarvis-estabilidade`. **Nunca** `main`, nunca produção,
> nunca banco de dados, nunca credenciais, nunca outro projeto.
>
> **Este documento e a atualização correspondente em `docs/JARVIS-AUDITORIA.md` foram
> commitados em `db5ff90`** (logo após `34abf45`, o último commit de código desta
> rodada) — sem nenhuma mudança de código, só os dois arquivos `.md`. Confirmado
> enviado à branch remota `claude/jarvis-estabilidade` no mesmo hash. Se uma sessão
> futura não tiver mais o histórico desta conversa, `git log --oneline` a partir de
> `db5ff90` já traz tudo o que havia a registrar até aqui — este documento é o
> substituto completo da conversa que o gerou, não um resumo parcial dela.

---

## 1. Objetivo

Estabilizar o Jarvis CRM (aplicação interna do Grupo Terrasan) corrigindo lacunas reais
de navegação, edição, gravação, paginação e retorno nos módulos Agenda, Propostas,
Produtividade, Relatórios, Chamados, Histórico, Contatos e na ficha de Empresa —
**sem** tocar em `main`, produção, banco de dados, credenciais, schema ou outros
projetos do mesmo repositório. Toda correção deve ter prova real (código executado
contra dados fictícios), nunca suposição, e nenhum dado/comportamento inexistente deve
ser simulado.

A referência de comportamento esperado é um sistema anterior, aqui chamado apenas de
**"o sistema de referência"** (mencionado nos commits como "Merlin") — o Jarvis está
sendo construído para aproximar (não substituir cegamente) esse comportamento conhecido
pelo time, usando somente os dados e campos que **realmente existem** no banco atual do
Jarvis.

---

## 2. Como retomar este trabalho (resumo rápido)

1. Leia este documento inteiro primeiro (visão geral + estado atual).
2. Leia `docs/JARVIS-AUDITORIA.md` para a evidência item a item (tabelas com teste citado
   para cada correção).
3. Rode `git log --oneline --reverse` na branch `claude/jarvis-estabilidade` para ver a
   ordem real dos commits (seção 4 abaixo já traz essa lista).
4. Siga a seção 13 (**Próximos passos, em ordem**) — ela já está priorizada.
5. Qualquer mudança de código continua exigindo: teste real antes/depois (seção 9),
   nunca tocar `main`/produção/banco/credenciais, e nunca simular dado inexistente
   (seção 11 lista exatamente o que está nessa situação hoje).

---

## 3. Decisões tomadas e por quê

| Decisão | Por quê |
|---|---|
| Todas as correções em commits pequenos e isolados, com teste citado na mensagem | Facilita reverter uma correção pontual sem afetar as demais (ver seção 15). |
| Nenhum teste automatizado é commitado no repositório | Os testes (Python/Playwright) vivem fora do repositório, em ambiente de trabalho temporário de cada sessão, e são descritos pelo nome/arquivo nas mensagens de commit e em `docs/JARVIS-AUDITORIA.md`. Isso evita que massa de teste/scripts de verificação, escritos para um ambiente efêmero, poluam o histórico do produto. **Consequência prática**: quem retomar precisa reescrever os testes citados (os nomes e o que cada um comprova estão documentados) se quiser reexecutá-los localmente — eles não estão disponíveis prontos neste repositório. |
| Nenhuma correção aplicada sem antes comprovar a lacuna (teste que falha no código anterior e passa depois) | Instrução explícita do dono do projeto: "não alegue paridade sem prova". Evita reportar como corrigido algo que já funcionava, ou deixar de notar uma regressão. |
| Itens sem correspondência segura nos dados atuais **não foram implementados** (ver seção 11) | Instrução explícita: "não simule dados inexistentes". Prefere deixar pendência documentada e pedir esclarecimento a inventar um campo, status ou regra que não existe no banco/código real. |
| Divisão de responsabilidade entre quem implementa/documenta e quem compara com o sistema de referência/testa/publica (seção 12) | Quem implementa (Claude, nesta frente) não tem acesso a produção/banco/credenciais; a comparação com o sistema de referência, a revisão final, o teste contra o ambiente publicado e a própria publicação ficam com outra frente (Codex). |

---

## 4. Linha do tempo (commits), branch `claude/jarvis-estabilidade`

Lista completa, em ordem cronológica real (mais antigo → mais recente). Datas no
fuso do commit, sem nenhuma informação de volume/acesso. Mensagens resumidas em
português quando o commit original estava em inglês.

| # | Commit | Resumo |
|---|---|---|
| 1 | `a61eaba` | Integração inicial — ordem da ficha de empresa (cadastro, histórico, contatos vinculados). |
| 2 | `0e7b487` | Visão de mês na Agenda; filtro de equipe em Produtividade; texto de ajuda por perfil. |
| 3 | `636bc4e` | Integração: calendário, relatório por equipe, ficha de empresa, validação de situação, informação de portal auditada. |
| 4 | `b0b149b` | Painel administrativo restrito ao master, dentro de Configurações. |
| 5 | `3ff3132` | Integração: dashboard do master, anexos de CRM por escopo, gestão de pedidos de privacidade. |
| 6 | `b32f567` | Revisão paginada de duplicidades por CNPJ (master). |
| 7 | `5582539` | Lembretes de agenda do próprio usuário no Dashboard. |
| 8 | `99d6878` | Integração: revisão de duplicidade validada, sugestões de vínculo de empresa, lembretes pessoais de agenda. *(ponto em que a branch diverge de `main`.)* |
| 9 | `4f8c6c6` | Impede sobrescrita silenciosa em PATCH de registros e cadastros (detecção de conflito, 1ª versão). |
| 10 | `c06246e` | Corrige PATCH parcial de verdade (nome, operação, prazo legado, trava). |
| 11 | `4b864da` | Restaura a ficha ao voltar de um contato vinculado; limpa estado ao trocar de área. |
| 12 | `c86d322` | Restaura posição de rolagem ao voltar (ficha e lista), com guarda contra resposta tardia; corrige falso 404 em pedidos de privacidade. |
| 13 | `7e5cdcb` | Edição envia só os campos alterados (entidades e registros, inclusive campos parciais de operação). |
| 14 | `cff4949` | Detecção de conflito por campo em empresa, contato, registro e situação rápida. |
| 15 | `3c91efe` | Lista de Contatos agrupada por empresa (fiel ao sistema de referência) + segundo telefone + ficha de empresa aproximada. |
| 16 | `1b838c2` | Ordena a lista de Contatos por empresa principal antes de paginar. |
| 17 | `b4beaf4` | Junção com empresa principal só na lista geral de Contatos, nunca em busca/sugestão. |
| 18 | `46f7c9a` | Uma única nova tentativa na conexão fria com o banco, antes de qualquer consulta. |
| 19 | `d9126d8` | Ficha da empresa mostra LinkedIn/Contato Comercial/Validação/Validado por quando preenchidos. |
| 20 | `c01830a` | Reforça validação de URL de LinkedIn (host, credenciais embutidas, barras invertidas, caracteres de controle, porta). |
| 21 | `d8b418c` | Separa Suporte em canais CM e RDO (8 áreas com canal CM; 3 dessas 8 também têm RDO). |
| 22 | `d6468ff` | Busca de contatos passa a casar empresa vinculada e telefone com formatação diferente da digitada. |
| 23 | `c77ec80` | Corrige falso positivo introduzido em `d6468ff`: só normaliza telefone quando o termo buscado é exclusivamente numérico/telefônico. |
| 24 | `dda8890` | Edição do segundo telefone do contato sem apagar as demais chaves do cadastro comprimido. |
| 25 | `acc2d03` | Autocomplete de contatos passa a respeitar o filtro "Sem empresa vinculada" (antes só a lista principal respeitava). |
| 26 | `acfd484` | Agenda: atalho "Atrasos" passa a ter limite de 30 dias (contagem do dashboard e os dois atalhos), como no sistema de referência. |
| 27 | `4690a70` | Propostas/Agenda/Chamados: corrige retorno sem caminho de volta ao sair da ficha de uma empresa (lista vazia ficava sem botão de voltar). |
| 28 | `ec22ca1` | Documentação: comprova que Produtividade já funcionava (período, responsável/equipe, sem contaminação entre telas). |
| 29 | `c9af53d` | Corrige estouro de data (ano 1) no cálculo de "Atrasos" com uma função de subtração de data protegida contra esse limite. |
| 30 | `7a95058` | Relatórios: 4 novas visões, todas com correspondência real nos dados (sem simular nada). |
| 31 | `74bf047` | Relatórios: seletor de visão, paginação e exportação CSV adaptados às 4 novas visões. |
| 32 | `66571a8` | Produtividade: filtro rápido de mês e ano, ao lado do filtro por responsável já existente. |
| 33 | `7e8e25c` | Chamados: nova visão "por responsável", visível apenas para o perfil master. |
| 34 | `1ec1a19` | Documentação: fecha a auditoria dos módulos Relatórios, Chamados, Histórico, Contatos, e lista os itens sem correspondência segura nos dados. |
| 35 | `34abf45` | Relatórios: ajusta o rótulo de uma das visões (o vínculo da consulta é com a empresa, não diretamente com a proposta) e garante ordenação estável (nome + identificador) na paginação das duas visões novas que são paginadas. |

> Ponto de partida combinado para o trabalho seguinte: **`34abf45`** — é o commit
> publicado e verificado, descrito na seção 10.

Branches paralelas vistas no repositório no momento desta atualização, fora do escopo
deste documento (não foram tocadas nem avaliadas aqui): `claude/jarvis-admin`,
`claude/jarvis-agenda-equipe-perfis`, `claude/jarvis-operacao`.

---

## 5. Arquitetura e arquivos

A aplicação Jarvis é composta por **dois arquivos principais**, cada um concentrando
toda a sua camada:

| Arquivo | Papel |
|---|---|
| `api/crm.py` | Backend. Uma única classe `handler` (servidor HTTP Python, função serverless), com um método `run_api()` que despacha por `action` (string da query string). Algumas ações têm método próprio (`entities()`, `records()`, `productivity()`, `tickets_by_owner()`, `contact_link()`, `merge_companies()`, `documents()`, `privacy()`, `groups()`, `users()`...); outras (`dashboard`, `reports`, `pipeline`, `login`, `logout`, `session`) ficam **embutidas diretamente** dentro de `run_api()`, sem método próprio. |
| `crm/app.js` | Frontend. Aplicação de página única (SPA) sem framework, em JavaScript puro, renderizando HTML via *template strings* direto no DOM (`$('#content').innerHTML = ...`). Toda navegação interna usa `history.replaceState` — **não existe navegação real de histórico do navegador dentro do app**; o botão "Voltar" do navegador não desfaz uma troca de tela interna. |
| `crm/index.html` | Casca HTML mínima que carrega `crm/app.js` como módulo. |
| `crm/styles.css` | Estilo visual, sem lógica. |
| `crm-v2/` | Variante/protótipo mais antigo, **não tocado** neste trabalho — não faz parte do escopo de nenhuma correção aqui descrita. |
| `jarvis.html` (raiz do repositório) | Página de marketing institucional sobre o Jarvis, **fora do escopo** — não é a aplicação em si, é a página pública que apresenta o produto. |
| `docs/JARVIS-AUDITORIA.md` | Evidência item a item (tabela por módulo, teste citado, status). |
| `docs/JARVIS-CONTINUIDADE.md` | Este arquivo. |
| `vercel.json` | Configuração de publicação: `api/crm.py` é publicado como função serverless (tempo máximo de execução de 30s); `crm/` é servido como arquivos estáticos, com cabeçalhos que impedem indexação por buscadores e restringem *framing*/CSP na rota `/crm/*`. |

**Padrões internos importantes para quem for mexer no backend:**

- Todo texto vindo de formulário passa por `clean()` (normaliza e limita tamanho).
- Datas usam sempre o formato `AAAA-MM-DD`; `iso_date()` valida o formato.
- Campos extras de cadastro (os que vieram da importação original e não têm coluna
  própria) ficam dentro de um campo comprimido (`payload`), acessado só por
  `pack()`/`unpack()` — **nunca** devolvido inteiro numa resposta de API; sempre
  extraído campo a campo (ex.: o segundo telefone do contato).
- Paginação genérica: `pagination(query)` lê um deslocamento (`offset`) bruto da
  query string; `page_window(query, total, limite)` é o ponto de entrada normal —
  ele mesmo chama `pagination()` quando não recebe um número de página explícito, e
  sempre limita o deslocamento à última página válida. **Não chamar as duas em
  sequência manualmente** — isso já é feito dentro de `page_window()`.
- Filtro genérico de registros: `record_filter(base, query, kind=None)` monta a
  cláusula `WHERE` e os parâmetros para consultas contra a tabela de registros
  (`records`). Ela usa **nomes de coluna sem prefixo** (`base=%s`, `kind=%s`, etc.) e
  referencia o nome literal da tabela (`records`) dentro das subconsultas `EXISTS` —
  por isso só pode ser reutilizada com segurança numa consulta cujo `FROM` seja
  exatamente `FROM records`, sem apelido (*alias*) e sem outra tabela unida que
  também tenha coluna `base` (a tabela de operações, por exemplo, também tem `base`).
  Qualquer nova consulta que precise do mesmo filtro deve seguir esse mesmo padrão
  (sem apelido na tabela principal) ou montar a cláusula manualmente com nomes
  totalmente qualificados — como já faz o método de produtividade.
- "Dono" de um registro (quem aparece como responsável): sempre resolvido como
  `COALESCE(responsável definido na operação, quem criou o registro)` — a mesma
  expressão é reaproveitada em produtividade e na nova visão de chamados por
  responsável; nunca foi duplicada com lógica diferente.

---

## 6. Áreas e bases compartilhadas

O Jarvis organiza o acesso em **áreas operacionais**. Cada área tem um rótulo visível
e resolve para uma **base de origem** (onde ficam empresas e contatos de fato
armazenados). Hoje existem 8 áreas, divididas em dois grupos que **compartilham** o
cadastro de empresas/contatos dentro do próprio grupo:

- **3 áreas** resolvem para a base de origem "fornecedores" (empresas/contatos
  compartilhados entre essas 3).
- **5 áreas** (as áreas ligadas a obras/construção) resolvem para a base de origem
  "construtoras" (empresas/contatos compartilhados entre essas 5).

**O que é compartilhado entre as áreas do mesmo grupo, e o que não é:**

| Compartilhado entre as áreas do grupo | Separado por área individual |
|---|---|
| Cadastro de empresas e de contatos | Responsável/dono de cada empresa dentro daquela área específica |
| Vínculos entre empresa e contato | Registros de atividade: tarefas, relatos/atendimentos, propostas, chamados, produtos, oportunidades, concorrentes |
| Mesclagem de empresas duplicadas (uma vez mesclada, vale para todas as áreas do grupo) | Canal de Suporte disponível (CM; e RDO só nas 3 áreas do grupo "fornecedores") |

Ou seja: duas áreas do mesmo grupo podem ver a **mesma** empresa e os **mesmos**
contatos, mas cada uma tem sua própria agenda, suas próprias propostas, seus próprios
chamados e relatos para aquela empresa — o histórico de uma área nunca aparece
misturado no histórico de outra, mesmo quando a empresa é a mesma.

Isso já foi verificado com teste real (ver `docs/JARVIS-AUDITORIA.md`, módulo
Histórico): um relato registrado numa área nunca aparece no histórico de outra área
que compartilha a mesma empresa.

---

## 7. Fluxos e estado atual por módulo

Resumo por módulo — a evidência detalhada de cada linha está em
`docs/JARVIS-AUDITORIA.md`. Legenda: **✅ corrigido nesta frente** (lacuna real
encontrada e corrigida, com teste citado) · **✔️ já funcional** (comprovado, sem
necessidade de mudança) · **🟡 pendente** (sem correspondência segura nos dados
atuais — ver seção 11) · **⏸️ adiado** (fora do escopo combinado por ora).

| Módulo | Navegação | Edição/gravação | Paginação | Retorno | Observações |
|---|---|---|---|---|---|
| **Agenda** (tarefas) | ✔️ | ✔️ | ✔️ | ✔️ | Atalho "Atrasos" agora limitado a 30 dias (✅); "Hoje"/"Futuros"/período manual/responsável já funcionavam. |
| **Empresa** (ficha) | ✔️ | ✔️ | ✔️ | ✔️ | Ordem da ficha confirmada: cadastro, endereço, dados cadastrais, histórico, contatos vinculados. |
| **Propostas** | ✔️ | ✔️ | ✔️ | ✅ | Retorno à empresa corrigido (lista vazia não deixava mais caminho de volta). |
| **Produtividade** | ✔️ | n/a (tela só de leitura) | n/a | ✔️ | Filtro rápido de mês/ano adicionado (✅); período manual, responsável/equipe e isolamento entre telas já funcionavam. |
| **Relatórios** | ✔️ | n/a (tela só de leitura) | ✅ nas 2 visões paginadas | n/a | 4 visões novas adicionadas (relatos por dia, empresas sem relato, contatos de empresas com proposta, descartados); rótulo ajustado; ordenação estável garantida (nome + identificador). |
| **Chamados** | ✔️ | ✔️ | ✔️ | ✅ | Retorno corrigido junto com Propostas/Agenda; nova visão "por responsável" (só master) adicionada. |
| **Suporte** | ✔️ | ✔️ | ✔️ | ✔️ | Canal CM/RDO separado por área; mesmo caminho genérico de registros, sem ramo próprio além do canal. |
| **Histórico** (relatos) | ✔️ | ✔️ | ✔️ | ✔️/n/a | Dois caminhos distintos (dentro da ficha da empresa, e lista geral pelo menu) — nenhuma lacuna encontrada em nenhum dos dois. |
| **Contatos** | ✔️ | ✔️ | ✔️ | ✔️ | Já corrigido em lotes anteriores (busca, segundo telefone, autocomplete); retorno nunca teve a lacuna que havia em Propostas/Agenda/Chamados. |
| **"CC e CM" em Propostas** | 🟡 | — | — | — | Sem correspondência no código/schema atual. Ver seção 11. |
| **"Reprospectar"** | 🟡 | — | — | — | Sem correspondência em nenhum status/situação existente. Ver seção 11. |
| **Comparação visual completa com o sistema de referência** | 🟡 | — | — | — | Ainda não concluída integralmente (ver seção 10/11). |
| **Reconciliação integral de identificadores entre os dois acessos** | 🟡 | — | — | — | Ainda não concluída integralmente (ver seção 10/11). |
| **Integrações externas / WhatsApp** | ⏸️ | — | — | — | Adiado — fora do escopo combinado até aqui. |
| **Histórico completo de propostas** | ⏸️ | — | — | — | Adiado — fora do escopo combinado até aqui. |

---

## 8. Critérios de aceite

Uma correção só é considerada concluída quando **todos** os itens abaixo são
verdadeiros:

1. A lacuna foi confirmada lendo o código real (nunca por suposição sobre o que "deveria"
   acontecer).
2. Existe um teste que **falha genuinamente** contra o código anterior à correção
   (prova de que a lacuna era real) e **passa** depois da correção.
3. O teste exercita o **código real de produção** (métodos reais do backend contra um
   banco simulado em memória; JavaScript real do frontend num navegador automatizado
   real) — nunca uma reimplementação paralela da lógica só para o teste passar.
4. Nenhum dado real, credencial, acesso de produção ou alteração de schema foi usado
   ou necessário para a correção.
5. Nenhum campo, status, regra de negócio ou integração foi inventado sem
   correspondência confirmada no código/dados atuais — se não houver essa
   correspondência, o item fica documentado como pendente (seção 11), não
   implementado por suposição.
6. A correção é isolada num commit próprio, com a mensagem citando o(s) teste(s) que
   comprovam a mudança.
7. Depois de publicado (pela frente responsável pela publicação), o comportamento é
   reconfirmado no ambiente real publicado — não só no ambiente local de
   desenvolvimento (ver seção 9 e seção 10).

---

## 9. Testes reais versus sintéticos

Duas camadas de verificação são usadas neste trabalho, nenhuma delas "sintética" no
sentido de reimplementar a lógica — a diferença é o **ambiente**, não a autenticidade
do código exercitado:

| Camada | Quem faz | Ambiente | O que prova |
|---|---|---|---|
| **Testes locais, código real + dados fictícios** | Quem implementa a correção | Local, sem rede real: backend testado chamando os métodos reais de `api/crm.py` contra um cursor de banco simulado em memória (dados fictícios, nunca reais); frontend testado com um navegador automatizado real, servindo o `crm/app.js` real, interceptando as chamadas de API e respondendo com dados fictícios. | Que a lógica do código real se comporta como esperado para os casos testados (inclusive casos de borda), isoladamente, sem depender do ambiente publicado nem de rede. |
| **Verificação pós-publicação** | Quem publica/revisa (ver seção 12) | Ambiente publicado real (aplicação já no ar), com chamadas HTTP reais | Que o comportamento verificado localmente também funciona de ponta a ponta no ambiente publicado de verdade — inclusive aspectos que o teste local não cobre (tempo de resposta real, configuração de publicação, dados reais existentes no banco de produção). |

**Nenhuma das duas camadas usa dado real de cliente/empresa/pessoa em nenhum teste
local** — todo nome, telefone, e-mail e empresa citados nos testes é fictício. A
verificação pós-publicação, por sua natureza, acontece contra o ambiente e os dados
reais, mas quem implementa a correção (seção 12, "Claude") **não tem e nunca teve**
acesso a esse ambiente, a credenciais ou ao banco de produção — essa verificação é
feita e relatada por quem tem esse acesso (seção 12, "Codex").

---

## 10. Evidência de publicação e verificação

Commit publicado e verificado: **`34abf45`**.

Evidência relatada por quem fez a publicação e a verificação pós-publicação (ver
seção 12) nesta rodada:

- Aplicação publicada respondendo (checagem HTTP, resposta 200).
- **Confirmado funcionando no ambiente publicado**: paginação da lista de Contatos
  (testada inclusive numa página bem adiante da lista e na última página — não só na
  primeira, que seria o caso mais fácil de passar por acaso); vínculos aparecendo
  corretamente na listagem; o salto direto para dentro do histórico de uma empresa;
  as quatro consultas novas de Relatórios; a nova visão de Chamados por responsável; e
  a tela de Produtividade.

Isso **não substitui** os itens ainda pendentes listados na seção 11 — a verificação
pós-publicação relatada aqui cobriu especificamente os pontos listados acima, não o
sistema inteiro.

---

## 11. Limitações e lacunas conhecidas

**Limitações de acesso, inerentes a este trabalho (não são "bugs", são a forma como o
trabalho foi combinado):**

- Quem implementa (seção 12, "Claude") nunca teve e não tem acesso a produção, ao
  banco de dados, a credenciais, nem a `main`. Todo teste local usa dados fictícios.
- Qualquer confirmação contra dado real, contra o ambiente publicado, ou contra o
  sistema de referência, depende inteiramente de quem tem esse acesso (seção 12,
  "Codex") relatar o resultado — este documento registra o que foi relatado (seção
  10), não algo verificado diretamente por quem escreveu este arquivo.

**Lacunas de trabalho ainda em aberto, em ordem de aparição nesta rodada:**

| Item | Situação | Detalhe |
|---|---|---|
| Comparação visual completa com o sistema de referência | Pendente | A verificação relatada na seção 10 cobre comportamento funcional (dado correto, navegação correta), não uma comparação visual completa, tela a tela, com o sistema de referência. |
| Reconciliação integral de identificadores entre os dois acessos | Pendente | Ainda não há uma conferência completa de que o mesmo registro (empresa, contato, proposta etc.) tem identificador compatível/rastreável nos dois sistemas de acesso em todos os casos — só os pontos citados na seção 10 foram verificados. |
| Regra "CC e CM" em Propostas (tabela por responsável, separada por CC e CM, cada uma com Em aberto/Perdido/Descartado) | **Não implementado** | Não existe "CC"/"CM" em nenhum lugar do código ou do schema relacionado a Propostas. O único conceito parecido é o canal **CM/RDO** de Suporte (seção 6), que é de outro módulo (`kind=support`), não de Propostas. Implementar exigiria inventar uma classificação nova sem dado real por trás — por isso não foi feito. **Pendência real**: esclarecer com quem definiu esse requisito o que exatamente "CC" e "CM" significam nessa tela — pode ser um campo que só uma área usa, ou um apelido local para um campo que já existe sob outro nome. |
| Visão "Reprospectar" em Relatórios | **Não implementado** | Não existe nenhum status/situação chamado ou parecido com "reprospectar" em nenhum valor conhecido de situação no código atual. **Pendência real**: esclarecer se é (a) um status novo que precisa ser criado no cadastro, (b) um filtro sobre propostas "Perdidas" com alguma condição adicional (por exemplo, reabertas depois de perdidas), ou (c) um conceito específico de uma área que ainda não está documentado no Jarvis. |
| Integrações externas (incluindo WhatsApp) | **Adiado** | Fora do escopo combinado para esta rodada — nenhuma investigação de viabilidade foi feita ainda. |
| Histórico completo de propostas | **Adiado** | Fora do escopo combinado para esta rodada. |

Nenhum dos itens acima foi simulado ou implementado por suposição — todos ficam como
pendência explícita, por instrução direta de nunca simular dado inexistente.

---

## 12. Divisão de responsabilidades

| Quem | Responsabilidade |
|---|---|
| **Claude** (quem implementa) | Lê o código real, confirma lacunas com teste real contra dados fictícios, corrige, documenta cada correção (commit + `docs/JARVIS-AUDITORIA.md`), nunca toca produção/banco/credenciais/`main`/outros projetos, nunca simula dado inexistente. |
| **Codex** (quem revisa, compara e publica) | Compara o comportamento do Jarvis com o sistema de referência, revisa as correções propostas, testa contra o ambiente publicado real (com dados reais, acesso real), e é quem efetivamente publica cada lote. A evidência da seção 10 veio desta frente. |

Esta divisão existe porque **só uma das duas frentes tem acesso a produção,
credenciais e ao sistema de referência real** — a outra trabalha inteiramente contra
código e dados fictícios locais, por desenho, não por limitação acidental.

---

## 13. Próximos passos, em ordem

1. **Esclarecer "CC e CM" em Propostas** (seção 11) — sem essa definição, o item
   continua sem poder ser implementado sem inventar dado.
2. **Esclarecer "Reprospectar"** (seção 11) — mesma situação.
3. **Fechar a comparação visual completa com o sistema de referência**, tela a tela —
   responsabilidade de quem tem acesso a ambos os sistemas (seção 12).
4. **Fechar a reconciliação integral de identificadores** entre os dois acessos —
   mesma responsabilidade.
5. **Avaliar integrações externas** (incluindo WhatsApp) — ainda nem a viabilidade foi
   avaliada; é o próximo item a entrar em escopo, não uma correção pendente.
6. **Avaliar histórico completo de propostas** — mesma situação do item anterior.
7. Continuar a auditoria dos poucos pontos secundários ainda não aprofundados em
   `docs/JARVIS-AUDITORIA.md` (nenhum identificado como lacuna aberta até o commit
   `34abf45`, mas a auditoria deve seguir acompanhando qualquer correção nova).

Itens 1 e 2 bloqueiam qualquer trabalho de implementação sobre eles — não adiantar
sem a definição. Itens 3 e 4 dependem de acesso que só a frente de revisão/publicação
tem. Itens 5 e 6 são escopo novo, ainda não iniciado.

---

## 14. Como validar o estado atual

Sem tocar em produção/banco/credenciais:

1. **Pelo código**: `git log --oneline --reverse claude/jarvis-estabilidade` reproduz
   a linha do tempo da seção 4; `git show <commit>` mostra o diff exato de qualquer
   correção citada.
2. **Pela documentação**: cada linha de `docs/JARVIS-AUDITORIA.md` cita o nome do
   teste que comprova aquele item — para reexecutar, é preciso reescrever o teste
   (ele não está versionado, ver seção 3) seguindo a descrição dada (qual método real
   chamado, qual dado fictício usado, qual resultado esperado).
3. **Pelo ambiente publicado** (só quem tem acesso, seção 12): reconferir os pontos
   da seção 10, e avançar nos pontos da seção 11 que dependem desse acesso.

---

## 15. Como reverter

Toda correção está isolada em commit próprio (lista completa na seção 4), então
reverter uma correção específica sem afetar as demais é direto:

```bash
# reverter SOMENTE uma correção pontual, mantendo as demais:
git revert <hash-do-commit>

# comparar o estado antes/depois de uma correção específica:
git show <hash-do-commit>

# voltar a branch inteira para um ponto anterior (sem apagar o histórico):
git log --oneline claude/jarvis-estabilidade   # escolher o commit-alvo
git revert --no-commit <commit-mais-novo>..<commit-alvo+1>
git commit -m "Reverte lote até <commit-alvo>"
```

**Nunca usar `git reset --hard` nem *force-push* nesta branch** sem necessidade
explícita e combinada — isso reescreveria o histórico que este documento e
`docs/JARVIS-AUDITORIA.md` citam commit a commit. Preferir sempre `git revert` (que
cria um novo commit desfazendo o anterior, preservando o histórico).

Reverter `main`/produção/banco **não é coberto por este documento** — essa ação, se
algum dia necessária, é exclusiva de quem tem esse acesso (seção 12, "Codex") e está
fora do escopo de qualquer trabalho feito pela frente de implementação.
