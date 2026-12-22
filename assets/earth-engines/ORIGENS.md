# Componentes de áudio e inferência

- basic-rnn.bin contém as quatro partes consecutivas dos parâmetros de [Magenta MusicRNN basic_rnn](https://storage.googleapis.com/magentadata/js/checkpoints/music_rnn/basic_rnn/weights_manifest.json), sem alterações de valor. [Orientação de hospedagem](https://github.com/magenta/magenta-js/blob/master/music/checkpoints/README.md). Arquivo magenta-LICENSE.
- [wllama](https://github.com/ngxson/wllama) 2.3.7, distribuição npm @wllama/wllama, módulo ES e WASM single-thread. Arquivo wllama-LICENSE.
- [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) 1.20.1, distribuição npm onnxruntime-web, WASM SIMD e ES module. Arquivos ort-LICENSE e ort-notices.md.
- [demucs-web](https://github.com/timcsy/demucs-web) 1.0.2, fontes do pacote npm e licença em demucs/LICENSE.

Os modelos opcionais Qwen e Demucs são selecionados localmente pelo titular. Não estão neste pacote.
