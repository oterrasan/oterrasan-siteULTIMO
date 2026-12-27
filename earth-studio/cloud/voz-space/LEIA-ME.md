# Cantar com minha voz — Hugging Face Space (gratuito)

Esta pasta é a versão em nuvem do "Cantar com minha voz" (hoje só local,
via `Abrir Earthsound.cmd`). Testado nesta sessão: a lógica de letra →
sílaba → partitura (com e sem áudio-guia) roda e produz os mesmos
resultados da versão local — ver `app.py`, funções `lyrics`/`plan`,
copiadas sem alteração de `outputs/Earthsound/canto.py`.

**O que NÃO está testado nem incluído**, porque depende de arquivos
privados ou grandes demais para esta auditoria, e que precisam ser
colocados aqui manualmente (como arquivos privados do Space, nunca
públicos) antes disso funcionar de ponta a ponta:

1. `models/frontend.onnx`, `models/dit.onnx`, `models/vocos.onnx` — os
   mesmos três arquivos que `earth-studio/fonte-real/local-voice/sing.py`
   já usa localmente hoje. Copiar exatamente os mesmos, do ambiente do
   Codex — não são os pesos `.pt` oficiais crus do SoulX-Singer, são a
   conversão para ONNX que já existe e já funciona aí.
2. `profile.npz` — o perfil de voz do Roberto. Continua sendo gerado
   localmente (no ambiente do Codex, com o `enroll()` completo, que na
   cópia de revisão que recebi vem desativado por privacidade) — só
   precisa ser copiado para dentro deste Space depois de pronto.

## Passos para colocar no ar (gratuito)

1. Criar uma conta grátis em huggingface.co (se ainda não tiver).
2. Criar um Space novo, **privado**, SDK "Gradio", hardware "CPU Basic"
   (gratuito).
3. Enviar todos os arquivos desta pasta para o Space.
4. Enviar `models/frontend.onnx`, `models/dit.onnx`, `models/vocos.onnx`
   e `profile.npz` (item 1 e 2 acima) para dentro do mesmo Space.
5. O Space builda sozinho a partir do `requirements.txt` e sobe o
   `app.py`. Terminado, aparece sozinho um endereço (algo como
   `https://seu-usuario-nome-do-space.hf.space`).

Depois disso, o painel "Cantar com minha voz" do site (`painel-voz.js`)
pode chamar esse endereço em vez de `/voz-local`, em vez de depender do
computador ligado.
