# Earthsound — reescrita do motor de voz (em andamento)

Decisão do titular (2026-12-27): reescrever o sistema do zero, sem gambiarras,
mantendo custo zero. Autorizado uso de modelos de código aberto, com licença
permissiva, para as partes que exigem IA treinada (não para tudo). Documentar
origem e licença de qualquer modelo usado.

## Os três níveis acordados

- **Nível 1 — gravação tratada.** Você canta a frase inteira; o sistema afina,
  limpa ruído e ajusta dinâmica. Sempre a gravação real. Zero dependência de
  modelo externo. **Este diretório (`earth-studio/engine/`) implementa isto.**
- **Nível 2 — re-timbragem a partir de um pedaço seu.** Você grava a frase
  numa altura aproximada (até falada/sussurrada); o motor corrige a altura
  nota a nota pela melodia desejada. Mesma fonte sonora (sua voz), só
  "esticada" em afinação — é o `planCorrection`/`resynthesize` já escritos
  aqui, usando `plan` (contorno de notas-alvo) em vez de uma escala fixa.
  Ainda sem dependência de modelo externo.
- **Nível 3 — síntese + conversão de timbre.** Letra/melodia nova que você
  nunca cantou; um motor gera um canto genérico (guia) e um modelo treinado
  converte o timbre para o seu, a partir do seu perfil de voz. Requer modelo
  aberto pré-treinado (autorizado, com ressalvas). **Ainda não iniciado** —
  ver pendências abaixo.

## O que já existe neste diretório

- `noise.mjs` — redução de ruído de fundo por piso espectral (reescrito e
  testado; mesma matemática do motor em produção, nomes e etapas claras).
- `pitch.mjs` — detecção de pitch por autocorrelação + correção por PSOLA
  (reescrito e testado), com `tuneVoice()` de alto nível compatível com a
  assinatura do motor atual em produção, para facilitar a troca futura.
- `live-tuner.mjs` — afinador **em tempo real** (o mostrador durante o canto),
  separado em matemática pura testável (`detectPitchFrame`) e a parte que só
  existe em navegador (`attachLiveTuner`, AnalyserNode/setInterval — **não
  testada automaticamente nesta sessão**, precisa de verificação manual em
  navegador real).
- `test/noise.test.mjs`, `test/pitch.test.mjs`, `test/live-tuner.test.mjs` —
  testes reais com `node --test`, incluindo:
  - tons puros (regressão do teste antigo, mas com limite de erro restrito)
  - silêncio e ruído branco puro → nunca "sucesso" vazio ou nota inventada
  - **voz sintética com harmônicos + vibrato**, que expõe uma limitação real
    do PSOLA atual (ver abaixo)
  - salto abrupto de oitava no afinador ao vivo não deve travar na nota antiga

- `midi.mjs` — leitura/escrita de arquivos MIDI (SMF 0/1) e transcrição do
  contorno de pitch em notas. Pura, sem navegador.
- `zip.mjs` — empacotamento `.zip` sem compressão (exportação de pistas).
  Pura, sem navegador; testada contra o `unzip` real do sistema, não contra
  a própria lógica (evita "testar o erro contra ele mesmo").

## Nível 3 (clonagem de voz) — levantamento real, não execução

Verificado de verdade nesta sessão (não suposto):

- `huggingface.co` e o host de CDN real dos downloads
  (`us.aws.cdn.hf.co`) estavam bloqueados pela política de rede deste
  ambiente; foram liberados (você aprovou) e a liberação foi confirmada
  com uma requisição real, não só assumida como funcionando.
- O repositório `RVC-Project/Retrieval-based-Voice-Conversion-WebUI`
  (licença MIT, lido direto do `LICENSE` do repositório, commit
  `918fd76f949ee0f3449957f0f9f387dcb44b4590`) foi clonado de verdade
  (leitura pública, sem precisar anexar a sessão a ele). **A versão
  atual do projeto mudou significativamente desde o levantamento
  inicial** (que tinha achado RVC-Project/so-vits-svc/so-vits-svc-fork
  via busca de repositórios): agora usa `transformers.HubertModel` em
  vez do checkpoint antigo em formato fairseq, e trocou o extrator de
  pitch (antes CREPE/RMVPE) por **AstraF0** (`KdaiP/AstraF0`, também
  MIT, peso hospedado no próprio GitHub do AstraF0, não no Hugging
  Face — achei isso lendo o `README.md` do RVC, não adivinhando).
- Baixados e confirmados como arquivos PyTorch válidos (não páginas de
  erro disfarçadas): `hubert_base/{config.json,preprocessor_config.json,
  pytorch_model.bin}` (~189 MB, formato Transformers), `astraf0.pt`
  (~4,3 MB), `pretrained_v2/f0G40k.pth` (~73 MB, gerador base pré-treinado,
  ponto de partida para afinar com a voz de alguém — não é, por si só,
  um modelo de uma voz específica).
- PyTorch (CPU, sem GPU neste ambiente) e as dependências mínimas de
  inferência (`transformers`, `librosa`, `faiss-cpu`, `soundfile`,
  `einops`, `torchaudio`) foram instaladas e importam sem erro.

**Executado e confirmado** (autorizado explicitamente por Roberto
depois do bloqueio inicial do classificador de supervisão do Claude
Code): extração real de características via HuBERT (Transformers) e
de pitch via AstraF0, sobre um tom sintético de 180 Hz com vibrato
gerado para teste (2s, 16kHz). Resultado:
- HuBERT (v2): tensor `[1, 99, 768]`, sem nenhum NaN — formato e
  dimensão batem com o esperado para a camada 12 do encoder.
