"""Earth Studio — candidato a motor nativo de áudio (FFmpeg) na nuvem.

AINDA NÃO ESTÁ em api/ — colocar este arquivo e seu requirements.txt sob
api/ quebrou o deploy de preview da Vercel (a implantação falhou logo
após a mudança, inclusive em um commit seguinte que só alterou um .md,
sem nenhum código novo — sinal de problema estrutural, não acaso).
Hipótese ainda não confirmada: a documentação atual da Vercel para
Python descreve um modelo novo, unificado (detecção automática de
framework, um requirements.txt só), diferente do modelo usado por
api/crm.py (um arquivo = uma função, convenção mais antiga); acrescentar
um segundo requirements.txt pode ter disparado essa detecção e
atrapalhado o crm.py. Fica aqui, fora de api/, até isso ser investigado
e testado sem risco para o deploy real.

Porta fiel da lógica de earth-studio/fonte-real/outputs/Earthsound/native.mjs
(ops edit/master/meter/encode; split fica de fora, depende de Demucs/ONNX e
roda hoje só localmente). FFmpeg vem do pacote `imageio-ffmpeg` (PyPI, MIT),
que empacota um binário real com os filtros necessários (afftdn, deesser,
adeclick, rubberband, loudnorm, alimiter) — confirmado nesta auditoria,
testado com requisições HTTP reais contra esta mesma classe `handler`.

Corpo direto (sem JSON) é só para clipes curtos, dentro do limite padrão de
corpo de requisição da Vercel (4.5 MB). Para áudio maior, o cliente envia o
áudio direto para o Vercel Blob e manda {"blob_url": "..."} aqui — caminho
oficialmente recomendado pela própria Vercel para corpos grandes.
"""
import json
import struct
import subprocess
import urllib.request
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG = None

MAX_DIRECT_BYTES = 4 * 1024 * 1024
MAX_AUDIO_BYTES = 44100 * 8 * 1800  # mesmo teto do motor local (1800s estéreo float32)
BLOB_HOST_SUFFIX = '.public.blob.vercel-storage.com'

CODECS = {
    'mp3': (['-c:a', 'libmp3lame', '-b:a', '320k', '-f', 'mp3'], 'audio/mpeg'),
    'flac': (['-c:a', 'flac', '-sample_fmt', 's32', '-f', 'flac'], 'audio/flac'),
    'wav24': (['-c:a', 'pcm_s24le', '-f', 'wav'], 'audio/wav'),
    'float': (['-c:a', 'pcm_f32le', '-f', 'wav'], 'audio/wav'),
    'raw': (['-f', 'f32le'], 'application/octet-stream'),
}


class APIError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(condition, message, status=400):
    if not condition:
        raise APIError(message, status)


def run_ffmpeg(data, filters, output_args):
    require(FFMPEG is not None, 'Motor FFmpeg indisponível nesta implantação.', 500)
    args = [FFMPEG, '-nostdin', '-hide_banner', '-nostats', '-loglevel', 'info',
            '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', 'pipe:0']
    if filters:
        args += ['-af', filters]
    args += ['-ar', '44100'] + output_args + ['pipe:1']
    try:
        proc = subprocess.run(args, input=data, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, timeout=270)
    except subprocess.TimeoutExpired:
        raise APIError('Processamento excedeu o tempo limite.', 504)
    log = proc.stderr.decode('utf-8', 'ignore')
    require(proc.returncode == 0, 'Falha no motor de áudio. ' + log[-220:], 500)
    return proc.stdout, log


def number(params, name, default, lo, hi):
    raw = params.get(name, [str(default)])[0]
    try:
        n = float(raw)
    except ValueError:
        raise APIError('Parâmetro fora da faixa.', 400)
    require(lo <= n <= hi, 'Parâmetro fora da faixa.', 400)
    return n


def measure(data, target, ceiling):
    loud = 'loudnorm=I=%s:LRA=11:TP=%s:print_format=json' % (target, ceiling)
    _, log = run_ffmpeg(data, loud, ['-f', 'null'])
    start, end = log.rfind('{'), log.rfind('}')
    require(start >= 0 and end > start, 'Não foi possível medir o áudio.', 400)
    return json.loads(log[start:end + 1])


def fetch_blob(url):
    try:
        host = urlparse(url).hostname or ''
        scheme = urlparse(url).scheme
    except ValueError:
        host, scheme = '', ''
    require(scheme == 'https' and host.endswith(BLOB_HOST_SUFFIX), 'URL de Blob inválida.', 400)
    with urllib.request.urlopen(url, timeout=25) as r:
        data = r.read(MAX_AUDIO_BYTES + 1)
    require(len(data) <= MAX_AUDIO_BYTES, 'Áudio excede o limite do motor (1800s estéreo).', 413)
    return data


