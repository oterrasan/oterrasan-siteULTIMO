"""Diagnósticos reutilizáveis sobre áudio já renderizado: desvio de oitava,
estabilidade de sustentação, e articulação (ataque breve vs. ruído contínuo
vs. silêncio/ausente — mesma métrica já validada nesta sessão para a
consoante final). Só numpy/scipy, sem dependência do motor. Rodar no Samsung
contra áudio real; aqui só com sintéticos, por instrução explícita."""
import numpy as np
from scipy.signal import butter, filtfilt


def require(test, message):
    if not test:
        raise ValueError(message)


def midi_to_hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def detect_octave_deviation(expected_note_midi, measured_f0_hz, tolerance_cents=80):
    """Separa desvio fino (afinação) de desvio de oitava (±12, ±24 semitons).
    measured_f0_hz: array de F0 (Hz), 0/NaN para quadros não sonoros (ignorados)."""
    f0 = np.asarray(measured_f0_hz, dtype=float)
    voiced = f0[np.isfinite(f0) & (f0 > 0)]
    if len(voiced) == 0:
        return dict(classe='sem_sinal_sonoro', n_quadros=0)
    expected_hz = midi_to_hz(expected_note_midi)
    cents = 1200 * np.log2(voiced / expected_hz)
    octave_shift = np.round(cents / 1200)
    fine_cents = cents - octave_shift * 1200
    frac_octave = np.mean(octave_shift != 0)
    frac_fine_off = np.mean(np.abs(fine_cents) > tolerance_cents)
    if frac_octave > .5:
        classe = 'desvio_de_oitava'
    elif frac_fine_off > .5:
        classe = 'desafinado_fino'
    else:
        classe = 'afinado'
    return dict(classe=classe, frac_octave=float(frac_octave), frac_fine_off=float(frac_fine_off),
                oitava_mediana=float(np.median(octave_shift)), n_quadros=len(voiced))


def detect_sustain_stability(f0_hz, frame_rate_hz, min_sustain_s=0.3):
    """Estabilidade de pitch ao longo de uma nota sustentada: desvio padrão em
    cents e tendência de deriva (regressão linear). Quadros não sonoros (<=0)
    são ignorados; se sobrar pouco sinal sonoro, reporta isso em vez de arriscar
    uma conclusão sobre poucos quadros."""
    f0 = np.asarray(f0_hz, dtype=float)
    voiced_mask = np.isfinite(f0) & (f0 > 0)
    n_min = max(2, int(min_sustain_s * frame_rate_hz))
    if voiced_mask.sum() < n_min:
        return dict(classe='sustentacao_curta_demais', n_quadros_sonoros=int(voiced_mask.sum()))
    idx = np.flatnonzero(voiced_mask)
    f0v = f0[idx]
    cents = 1200 * np.log2(f0v / f0v[0])
    std_cents = float(np.std(cents))
    t = idx / frame_rate_hz
    slope = float(np.polyfit(t, cents, 1)[0]) if len(t) > 1 else 0.0
    classe = 'estavel' if std_cents < 40 else 'instavel'
    return dict(classe=classe, std_cents=std_cents, deriva_cents_por_s=slope, n_quadros_sonoros=int(voiced_mask.sum()))


def _envelope_db(x, rate, win_ms=5, hop_ms=2.5):
    win = max(1, int(rate * win_ms / 1000))
    hop = max(1, int(rate * hop_ms / 1000))
    n = max(0, (len(x) - win) // hop + 1)
    levels = np.empty(n)
    for i in range(n):
        seg = x[i * hop:i * hop + win]
        levels[i] = np.sqrt(np.mean(seg ** 2) + 1e-12)
    return 20 * np.log10(np.maximum(levels, 1e-9)), hop


def classify_tail(x, rate, band=None):
    """Ataque breve / ruído contínuo / silêncio-ausente, no trecho logo após
    uma vogal (p.ex. a consoante final). band=(lo_hz,hi_hz) filtra antes de
    classificar, pra separar um achado espectral específico (como o pico
    relatado em 3,5-9,5kHz) de energia de formante da vogal."""
    xf = x
    if band is not None:
        lo, hi = band
        sos_lo = lo / (rate / 2)
        sos_hi = min(hi / (rate / 2), 0.999)
        b, a = butter(4, [sos_lo, sos_hi], btype='band')
        xf = filtfilt(b, a, x)
    db, hop = _envelope_db(xf, rate)
    if len(db) < 4:
        return dict(classe='indefinido', motivo='trecho curto demais')
    peak = db.max()
    tail_end = np.mean(db[-max(2, len(db) // 6):])
    transiency = peak - tail_end
    half = peak - 6.0
    above = db > half
    runs = []
    i = 0
    while i < len(above):
        if above[i]:
            j = i
            while j < len(above) and above[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    longest = max((b2 - a2 for a2, b2 in runs), default=0)
    dur_half_ms = longest * hop / rate * 1000
    is_silent = peak < -40.0
    is_brief = (not is_silent) and transiency > 10.0 and dur_half_ms < 35
    classe = 'silencio/ausente' if is_silent else ('ataque_breve' if is_brief else 'ruido_continuo')
    return dict(classe=classe, pico_db=round(float(peak), 1), transiencia_db=round(float(transiency), 1),
                duracao_meio_pico_ms=round(float(dur_half_ms), 1))
