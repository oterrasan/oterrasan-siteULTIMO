"""Earth Studio — "Cantar com minha voz" como Hugging Face Space (SoulX-Singer).

Porta a inferência de ../../fonte-real/outputs/Earthsound/canto.py (as
funções lyrics/plan, copiadas aqui sem alteração de lógica — testadas
nesta sessão, inclusive o caminho com áudio-guia real) para uma interface
Gradio, para rodar de graça na nuvem (Space privado, nível gratuito
"CPU Basic") em vez de só no computador local via Abrir Earthsound.cmd.

O que este Space AINDA PRECISA RECEBER, e que eu não tenho e não inventei:
  - models/frontend.onnx, models/dit.onnx, models/vocos.onnx — os MESMOS
    arquivos que earth-studio/fonte-real/local-voice/sing.py já usa hoje,
    localmente. Não são os pesos .pt oficiais crus do SoulX-Singer — são
    a conversão para ONNX que já existe e já roda no ambiente de Codex;
    a ideia é copiar essa conversão para cá, não gerar uma nova.
  - profile.npz — o perfil de voz do Roberto (voz de referência + tokens),
    produzido pelo enroll() que só existe, completo, no ambiente do
    Codex (na cópia de revisão que recebi, essa função vem desativada
    por privacidade). Gerar isso continua acontecendo localmente, uma
    vez só; só a parte de CANTAR (usada toda vez) muda para a nuvem.

sing.py e ref/utils/phoneme/phone_set.json, ao lado deste arquivo, são
cópias fiéis dos originais em local-voice/ — nenhuma linha alterada.
"""
import re
from pathlib import Path

import gradio as gr
import numpy as np
import cmudict
import parselmouth as pm

import sing

ROOT = Path(__file__).resolve().parent
PROFILE_PATH = ROOT / 'profile.npz'


def require(test, message):
    if not test:
        raise ValueError(message)


# --- letra -> sílaba -> partitura (cópia fiel de outputs/Earthsound/canto.py) ---

def lyrics(text):
    require(isinstance(text, str) and 0 < len(text.strip()) <= 250, 'Escreva até 250 caracteres.')
    text = text.lower().replace('\u2019', "'")
    require(not re.search(r"[^a-z' ,.!?\n\-]", text), 'Use palavras em inglês, sem números ou marcações.')
    lex = cmudict.dict()
    parts = []
    for group in re.split(r'[,!?.\n]+', text):
        line = []
        for word in re.findall("[a-z]+(?:'[a-z]+)?", group):
            require(word in lex, 'Pronúncia ausente para "' + word + '". Experimente uma grafia fonética.')
            phon = lex[word][0]
            vowels = [i for i, p in enumerate(phon) if p[-1].isdigit()]
            require(vowels, 'Sem vogais para ' + word)
            cuts = [0] + [max(a + 1, b - 1) for a, b in zip(vowels, vowels[1:])] + [len(phon)]
            line.extend([(word if j == 0 else '+' + word, phon[a:b]) for j, (a, b) in enumerate(zip(cuts, cuts[1:]))])
        if line:
            parts.append(line)
    require(0 < sum(map(len, parts)) <= 32, 'Use de 1 a 32 sílabas por tomada.')
    return parts


def plan(lines, bpm, shift, guide):
    seq = [x for line in lines for x in line]
    pron = {}
    for w, ph in seq:
        k = w.lstrip('+')
        if not w.startswith('+'):
            pron[k] = []
        pron[k].append(' '.join(ph))
    if guide is not None:
        raw = guide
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
    else:
        beat = 3000 / bpm
        score = [['', 0, 9]]
        for j, line in enumerate(lines):
            for i, (w, ph) in enumerate(line):
                strong = any(p.endswith('1') for p in ph)
                last = i == len(line) - 1
                steps = [0, 3, 5, 7, 5, 3, 2, 0] if j % 2 == 0 else [5, 3, 2, 0, 3, 2, 0, -2]
                note = 52 + shift + (0 if last else steps[i % 8])
                dur = max(len(ph) + 5, round(beat * (1.32 if last else .88 if strong else .55)))
                score.append([w, note, dur])
            score.append(['', 0, round(.52 * beat)])
    require(sum(e[2] for e in score) <= 1000, 'Passe uma frase menor ou aumente o andamento. Limite de 20 segundos.')
    return score, pron


