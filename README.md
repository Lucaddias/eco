# Eco

**Fala de ida e volta com modelos minúsculos, tudo no seu computador.**

Eco liga dois modelos minúsculos da [Stellon Labs / KittenML](https://stellonlabs.com/): o **Kitten‑TTS 2 Nano** (17M parâmetros, ~17 MB, CPU) e o **Kitten‑ASR Tiny**. O texto vira áudio, o áudio vira texto, e a diferença mede o quanto a fala sintética é inteligível. A máquina vira o próprio juiz, e a mesma régua avalia a **sua** pronúncia.

![Pipeline do Eco](docs/eco-pipeline.svg)

## O que tem aqui

- **Benchmark retomável** (`scripts/run_experiments.py`) com 13 experimentos, a maioria sobre o FLORES‑101 (frases paralelas em 15 idiomas):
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
  - E12: nomes estrangeiros, grafia fonética × contexto do ASR
  - E13: reprodutibilidade (lote × frase a frase × nova síntese)
- **App Eco Coach** (`python -m eco serve` → http://127.0.0.1:8790), com quatro abas:
  - Treino de pronúncia: diff colorido palavra a palavra e clique na palavra para ouvi‑la devagar. Por padrão, as frases vêm sem nomes próprios, porque nomes são ~60% dos erros do próprio ASR (E1) e a nota não deve cair por eles;
  - Estúdio: descobre o que confunde a máquina e qual voz é mais clara;
  - Resultados: gráficos dos experimentos;
  - Sobre: como funciona e o que fica no seu computador.
- **CLI** `eco` (ou `python -m eco`): `eco echo "texto" --lang pt --all-voices`, `eco lint`, `eco hear`, `eco serve`.
- **`eco lint`** (CLI e botão "Sugerir reescrita" no Estúdio): acha palavras que o TTS embaralha e testa reescritas (moeda, números, símbolos, siglas), ficando com a que volta melhor. Exemplo: "O ingresso custa R$ 25." (19% WER) → "O ingresso custa vinte e cinco reais." (0%). Avaliado contra o gabarito (E11) em seis idiomas: melhora 17 de 252 frases difíceis, não piora nenhuma e empata com o melhor possível (WER 14,5% → 13,4%).
- **Nomes para o ASR** (Estúdio): um campo opcional que passa os nomes da frase ao reconhecedor como contexto. Exemplo: "Wojciech moved from Gdańsk to Worcester." volta com WER 50% sem os nomes e 17% com eles. Na CLI: `python -m eco echo "…" --names "Wojciech, Gdańsk"` ou `--auto-names` (pega as palavras com maiúscula; a primeira da frase conta se nunca aparece em minúscula no FLORES daquele idioma; no máximo 5 nomes, porque com listas longas o ASR às vezes copia o contexto como transcrição).

## Achados principais

Ida e volta TTS Nano → ASR Tiny, as mesmas 30 frases do FLORES‑101 em cada idioma, todas as 37 vozes ([detalhes](docs/RESULTADOS.md)):

![WER de ida e volta por idioma](docs/eco-results.svg)

| Idioma | WER | Idioma | WER |
|---|---|---|---|
| Inglês | **4,0%** | Italiano | 12,5% |
| Espanhol | 6,8% | Alemão | 14,1% |
| Português | 8,0% | Russo | 20,7% |
| Francês | 8,5% | Hindi | CER rom. ≈ 23% |

- **Nomes próprios causam ~60% dos erros** em inglês e português: um nome erra 8–9× mais que uma palavra comum, que fica em 1,7% (en) e 3,6% (pt).
- **A voz quase não importa**: melhor e pior voz de um idioma diferem 1,0–1,2×.
- **Italiano: 14% das trocas são só de consoante dobrada** (atleti → attleti), em palavras comuns. É hipótese: o TTS não marca bem a geminação.
- **Ruído**: ruído branco a 10 dB custa só +5 pontos de WER e o canal telefônico de 8 kHz não custa nada. Já três vozes concorrentes a 5 dB fazem o ASR transcrever quem não devia e, às vezes, **entrar em loop** ("uma cidade que não tem uma cidade que não tem...").
- **Velocidade**: até 1,25× o WER não muda; a 1,5× ele dobra ou triplica.
- **Tamanho**: o Mini (82M) não é mais inteligível que o Nano (17M), e o Pico (7M) fica a 1 ponto. Pesos int4 (metade do tamanho) também não custam nada.
- **Front‑end de texto**: dar ao TTS o texto já verbalizado derruba o erro em moeda (português 31% → 5%) e em abreviações (português 30% → 1%, italiano 21% → 3%). Nomes estrangeiros não melhoram (40–67%), e soletrar siglas que se falam como palavra piora. O alemão é o contrário: números por extenso viram compostos longos que o TTS embaralha, e com dígitos ele erra menos.
- **O ASR escreve Hindi, japonês e coreano em alfabeto latino**, mesmo com o idioma informado. Comparando por uma romanização própria, o CER fica em 23% (Hindi) e 37–40% (coreano, japonês); holandês 20% de WER, nórdicos 38–54%.
- **Contexto**: passar ao ASR os nomes da frase reduz o erro nos nomes (português 42% → 25%) sem piorar o resto. Com nomes estrangeiros difíceis, os acertos sobem de 10–16% para 32–40%. Já escrever o nome "como se fala" para o TTS ("Shivawn"), sozinho, piora: o ASR escreve o que ouve (E12).
- **Reprodutibilidade**: o ASR é determinístico no mesmo lote, mas o TTS tem ruído próprio e nunca gera o mesmo áudio duas vezes. Isso muda 7% das transcrições e até 0,4 ponto de WER por idioma: diferenças menores que isso entre rodadas são ruído (E13).
- O TTS Nano gera fala **~13–15× mais rápido que tempo real** na CPU.

## Rodar

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest              # 160 testes rápidos (sem baixar modelos)
.venv/bin/eco serve                     # app (ou: python -m eco serve)
.venv/bin/eco echo "O ingresso custa R$ 25." --lang pt --all-voices
./scripts/run_everything.sh             # todos os experimentos (horas; retomável)
.venv/bin/python scripts/summarize.py --write-docs
```

Para japonês no Kitten‑TTS 2 Mini, instale também o extra `ja`: `uv pip install --python .venv/bin/python -e ".[ja]"`.

`transformers<5` é obrigatório (a 5.x quebra o ASR; ver D2). No macOS, dentro de pasta sincronizada pelo iCloud, use `.venv.nosync` (D8).

## Limitações

- **"Inteligível para um ASR" não é "agradável para um humano".** Todas as notas vêm de um único reconhecedor (Kitten‑ASR Tiny). Uma voz que soa natural pode errar mais aqui, e vice‑versa. Não há ouvintes humanos no benchmark.
- **O juiz também erra.** Parte do erro medido é do ASR, não do TTS: nomes estrangeiros, sotaque de idiomas pouco treinados e, sob vozes concorrentes, loops do decodificador.
- **Amostras pequenas fora do E1.** E2 a E9 usam 20 frases por idioma. Diferenças de 1–2 pontos ficam dentro do ruído (veja os intervalos de 95% em RESULTADOS). Além disso, o próprio TTS tem ruído: duas rodadas idênticas diferem em até 0,4 ponto (E13).
- **Hindi, japonês e coreano são aproximados.** O ASR responde em alfabeto latino, e a comparação usa uma romanização própria (D9, D18).
- **Heurísticas declaradas.** "Nome próprio" é "palavra com maiúscula fora do início da frase" (inválida em alemão, que fica de fora), e o `eco lint` cobre só moeda, números, símbolos e siglas, com moeda em en/pt/es/fr/de/it.
- **Uma máquina.** As velocidades são de um Mac com Apple Silicon (TTS na CPU, ASR no MPS), dividido com outros processos durante parte dos testes.

## Ouça

Amostras com o que o ASR ouviu de cada uma: [docs/samples](docs/samples/README.md). Por exemplo, só o Nano transforma "4‑month‑old" em "form‑unthled"; Pico e Mini acertam. E "O almoço custou R$ 8,50." volta como "…a hardware 8,50", enquanto a versão por extenso volta certa.

## Documentação

- [docs/DECISOES.md](docs/DECISOES.md): escolhas e alternativas descartadas
- [docs/DIARIO.md](docs/DIARIO.md): linha do tempo, incluindo o que falhou
- [docs/RESULTADOS.md](docs/RESULTADOS.md): métricas
- [tests/README.md](tests/README.md): como rodar os testes
- [DATA_LICENSES.md](DATA_LICENSES.md): licenças de dados e modelos (código: MIT)