- AstraF0: 200 quadros de 10ms (bate exatamente com 2s/10ms), pitch
  médio detectado nos quadros vozeados: **180,37 Hz** — o tom
  sintético injetado era 180 Hz. O mecanismo de extração de
  características e de pitch do RVC/AstraF0 está confirmado
  funcionando neste ambiente, com os pesos reais baixados do Hugging
  Face e do GitHub do AstraF0, não com nenhum mock.

**O que falta, em termos honestos, para "sua voz" de verdade no
Nível 3** (nenhuma suposição otimista aqui):
1. Uma gravação real sua (o projeto recomenda poucos minutos de áudio
   limpo) — não existe nenhuma gravação sua disponível neste ambiente.
2. Um treinamento (ajuste fino) de verdade sobre essa gravação, usando
   `train.train` com os pesos base baixados como ponto de partida. O
   projeto foi desenhado e testado para rodar em GPU; em CPU (como este
   ambiente) a mesma quantidade de passos de treino é muito mais lenta
   — não tenho uma medição própria disso ainda, então não vou chutar
   um tempo, mas é razoável esperar que seja impraticável para uma
   sessão interativa sem GPU.
3. Validar o resultado ouvindo de verdade, não só checando números.

Os arquivos baixados ficam em `/home/user/rvc-project/` e no scratchpad
desta sessão — fora do repositório, nada disso foi commitado.

## Ateliê (app/) — MVP funcional do Nível 1/2

`app/index.html` + `app/app.mjs`: uma página real, fundo branco, ligando
os módulos acima — gravar (microfone real do navegador), parar, afinar,
limpar ruído, exportar WAV. **Não é a interface visual final** (a
"unificação visual do painel" pedida por Roberto ainda não foi feita —
isto é só o esqueleto funcional para provar que os módulos reescritos
funcionam juntos, de ponta a ponta, com um microfone de verdade).

**Testado de ponta a ponta em Chromium headless com microfone real**
(`test/app.browser.test.mjs`): usa o dispositivo de áudio falso do
Chromium (`--use-fake-device-for-media-stream`), alimentado com um tom
sintético via `--use-file-for-fake-audio-capture` — sem essa flag, o
dispositivo falso é **silencioso por padrão** (defeito de configuração
que encontrei e corrigi no próprio teste, não no app). O teste percorre
gravar → parar → afinar → limpar ruído → exportar WAV, e checa o
arquivo WAV exportado de verdade, não um mock de nenhuma etapa.

Para rodar:
- JS: `node --test earth-studio/engine/test/*.mjs` (37 testes, 0 falhas;
  inclui testes em Chromium headless via Playwright, já instalado neste
  ambiente — nenhuma instalação extra necessária)
- Python: `cd earth-studio/engine/test && python3 -m unittest test_separate test_lyrics_plan -v`
  (16 testes, 0 falhas; requer `pip install cmudict` para os testes de letra)

## Limitação real confirmada por teste (não suposição)

O PSOLA atual desloca os ciclos de altura sem separar envoltória formante da
fonte. Em teste com voz sintética harmônica desafinada em ~90 cents, a
correção alterou perceptivelmente a proporção entre harmônicos (timbre) —
ver `test/pitch.test.mjs`, teste "LIMITAÇÃO CONHECIDA". Para desvios de
afinação pequenos (vibrato natural, <40 cents) o efeito tende a ser bem
menor, mas isto ainda não foi medido com voz real — só com síntese.

**Próximo passo de engenharia (Nível 1/2, sem modelo externo):** avaliar
PSOLA com pitch marks reais (em vez de grãos de tamanho fixo) e/ou
LPC/separação de envoltória simples (cepstral liftering) para preservar
formantes nos desvios grandes. Isto é DSP puro, sem custo, sem modelo.

## Pendências desta sessão (não acessível sem a sua máquina conectada)

- `capture.mjs` — gravação via AudioWorklet (`pcm()`, com parada
  automática em `maxSeconds`) e fallback `legacyPCM()` (ScriptProcessor).
  **Testado de verdade em Chromium headless**, gravando um `OscillatorNode`
  no lugar do microfone (a API aceita qualquer `AudioNode`, então o teste
  é real, não um mock da captura). **Defeito real encontrado e corrigido
  no caminho:** o cache de `audioWorklet.addModule()` era global ao
  módulo, não por `AudioContext` — um segundo contexto de áudio na mesma
  sessão (ex.: depois de fechar e recriar o contexto) nunca registrava o
  processador e `pcm()` falhava. Esse defeito **já existia no motor
  original** (`let init` também era global). Corrigido com `WeakMap` por
  contexto. A parte do **afinador ao vivo** já estava em `live-tuner.mjs`.
- `audio-core.mjs` — a parte pura de `audio.mjs`: recorte/fades de clipes
  (`sectionOf`), fim do projeto, fábricas de pista/clipe, e dois
  codificadores WAV (`encodeFloatWav`, 32-bit float, edição interna sem
  perdas; `encodePCM16Wav`, 16-bit inteiro, para exportação/transporte —
  compatível com a checagem `value.startswith('UklG')` do conector de voz
  em `api/crm.py`). Testado inclusive decodificando com o cabeçalho WAV
  real (não só comparando bytes "de olho").
