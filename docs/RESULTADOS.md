# Resultados

Todas as tabelas da seção "Tabelas" são geradas por `scripts/summarize.py --write-docs` a partir de `results/*.jsonl`, com as métricas recalculadas pela normalização atual. A interpretação abaixo foi escrita à mão a partir dessas tabelas.
Metodologia: [DECISOES.md](DECISOES.md). Linha do tempo e hipóteses refutadas: [DIARIO.md](DIARIO.md).

**Configuração.**
- Modelos: Kitten‑TTS 2 Nano (int8, ONNX, CPU) → Kitten‑ASR Tiny (MPS, idioma forçado).
- Frases: as 30 primeiras do FLORES‑101 `devtest`, as mesmas em todos os idiomas.
- WER de corpus, com IC 95% por bootstrap sobre frases.
- Mac Apple Silicon compartilhado com outras cargas. Por isso os tempos (RTF) do E1 são indicativos; as medições dedicadas estão no DIARIO.

## Principais achados

### 1. Inteligibilidade de ida e volta (E1)

| Idioma | WER | IC 95% |
|---|---|---|
| Inglês | **4,0%** | 3,5–4,5% |
| Espanhol | 6,8% | 5,9–7,8% |
| Português | 8,0% | 7,0–9,1% |
| Francês | 8,5% | 7,1–10,1% |
| Italiano | 12,5% | 11,3–13,8% |
| Alemão | 14,1% | 12,8–15,4% |
| Russo | 20,7% | 18,2–23,3% |
| Hindi | CER romanizada ≈ 23% | ver item 5 |

Um modelo de **17M parâmetros** gera fala que um ASR minúsculo transcreve com 4% de erro em inglês e menos de 9% em espanhol, português e francês, num texto difícil (notícias com muitos nomes estrangeiros).

### 2. Os nomes próprios são o problema, não a língua comum
Fora do inglês, um nome erra **3–9× mais** que uma palavra comum. Em inglês e português, os nomes são 13–16% das palavras e somam **~60% de todos os erros**. Em palavras comuns, o erro cai para 1,7% (en), 3,6% (pt) e 3,8% (es). As trocas mais frequentes confirmam: Siminoff → Simonov, ZMapp → ZMap, Sara → Sarah, Danius → Danias.
*Consequência prática:* para um app de voz, o risco está nos nomes e nas siglas do conteúdo. O `eco lint` e o viés de contexto do ASR (E7) atacam exatamente isso.

### 3. A voz quase não importa (exceto no russo)
Dentro de cada idioma, a melhor e a pior voz diferem só **1,0–1,2×** (en: Danny 3,6% vs Serena 4,4%). No russo, Sergei (24,4%) erra 1,3× mais que Olga (18,5%). Para quem escolhe voz, o critério pode ser estético.

### 4. Dois padrões de erro específicos de idioma
- **Italiano, consoantes dobradas:** 14% das trocas diferem *só* numa consoante dobrada, nos dois sentidos (atleti → attleti, marrone → marone), em palavras comuns. Nos outros idiomas, esse tipo de troca aparece quase só em nomes (ZMapp). Como a geminação é distintiva em italiano, a hipótese é que o Nano não marca bem a duração das consoantes. *Não verificado com ouvintes humanos.*
- **Espanhol e português, acentos:** 16% e 11% das trocas diferem só no acento (indicara → indicará). Ignorando acentos, o WER cairia de 6,8% para 5,8% (es) e de 8,0% para 7,2% (pt). Seguem contando como erro, porque o acento pode mudar o sentido.
- *Refutado:* "o russo erra por terminações de caso". As trocas "mesmo radical, final diferente" são 26% no russo, na mesma faixa dos outros idiomas (21–31%). O russo erra mais em tudo (CER 7,5%, 3× a dos demais).
- *Refutado:* "o ASR prefere a grafia de Portugal". A única ocorrência sistemática é comitê → comité.

### 5. Hindi: o ASR responde em alfabeto latino
Mesmo com `language="Hindi"`, o Kitten‑ASR Tiny transcreve em romanização informal ("Namaste, apa kese hai?"). Comparando os sistemas de escrita, o WER fica em 101%. Com a transliteração do `eco/translit.py`, a **CER romanizada fica em ~23%**, e o WER romanizado em ~60% (inflado pela segmentação de palavras: "unhone" vs "unho ne"). A aproximação está documentada em DECISOES D5.

### 6. Velocidade
TTS Nano: ~13–15× mais rápido que tempo real na CPU. ASR Tiny no MPS: ~8–10× mais rápido que tempo real em lote, sem disputa de memória.

