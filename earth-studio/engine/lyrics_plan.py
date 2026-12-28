"""Planejamento de letra -> sílabas -> notas, para canto sintetizado.

Reescrito a partir do motor auditado (antigo planejamento-vocal.py),
separado em:

1. `split_syllables()` — quebra a letra em sílabas usando o CMU Pronouncing
   Dictionary. Pura, sem áudio, **testada de verdade** nesta sessão
   (cmudict instalado via PyPI, pacote de dados aberto, sem custo).
2. `plan_without_guide()` — distribui as sílabas no tempo usando só o BPM,
   sem nenhuma gravação de referência. Pura, **testada de verdade**.
3. `plan_with_guide()` — alinha as sílabas a uma gravação-guia real (usa
   detecção de pitch via Praat/parselmouth). Portada sem alteração de
   lógica, mas **NÃO testada nesta sessão**: parselmouth não está
   instalado neste ambiente e não foi instalado sem necessidade
   comprovada (é uma biblioteca grande, com binários compilados do
   Praat — diferente de cmudict, que é só dados abertos). Antes de usar
   em produção, instalar parselmouth num ambiente de teste e validar
   com uma guia real.
"""
import re


class PlanError(Exception):
    pass


def require(ok, message):
    if not ok:
        raise PlanError(message)


def split_syllables(text, lexicon):
    """
    @param text letra em inglês, até 250 caracteres, só letras/apóstrofo/pontuação básica
    @param lexicon dict palavra(minúscula) -> lista de pronúncias CMU (ex.: cmudict.dict())
    @returns list[list[tuple[str, list[str]]]] uma lista de linhas; cada linha é uma lista
             de (rótulo_da_sílaba, fonemas); rótulo tem prefixo '+' para sílabas que
             continuam a mesma palavra (sem novo ataque de pronúncia)
    """
    require(isinstance(text, str) and 0 < len(text.strip()) <= 250, 'Escreva até 250 caracteres.')
    text = text.lower().replace('\u2019', "'")
    require(not re.search(r"[^a-z' ,.!?\n\-]", text), 'Use palavras em inglês, sem números ou marcações.')
    parts = []
    for group in re.split(r'[,!?.\n]+', text):
        line = []
        for word in re.findall("[a-z]+(?:'[a-z]+)?", group):
            require(word in lexicon, 'Pronúncia ausente para “' + word + '”. Experimente uma grafia fonética.')
            phon = lexicon[word][0]
            vowels = [i for i, p in enumerate(phon) if p[-1].isdigit()]
            require(vowels, 'Sem vogais para ' + word)
            cuts = [0] + [max(a + 1, b - 1) for a, b in zip(vowels, vowels[1:])] + [len(phon)]
            line.extend([(word if j == 0 else '+' + word, phon[a:b]) for j, (a, b) in enumerate(zip(cuts, cuts[1:]))])
        if line:
            parts.append(line)
    require(0 < sum(map(len, parts)) <= 32, 'Use de 1 a 32 sílabas por tomada.')
    return parts


def plan_without_guide(lines, bpm, shift):
    """Distribui as sílabas no tempo só pelo andamento (sem gravação-guia).
    @returns list[[rótulo, nota_midi, duração_em_quadros_de_10ms]]
    """
    beat = 3000 / bpm
    score = [['', 0, 9]]
    for j, line in enumerate(lines):
        for i, (w, ph) in enumerate(line):
            strong = any(p.endswith('1') for p in ph)
            last = i == len(line) - 1
            steps = [0, 3, 5, 7, 5, 3, 2, 0] if j % 2 == 0 else [5, 3, 2, 0, 3, 2, 0, -2]
            note = 52 + shift + (0 if last else steps[i % 8])
            dur = max(len(ph) + 5, round(beat * (1.32 if last else 0.88 if strong else 0.55)))
            score.append([w, note, dur])
        score.append(['', 0, round(0.52 * beat)])
    require(sum(e[2] for e in score) <= 1000, 'Passe uma frase menor ou aumente o andamento. Limite de 20 segundos.')
    return score


def pronunciations_by_word(lines):
    seq = [x for line in lines for x in line]
    pron = {}
    for w, ph in seq:
        k = w.lstrip('+')
        if not w.startswith('+'):
            pron[k] = []
        pron[k].append(' '.join(ph))
    return pron


def plan_with_guide(lines, shift, guide_b64):
    """Alinha as sílabas a uma gravação-guia real via detecção de pitch
    (Praat/parselmouth). NÃO TESTADA NESTA SESSÃO — ver aviso no topo do
    arquivo. Lançará ImportError claro se parselmouth não estiver
    instalado, em vez de falhar de forma confusa.
    """
    try:
        import parselmouth as pm
    except ImportError as err:
        raise PlanError('parselmouth não está instalado neste ambiente. Esta função não foi validada nesta sessão.') from err
    import base64
    import numpy as np

    seq = [x for line in lines for x in line]
    raw = np.frombuffer(base64.b64decode(guide_b64, validate=True), dtype='<f4')
    require(12000 <= len(raw) <= 24000 * 20 and np.isfinite(raw).all(), 'A guia deve ter de 0,5 a 20 segundos.')
    pitch = pm.Sound(raw, 24000).to_pitch(.01, 65, 600)
    ticks = np.arange(round(len(raw) / 480)) * .02 + .01
    hz = np.interp(ticks, pitch.xs(), pitch.selected_array['frequency'])
    voiced = np.flatnonzero(hz > 60)
    require(len(voiced) >= max(12, 5 * len(seq)), 'Não encontrei canto suficiente na guia.')
    left = max(0, voiced[0] - 3)
    right = min(len(hz), voiced[-1] + 4)
    edges = [left]
    power = np.array([np.mean(s * s) for s in np.array_split(raw, len(hz))])
    for i in range(1, len(seq)):
        mid = voiced[int(i * len(voiced) / len(seq))]
        span = max(1, int(.32 * len(voiced) / len(seq)))
        lo = max(edges[-1] + 10, mid - span)
        hi = min(right - 10 * (len(seq) - i), mid + span)
        require(hi >= lo, 'A guia é curta para essa letra.')
        edges.append(lo + int(np.argmin(power[lo:hi + 1])))
    edges.append(right)
    score = []
    if left >= 3:
        score.append(['', 0, int(left)])
    else:
        edges[0] = 0
    if len(hz) - right < 3:
        edges[-1] = len(hz)
    for (w, ph), a, b in zip(seq, edges, edges[1:]):
        h = hz[a:b]
        good = np.flatnonzero(h > 60)
        require(len(good) > 0, 'Há uma pausa longa. Divida a guia em frases.')
        note = round(69 + 12 * np.log2(np.median(h[good]) / 440)) + shift
        require(30 <= note <= 88 and b - a >= len(ph) + 3, 'Revise a duração ou a altura da guia.')
        dur = int(b - a)
        rest = int(b - a - good[-1] - 1)
        if rest >= 9 and dur - rest >= len(ph) + 4:
            score.extend([[w, note, dur - rest], ['', 0, rest]])
        else:
            score.append([w, note, dur])
    if len(hz) - right >= 3:
        score.append(['', 0, int(len(hz) - right)])
    require(sum(e[2] for e in score) <= 1000, 'Passe uma frase menor ou aumente o andamento. Limite de 20 segundos.')
    return score