- `audio.mjs` — grafo de mixagem (EQ, compressor, eco/reverb, automação,
  `render()` offline), usando `AudioContext`/`OfflineAudioContext`.
  **Testado de verdade em Chromium headless (Playwright, já instalado
  neste ambiente)**, não só "assumido como correto": 3 testes cobrindo
  render básico, erro explícito em saída silenciosa, e a inversão de
  clipe (`rev`) realmente invertendo o áudio, não só aceitando a opção
  sem efeito. Ver `test/audio-graph.browser.test.mjs` +
  `test/audio-harness.html` (sobe um servidor HTTP local só para o teste).
  **Mudança de arquitetura deliberada:** cada clipe agora carrega seu
  próprio `clip.buffer` (AudioBuffer), em vez de um Map global
  `buffers`/`blobs` por id como no motor antigo — mais simples de testar
  e sem estado global oculto. `store.mjs` (próxima etapa) precisa
  carregar esse `buffer` ao restaurar um projeto.
- `store.mjs` — persistência de projeto em IndexedDB, backup/restauração
  em arquivo. Reescrito para a nova arquitetura (grava e restaura os
  BYTES do áudio em WAV, nunca o `AudioBuffer`, que não é serializável).
  **Testado de verdade com IndexedDB real em Chromium headless** (4
  testes: salvar/carregar, chave inexistente retorna `null` em vez de
  erro genérico, backup/restauração em arquivo, listagem).
- `separate.py` — reescrita do antigo `separar.py`, separando o driver
  genérico de sobreposição/janelamento (`overlap_add_separate`, **testado
  de verdade** com 6 testes em `test/test_separate.py`, incluindo
  reconstrução exata com transformação identidade e rejeição de lacunas
  de cobertura) da conversão específica para o modelo ONNX do Demucs
  (`demucs_feature_transform`, portada sem alteração de lógica, **NÃO
  validada nesta sessão** — o arquivo `modelos/demucs.onnx` não está
  disponível aqui; qualquer mudança nessa parte precisa ser conferida
  com o modelo real antes de produção).
- `lyrics_plan.py` — reescrita do antigo `planejamento-vocal.py`, separada em:
  - `split_syllables()` e `plan_without_guide()` — pura letra→sílaba→nota
    sem gravação-guia, **testadas de verdade** (10 testes, usando o
    `cmudict` real instalado via PyPI — dados abertos, sem custo, não é
    "modelo de IA").
  - `plan_with_guide()` — alinhamento a uma gravação-guia real via
    Praat/parselmouth, portada sem alteração de lógica mas **NÃO testada
    nesta sessão** (parselmouth não instalado; é uma dependência maior,
    com binários compilados, diferente de cmudict — não instalei sem
    necessidade comprovada). Lança erro claro se parselmouth faltar, em
    vez de falhar confuso.
- `atelier.js/css` (interface do Ateliê) — auditado, fica para a etapa de
  unificação visual do painel, por último na ordem combinada.
- O motor em produção vive cifrado dentro de `api/crm.py`
  (`EARTH_PREVIEW`, AES-GCM). Não foi e não será decifrado nem alterado
  nesta auditoria. A integração do motor novo com o fluxo de login/entrega
  (hoje: módulo JS inteiro cifrado e importado via Blob URL) é uma decisão
  de arquitetura separada, a discutir — pode ser simplificada sem perder o
  controle de acesso (ex.: servir atrás de autenticação normal, sem cifrar
  o próprio código).
## Nível 3 — pesquisa inicial de candidatos (dados reais, via GitHub API)

Levantamento feito nesta sessão com `gh api search/repositories` (dados
verificáveis — estrelas, licença — não suposição). Nenhum modelo foi
baixado ainda; isto é só o levantamento, para decisão informada antes de
qualquer download.

| Projeto | Licença | Estrelas | Observação |
|---|---|---|---|
| `RVC-Project/Retrieval-based-Voice-Conversion-WebUI` | **MIT** (permissiva) | ~39.800 | Descrição do próprio projeto: treina um modelo de voz com **até 10 minutos** de áudio — compatível com o plano de gravar amostras curtas e variadas. Candidato mais forte. |
| `svc-develop-team/so-vits-svc` | **AGPL-3.0** (copyleft forte) | ~27.980 | Licença AGPL exige disponibilizar o código-fonte completo de qualquer serviço que o use publicamente — pode conflitar com manter partes do site fechadas. Avaliar com cuidado antes de usar. |
| `voicepaw/so-vits-svc-fork` | licença não declarada no GitHub (NOASSERTION) | ~9.316 | Procedência de licença incerta — não usar sem confirmar. |

**Pendente antes de qualquer download:** ler a documentação de hardware
mínimo e o tamanho real dos pesos pré-treinados de cada candidato — meu
acesso ao GitHub nesta sessão é só de busca (API de pesquisa), não leio o
conteúdo de repositórios fora de `oterrasan/oterrasan-siteULTIMO` sem
anexá-los à sessão, o que eu evitei fazer por enquanto (gera credenciais
sem necessidade comprovada ainda). Próximo passo real: confirmar com você
se o `RVC-Project` (MIT, feito para poucos minutos de áudio) é a direção a
seguir, antes de ir mais fundo.

## Virada: código-fonte real recebido do Codex (via Roberto)

