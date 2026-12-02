# Licenças dos dados e modelos

O **código** deste repositório está sob a licença MIT (ver [`LICENSE`](LICENSE)).
Os **dados** e **modelos** usados têm licenças próprias, listadas abaixo. Leia antes de redistribuir.

## Dados incluídos no repositório

| Caminho | Origem | Licença | O que fizemos |
|---|---|---|---|
| `data/flores101/` | [FLORES‑101](https://github.com/facebookresearch/flores) (Goyal et al., 2021), Meta AI. Baixado de `https://dl.fbaipublicfiles.com/flores101/dataset/flores101_dataset.tar.gz` (SHA‑256 `49fa8020…6cba6`) | **CC BY‑SA 4.0** | Cópia sem alterações dos splits `dev` e `devtest` de 15 idiomas (eng, deu, spa, ita, por, rus, fra, hin, dan, fin, jpn, kor, nld, swe, tur). O README original está em `data/flores101/README.orig`. |
| `data/stress/*.tsv` | Escrito para este projeto | **CC0 1.0** (domínio público) | 42 frases por idioma (en, pt, es, fr, de, it) para o teste de normalização de texto (E6), com as formas faladas aceitas. Nomes de pessoas e lugares são fictícios ou genéricos; e‑mails e sites usam domínios de exemplo (`example.*`, `exemplo.*`, `ejemplo.*`, `exemple.*`, `beispiel.*`, `esempio.*`), e os telefones são inventados. |
| `data/names/*.tsv` | Escrito para este projeto | **CC0 1.0** (domínio público) | 10 frases por idioma (en, pt, es) com nomes estrangeiros reais e comuns (pessoas famosas, cidades) e grafias fonéticas escritas à mão (E12). |
| `results/*.jsonl` | Gerado por este projeto | **CC BY‑SA 4.0** | Cada registro contém a frase de referência do FLORES‑101 (obra derivada, por isso herda CC BY‑SA) e a transcrição do ASR. Registros do E6 contêm frases do `data/stress` (CC0). |
| `docs/samples/*.wav` (se presentes) | Gerado pelo Kitten‑TTS 2 Nano | Apache‑2.0 (licença do modelo) | Amostras curtas de áudio sintetizado para o README. |

### Atribuição exigida pelo FLORES‑101

> Naman Goyal, Cynthia Gao, Vishrav Chaudhary, Peng‑Jen Chen, Guillaume Wenzek, Da Ju, Sanjana Krishnan, Marc'Aurelio Ranzato, Francisco Guzmán, Angela Fan. *The FLORES‑101 Evaluation Benchmark for Low‑Resource and Multilingual Machine Translation.* TACL, 2022. Dados sob CC BY‑SA 4.0.

As frases do FLORES‑101 vêm de artigos do Wikinews, Wikijunior e Wikivoyage (também CC BY‑SA), traduzidos por profissionais.

## Modelos (não incluídos; baixados do Hugging Face na primeira execução)

| Modelo | Revisão usada | Licença | Observação |
|---|---|---|---|
| [`KittenML/kitten-tts-2-nano`](https://huggingface.co/KittenML/kitten-tts-2-nano) | `0843ae6147` | **Apache‑2.0** | Modelo principal de TTS (17M parâmetros por idioma). |
| [`KittenML/kitten-tts-2-pico`](https://huggingface.co/KittenML/kitten-tts-2-pico) | `a5632deac7` | **Apache‑2.0** | Usado só no experimento E8. |
| [`KittenML/kitten-tts-2-mini`](https://huggingface.co/KittenML/kitten-tts-2-mini) | `8e89ae2a71` | **Apache‑2.0** | Usado só nos experimentos E8 e E9. |
| [`KittenML/kitten-asr-tiny`](https://huggingface.co/KittenML/kitten-asr-tiny) | `bbb155ad3b` | **não declarada no card** (em 2026‑12‑01) | Usado como juiz automático. Não redistribuímos os pesos. Antes de uso comercial, consulte a Stellon Labs. |
| Pacote Python [`kittenml`](https://pypi.org/project/kittenml/) 0.9.9 | — | Apache‑2.0 | SDK que carrega os modelos acima. |

O Kitten‑TTS 2 (o modelo "grande", 1,7B) usa a *Stellon Labs Community License*, mais restritiva, que **proíbe usar o áudio gerado para treinar outros modelos**. Este projeto **não** usa esse modelo, só as variantes minúsculas (Pico/Nano/Mini).

## O que você pode fazer

- Usar, modificar e redistribuir o **código**: MIT.
- Redistribuir `data/flores101/` e `results/`: sim, mantendo a atribuição acima e a mesma licença (CC BY‑SA 4.0).
- Usar `data/stress/` e `data/names/`: livremente (CC0).
- Áudio gerado com Pico, Nano ou Mini: Apache‑2.0.