<!-- Seções dos experimentos E2–E11 são acrescentadas conforme terminam. -->

## Tabelas

<!-- AUTO:BEGIN -->
Gerado em 2026-12-01 por `scripts/summarize.py`. 1.110 idas e voltas. 3.4 h de fala sintetizada. WER médio em 7 idiomas (áudio limpo): 10.7%. TTS 13× mais rápido que tempo real.

### E1 · Inteligibilidade de ida e volta por idioma (todas as vozes)

| Idioma | Frases | WER | IC 95% | CER | Sub/Del/Ins | Frases perfeitas | TTS RTF | ASR RTF |
|---|---|---|---|---|---|---|---|---|
| Inglês | 300 | 4.0% | 3.5%–4.5% | 1.2% | 3.3% / 0.3% / 0.3% | 38% | 0.091 | 0.248 |
| Espanhol | 120 | 6.8% | 5.9%–7.8% | 2.0% | 5.9% / 0.6% / 0.3% | 15% | 0.095 | 0.123 |
| Português | 120 | 8.0% | 7.0%–9.1% | 2.2% | 6.7% / 0.6% / 0.6% | 21% | 0.055 | 0.096 |
| Francês | 90 | 8.5% | 7.1%–10.1% | 2.5% | 7.1% / 0.7% / 0.7% | 21% | 0.062 | 0.116 |
| Italiano | 120 | 12.5% | 11.3%–13.8% | 2.8% | 9.9% / 1.4% / 1.2% | 7% | 0.060 | 0.107 |
| Alemão | 120 | 14.1% | 12.8%–15.4% | 3.2% | 11.8% / 1.4% / 0.9% | 9% | 0.089 | 0.911 |
| Russo | 120 | 20.7% | 18.2%–23.3% | 7.5% | 17.3% / 2.2% / 1.2% | 1% | 0.056 | 0.125 |
| Hindi | 120 | 101.4% | 100.8%–102.0% | 90.7% | 93.6% / 6.1% / 1.8% | 0% | 0.070 | 0.184 |

Hindi, comparação romanizada aproximada: WER 60.0%, CER 22.6% (o ASR escreve Hindi em alfabeto latino; ver DECISOES.md).

### E1 · Ranking de vozes (mesmas frases dentro de cada idioma)

| Idioma | Voz | Frases | WER | CER | Frases perfeitas |
|---|---|---|---|---|---|
| Inglês | Danny | 30 | 3.6% | 0.9% | 40% |
| Inglês | Eleanor | 30 | 3.8% | 1.2% | 40% |
| Inglês | Otis | 30 | 3.8% | 1.1% | 40% |
| Inglês | Vincent | 30 | 3.8% | 1.2% | 40% |
| Inglês | Grace | 30 | 4.0% | 1.2% | 40% |
| Inglês | Iris | 30 | 4.1% | 1.1% | 37% |
| Inglês | Martha | 30 | 4.1% | 1.3% | 37% |
| Inglês | Max | 30 | 4.1% | 1.1% | 37% |
| Inglês | Edith | 30 | 4.3% | 1.3% | 37% |
| Inglês | Serena | 30 | 4.4% | 1.5% | 37% |
| Alemão | Mia | 30 | 13.8% | 3.1% | 10% |
| Alemão | Lukas | 30 | 14.2% | 3.1% | 17% |
| Alemão | Paul | 30 | 14.2% | 3.5% | 3% |
| Alemão | Anna | 30 | 14.3% | 3.0% | 7% |
| Espanhol | Elena | 30 | 6.5% | 1.9% | 20% |
| Espanhol | Mateo | 30 | 6.5% | 1.9% | 17% |
| Espanhol | Sofia | 30 | 6.9% | 2.1% | 17% |
| Espanhol | Pablo | 30 | 7.2% | 2.2% | 7% |
| Italiano | Francesca | 30 | 12.1% | 2.6% | 7% |
| Italiano | Davide | 30 | 12.5% | 2.6% | 7% |
| Italiano | Giorgio | 30 | 12.7% | 3.0% | 7% |
| Italiano | Alessandro | 30 | 12.9% | 3.0% | 7% |
| Português | Larissa | 30 | 7.9% | 2.0% | 20% |
| Português | Caio | 30 | 8.0% | 2.1% | 20% |
| Português | Juliana | 30 | 8.0% | 2.5% | 20% |
| Português | Gustavo | 30 | 8.1% | 2.2% | 23% |
| Russo | Olga | 30 | 18.5% | 6.5% | 0% |
| Russo | Tatiana | 30 | 18.9% | 6.4% | 0% |
| Russo | Alexei | 30 | 21.0% | 7.9% | 3% |
| Russo | Sergei | 30 | 24.4% | 9.2% | 0% |
| Francês | Juliette | 30 | 8.1% | 2.4% | 20% |
| Francês | Gabriel | 30 | 8.2% | 2.4% | 23% |
| Francês | Nicolas | 30 | 9.2% | 2.8% | 20% |
| Hindi | Vikram | 30 | 61.4% | 26.3% | 0% |
| Hindi | Priya | 30 | 61.3% | 21.9% | 0% |
| Hindi | Arjun | 30 | 58.5% | 22.1% | 0% |
| Hindi | Ananya | 30 | 58.8% | 20.0% | 0% |