def fix_wav_header(data):
    buf = bytearray(data)
    struct.pack_into('<I', buf, 4, len(buf) - 8)
    k = buf.find(b'data', 12)
    if k > 0:
        struct.pack_into('<I', buf, k + 4, len(buf) - k - 8)
    return bytes(buf)


def process(params, data):
    op = (params.get('op', ['']) or [''])[0]
    require(len(data) >= 8 and len(data) % 8 == 0 and len(data) <= MAX_AUDIO_BYTES,
            'Tamanho de áudio inválido.', 400)

    target = number(params, 'target', -14, -30, -7)
    ceiling = number(params, 'ceiling', -1.5, -6, -0.3)

    if op == 'meter':
        return json.dumps(measure(data, target, ceiling)).encode(), 'application/json'

    chain = []
    if op == 'edit':
        tempo = number(params, 'tempo', 1, 0.5, 2)
        pitch = number(params, 'pitch', 0, -12, 12)
        nr = number(params, 'noise', 0, 0, 36)
        de = number(params, 'deess', 0, 0, 1)
        if nr:
            chain.append('afftdn=nr=%s:nf=-42:tn=1' % nr)
        if de:
            chain.append('deesser=i=%s:m=0.5:f=0.5' % de)
        if (params.get('clicks', ['']) or [''])[0] == '1':
            chain.append('adeclick')
        if pitch or tempo != 1:
            preserve = 'preserved' if (params.get('preserve', ['']) or [''])[0] == '1' else 'shifted'
            chain.append('rubberband=tempo=%s:pitch=%s:pitchq=quality:formant=%s' % (
                tempo, 2 ** (pitch / 12), preserve))
        n = round(len(data) / 8 / tempo)
        chain.append('apad=whole_len=%d' % n)
        chain.append('atrim=end_sample=%d' % n)
    elif op == 'master':
        s = measure(data, target, ceiling)
        try:
            i, tp, lra, threshold, offset = (float(s[k]) for k in
                ('input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset'))
        except (KeyError, TypeError, ValueError):
            raise APIError('Use um trecho mais longo com sinal audível.', 400)
        loud = 'loudnorm=I=%s:LRA=11:TP=%s:print_format=json' % (target, ceiling)
        chain.append('%s:linear=true:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s' % (
            loud, i, tp, lra, threshold, offset))
        chain.append('aresample=44100')
        chain.append('alimiter=limit=%s:level=0:latency=1' % (10 ** (ceiling / 20)))
    elif op != 'encode':
        raise APIError('Operação desconhecida.', 400)

    fmt = (params.get('format', ['raw']) or ['raw'])[0]
    require(fmt in CODECS, 'Formato desconhecido.', 400)
    output_args, content_type = CODECS[fmt]
    out_bytes, _ = run_ffmpeg(data, ','.join(chain), output_args)
    require(len(out_bytes) > 0, 'Saída vazia.', 400)
    if fmt in ('wav24', 'float'):
        out_bytes = fix_wav_header(out_bytes)
    return out_bytes, content_type


class handler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(200, json.dumps({'ready': FFMPEG is not None}).encode(), 'application/json')

    def do_POST(self):
        try:
            params = parse_qs(urlparse(self.path).query)
            length = int(self.headers.get('Content-Length', 0) or 0)
            content_type = self.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                require(0 < length <= 4096, 'Corpo JSON inválido.', 400)
                body = json.loads(self.rfile.read(length) or b'{}')
                blob_url = body.get('blob_url') if isinstance(body, dict) else None
                require(isinstance(blob_url, str) and blob_url, 'blob_url ausente.', 400)
                data = fetch_blob(blob_url)
            else:
                require(0 < length <= MAX_DIRECT_BYTES,
                        'Envio direto limitado a %d MB; use blob_url para áudio maior.' % (
                            MAX_DIRECT_BYTES // (1024 * 1024)), 413)
                data = self.rfile.read(length)
            out_bytes, out_type = process(params, data)
            self.reply(200, out_bytes, out_type)
        except APIError as e:
            self.reply(e.status, str(e).encode('utf-8'), 'text/plain; charset=utf-8')
        except Exception as e:
            self.reply(500, ('Erro interno: ' + str(e)).encode('utf-8'), 'text/plain; charset=utf-8')
