Gerado em 2026-12-01 por `scripts/summarize.py`. 3.378 idas e voltas. 11.2 h de fala sintetizada. WER médio em 7 idiomas (áudio limpo): 10.7%. TTS 15× mais rápido que tempo real.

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

| Condição | Inglês | Alemão | Espanhol | Italiano | Português | Russo | Francês | Média (7) | Hindi (CER rom.) |
|---|---|---|---|---|---|---|---|---|---|
| clean | 3.8% | 14.1% | 7.2% | 10.7% | 8.1% | 20.0% | 8.2% | 10.3% | 23.3% |
| white20 | 4.7% | 15.5% | 7.5% | 12.5% | 9.5% | 23.2% | 9.5% | 11.8% | 37.4% |
| white10 | 8.7% | 21.7% | 9.6% | 15.7% | 15.6% | 26.4% | 12.7% | 15.8% | 28.8% |
| white5 | 18.9% | 34.7% | 12.8% | 22.2% | 30.9% | 46.7% | 22.2% | 26.9% | 42.8% |
| white0 | 48.6% | 56.9% | 20.6% | 42.2% | 55.5% | 63.5% | 51.3% | 48.4% | 56.0% |
| babble10 | 7.1% | 26.1% | 10.2% | 18.4% | 23.1% | 31.2% | 13.3% | 18.5% | 29.5% |
| babble5 | 38.8% | 49.3% | 21.6% | 38.0% | 215.2% | 55.0% | 28.8% | 63.8% | 47.3% |
| babble0 | 177.9% | 195.8% | 169.4% | 418.8% | 167.2% | 154.5% | 285.9% | 224.2% | 157.0% |
| telephone | 3.6% | 13.7% | 7.2% | 10.4% | 8.9% | 21.8% | 8.4% | 10.6% | 23.6% |

#### E2 · Decomposição dos erros (7 idiomas juntos)

| Condição | WER | Subst. | Omissões | Inserções | Mediana por frase | Loops | WER sem loops |
|---|---|---|---|---|---|---|---|
| clean | 10.1% | 8.4% | 0.9% | 0.8% | 9.1% | 0/140 | 10.1% |
| white20 | 11.5% | 9.6% | 1.1% | 0.8% | 11.1% | 0/140 | 11.5% |
| white10 | 15.5% | 12.8% | 1.3% | 1.3% | 15.2% | 0/140 | 15.5% |
| white5 | 26.3% | 21.3% | 2.3% | 2.8% | 24.2% | 0/140 | 26.3% |
| white0 | 47.7% | 37.9% | 2.9% | 6.8% | 48.0% | 0/140 | 47.7% |
| babble10 | 18.1% | 14.5% | 1.9% | 1.7% | 17.9% | 0/140 | 18.1% |
| babble5 | 63.7% | 34.4% | 3.0% | 26.4% | 40.5% | 3/140 | 42.6% |
| babble0 | 226.0% | 66.5% | 18.9% | 140.6% | 100.0% | 22/140 | 101.0% |
| telephone | 10.4% | 8.7% | 0.9% | 0.8% | 9.5% | 0/140 | 10.4% |

### E3 · Velocidade da fala (parâmetro `speed` do TTS) × WER

| speed | Inglês | Alemão | Espanhol | Italiano | Português | Russo | Francês | Duração média (s) |
|---|---|---|---|---|---|---|---|---|
| 0.7× | 4.2% | 14.3% | 7.2% | 10.2% | 7.2% | 17.7% | 8.4% | 17.9 |
| 0.85× | 4.2% | 13.7% | 6.9% | 9.6% | 8.0% | 17.7% | 8.2% | 13.7 |
| 1.0× | 3.8% | 13.9% | 7.2% | 11.0% | 8.0% | 19.6% | 8.2% | 12.3 |
| 1.25× | 4.3% | 14.6% | 6.9% | 12.0% | 9.4% | 19.8% | 10.1% | 10.6 |
| 1.5× | 9.5% | 32.0% | 23.0% | 36.4% | 18.8% | 40.7% | 19.9% | 7.8 |
| 2.0× | 29.1% | 48.1% | 34.0% | 63.3% | 38.8% | 57.3% | 34.4% | 6.7 |

### E4 · Idioma forçado vs. detecção automática no ASR (WER)

| Idioma | Forçado | Automático |
|---|---|---|
