"""Utilidades de perfil multi-referência: ganho de loudness entre buckets,
concatenação ref+score ao estilo perfil196.condition, e checagem de risco de
extrapolação de registro. Só numpy/stdlib, sem dependências do motor real."""
import numpy as np

HOP = 480


def require(test, message):
    if not test:
        raise ValueError(message)


def validate_reference_waveform(v, ref):
    """Espelha a checagem de perfil196.condition: len(v)==480*sum(d), finito."""
    total = sum(d for _, _, d in ref)
    require(len(v) == HOP * total, 'Referência com %d amostras, esperado %d.' % (len(v), HOP * total))
    require(np.isfinite(v).all(), 'Referência contém valores não finitos.')


def strip_open_restore(rpron, zone):
    """Espelha 'se open remove restore de rpron' — não muda o dicionário
    original, devolve uma cópia."""
    if zone != 'open' or not rpron or 'restore' not in rpron:
        return dict(rpron or {})
    out = dict(rpron)
    del out['restore']
    return out


def concat_encoded(ref_enc, score_enc, drop_leading=1):
    """Reconstrução do contrato descrito ('encode separado de ref e score e
    concatena note_pitch/note_type/note_text removendo os primeiros tokens,
    desloca mel2note e concatena f0_coarse'). IMPORTANTE: não tenho o
    perfil196.py real pra conferir byte a byte — confirme drop_leading contra
    o arquivo real antes de aplicar no Samsung; o padrão aqui é 1 (o token
    <PAD>/base inicial que encode() sempre antepõe a cada 'parte').

    Faz as checagens estruturais que a concatenação precisa satisfazer:
    comprimentos consistentes entre os arrays, índices de mel2note sempre
    dentro dos limites do texto concatenado.

    LIMITE CONHECIDO: isto só desloca corretamente entradas de mel2note que
    já apontam para um token real (>= drop_leading) no score. Uma entrada
    que aponte pro(s) token(s) removido(s) (ex.: quadros de sobra mapeados
    pro <PAD>/base, ver sing.py:70) não tem para onde ir depois do corte, e
    esta função NÃO detecta nem corrige esse caso — ela desloca mesmo assim,
    o que pode acabar reaproveitando por engano um token do fim do ref. Se o
    score tiver length com sobra (remainder != 0), confirme manualmente como
    perfil196.py trata isso antes de aplicar no Samsung; a mitigação mais
    simples é escolher length sem sobra (ver recomendação já registrada).
    """
    for key in ('note_text', 'note_type', 'note_pitch'):
        require(key in ref_enc and key in score_enc, 'Faltando campo ' + key)
    require(drop_leading >= 0, 'drop_leading inválido.')
    text = list(ref_enc['note_text']) + list(score_enc['note_text'][drop_leading:])
    kind = list(ref_enc['note_type']) + list(score_enc['note_type'][drop_leading:])
    pitch = list(ref_enc['note_pitch']) + list(score_enc['note_pitch'][drop_leading:])
    require(len(text) == len(kind) == len(pitch), 'Arrays de texto/tipo/pitch com tamanhos diferentes após concatenar.')

    shift = len(ref_enc['note_text']) - drop_leading
    idx = list(ref_enc['mel2note']) + [i + shift for i in score_enc['mel2note']]
    require(all(0 <= i < len(text) for i in idx), 'mel2note com índice fora dos limites após o deslocamento.')

    f0 = list(ref_enc['f0_coarse']) + list(score_enc['f0_coarse'])
    require(len(f0) == len(idx), 'f0_coarse não bate com mel2note em tamanho.')

    return dict(note_text=text, note_type=kind, note_pitch=pitch, mel2note=idx, f0_coarse=f0)


def loudness_gains(bucket_rms_db, target_db=None):
    """Ganho independente por bucket pra alcançar um alvo comum de RMS,
    endereçando 'cada trecho é normalizado por pico .82, sem equalização de
    loudness comprovada' — normalização por pico não garante loudness igual
    entre buckets com fator de crista (crest factor) diferente."""
    require(bucket_rms_db, 'Sem buckets para calcular ganho.')
    if target_db is None:
        target_db = float(np.median(list(bucket_rms_db.values())))
    return {b: 10 ** ((target_db - rms) / 20) for b, rms in bucket_rms_db.items()}, target_db


def register_extrapolation_risk(score, tested_range_midi):
    """Alerta quando a partitura pede notas fora da faixa já testada/gravada
    de um bucket (relevante para 'regressão nos graves' — grave demais pode
    estar fora de qualquer referência real, exigindo transposição mecânica
    que soa metálica, como já observado)."""
    notes = [note for word, note, dur in score if word]
    require(notes, 'Partitura sem palavras cantadas.')
    lo, hi = tested_range_midi
    below = [n for n in notes if n < lo]
    above = [n for n in notes if n > hi]
    return dict(
        risco='fora_da_faixa_testada' if (below or above) else 'dentro_da_faixa',
        abaixo=sorted(set(below)), acima=sorted(set(above)),
        faixa_testada=tested_range_midi,
    )
