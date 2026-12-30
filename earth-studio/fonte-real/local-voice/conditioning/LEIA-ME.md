# Condicionamento multi-zona (low/mid/firm/open/high) — módulo isolado

Feito a partir do contrato que o Codex descreveu para `perfil196.py` /
`interpretacao197.py` (arquivos só existem no Samsung, fora deste checkout).
Só numpy/scipy, sem `cmudict`/`onnxruntime`/`soundfile`/`parselmouth` — por
isso roda e é testado aqui com dados sintéticos, e é reaplicável lá sem
dependência nova.

**Não altera nenhum arquivo real do motor.** É um módulo novo, isolado, ao
lado de `sing.py`/`canto.py` nesta mesma pasta, em `conditioning/`.

## Arquivos

- `zonas.py` — `register()`, `choose_legacy()` (reproduz o bug: só a zona
  `firm` consulta a guia), `choose_fixed()` (correção: toda zona pode ser
  refinada pela guia, limitada a 1 zona de distância da indicada por altura),
  `choose()` (ponto único, `legacy=True/False`), `select_zone()` (espelha
  `sustenta197.render`: `force` pula tudo).
- `perfil.py` — `validate_reference_waveform` (checagem `len(v)==480*sum(d)`
  finito), `strip_open_restore` (regra "open remove restore de rpron"),
  `concat_encoded` (concatenação ref+score com desvio de índice — **ver
  limite abaixo**), `loudness_gains` (ganho por bucket, já que pico .82 não é
  loudness), `register_extrapolation_risk` (grave/agudo fora da faixa
  testada).
- `diagnostico.py` — `detect_octave_deviation`, `detect_sustain_stability`,
  `classify_tail` (ataque breve / ruído contínuo / silêncio — a métrica da
  consoante final já validada, agora com filtro de banda opcional).
- `test_conditioning.py` — 30/30 passando. Rodar: `python3 -I test_conditioning.py`.

## O bug confirmado, com números reais

`register(score)` tira a média de MIDI ponderada por duração só das palavras.
`choose()` original: se a zona não é `firm`, **retorna na hora**, sem nunca
olhar a guia ou a letra. Testado com o melisma real de "now" que vocês
passaram (1,10s@67 + 1,04s@66 + 2,58s@64 + resto@66 = 6,28s): média = 65,35 →
zona `high` → devolvida direto, nunca consulta guia. É exactly o caminho que
força o falsete fino que o Roberto rejeitou, mesmo quando a guia pede peito.

`choose_fixed()` corrige isso: computa a mesma projeção espectral (FFT Hann
1200/480, razão dB bins 45:180 vs 4:45) contra âncoras de **todas** as zonas
(não só mid/firm), e escolhe a mais próxima — limitado a andar no máximo 1
zona de distância da indicada pela altura, pra não mandar um trecho grave
direto pra `high` por causa de um trecho de guia anômalo. Sem guia utilizável,
cai exatamente no mesmo resultado da altura pura (comportamento legado
preservado nesse caso).

## Limitações explícitas

1. **Não tenho o `perfil196.py` real.** `concat_encoded` é uma reconstrução
   do contrato descrito ("encode separado, remove os primeiros tokens,
   desloca mel2note, concatena f0_coarse"), testada só pro caso **sem
   sobra/PAD no length do score** (que já é a prática recomendada). O caso
   COM sobra (`length` que deixa resto) não tem tratamento especial aqui —
   confirmem contra o arquivo real antes de aplicar, e prefiram `length` sem
   resto enquanto isso não for confirmado.
2. **`choose_fixed` ainda não foi testado com a projeção espectral real** das
   5 âncoras (low/mid/firm/open/high) — as âncoras usadas nos testes são
   valores fictícios de exemplo. Antes de aplicar, calculem a projeção real
   de cada uma das 5 referências enroladas (mesma função `guide_projection`,
   aplicada ao próprio áudio de referência de cada zona) e usem esses valores
   como `anchors=`.
3. **`loudness_gains` não foi aplicada a nenhum áudio real** — é só a
   matemática do ganho; falta decidir ONDE aplicar no pipeline real
   (provavelmente dentro de `perfil196.condition`, antes do `mel()`).
4. Nada aqui foi rodado com os modelos ONNX reais — tudo é lógica
   simbólica/numérica, testável sem eles.

## Como aplicar no Samsung

1. Copiar a pasta `conditioning/` inteira pra dentro de
   `.../outputs/Earthsound/` (ao lado de `interpretacao197.py`).
2. Em `interpretacao197.choose()`, trocar a chamada direta pela nova:
   ```python
   from conditioning.zonas import choose as choose_v2
   zone, info = choose_v2(score, guide=guide_raw_float32, mid_anchor=..., firm_anchor=...,
                           anchors=ANCHORS_MEDIDAS, legacy=False)
   ```
   mantendo `legacy=True` como padrão até validar `ANCHORS_MEDIDAS` com áudio
   real — isso dá o A/B determinístico pedido (mesmo score/seed, só muda
   `legacy`).
3. Rodar `test_conditioning.py` lá também (mesmas dependências: numpy, scipy
   — já presentes) antes de ligar `legacy=False` em qualquer tomada real.
