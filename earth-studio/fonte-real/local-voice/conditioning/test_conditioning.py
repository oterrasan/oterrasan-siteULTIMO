#!/usr/bin/env python3
"""Testes funcionais, só com dados sintéticos/numéricos (nenhum áudio real).
Roda com: python3 -I test_conditioning.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from zonas import register, choose_legacy, choose_fixed, choose, select_zone, guide_projection, ZONES
from perfil import validate_reference_waveform, strip_open_restore, concat_encoded, loudness_gains, register_extrapolation_risk
from diagnostico import detect_octave_deviation, detect_sustain_stability, classify_tail

passed = 0
failed = 0


def check(label, cond):
    global passed, failed
    if cond:
        passed += 1
        print('[OK]', label)
    else:
        failed += 1
        print('[FALHOU]', label)


# --- teste197.py: âncoras do modo legado (47 low, 60 open, 67 high) ---
check('register(47)==low', register([['t', 47, 20]])[0] == 'low')
check('register(60)==open', register([['t', 60, 20]])[0] == 'open')
check('register(67)==high', register([['t', 67, 20]])[0] == 'high')

# --- caso real: refrão de It's Now, "now" em melisma, dados dados pelo Codex ---
# 1,10s@67, 1,04s@66, 2,58s@64, resto até 6,28s@66 -> em quadros de 20ms
now_score = [
    ['now', 67, 55],      # 1.10s
    ['+now', 66, 52],     # 1.04s
    ['+now', 64, 129],    # 2.58s
    ['+now', 66, 78],      # resto ate 6.28s
]
total_s = sum(d for _, _, d in now_score) * 0.02
check('duração total do melisma "now" bate com 6,28s', abs(total_s - 6.28) < 0.01)
zone_now, mean_now, _, _ = register(now_score)
check('registro do "now" cai em zona alta (bug: nunca consulta guia/intenção)',
      zone_now == 'high' and mean_now >= 65)
print('    media MIDI do "now":', round(mean_now, 2), '-> zona (legado):', zone_now)

legacy_zone, legacy_info = choose_legacy(now_score, guide_ratio_db=-2.0, n_strong=50,
                                          mid_anchor=-8.0, firm_anchor=2.0)
check('choose_legacy ignora a guia pra zona != firm (bug confirmado)',
      legacy_zone == 'high' and legacy_info['path'] == 'pitch_only')

# com a guia indicando timbre "firm"-like (razao alta, perto da ancora firm),
# a correção deve puxar pra uma zona mais cheia do que 'high' puro por altura,
# sem pular direto pra 'low' (max_jump=1 zona por vez)
fixed_zone, fixed_info = choose_fixed(
    now_score, guide_ratio_db=1.5, n_strong=50,
    anchors=dict(low=-15.0, mid=-8.0, firm=2.0, open=6.0, high=10.0), max_jump=1)
check('choose_fixed consulta a guia mesmo fora da zona firm (correção do bug)',
      fixed_info['path'] == 'guide_projection_all_zones')
check('choose_fixed não pula mais de 1 zona da indicada por altura',
      abs(ZONES.index(fixed_zone) - ZONES.index('high')) <= 1)

# sem guia (ou guia curta demais), choose_fixed cai no mesmo resultado do legado
same_zone, same_info = choose_fixed(now_score, guide_ratio_db=None, n_strong=0, anchors=None)
check('choose_fixed sem guia reproduz a decisão por altura (comportamento legado preservado)',
      same_zone == zone_now and same_info['path'] == 'pitch_only_no_guide')

# --- rota manual (sustenta197.render pula choose quando force preenchido) ---
forced_zone, forced_info = select_zone(now_score, force='firm')
check('select_zone com force pula choose() inteiramente', forced_zone == 'firm' and forced_info['path'] == 'forced')
try:
    select_zone(now_score, force='agudo-invalido')
    check('select_zone rejeita força inválida', False)
except ValueError:
    check('select_zone rejeita força inválida', True)

# --- invariância de ganho (teste197.py: 1, .1, .01) ---
rng = np.random.default_rng(0)
t = np.arange(24000 * 2) / 24000
base_guide = (0.3 * np.sin(2 * np.pi * 900 * t) + 0.1 * np.sin(2 * np.pi * 4000 * t) +
              0.02 * rng.standard_normal(len(t))).astype('f')
ratios = []
for gain in (1.0, 0.1, 0.01):
    r, n = guide_projection(base_guide * gain)
    ratios.append(r)
check('guide_projection é invariante a ganho global (1, .1, .01)',
      all(abs(r - ratios[0]) < 0.05 for r in ratios))

# --- concatenação ref+score (contrato descrito, confirmar drop_leading no real) ---
ref_enc = dict(note_text=[0, 1, 2, 3, 4], note_type=[1, 2, 2, 2, 1], note_pitch=[0, 60, 60, 60, 60],
               mel2note=[0, 1, 2, 3, 4], f0_coarse=[0, 0, 0, 0, 0])
score_enc = dict(note_text=[0, 5, 6, 7], note_type=[1, 2, 2, 1], note_pitch=[0, 65, 65, 65],
                 mel2note=[1, 2, 3, 1, 2, 3], f0_coarse=[0, 0, 0, 0, 0, 0])
cat = concat_encoded(ref_enc, score_enc, drop_leading=1)
check('concat_encoded remove o token inicial do score', cat['note_text'] == [0, 1, 2, 3, 4, 5, 6, 7])
check('concat_encoded desloca mel2note do score pelo tamanho do ref (menos o token removido) '
      '— caso sem sobra/PAD (recomendado), único caso coberto sem ambiguidade',
      cat['mel2note'] == [0, 1, 2, 3, 4, 5, 6, 7, 5, 6, 7])
check('concat_encoded concatena f0_coarse no tamanho certo', len(cat['f0_coarse']) == len(cat['mel2note']))

# --- validação de referência (len(v)==480*sum(d), finito) ---
ref_tokens = [['a', 60, 10], ['', 0, 5]]
good_v = np.zeros(480 * 15, dtype='f')
validate_reference_waveform(good_v, ref_tokens)  # não deve levantar
check('validate_reference_waveform aceita tamanho correto', True)
try:
    validate_reference_waveform(np.zeros(100, dtype='f'), ref_tokens)
    check('validate_reference_waveform rejeita tamanho errado', False)
except ValueError:
    check('validate_reference_waveform rejeita tamanho errado', True)
try:
    bad_v = good_v.copy(); bad_v[0] = np.inf
    validate_reference_waveform(bad_v, ref_tokens)
    check('validate_reference_waveform rejeita valor não finito', False)
except ValueError:
    check('validate_reference_waveform rejeita valor não finito', True)

# --- 'se open remove restore de rpron' ---
rpron_in = {'restore': ['R IY0 S T AO1 R'], 'other': ['DH AH0']}
check('strip_open_restore remove restore só na zona open',
      'restore' not in strip_open_restore(rpron_in, 'open') and 'other' in strip_open_restore(rpron_in, 'open'))
check('strip_open_restore preserva restore fora da zona open',
      'restore' in strip_open_restore(rpron_in, 'firm'))
check('strip_open_restore não muda o dicionário original', 'restore' in rpron_in)

# --- ganho de loudness entre buckets (peak .82 não é loudness) ---
gains, target = loudness_gains(dict(low=-24.0, mid=-20.0, firm=-14.0, open=-18.0, high=-22.0))
check('loudness_gains dá ganho >1 pro bucket mais baixo (firm fica abaixo de 1)',
      gains['low'] > 1.0 and gains['firm'] < 1.0)

# --- risco de extrapolação de registro (regressão nos graves) ---
risk = register_extrapolation_risk([['a', 40, 20], ['b', 60, 20]], tested_range_midi=(50, 70))
check('register_extrapolation_risk detecta nota abaixo da faixa testada',
      risk['risco'] == 'fora_da_faixa_testada' and 40 in risk['abaixo'])

# --- desvio de oitava ---
expected_note = 67  # G4
hz = 440 * 2 ** ((expected_note - 69) / 12)
f0_dropped = np.full(50, hz / 2)  # caiu uma oitava, como relatado na primeira geração
f0_ok = np.full(50, hz)
check('detect_octave_deviation identifica queda de oitava', detect_octave_deviation(expected_note, f0_dropped)['classe'] == 'desvio_de_oitava')
check('detect_octave_deviation não aponta oitava quando está correto', detect_octave_deviation(expected_note, f0_ok)['classe'] == 'afinado')

# --- estabilidade de sustentação ---
rate_frames = 50.0  # 20ms por quadro
stable_f0 = np.full(40, 300.0)
unstable_f0 = 300.0 + 60 * np.sin(np.linspace(0, 6 * np.pi, 40))
check('detect_sustain_stability classifica sustentação estável', detect_sustain_stability(stable_f0, rate_frames)['classe'] == 'estavel')
check('detect_sustain_stability classifica sustentação instável', detect_sustain_stability(unstable_f0, rate_frames)['classe'] == 'instavel')

# --- articulação / consoante final (reaproveitado e formalizado) ---
def make_tail(kind, seed):
    rng2 = np.random.default_rng(seed)
    n = int(0.25 * 24000)
    if kind == 'ataque':
        x = rng2.normal(0, 0.003, n)
        b0, bl = int(0.03 * 24000), int(0.015 * 24000)
        env = np.exp(-np.arange(bl) / (bl * 0.3))
        x[b0:b0 + bl] += rng2.normal(0, 0.25, bl) * env
        return x
    if kind == 'ruido':
        return rng2.normal(0, 0.04, n)
    return rng2.normal(0, 0.002, n)

ok_tail = all(classify_tail(make_tail('ataque', s), 24000)['classe'] == 'ataque_breve' for s in range(10))
ok_noise = all(classify_tail(make_tail('ruido', s), 24000)['classe'] == 'ruido_continuo' for s in range(10))
ok_silence = all(classify_tail(make_tail('sil', s), 24000)['classe'] == 'silencio/ausente' for s in range(10))
check('classify_tail: 10/10 ataque_breve', ok_tail)
check('classify_tail: 10/10 ruido_continuo', ok_noise)
check('classify_tail: 10/10 silencio/ausente', ok_silence)

print()
print('%d passaram, %d falharam' % (passed, failed))
sys.exit(1 if failed else 0)
