"""Earth Studio — "Referência de estilo" (nunca áudio de terceiros).

Pedido do titular: poder digitar o nome de um artista/banda/música, OU
colar um link do YouTube, e receber uma SUGESTÃO de andamento, tom e
gênero para orientar uma composição nova (voz e melodia do próprio
usuário, no motor já existente de "Montar uma base em camadas").

O que este módulo NUNCA faz, por decisão deliberada, não por limitação
técnica: baixar ou processar o áudio/vídeo de uma gravação comercial de
terceiros. Isso violaria os Termos de Serviço do YouTube e, no Brasil,
a Lei 9.610/98 (direito autoral sobre a gravação), além de poder
esbarrar em direito de imagem e voz do artista — é o mesmo fundamento
dos processos movidos por gravadoras (Universal, Sony, Warner) contra a
Suno e a Udio em 2024, por treinarem com gravações comerciais protegidas.

Por isso, de um link do YouTube só se lê o TÍTULO e o CANAL (texto
público, via o endpoint oficial e gratuito de oEmbed do próprio
YouTube — https://oembed.com, adotado pelo YouTube para prévias de
link; não precisa de chave e não baixa vídeo nem áudio). Esse texto, e
o texto digitado livremente, alimentam a MESMA tabela heurística de
gênero/andamento abaixo.

IMPORTANTE, como o próprio Codex observou ao revisar este recurso:
título e nome de artista sozinhos NÃO comprovam o BPM ou o tom reais de
uma música. O resultado é sempre rotulado como estimativa, e os campos
do Ateliê continuam editáveis manualmente antes de "Montar base".
"""
import json
import re
import unicodedata
import urllib.request
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, quote


class APIError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(condition, message, status=400):
    if not condition:
        raise APIError(message, status)


