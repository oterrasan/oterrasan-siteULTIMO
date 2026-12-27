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
