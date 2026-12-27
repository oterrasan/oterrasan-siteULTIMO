"""Earth Studio — ponte de "Cantar com minha voz" para a nuvem, de graça.

Usada por crm.py dentro de action=earth_voice, op=generate — só quando a
variável de ambiente EARTH_VOICE_SPACE_URL está configurada. Sem ela,
render() devolve (None, None) e quem chamou segue o caminho de sempre
(fila para o conector do Windows), sem nenhuma mudança de comportamento.

Faz, pela nuvem, o mesmo papel que hoje só o computador do titular faz:
recebe o pedido (letra, guia vocal opcional, parâmetros) e devolve o WAV
cantado, chamando o Space privado e gratuito do Hugging Face descrito em
earth-studio/cloud/voz-space/ (Gradio, hardware "CPU Basic", função
cantar() com api_name="cantar").

Formato da guia vocal recebida (quando presente): string base64 de PCM
float32 bruto, mono, 24000 Hz — exatamente o que o painel "Minha voz" do
navegador produz (verify19.mjs, função guide(): OfflineAudioContext a
24000 Hz, getChannelData(0).buffer, sem cabeçalho WAV nenhum). Convertida
aqui para um arquivo WAV temporário (só stdlib, sem numpy/scipy) porque o
Space só aceita um arquivo como entrada de áudio.
"""
import array
import base64
import os
import shutil
import tempfile
import wave

RATE = 24000


def configured():
    return bool(os.environ.get('EARTH_VOICE_SPACE_URL', '').strip())


def _write_wav_from_float32(path, raw_bytes, rate=RATE):
    count = len(raw_bytes) // 4
    floats = array.array('f')
    floats.frombytes(raw_bytes[:count * 4])
    ints = array.array('h', (max(-32768, min(32767, round(x * 32767))) for x in floats))
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(ints.tobytes())


def render(request):
    """request: dict com text, bpm, shift, quality (bool), seed, guide (opcional, base64).
    Devolve (wav_base64, None) em sucesso, (None, mensagem_de_erro) em
    falha, ou (None, None) se a nuvem não estiver configurada."""
    url = os.environ.get('EARTH_VOICE_SPACE_URL', '').strip()
    if not url:
        return None, None
    token = os.environ.get('EARTH_VOICE_SPACE_TOKEN', '').strip() or None

    tmpdir = tempfile.mkdtemp(prefix='earthvoice-')
    try:
        guide_path = None
        if request.get('guide'):
            try:
                raw = base64.b64decode(request['guide'], validate=True)
            except Exception:
                return None, 'Guia inválida.'
            guide_path = os.path.join(tmpdir, 'guide.wav')
            _write_wav_from_float32(guide_path, raw)

        from gradio_client import Client, handle_file
        client = Client(url, token=token)
        result = client.predict(
            request.get('text', ''),
            'Seguir áudio-guia' if guide_path else 'Automática',
            handle_file(guide_path) if guide_path else None,
            int(request.get('bpm', 100)),
            int(request.get('shift', 0)),
            'Detalhada (mais lenta)' if request.get('quality') else 'Teste (mais rápida)',
            int(request.get('seed', 0)),
            api_name='/cantar',
        )
        audio_out, status = result
        if not audio_out:
            return None, (status or 'Não foi possível gerar o canto.')[:190]
        path = audio_out['path'] if isinstance(audio_out, dict) else audio_out
        with open(path, 'rb') as f:
            wav = f.read()
        if not wav.startswith(b'RIFF'):
            return None, 'O Space devolveu um formato de áudio inesperado.'
        return base64.b64encode(wav).decode('ascii'), None
    except Exception as err:
        return None, ('Falha ao falar com o Space na nuvem: ' + str(err))[:190]
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