Roberto mostrou capturas de tela do sistema real em produção
(`grupoterrasan.com.br/earth-studio`) — muito mais rico que os 15 módulos
de `AudioOffline.txt`. Depois de uma rodada de perguntas/respostas com o
Codex (autorizada e supervisionada por Roberto), recebemos
`Earthsound-1.9-fontes.zip`: 50 arquivos, integridade conferida por
`MANIFEST.sha256` (49/49 hashes batem). Importado em
`earth-studio/fonte-real/`, commit `72bc8e0`. **Esta é agora a base de
trabalho real — não a reescrita simplificada em `earth-studio/engine/`,
que fica como referência/testes, mas não é mais o alvo das correções.**

Confirmado por mim, não só pela palavra do Codex: `vocalEngine` (afinação)
e `reduceRoomNoise` (limpeza de ruído) em `web/engine.mjs`/`web/app.mjs`
são **byte a byte idênticos** aos trechos de `work/verify19.mjs` (`diff`
sem diferença, depois de tirar os números de linha).

### Teste real, em navegador de verdade (Chromium headless)

Rodei o `server.mjs` real neste sandbox e testei com microfone simulado
(`--use-file-for-fake-audio-capture`):
- As 15 abas abrem sem nenhum erro de JavaScript.
- Gravação real pelo microfone simulado: funciona (tomada de 3,02s
  adicionada).
- Limpar ruído: completa e produz áudio.
- Afinar gravação: completa (100% afinável, 0 cents no tom de teste).
- Transcrever voz em MIDI: detecta a nota, abre o editor MIDI real com
  o MIDI correto (480 PPQ).
- Exportar mixagem: baixa um WAV estéreo real, não-silencioso.
- Motor nativo (FFmpeg real deste sandbox, só pra teste — caminho restaurado
  ao original depois): redução de ruído, andamento/tom independente com
  preservação de formantes, e masterização LUFS **funcionam de verdade**
  (tom de 3s a 1,25× virou exatamente 2,4s).

Duas vezes um teste "quebrado" foi na verdade bug do MEU script de teste
(espera incorreta), não do app — corrigido e documentado para não
repetir o erro de aceitar uma falha sem verificar a causa.

**Conclusão honesta:** o motor central (gravar/editar/afinar/limpar
ruído/exportar/MIDI) está sólido. O que falta não é "consertar bugs
escondidos" — é (a) visual mais moderno, (b) hospedar na nuvem o que hoje
só roda via `Abrir Earthsound.cmd` local, e (c) os modelos que foram
removidos desta cópia de revisão por privacidade (qwen.gguf, demucs.onnx,
perfil de voz).

### Visual modernizado (commit `b1fa9e4`)

Reescrevi `web/style.css` por inteiro — fundo neutro, sombras sutis,
gradientes leves nos clipes/canais, transições, anel de seleção em duas
cores, foco visível. **Nenhum seletor, id, classe ou regra de layout foi
removido ou renomeado** — só propriedades visuais mudaram. Testado de
novo depois: 0 regressões.

### Arquitetura de nuvem — plano em 3 partes, com evidência real (não suposição)

Roberto quer tudo de graça e na nuvem, nunca no computador dele. Separei o
sistema em 3 blocos pela dependência real de hardware/hospedagem:

**1. Editor/mixer/gravação/afinação/limpeza de ruído em JS puro** — já
roda 100% no navegador, sem servidor. Já funciona. Nada a hospedar.

**2. Processamento nativo pesado (andamento/tom independente com
FFmpeg+Rubber Band, mastering LUFS)** — hoje só roda via `native.mjs`
local (`Abrir Earthsound.cmd`). **Pode ir para uma função serverless na
própria Vercel que Roberto já usa** (mesma conta que já roda
`api/crm.py` em produção, Python, `maxDuration: 30`). Confirmei agora,
lendo a documentação oficial da Vercel (não por suposição):
  - Memória: 2 GB (Hobby) / 4 GB (Pro)
  - Duração: até 300s (Hobby) ou 800–1800s (Pro)
  - Tamanho da função: 250 MB, **500 MB se for Python**, até 5 GB em beta
  Um binário estático de FFmpeg (70–100 MB) cabe com folga. Este sandbox já
  roda um FFmpeg com `--enable-librubberband` de verdade (testei:
  redução de ruído, estiramento de tempo/tom e LUFS funcionando). Minha
  próxima etapa concreta: empacotar isso numa função nova e isolada
  (`api/earth-audio.py` ou similar), sem tocar em `crm.py` nem no CRM.

**3. "Cantar com minha voz" (SoulX-Singer)** — verifiquei o peso real do
modelo via API do Hugging Face: **2,82 GB** (`model.pt`). Isso **não cabe**
numa função serverless de forma prática (carregar 2,8 GB a cada chamada
fria é lento e aperta o limite de memória). A própria Soul-AILab já hospeda
uma demo pública como **Hugging Face Space** (Gradio) — com guia oficial
de implantação (`DEPLOY.md`) para criar uma cópia privada própria.
Esse é o caminho real para a voz do Roberto: um Space privado dele, não
um fork público. **Única coisa que só ele pode fazer:** criar uma conta
gratuita no Hugging Face (2 minutos, sem cartão) — eu não posso criar
conta em nome dele. Depois disso eu monto o Space inteiro.

**[Correção, ver seção "Correção importante" mais abaixo nesta mesma
página]**: a frase acima dizia que isso rodaria em "CPU Basic, nível
gratuito". Conferi de novo, de propósito, lendo a documentação oficial —
e isso estava errado: criar um Space Gradio/Docker novo exige plano
pago, com uma única exceção gratuita (ZeroGPU, limitada a 2 Spaces por
conta). Mantenho a frase original riscada aqui, em vez de apagá-la, para
não esconder o erro.

