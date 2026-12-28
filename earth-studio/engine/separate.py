"""Separação de instrumentos por overlap-add, com o modelo injetável.

Reescrito a partir do motor auditado (antigo separar.py) para separar duas
responsabilidades:

1. `overlap_add_separate()` — o driver genérico de sobreposição/janelamento
   (fatiar em blocos, aplicar uma transformação por bloco, remontar com
   rampa triangular). Isto é testável de verdade aqui, sem precisar do
   modelo Demucs real.
2. `demucs_feature_transform()` — a conversão específica para o formato de
   entrada/saída do modelo ONNX do Demucs (FFT, reshape, chamada ao
   modelo). Esta parte foi portada da versão auditada SEM alteração de
   lógica, mas **não pôde ser testada nesta sessão**: o arquivo do modelo
   (`modelos/demucs.onnx`) não está disponível neste ambiente. Qualquer
   mudança aqui precisa ser validada com o modelo real antes de ir para
   produção — não aceite isto como testado só porque o arquivo roda.

Entrada: áudio estéreo float32 intercalado a 44100 Hz, lido de stdin.
Saída: 4 fontes (voz, bateria, baixo, outros) × 2 canais, nessa ordem,
escritas em stdout.
"""
import sys
import time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

LENGTH = 343980
HOP = 1024
STRIDE = 257985
MAX_SECONDS = 600
RATE = 44100


def overlap_add_separate(audio, transform, length=LENGTH, stride=STRIDE, progress=None):
    """Percorre `audio` (2, n) em blocos de `length` amostras, deslocando
    `stride` por vez, aplica `transform(block)` -> (sources, 2, length) em
    cada bloco, e remonta com rampa triangular (Hann linear) para evitar
    descontinuidades nas junções. Retorna (sources, 2, n).

    `transform` deve devolver EXATAMENTE `length` amostras por canal — é
    responsabilidade do chamador (aqui, demucs_feature_transform) garantir
    isso para o bloco cheio; blocos finais menores são preenchidos com
    zero antes de chamar `transform` e cortados depois.
    """
    n = audio.shape[1]
    if not (0 < n <= RATE * MAX_SECONDS):
        raise ValueError(f'Áudio deve ter entre 0 e {MAX_SECONDS} segundos.')
    weights = np.zeros(n, 'f')
    out = None
    for i in range(0, n, stride):
        stop = min(n, i + length)
        m = stop - i
        x = np.zeros((2, length), 'f')
        x[:, :m] = audio[:, i:stop]
        result = transform(x)
        if out is None:
            out = np.zeros((result.shape[0], 2, n), 'f')
        ramp = np.minimum(np.arange(1, m + 1), np.arange(m, 0, -1)).clip(max=length - stride).astype('f')
        out[:, :, i:stop] += result[:, :, :m] * ramp
        weights[i:stop] += ramp
        if progress:
            progress(stop, n)
        if stop == n:
            break
    for k in range(out.shape[0]):
        out[k] /= weights
        if not np.isfinite(out[k]).all():
            raise ValueError('Sinal inválido na fonte %d (divisão por peso zero ou modelo instável).' % k)
    return out


def demucs_feature_transform(model, hop=HOP, length=LENGTH):
    """Fecha sobre `model` (sessão onnxruntime) e devolve a função de
    transformação de um bloco, no formato esperado por overlap_add_separate.
    Lógica portada sem alteração do motor auditado — NÃO validada nesta
    sessão contra o modelo real (ver aviso no topo do arquivo).
    """
    win = np.hanning(4097)[:-1].astype('f')

    def frames(x):
        return sliding_window_view(x, 4096, axis=-1)[..., ::hop, :]

    def transform(x):
        z = np.pad(x, ((0, 0), (1536, 1536 + 336 * hop - length)), mode='reflect')
        spec = np.fft.rfft(frames(z) * win, norm='ortho')[:, :, :2048].transpose(0, 2, 1)
        features = np.stack([spec.real, spec.imag], axis=1).reshape(1, 4, 2048, 336)
        freq, base = model.run(None, {'input': x[None], 'x': np.ascontiguousarray(features, dtype='f')})
        freq = freq.reshape(4, 2, 2, 2048, 336)
        spec2 = (freq[:, :, 0] + 1j * freq[:, :, 1]).transpose(0, 1, 3, 2)
        vals = np.fft.irfft(spec2, n=4096, norm='ortho') * win
        total = np.zeros((4, 2, 339 * hop), 'f')
        norm = np.zeros(total.shape[-1], 'f')
        for j in range(336):
            a = j * hop
            total[:, :, a:a + 4096] += vals[:, :, j]
            norm[a:a + 4096] += win ** 2
        region = slice(1536, 1536 + length)
        return base[0] + total[:, :, region] / norm[region]

    return transform


def main():
    import onnxruntime as ort
    start = time.monotonic()
    audio = np.frombuffer(sys.stdin.buffer.read(), '<f4').reshape(-1, 2).T
    opts = ort.SessionOptions()
    opts.enable_cpu_mem_arena = False
    opts.enable_mem_pattern = False
    opts.intra_op_num_threads = 4
    opts.inter_op_num_threads = 1
    opts.add_session_config_entry('session.intra_op.allow_spinning', '0')
    model = ort.InferenceSession('modelos/demucs.onnx', opts, providers=['CPUExecutionProvider'])
    transform = demucs_feature_transform(model)

    def progress(stop, n):
        print(f'{stop}/{n} {time.monotonic() - start:.1f}s', file=sys.stderr, flush=True)

    out = overlap_add_separate(audio, transform, progress=progress)
    for k in [3, 0, 1, 2]:
        sys.stdout.buffer.write(memoryview(out[k]).cast('B'))


if __name__ == '__main__':
    main()
