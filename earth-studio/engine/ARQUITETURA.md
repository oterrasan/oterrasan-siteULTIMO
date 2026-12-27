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

Para rodar:
- JS: `node --test earth-studio/engine/test/*.mjs` (26 testes, 0 falhas)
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

- Do `capture.mjs` original, a parte do **afinador ao vivo** já foi
  reescrita e testada (`live-tuner.mjs`). Falta ainda a parte de
  **gravação** (AudioWorklet `pcm()`) — essa é só "cola" de navegador,
  com pouca lógica própria para testar isoladamente; será revisada e
  limpa na próxima etapa, com verificação manual em navegador real
  (não dá para automatizar sem navegador).
- `audio-core.mjs` — a parte pura de `audio.mjs`: recorte/fades de clipes
  (`sectionOf`), fim do projeto, fábricas de pista/clipe, e dois
  codificadores WAV (`encodeFloatWav`, 32-bit float, edição interna sem
  perdas; `encodePCM16Wav`, 16-bit inteiro, para exportação/transporte —
  compatível com a checagem `value.startswith('UklG')` do conector de voz
  em `api/crm.py`). Testado inclusive decodificando com o cabeçalho WAV
  real (não só comparando bytes "de olho").
- A parte de `audio.mjs` presa a `AudioContext`/`OfflineAudioContext`
  (grafo de mixagem, EQ, compressor, render) ainda não foi reescrita — só
  é testável em navegador real, não em Node.
- `store.mjs` depende inteiramente de `indexedDB`, só navegador — auditado,
  não reescrito ainda.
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
- Nível 3 (modelo de conversão de voz/síntese) — pesquisa de candidatos
  abertos (licença, tamanho, qualidade, onde hospedar de graça) ainda não
  iniciada nesta sessão. Primeiro pedido que será feito via Codex/Roberto:
  levantar 2–3 opções reais (ex. projetos de conversão de voz cantada de
  código aberto) com link, licença e requisitos de hardware, para eu
  revisar antes de qualquer download.