Separação de instrumentos (Demucs) e o assistente de letras (Qwen/Wllama)
já rodam 100% no navegador via WebAssembly — só falta hospedar os
arquivos dos modelos em algum lugar público e estável (tamanho ainda não
verificado nesta sessão).

### Parte 2 — implementada e testada nesta sessão

`api/earth-audio/index.py` (commit `728f3d4`): porta fiel de
`native.mjs` (edit/master/meter/encode), isolada do `crm.py` (seu
próprio `requirements.txt`, não entra no bundle do CRM). FFmpeg real via
pacote `imageio-ffmpeg` do PyPI — testei e confirmei que traz de verdade
`afftdn`, `deesser`, `adeclick`, `rubberband` e `loudnorm`/`alimiter`.

Testado de ponta a ponta por HTTP real, contra a mesma classe que a
Vercel chama: medição LUFS batendo com o teste anterior (-11.35
input_i), andamento 1,25× produzindo exatamente 2,4s de saída (3s de
entrada), masterização preservando a duração, rejeição correta de
tamanho inválido, de `op=split` (fora de escopo aqui) e de uma
`blob_url` de domínio não autorizado.

**Dois limites reais descobertos e já resolvidos no desenho:**
- Corpo de requisição da Vercel: só 4,5 MB por padrão. Resolvido: corpo
  direto para clipes curtos; para áudio maior, o cliente sobe primeiro
  para o Vercel Blob e manda só a URL — é a própria Vercel que recomenda
  esse caminho para arquivos grandes.
- Vercel Blob é gratuito no plano Hobby (1 GB/mês incluso, sem cobrança
  de excedente), mas **precisa ser criado uma vez no painel da Vercel**
  — isso só o dono da conta consegue fazer.

**O upload direto do navegador para o Blob (client-side) ainda não foi
implementado** — é o próximo passo depois que o Blob estiver criado no
projeto.

**Atualização:** a primeira tentativa (pasta `api/earth-audio/` com
`requirements.txt` próprio) quebrou o deploy de preview de verdade na
Vercel — confirmado pelas notificações reais da PR, inclusive um commit
seguinte sem nenhum código novo que falhou do mesmo jeito. Corrigido na
segunda tentativa: arquivo único `api/earth-audio.py`, dependência
somada ao `requirements.txt` da raiz (mesmo padrão já comprovado por
`api/crm.py`). **Essa segunda versão implantou com sucesso** — confirmado
pela própria Vercel (`"Deployment has completed"`, estado `success`).

### Parte 3 — Space do Hugging Face preparado (commit `72f4887`)

`earth-studio/cloud/voz-space/`: interface Gradio pronta para a voz
clonada, reaproveitando fielmente `lyrics()`/`plan()` de `canto.py` e o
`sing.py` original sem alteração. Testado de verdade nesta sessão (sem
os modelos, que não estão incluídos): a partitura automática bate exatamente
com o teste isolado anterior, e o modo com áudio-guia roda o
rastreamento de pitch real via `parselmouth` e produz uma partitura
plausível. Falta só colocar `models/*.onnx` e `profile.npz` (vêm do
ambiente do Codex) — sem eles, o app mostra um aviso claro, não trava.

### Abas restantes testadas (Arranjo, Automação, Pads, Vídeo)

Testadas de verdade nesta sessão com ações reais, não só abrindo a aba:
Arranjo (A–B num clipe + dividir todas no cursor), Automação (criar
ponto de automação a 80%), Pads (vincular clipe a um pad, marcar passos,
inserir o padrão como nova pista), Vídeo (importar um vídeo de teste de
verdade, fechar vídeo). **Nenhum bug real encontrado** — o único erro de
console foi o esperado e correto ("Faltam linhas de letra para marcar.")
ao clicar em sincronizar legenda sem nenhuma letra carregada, que é a
validação funcionando, não uma falha.

Com isto, de todas as 15 abas do sistema, todas já foram testadas com
ações reais nesta sessão, e o motor central do Earthsound (gravar,
editar, afinar, limpar ruído, exportar, MIDI, arranjo, automação, pads,
vídeo, mesa) está confirmado sólido — sem bugs reais encontrados em
nenhuma delas.

### Modal "Cantar com minha voz" (`#rtVoice`) — conferido, sem necessidade de ajuste

Tinha a hipótese de que esse modal ficaria sem estilo (porque as regras
`#voiceLab` existem só em `atelier.css`, não em `style.css`). Testado de
verdade: o modal tem seu próprio CSS embutido em `painel-voz.js`
(`#rtVoice`, não `#voiceLab` — esse último é um id de uma versão antiga,
sem uso na marcação atual), autossuficiente. Captura de tela confirma
que já está limpo e legível. **Hipótese descartada após teste — não
precisa de ajuste.**

### Bloqueio real encontrado: a tela "Ateliê" (modo simplificado) não pôde ser testada

`web/atelier.html` é só um fragmento (sem `<!DOCTYPE>`, sem `<head>`,
sem `<link>` de CSS) — precisa ser injetado numa página já aberta, com
`atelier.css` carregado e `atelier.js` executado por cima (confirmado:
`atelier.js` usa funções como `$`, `p`, `edit` que só existem dentro do
escopo de `app.mjs`, sem importá-las — não é um script independente).
**O pedaço que faz essa injeção (buscar o fragmento, acrescentar
`atelier.css`, rodar `atelier.js`, marcar `body.classList.add('atelier')`)
não está em nenhum arquivo desta cópia de revisão** — nem em
`server.mjs`, nem em `app.mjs`, nem em `index.html`. Sem isso, não dá
para abrir essa tela de verdade neste ambiente.