def reference():
    require(PROFILE_PATH.exists(), 'profile.npz ainda não foi colocado neste Space.')
    import json
    with np.load(PROFILE_PATH, allow_pickle=False) as data:
        return data['voice'], json.loads(str(data['tokens']))


# --- modelos carregados uma vez só, na primeira chamada ---
_cache = {}


def _lazy_load():
    if 'frontend' not in _cache:
        for f in ('frontend.onnx', 'dit.onnx', 'vocos.onnx'):
            require((ROOT / 'models' / f).exists(), 'models/' + f + ' ainda não foi colocado neste Space.')
        _cache['voice'], _cache['ref'] = reference()
        _cache['frontend'] = sing.model('frontend')
        _cache['dit'] = sing.model('dit')
        _cache['vocos'] = sing.model('vocos')


def _guide_from_gradio(audio):
    if audio is None:
        return None
    sr, data = audio
    data = np.asarray(data)
    if data.dtype.kind == 'i':
        data = data.astype('f') / (2 ** (data.dtype.itemsize * 8 - 1))
    else:
        data = data.astype('f')
    if data.ndim > 1:
        data = data.mean(axis=1)
    from scipy.signal import resample_poly
    return resample_poly(data, 24000, sr).astype('<f4')


def cantar(texto, modo, audio_guia, bpm, altura, qualidade, seed):
    try:
        _lazy_load()
        bpm = int(bpm)
        shift = int(altura)
        seed = int(seed)
        require(60 <= bpm <= 160 and -7 <= shift <= 7, 'Parâmetros inválidos.')
        guide = _guide_from_gradio(audio_guia) if modo == 'Seguir áudio-guia' else None
        score, pron = plan(lyrics(texto), bpm, shift, guide)
        inputs = sing.encode(_cache['ref'], score, pron)
        p = sing.mel(_cache['voice'])
        cond = _cache['frontend'].run(None, inputs)[0]
        steps = 18 if qualidade == 'Detalhada (mais lenta)' else 10
        z = sing.sample(_cache['dit'], p, cond, steps, seed, 2.5)
        y = sing.decode(_cache['vocos'], z)
        require(np.isfinite(y).all() and np.mean(y * y) > 1e-6, 'Renderização sem áudio útil.')
        return (sing.RATE, y), 'Pronto.'
    except ValueError as err:
        return None, 'Aviso: ' + str(err)


with gr.Blocks(title='Cantar com minha voz — Earth Studio') as demo:
    gr.Markdown('## Cantar com minha voz\nPerfil vocal local de Roberto Terrasan · SoulX-Singer')
    with gr.Row():
        with gr.Column():
            texto = gr.Textbox(label='Letra (em inglês, até 250 caracteres)', lines=3)
            modo = gr.Radio(['Automática', 'Seguir áudio-guia'], value='Automática', label='Melodia')
            audio_guia = gr.Audio(label='Áudio-guia (0,5 a 20s, só se "Seguir áudio-guia")', type='numpy')
            bpm = gr.Slider(60, 160, value=100, step=1, label='Andamento (BPM)')
            altura = gr.Slider(-7, 7, value=0, step=1, label='Altura (semitons)')
            qualidade = gr.Radio(['Teste (mais rápida)', 'Detalhada (mais lenta)'], value='Teste (mais rápida)', label='Qualidade')
            seed = gr.Number(value=83, precision=0, label='Semente (seed)')
            botao = gr.Button('Cantar', variant='primary')
        with gr.Column():
            saida = gr.Audio(label='Resultado')
            status = gr.Textbox(label='Status', interactive=False)
    botao.click(cantar, [texto, modo, audio_guia, bpm, altura, qualidade, seed], [saida, status], api_name='cantar')

demo.queue()

if __name__ == '__main__':
    demo.launch()
