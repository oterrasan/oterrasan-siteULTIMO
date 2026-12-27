# Earthsound · EARTH 83

**Para usar todos os motores, abra [Abrir Earthsound.cmd](Abrir%20Earthsound.cmd) no Windows.** Se já houver uma versão anterior aberta, faça backup e encerre o servidor anterior antes de abrir a atualização. O estúdio roda localmente no navegador. Não precisa de conta ou cartão.

## Ferramentas de produção

| Aba | Uso |
|---|---|
| Tomadas | Grave em WAV de ponto flutuante de 32 bits via AudioWorklet, com indicação de nota, desvio e pico no rodapé. A precisão da entrada depende da interface. O aplicativo usa o formato do navegador quando o PCM está indisponível. |
| Mesa | Encaminhe cada pista ao master ou a um dos quatro grupos. Ajuste volume, panorama e compressão dos grupos. Copie o efeito de uma pista e cole em outra. |
| Estúdio | Ajuste o andamento entre 0,5 e 2 vezes e o tom entre −12 e +12 semitons. Selecione a preservação de formantes para voz. Reduza ruído, sibilância ou estalos. O aplicativo cria uma pista independente. |
| Arranjo | Selecione os limites A e B ou um marcador. Repita a seção, feche o espaço ou insira uma pausa em todas as pistas de áudio. Marcadores e pontos de volume acompanham a edição. Vídeo e MIDI ficam independentes. |
| MIDI | Abra um arquivo SMF 0 ou 1 com divisão por pulsos ou envie a transcrição da aba Edição ao editor. Ajuste posição, altura, duração e intensidade. A transposição e a quantização afetam a pista MIDI selecionada. O editor guarda um documento MIDI por sessão. Exporte antes de abrir outro. A mixagem de áudio não sintetiza o MIDI. |
| Master | Meça o nível integrado e o pico verdadeiro. Ao criar o master, o programa salva a versão atual, aplica o alvo, mede de novo e coloca a saída em solo. Para preservar o nível medido, desmarque **Normalizar** ao exportar. Reabra a versão anterior para continuar a mixagem. |
| Projetos | Marque favoritos, nomeie pastas e traga uma ou mais pistas de outra versão para o cursor. A operação preserva o andamento da sessão de destino. |
| Exportar | Escolha WAV 16 ou 24 bits, WAV float 32, FLAC ou MP3 320 kbps para a mixagem ou a pista selecionada. O ZIP usa WAV 16 sem o master e sem processamento dos grupos. |

**Abertura direta** — dê dois cliques em Earthsound.html e use o Chrome. Essa edição funciona sem servidor para gravação, edição, afinação, transcrição de voz, mixer e exportação. A separação Demucs e o assistente Qwen exigem o iniciador abaixo. O modo direto e o modo servidor têm armazenamentos separados. Para trocar de modo, clique em Backup e abra o arquivo .earth em Projetos no outro modo.

**Abertura com os modelos locais**

Abra **Abrir Earthsound.cmd** nesta pasta. O navegador deve abrir http://127.0.0.1:41835/. Se a aba não aparecer, use esse endereço. Mantenha a janela do servidor aberta enquanto trabalha. Para encerrar, aguarde a indicação de salvamento, faça um backup e feche a janela do servidor.

O programa usa o Node e o Python do ambiente Codex deste Windows. A pasta motores traz as cópias locais de FFmpeg, NumPy e ONNX Runtime. A versão HTML direta não inclui os motores do servidor, nem a medição EBU ou os codecs externos. Use o mesmo navegador e perfil para recuperar a sessão. Trabalhe em uma única aba para evitar sobrescrever o rascunho. Preserve a pasta inteira. Este pacote é privado, destinado ao uso pessoal neste computador. Confira as licenças dos componentes antes de redistribuir.

## Primeira sessão