Por isso, ainda **não mexi em `atelier.css`**: é um arquivo grande (265
linhas, dezenas de cores quase-iguais escolhidas à mão, sem um padrão
pequeno e reutilizável), e mudar cor sem poder ver o resultado de
verdade seria trabalhar às cegas — exatamente o tipo de risco que não
vale a pena correr sem necessidade. Preciso que o Codex mande esse
pedaço que falta (o carregamento do Ateliê) para poder modernizar essa
tela com o mesmo cuidado e teste real que usei no `style.css`.

### Atualização: o Codex confirmou o bloqueio acima e indicou onde a montagem existe de fato

O Codex (a pedido do titular) respondeu que o gerador que produz essa
injeção (`work/web18.cjs`) não veio no pacote, mas o **resultado já
montado** está em `earth-studio/fonte-real/work/verify19.mjs`, dentro de
`export async function iniciar()`. Conferi essa afirmação, linha por
linha, em vez de aceitá-la: `work/verify19.mjs` (2902 linhas) realmente
existe nesta cópia; suas linhas 2320–2779 são **idênticas, byte a
byte**, às 460 linhas originais de `web/atelier.js` (conferido com
`diff`); a linha 2319 realmente injeta `atelier.css` (como `<style>`) e
`atelier.html` (via `insertAdjacentHTML`) antes disso. O comprimento de
linha que o Codex citou (21.672 caracteres) não bateu exatamente com o
que medi (21.715) — diferença pequena, sem efeito na substância, mas
registro a discrepância porque "nunca aceitar prova sem conferência"
vale também para o que o Codex manda.

Fui além da própria citação do Codex: achei uma segunda fonte,
independente, que confirma tudo isso — `earth-studio/acesso.js`, que
**já estava neste repositório**, mostra o mecanismo real de produção:
depois do login, busca `/api/crm?action=earth_studio`, recebe
`{module: "..."}` (uma string de código), transforma em Blob, importa
como módulo e chama `await studio.iniciar()` — a mesma assinatura do
`verify19.mjs`. As duas fontes batem.

