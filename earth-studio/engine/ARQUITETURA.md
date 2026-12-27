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

Para rodar: `node --test earth-studio/engine/test/*.mjs` (11 testes, 0 falhas
nesta sessão)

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
- `audio.mjs`, `files.mjs`, `notes.mjs`, `store.mjs`, `separar.py`
  (Demucs), `atelier.js/css` e `planejamento-vocal.py` foram **lidos e
  auditados** (ver relatório da sessão), mas ainda **não reescritos**
  aqui — ficaram para as próximas etapas, por ordem de prioridade
  combinada com você.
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