(Hindi: métricas romanizadas.)

### E1 · Melhor vs. pior voz

| Idioma | Melhor voz | Pior voz | Razão |
|---|---|---|---|
| Alemão | Mia (13.8%) | Anna (14.3%) | 1.0× |
| Inglês | Danny (3.6%) | Serena (4.4%) | 1.2× |
| Espanhol | Elena (6.5%) | Pablo (7.2%) | 1.1× |
| Francês | Juliette (8.1%) | Nicolas (9.2%) | 1.1× |
| Hindi | Arjun (58.5%) | Vikram (61.4%) | 1.0× |
| Italiano | Francesca (12.1%) | Alessandro (12.9%) | 1.1× |
| Português | Larissa (7.9%) | Gustavo (8.1%) | 1.0× |
| Russo | Olga (18.5%) | Sergei (24.4%) | 1.3× |

### E1 · Nomes próprios vs. demais palavras

| Idioma | % de palavras que são nomes | Erro em nomes | Erro no resto | Razão | Fatia de todos os erros |
|---|---|---|---|---|---|
| Inglês | 16.2% | 13.6% | 1.7% | 7.9× | 60.3% |
| Espanhol | 10.2% | 30.5% | 3.8% | 8.1× | 47.8% |
| Italiano | 9.8% | 30.0% | 9.3% | 3.2× | 26.2% |
| Português | 13.1% | 32.5% | 3.6% | 9.0× | 57.6% |
| Russo | 11.8% | 55.0% | 14.7% | 3.7× | 33.3% |
| Francês | 9.3% | 34.5% | 5.1% | 6.8× | 41.0% |

Alemão fica de fora: todo substantivo alemão é maiúsculo, e a heurística contaria ~30% das palavras como nomes.

### E1 · Trocas que diferem só no acento ou numa consoante dobrada

| Idioma | Trocas | Só acento (% das trocas) | Só consoante dobrada (%) | WER | WER ignorando acentos |
|---|---|---|---|---|---|
| Inglês | 258 | 3% | 8% | 4.0% | 3.9% |
| Alemão | 370 | 2% | 6% | 14.1% | 13.8% |
| Espanhol | 224 | 16% | 0% | 6.8% | 5.8% |
| Italiano | 343 | 3% | 14% | 12.5% | 12.3% |
| Português | 233 | 11% | 4% | 8.0% | 7.2% |
| Russo | 527 | 0% | 2% | 20.7% | 20.7% |
| Francês | 202 | 2% | 2% | 8.5% | 8.4% |

### E1 · Trocas mais frequentes (referência → ouvido)

| Idioma | Referência | Ouvido | Vezes |
|---|---|---|---|
| Inglês | siminoff | simonov | 29 |
| Inglês | zmapp | zmap | 20 |
| Alemão | während | wehrend | 12 |
| Português | comitê | comité | 12 |
| Russo | симинофф | симинов | 12 |
| Italiano | atleti | attleti | 11 |
| Inglês | sara | sarah | 10 |
| Inglês | danius | danias | 10 |
| Inglês | sveriges | svarias | 10 |
| Inglês | selections | elections | 10 |
| Inglês | gosling | gozling | 10 |
| Inglês | carotenoid | carotinoid | 10 |
| Inglês | danius | dania | 9 |
| Inglês | nassar | nasser | 9 |
| Inglês | erdoğan | erdogan | 9 |

### E2 · Robustez a ruído (WER, primeira voz de cada idioma)

| Condição | Inglês | Alemão | Espanhol | Italiano | Média (7) | Hindi (CER rom.) |
|---|---|---|---|---|---|---|
| clean | 3.8% | 14.1% | 7.2% | 10.4% | 8.9% | – |
<!-- AUTO:END -->