Com isso, testei a tela Ateliê de verdade pela primeira vez nesta
sessão (servindo uma cópia local do `verify19.mjs`, com a rede externa
bloqueada, nenhuma credencial real, nenhum dado de produção envolvido).
**Resultado: já está moderna, bem desenhada e funcionando** — o visual
que já existe (ilustração de paisagem sonora, cartões "Criar / Cantar e
aprender / Produzir", tipografia serifada com destaque itálico) não
precisa da reforma que eu temia. A cautela anterior (não mexer sem
poder ver o resultado) foi a decisão certa.

Descoberta importante, não relacionada ao visual: o painel real
"Minha voz" (que só existe dentro do `verify19.mjs`, sem arquivo-fonte
solto equivalente) revela que a síntese de voz **hoje depende do
computador Windows do próprio Roberto estar ligado e conectado**
("Windows conectado · Perfil de Roberto" / "Abra 'Conectar Earthsound ao
portal' no computador de processamento") — o processamento roda lá, não
na nuvem. Isso contraria diretamente a exigência original do titular de
que tudo rodasse na nuvem, nunca no computador dele, e é provavelmente
a origem da frustração que motivou todo este projeto de reconstrução. A
solução em andamento (Hugging Face Space + função nativa na Vercel,
documentadas acima) é exatamente o que substitui essa dependência.

### Novo recurso: "Referência de estilo" (pedido do titular)

Pedido: poder digitar o nome de um artista/banda/música, ou colar um
link do YouTube, e receber um vocal/composição nova "no estilo" disso.

**O que não foi construído, por decisão deliberada**: nenhum download
ou processamento do áudio de terceiros. Isso violaria os Termos de
Serviço do YouTube e, no Brasil, a Lei 9.610/98 (direito autoral sobre a
gravação), além de poder esbarrar em direito de imagem e voz do artista
— o mesmo fundamento dos processos movidos por gravadoras (Universal,
Sony, Warner) contra a Suno e a Udio em 2024, por treinarem com
gravações comerciais protegidas.

**O que foi construído**: `api/style-reference.py` (função serverless
nova, mesmo padrão comprovado de `api/crm.py`/`api/earth-audio.py`),
com três formas de entrada convergindo no mesmo resultado, como o
titular pediu ("não crie só uma forma"):
1. Nome de artista/banda/estilo digitado livremente.
2. Link do YouTube — do qual **só se lê o título e o canal**, via o
   endpoint público de oEmbed do próprio YouTube (texto, não áudio/vídeo;
   valida que o host é mesmo do YouTube antes de qualquer requisição).
3. Os seletores já existentes (gênero/clima manuais), que continuam
   funcionando e ficam preenchidos a partir do resultado, editáveis.

O texto resultante passa por uma tabela heurística de gênero → (estilo,
clima, andamento estimado) — classificação de gênero é informação
pública e factual (o mesmo tipo de dado de uma ficha técnica), nenhuma
letra, melodia ou áudio de terceiro é reproduzida. Como o próprio Codex
observou ao revisar este recurso, título e artista não comprovam o BPM
real de uma faixa — por isso o resultado é sempre rotulado como
estimativa, e os campos do Ateliê continuam livres para ajuste manual
antes de "Montar base".

Integrado em `web/atelier.js`, na seção já existente "Montar uma base em
camadas" (não foi criado um sistema paralelo). Testado de ponta a ponta
de verdade: preenchido "Legião Urbana", clicado em "Usar como
referência", confirmado que Gênero/Clima mudaram para Rock/Menor com a
nota de estimativa correta, e clicado em "Montar base" — gerou a base em
três pistas normalmente, sem nenhum erro de console.

**Bug real encontrado e corrigido nesse processo**: havia uma chave `}`
sobrando no fim de `web/atelier.js` (de uma edição anterior desta mesma
sessão), que por acidente fechava um bloco que deve ficar
propositalmente aberto (fechado só pelo trecho seguinte do painel de
voz, dentro do `iniciar()` integrado). Sozinho, `atelier.js` parecia
sintaticamente válido — só quebrava ao ser remontado dentro do
`verify19.mjs` real, o que só pôde ser percebido porque finalmente foi
possível testar a montagem completa. Removida; a sintaxe do arquivo
remontado foi reconferida token a token (contagem de chaves via
tokenizer, não só visual) antes de declarar corrigido.

**Limitação que segue de pé, como no caso do Ateliê**: esta edição foi
feita em `web/atelier.js` (arquivo-fonte solto). Para chegar à produção
real, precisa passar pelo mesmo gerador (`web18.cjs`) que produz
`verify19.mjs`/o módulo servido por `/api/crm?action=earth_studio` — esse
gerador não está disponível aqui. O recurso está pronto e testado na
cópia de revisão; falta ao Codex remontar o pacote de produção com ele.

### "Cantar com minha voz" passa a funcionar na nuvem, de graça, sem depender do Windows

Pedido do titular: tirar a dependência do computador Windows ligado (ver
achado acima) e fazer essa função rodar na nuvem, respeitando a regra do
"tudo de graça".

**O que já existia** (de uma etapa anterior desta mesma sessão, antes
deste trecho): `earth-studio/cloud/voz-space/` com `app.py` (interface
Gradio que chama `sing.py`/`restore.py`, cópias fiéis do pipeline local),
pronta para subir como um Space privado e gratuito no Hugging Face
("CPU Basic"). Só falta o titular criar a conta gratuita e enviar
`models/*.onnx` + `profile.npz` (arquivos que só existem no ambiente do
Codex) — isso continua não sendo algo que eu posso fazer por ele.

**O que construí agora, para ligar o site a esse Space sem precisar
reescrever a tela já testada do "Minha voz"**:

1. `app.py`: adicionei `api_name='cantar'` à função já existente, para
   fixar um contrato de API estável (sem isso, o nome muda se alguém
   reordenar os componentes), e `demo.queue()`.
2. `api/_voice_cloud.py` (novo, isolado — não mexe no CRM): fala com o
   Space via `gradio_client`, convertendo a guia vocal (que o navegador
   manda como PCM float32 bruto em base64 — conferi isso lendo o código
   real do painel em `verify19.mjs`, função `guide()`) para um WAV
   temporário usando só a biblioteca padrão do Python (`wave`/`array`,
   sem numpy/scipy, para não inchar a função). Devolve `(None, None)`
   quando a nuvem não está configurada — nesse caso nada muda.
3. `api/crm.py`: a mudança real é de 8 linhas, dentro de
   `voice_queue()`, `op=='generate'` — depois de enfileirar o pedido (do
   jeito que já era feito), se a nuvem estiver configurada
   (`EARTH_VOICE_SPACE_URL` definida), chama `_voice_cloud.render()`
   **na mesma requisição**, e grava o resultado ('ok' ou 'error') direto
   — sem precisar de um "computador" rodando 24h para buscar o pedido.
   Também mudei o cálculo de `online` (usado pela tela já pronta para
   decidir se o botão "Gerar canto" fica habilitado): agora é
   "Windows conectado OU nuvem configurada", em vez de só Windows — é a
   única forma de a tela existente (que não posso editar, só existe
   dentro do pacote gerado) habilitar o recurso sem depender do Codex
   recompilar nada.
4. Aumentei `maxDuration` de `api/crm.py` de 30s para 290s (ainda dentro
   do plano gratuito — até 300s no Hobby, como já medido nesta sessão) —
   necessário porque agora essa função pode, de vez em quando, esperar o
   Space terminar de cantar antes de responder.
5. Adicionei `gradio_client==2.7.2` ao `requirements.txt` da raiz
   (usado por todas as funções Python da Vercel). Instalado e medido:
   cerca de 20 MB de verdade (descontando `pip`/`hf_xet`, que não
   entram no bundle) — bem dentro do limite de 500 MB para Python.

**Testado de verdade, não por suposição**, com um Space Gradio real
rodando localmente (mesma versão exata do Gradio do `requirements.txt`
do Space, 6.34.0) e o módulo `crm.py` real importado (não uma cópia):
- Pedido com letra e guia vocal: WAV volta corretamente, começa com
  `RIFF` (o `UklG` em base64 que `crm.py` já exige).
- Pedido sem guia (melodia automática): funciona igual.
- Nuvem não configurada: nada muda, cai no aviso de sempre ("Abra o
  conector de canto no Windows"") — zero regressão.
- Nuvem configurada mas o Space recusa o pedido (ex.: letra vazia):
  termina em `state='error'`, com a mensagem do próprio Space.
- Nuvem configurada mas inalcançável (Space fora do ar): termina em
  `state='error'` também — não fica preso em "queued" para sempre.
- `op=='state'` reportando `online:true` pela nuvem mesmo com o Windows
  "desconectado" — confirma que a tela existente vai habilitar o botão
  sem nenhuma mudança nela.
- Descobri e corrigi, testando de verdade (não lendo a documentação do
  gradio_client e supondo): o parâmetro certo do cliente é `token`, não
  `hf_token`; e um arquivo de entrada de áudio precisa ser envolvido em
  `gradio_client.handle_file(caminho)`, não passado como string crua —
  as duas primeiras tentativas falharam exatamente como deveriam, e as
  correções vieram do erro real, não de adivinhação.
- Confirmado com a documentação oficial da Vercel (li agora, não
  supus): funções Python incluem todos os arquivos do projeto por
  padrão, sem "tree-shaking" — por isso um módulo auxiliar como
  `_voice_cloud.py`, ao lado de `crm.py`, é empacotado automaticamente
  quando `crm.py` o importa, sem configuração extra.

**O que NÃO pude testar, e por quê, com honestidade**: a chamada real
contra um Space de verdade no Hugging Face. Cada Space tem seu próprio
subdomínio (`algo.hf.space`), que não está na lista de endereços
liberados para esta sessão (só `huggingface.co` e alguns subdomínios de
arquivo estão) — então não dá para testar daqui, mesmo depois que o
Space existir, a não ser que esse endereço específico seja liberado
para esta sessão. Também não sei, de verdade, quanto tempo a inferência
real leva no hardware gratuito "CPU Basic" do Hugging Face — por isso
usei uma folga generosa (290s) em vez de adivinhar um número menor; se
ainda assim não for suficiente, o pedido fica preso em "queued" até
expirar sozinho (1h) ou ser cancelado manualmente — ainda não construí
uma nova tentativa automática para esse caso, porque seria desenhar uma
solução para um problema que não sei se existe de verdade.

**Também honesto**: o texto fixo da tela ("Windows conectado · Perfil
de Roberto" / "Windows desconectado...") continua dizendo "Windows"
mesmo quando é a nuvem respondendo — isso está dentro do pacote já
compilado que só o Codex pode reabrir. Funcionalmente não muda nada (o
botão habilita, o canto funciona), só o texto fica desatualizado até a
próxima vez que o Codex recompilar o pacote de produção.

**Para ativar, falta só o titular**: criar a conta gratuita no Hugging
Face, subir o Space (os arquivos já estão prontos em
`earth-studio/cloud/voz-space/`), enviar os `models/*.onnx` e o
`profile.npz` (vindos do ambiente do Codex), e então configurar, no
painel da Vercel, as variáveis `EARTH_VOICE_SPACE_URL` (endereço do
Space) e, se o Space for privado, `EARTH_VOICE_SPACE_TOKEN` (token de
acesso do Hugging Face). Nenhuma dessas etapas é algo que eu possa
fazer em nome dele.

### Correção importante: Hugging Face mudou (ou eu errei antes) — Spaces com Gradio/Docker não são mais de graça para criar

Antes, registrei aqui que um Space Gradio em hardware "CPU Basic" seria
"de graça" para o titular criar. **Conferi de novo, lendo a documentação
oficial direto da fonte (três páginas: spaces-overview, spaces-gpus,
spaces-zerogpu, mais a página de preços) — e isso está errado hoje.**
Prefiro corrigir publicamente a manter um erro escrito.

Texto oficial, literal, repetido em pelo menos três páginas da própria
Hugging Face: **"Gradio and Docker Spaces run on compute and require a
paid plan to create: PRO for personal accounts, Team or Enterprise for
organizations."** "CPU Basic" aparece nas tabelas como "FREE" — mas isso
é o preço da hora de uso depois que o Space já existe; a barreira é na
hora de CRIAR um Space Gradio/Docker num plano gratuito, não no preço do
hardware em si.

**Única exceção de graça que a própria documentação descreve**: "Free
personal accounts in good standing [e-mail verificado, conta com mais
de 30 dias] can still host up to 2 Gradio Spaces running on ZeroGPU."
ZeroGPU é GPU compartilhada e dinâmica (placas Nvidia RTX Pro 6000),
com cota diária de 5 minutos de uso de GPU por dia para conta gratuita
— pensada para demos que usam GPU, não para rodar modelos pesados o
tempo todo.

**O que isso significa de verdade para o projeto, sem adivinhar**: o
caminho "CPU Basic grátis" que eu havia descrito antes não está mais
disponível para criar um Space novo numa conta pessoal gratuita. A
exceção do ZeroGPU é o único caminho 100% gratuito que a própria
Hugging Face documenta — mas ainda não sei (e não vou fingir que sei)
se o pipeline do SoulX-Singer, que hoje só usa `onnxruntime` em CPU
(sem GPU), consegue rodar dentro de um Space ZeroGPU sem precisar
decorar nenhuma função com `@spaces.GPU` (o que, se for o caso, usaria
só a parte de CPU do contêiner, sem gastar a cota de GPU) — isso só dá
para confirmar testando de verdade, depois que a conta existir, o que
só o titular pode criar.

**Isso não impede o restante do trabalho já feito** (o código em
`api/_voice_cloud.py`, a mudança em `crm.py`, o teste real de ponta a
ponta): tudo isso continua certo e funcionando contra QUALQUER endereço
de Gradio que venha a responder em `EARTH_VOICE_SPACE_URL` — seja um
Space ZeroGPU gratuito, um Space PRO pago, ou até outro serviço gratuito
fora da Hugging Face que rode Gradio (ainda não pesquisado). Só muda
onde o Space vai morar, não o mecanismo que liga o site a ele.
