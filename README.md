# Eco

**Fala de ida e volta com modelos minúsculos, tudo no seu computador.**

Eco liga dois modelos minúsculos da [Stellon Labs / KittenML](https://stellonlabs.com/): o **Kitten‑TTS 2 Nano** (17M parâmetros, ~17 MB, CPU) e o **Kitten‑ASR Tiny**. O texto vira áudio, o áudio vira texto, e a diferença mede o quanto a fala sintética é inteligível. A máquina vira o próprio juiz, e a mesma régua avalia a **sua** pronúncia.

![Pipeline do Eco](docs/eco-pipeline.svg)

## O que tem aqui

- **Benchmark retomável** (`scripts/run_experiments.py`) com 11 experimentos sobre o FLORES‑101 (frases paralelas em 15 idiomas):
  - E1: idiomas × 37 vozes
  - E2: ruído branco, babble e canal telefônico
  - E3: velocidade da fala
  - E4: idioma forçado × detecção automática
  - E5: pesos int8 × int4
  - E6: estresse de normalização (números, datas, moeda, siglas…)
  - E7: viés de contexto com nomes próprios
  - E8: Pico 7M × Nano 17M × Mini 82M
  - E9: os idiomas extras do Mini
  - E10: TTS lendo a forma falada ideal (isola o front-end de texto)
  - E11: avaliação do `eco lint` contra o gabarito
- **App Eco Coach** (`python -m eco serve` → http://127.0.0.1:8790), com três abas:
  - Treino de pronúncia: diff colorido palavra a palavra e clique na palavra para ouvi‑la devagar;
  - Estúdio: descobre o que confunde a máquina e qual voz é mais clara;
  - Resultados: gráficos dos experimentos.
- **CLI**: `python -m eco echo "texto" --lang pt --all-voices`.
- **`eco lint`** (CLI e botão "Sugerir reescrita" no Estúdio): acha palavras que o TTS embaralha e testa reescritas (moeda, números, símbolos, siglas), ficando com a que volta melhor. Exemplo: "O ingresso custa R$ 25." (19% WER) → "O ingresso custa vinte e cinco reais." (0%).

## Achados até agora

- **Nomes próprios dominam os erros**: em inglês são ~12% das palavras e ~41% dos erros (5× mais erro por palavra).
- **O ASR escreve Hindi em alfabeto latino**, mesmo com `language="Hindi"`. Comparando os sistemas de escrita diretamente, o WER fica em 103%. Com uma transliteração própria, a CER real fica em ~19%.
- O TTS Nano gera fala **~15× mais rápido que tempo real** na CPU. O ASR em MPS fica ~10× mais rápido que tempo real em lote.
- WER do piloto (áudio limpo):
  - en 5,8%
  - fr/pt 9,2%
  - es 9,9%
  - it 10,3%
  - de 13,7%
  - ru 18%
- Números completos: [docs/RESULTADOS.md](docs/RESULTADOS.md).

## Rodar

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest              # 115 testes rápidos
.venv/bin/python -m eco serve           # app
./scripts/run_everything.sh             # todos os experimentos (horas; retomável)
.venv/bin/python scripts/summarize.py --write-docs
```

`transformers<5` é obrigatório (a 5.x quebra o ASR; ver D2). No macOS, dentro de pasta sincronizada pelo iCloud, use `.venv.nosync` (D8).

## Ouça

Amostras com o que o ASR ouviu de cada uma: [docs/samples](docs/samples/README.md). Por exemplo, só o Nano transforma "4‑month‑old" em "form‑unthled"; Pico e Mini acertam.

## Documentação

- [docs/DECISOES.md](docs/DECISOES.md): escolhas e alternativas descartadas
- [docs/DIARIO.md](docs/DIARIO.md): linha do tempo, incluindo o que falhou
- [docs/RESULTADOS.md](docs/RESULTADOS.md): métricas
- [tests/README.md](tests/README.md): como rodar os testes
- [DATA_LICENSES.md](DATA_LICENSES.md): licenças de dados e modelos (código: MIT)