def strip_accents(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')


def normalize(text):
    text = strip_accents((text or '').lower())
    return re.sub(r'[^a-z0-9 ]+', ' ', text)


# style: índice em ['Balada acústica','Pop','Rock','Eletrônica','Valsa'],
# o mesmo array usado por web/atelier.js. mood: 0=Maior, 1=Menor.
# bpm: estimativa típica do estilo/artista (não da faixa específica).
# Classificação de gênero é fato público (o mesmo tipo de dado de uma
# ficha técnica/Wikipedia) — nenhuma letra, melodia ou áudio é reproduzido.
GENRE_KEYWORDS = [
    (['bossa nova', 'joao gilberto', 'tom jobim', 'baden powell'], 0, 0, 132),
    (['balada', 'piano ballad', 'adele', 'elton john', 'coldplay'], 0, 1, 72),
    (['mpb', 'caetano veloso', 'gilberto gil', 'chico buarque', 'gal costa', 'djavan', 'marisa monte'], 0, 0, 96),
    (['samba', 'pagode', 'zeca pagodinho', 'beth carvalho'], 1, 0, 100),
    (['axe', 'ivete sangalo', 'claudia leitte', 'bahia'], 1, 0, 128),
    (['sertanejo', 'henrique e juliano', 'jorge e mateus', 'gusttavo lima', 'marilia mendonca'], 1, 0, 120),
    (['funk carioca', 'funk', 'mc', 'anitta'], 3, 0, 130),
    (['pop', 'taylor swift', 'ed sheeran', 'ariana grande', 'dua lipa', 'bruno mars'], 1, 0, 104),
    (['rock', 'legiao urbana', 'titas', 'capital inicial', 'imagine dragons', 'linkin park', 'foo fighters', 'nirvana', 'guns n roses', 'queen'], 2, 1, 112),
    (['punk', 'ramones', 'sex pistols'], 2, 1, 165),
    (['metal', 'metallica', 'iron maiden', 'black sabbath'], 2, 1, 130),
    (['reggae', 'bob marley', 'natiruts'], 0, 0, 84),
    (['eletronica', 'edm', 'house', 'techno', 'avicii', 'daft punk', 'alok', 'calvin harris'], 3, 0, 124),
    (['valsa', 'waltz'], 4, 0, 90),
    (['forro', 'luiz gonzaga'], 1, 0, 110),
    (['gospel', 'louvor'], 0, 0, 80),
    (['rap', 'hip hop', 'racionais', 'emicida'], 2, 1, 92),
    (['jazz'], 0, 1, 120),
]

STYLE_NAMES = ['Balada acústica', 'Pop', 'Rock', 'Eletrônica', 'Valsa']
MOOD_NAMES = ['Maior • aberto', 'Menor • introspectivo']


def match_style(raw_text):
    text = normalize(raw_text)
    require(bool(text.strip()), 'Escreva um nome ou cole um link.', 400)
    best = None
    for keywords, style, mood, bpm in GENRE_KEYWORDS:
        for kw in keywords:
            if kw in text:
                score = len(kw)
                if best is None or score > best[0]:
                    best = (score, keywords[0], style, mood, bpm)
    if best is None:
        return {
            'matched': None,
            'style': 1, 'styleName': STYLE_NAMES[1],
            'mood': 0, 'moodName': MOOD_NAMES[0],
            'bpm': 100,
            'note': 'Não reconheci um gênero a partir de "%s". Usei um padrão neutro '
                    '(Pop, Maior, 100 BPM) — ajuste os campos abaixo como preferir.' % raw_text.strip()[:80],
        }
    _, label, style, mood, bpm = best
    return {
        'matched': label,
        'style': style, 'styleName': STYLE_NAMES[style],
        'mood': mood, 'moodName': MOOD_NAMES[mood],
        'bpm': bpm,
        'note': 'Estimativa a partir de "%s" (reconhecido como %s). Título e artista não '
                'comprovam o andamento real da faixa — ajuste os campos abaixo como preferir.'
                % (raw_text.strip()[:80], label),
    }


YOUTUBE_HOSTS = {'www.youtube.com', 'youtube.com', 'm.youtube.com', 'music.youtube.com', 'youtu.be'}


def youtube_title_author(url):
    parsed = urlparse(url)
    require(parsed.scheme == 'https', 'Use um link do YouTube com https.', 400)
    require(parsed.hostname in YOUTUBE_HOSTS, 'Isso não parece um link do YouTube.', 400)
    oembed_url = 'https://www.youtube.com/oembed?url=' + quote(url, safe='') + '&format=json'
    req = urllib.request.Request(oembed_url, headers={'User-Agent': 'Earthsound-StyleReference/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            require(resp.status == 200, 'YouTube não reconheceu esse link.', 400)
            data = json.loads(resp.read(1 << 20))
    except APIError:
        raise
    except Exception:
        raise APIError('Não consegui ler esse link do YouTube agora. Tente o nome do artista/música direto.', 502)
    title = data.get('title') or ''
    author = data.get('author_name') or ''
    require(title or author, 'O YouTube não retornou título para esse link.', 400)
    return title, author


class handler(BaseHTTPRequestHandler):
    def reply(self, status, body):
        payload = json.dumps(body).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        self.reply(200, {'ready': True})

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length', 0) or 0)
            require(0 < length <= 4096, 'Corpo inválido.', 400)
            body = json.loads(self.rfile.read(length) or b'{}')
            require(isinstance(body, dict), 'Corpo inválido.', 400)
            mode = body.get('mode')
            if mode == 'youtube':
                url = body.get('url')
                require(isinstance(url, str) and url, 'url ausente.', 400)
                title, author = youtube_title_author(url)
                result = match_style(title + ' ' + author)
                result['source'] = {'title': title, 'author': author}
            elif mode == 'text':
                text = body.get('text')
                require(isinstance(text, str) and text, 'text ausente.', 400)
                result = match_style(text)
                result['source'] = {'title': text, 'author': ''}
            else:
                raise APIError('mode precisa ser "text" ou "youtube".', 400)
            self.reply(200, result)
        except APIError as e:
            self.reply(e.status, {'error': str(e)})
        except Exception as e:
            self.reply(500, {'error': 'Erro interno: ' + str(e)})
