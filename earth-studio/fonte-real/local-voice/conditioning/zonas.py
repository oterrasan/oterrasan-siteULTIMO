"""Seleção de zona vocal (low/mid/firm/open/high) e utilidades de condicionamento
para o perfil multi-referência do Earthsound (perfil-roberto-196.npz).

Reconstrução independente, feita a partir do contrato descrito pelo Codex para
interpretacao197.py/perfil196.py (arquivos só existem no Samsung, fora deste
checkout). Não importa cmudict/onnxruntime/soundfile/parselmouth — só numpy,
para rodar e ser testado aqui com dados sintéticos, e ser reaplicado lá.

BUG CONFIRMADO (ponto de partida): em interpretacao197.choose(), register(score)
decide a zona só pela média de MIDI ponderada por duração; se a zona não é
'firm', a função retorna na hora — low/open/high NUNCA consultam a guia nem a
letra. Isso força agudos (zona 'high') mesmo quando a intenção/guia pede voz
cheia (peito), que é exatamente o "falsete fino" que Roberto rejeitou.
"""
import numpy as np

ZONES = ('low', 'mid', 'firm', 'open', 'high')


def require(test, message):
    if not test:
        raise ValueError(message)


def register(score):
    """Média de MIDI ponderada por duração, só das palavras (pausas fora).
    Espelha interpretacao197.register(score)."""
    notes = [(note, dur) for word, note, dur in score if word]
    require(notes, 'Partitura sem palavras cantadas.')
    total = sum(d for _, d in notes)
    mean = sum(n * d for n, d in notes) / total
    if mean < 53:
        zone = 'low'
    elif mean < 58:
        zone = 'firm'
    elif mean < 65:
        zone = 'open'
    else:
        zone = 'high'
    return zone, mean, notes, total


def guide_projection(guide, win=1200, hop=480, lo_band=(4, 45), hi_band=(45, 180),
                      strong_percentile=60):
    """Projeção espectral (FFT Hann) do guia: razão em dB entre a banda alta
    (bins hi_band, timbre mais 'firm'/pressionado) e a banda baixa (bins
    lo_band, timbre mais 'mid'/solto), mediana só dos quadros fortes.
    Espelha a lógica descrita dentro do ramo 'firm' de choose().
    Retorna (razao_db, n_quadros_fortes); (None, 0) se guia ausente/curto demais.
    """
    if guide is None or len(guide) < win:
        return None, 0
    window = np.hanning(win)
    n = (len(guide) - win) // hop + 1
    if n <= 0:
        return None, 0
    energies = np.empty(n)
    for i in range(n):
        seg = guide[i * hop:i * hop + win] * window
        energies[i] = np.sum(np.abs(np.fft.rfft(seg)) ** 2)
    threshold = np.percentile(energies, strong_percentile)
    ratios = []
    for i in range(n):
        if energies[i] < threshold:
            continue
        seg = guide[i * hop:i * hop + win] * window
        mag = np.abs(np.fft.rfft(seg)) + 1e-9
        db = 20 * np.log10(mag)
        lo = np.mean(db[lo_band[0]:lo_band[1]])
        hi = np.mean(db[hi_band[0]:hi_band[1]])
        ratios.append(hi - lo)
    if not ratios:
        return None, 0
    return float(np.median(ratios)), len(ratios)


def relative_position(value, anchor_lo, anchor_hi):
    if anchor_hi == anchor_lo:
        return 0.5
    return (value - anchor_lo) / (anchor_hi - anchor_lo)


def choose_legacy(score, guide_ratio_db=None, n_strong=0, mid_anchor=None, firm_anchor=None):
    """Reprodução fiel do bug: só a zona 'firm' consulta a guia."""
    zone, mean, notes, total = register(score)
    info = dict(mean=mean, zone_by_pitch=zone)
    if zone != 'firm':
        info['path'] = 'pitch_only'
        return zone, info
    if n_strong > 4 and mid_anchor is not None and firm_anchor is not None and guide_ratio_db is not None:
        rel = relative_position(guide_ratio_db, mid_anchor, firm_anchor)
        info['rel'] = rel
        if rel < .37:
            info['path'] = 'guide_projection'
            return 'mid', info
        if rel > .63:
            info['path'] = 'guide_projection'
            return 'firm', info
    strong = sum(d for n_, d in notes if n_ >= mean + 2)
    frac = strong / total
    info['path'] = 'fallback_duration'
    info['strong_frac'] = frac
    if frac >= .15 or mean >= 55:
        return 'firm', info
    return 'mid', info


def choose_fixed(score, guide_ratio_db=None, n_strong=0, anchors=None, max_jump=1):
    """Correção proposta: toda zona pode ser refinada pela guia, não só 'firm'.

    anchors: dict zona->razao_db de projeção (calibrado nas 5 referências
    enroladas). Sem guia utilizável ou sem âncoras, cai no comportamento por
    altura (idêntico ao legado nesse caso-base). max_jump limita o quanto a
    guia pode afastar a escolha da zona indicada pela altura, pra evitar que
    um trecho de guia anômalo jogue um trecho claramente grave direto pra
    'high', ou vice-versa — só refina uma zona vizinha por vez.
    """
    zone, mean, notes, total = register(score)
    info = dict(mean=mean, zone_by_pitch=zone)
    if guide_ratio_db is None or n_strong <= 4 or not anchors:
        info['path'] = 'pitch_only_no_guide'
        return zone, info
    candidates = {z: v for z, v in anchors.items() if v is not None}
    require(candidates, 'Nenhuma âncora de projeção disponível.')
    best = min(candidates, key=lambda z: abs(candidates[z] - guide_ratio_db))
    idx_pitch = ZONES.index(zone)
    idx_best = ZONES.index(best)
    if abs(idx_best - idx_pitch) > max_jump:
        step = 1 if idx_best > idx_pitch else -1
        best = ZONES[idx_pitch + step * max_jump]
    info['path'] = 'guide_projection_all_zones'
    info['picked_by_projection'] = min(candidates, key=lambda z: abs(candidates[z] - guide_ratio_db))
    return best, info


def choose(score, guide=None, mid_anchor=None, firm_anchor=None, anchors=None, legacy=True):
    """Ponto único de decisão. legacy=True reproduz o comportamento atual do
    Samsung (com o bug); legacy=False usa choose_fixed. Mesma assinatura de
    entrada nos dois modos, pra permitir comparação A/B determinística."""
    guide_ratio_db, n_strong = guide_projection(guide) if guide is not None else (None, 0)
    if legacy:
        return choose_legacy(score, guide_ratio_db, n_strong, mid_anchor, firm_anchor)
    return choose_fixed(score, guide_ratio_db, n_strong, anchors)


def select_zone(score, force=None, **kwargs):
    """Espelha sustenta197.render: force preenchido pula choose() inteiramente
    (rota manual antiga, sempre preservada)."""
    if force is not None:
        require(force in ZONES, 'Zona forçada inválida: ' + str(force))
        return force, dict(path='forced')
    return choose(score, **kwargs)