1. Importe uma voz isolada ou arraste arquivos para a tela. Cada um entra em pista própria no cursor. Para gravar, use fones e dê acesso ao microfone no navegador. O retorno começa desligado. A contagem é visual.
2. Salve uma versão antes de editar. Defina A e B em segundos ou mova o cursor e use os botões A e B. Para ensaiar em poucos segundos, selecione um clipe e use Aparar A–B. O áudio de origem continua no projeto enquanto o clipe existir.
3. Em Voz, use a correção cromática se a tonalidade for incerta. A segunda voz fica silenciada inicialmente. Os tratamentos silenciam a pista de origem inteira. Confira o botão M antes de avaliar os outros trechos. O botão S isola uma ou mais pistas. Espaço toca ou pausa.
4. Em Edição, use Transcrever voz em MIDI com uma voz isolada. Corrija as alturas na lista e salve o MIDI ou aplique as notas à voz antes de sair do painel. A aplicação cria uma nova pista. A edição temporária de notas não integra o backup.
5. Para usar a separação, comece com um trecho curto. O Demucs roda na CPU e pode demorar vários minutos. A interface aceita até cinco minutos por clipe na separação e dez minutos no tratamento vocal. Espere aparecer “Salvo localmente” antes de recarregar.
6. Na aba Master, escute e meça a saída. A normalização da exportação ajusta o pico amostral. Evite saturação nas pistas. Efeitos que ultrapassam o fim do último clipe podem ser cortados. Para preservar uma cauda, selecione um intervalo A–B mais longo e exporte esse intervalo.
7. Use **Salvar versão** para guardar um ponto de retorno. **Projetos** pesquisa títulos e reabre versões. **Backup** baixa um .earth com as fontes completas utilizadas, mesmo quando o trecho foi aparado. Para restaurar use **Projetos → Abrir backup**. O vídeo de referência permanece fora do pacote.

## Privacidade e armazenamento

As edições ficam em IndexedDB no perfil do navegador e podem desaparecer se os dados locais forem apagados. Áudios removidos da linha do tempo podem permanecer na base local. O backup e o ZIP podem conter material privado. O ZIP inclui pistas silenciadas com sinal e o texto da sessão. Para uma cópia só do resultado, use Exportar → Mixagem. O aplicativo não envia os arquivos a Suno, BandLab ou outro servidor externo.

## Validação desta entrega

- Teste local no Chrome com perfil temporário. Importação de uma cópia AIFC de 34.180.096 bytes. O motor nativo concluiu a gravação de 5.233.200 amostras por canal em 125 segundos. Pela interface, o teste que verificou salvamento e reabertura levou 149 segundos na separação. O navegador recuperou a origem e os quatro grupos. Esse ensaio verifica o fluxo técnico, sem avaliar a qualidade de isolamento em uma banda completa.
- Em um recorte de oito segundos, o ajuste de andamento a 1,25 e altura de −2 semitons produziu 6,400 segundos. O teste separado de master levou a entrada de −11,36 LUFS e −2,58 dBTP para −14,00 LUFS e −5,22 dBTP. Esses valores pertencem ao trecho de teste.
- A mesa conservou o volume do grupo ao recarregar. O editor MIDI reabriu as alterações de intensidade. A captação simulada produziu WAV float pelo servidor e usou o formato do navegador no HTML direto.
- Exportação WAV estéreo de 1.411.244 bytes, pico normalizado −1,0 dBFS e RMS −21,0 dBFS no trecho testado. Saída MIDI de 86 bytes com cabeçalho MThd e ZIP de 4.234.217 bytes. Não houve teste de importação em outra DAW.
- Exercitados reprodução, divisão, duplicação, reversão, desfazer, perfil de efeitos, pads, ponto de automação, medição, comando de marcador, recarga, restauração do backup e gravação com entrada simulada. Qwen respondeu a uma instrução curta localmente.
- Não houve aprovação auditiva, medição com microfone físico, validação de vídeo, controlador MIDI físico ou teste no Mac. A comparação de recursos e as diferenças estão em Comparativo.md.
- Os arquivos de teste e gravações pessoais não fazem parte da pasta de entrega. O catálogo incluído contém os 36 títulos históricos. Nenhuma música foi publicada ou gerada durante a validação.
