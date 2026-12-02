Gerado em 2026-12-02 por `scripts/summarize.py`. 7.826 idas e voltas. 21.1 h de fala sintetizada. WER médio em 7 idiomas (áudio limpo): 10.7%. TTS 15× mais rápido que tempo real.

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
| Inglês | 3.8% | 3.8% |
| Alemão | 14.1% | 14.1% |
| Espanhol | 7.3% | 7.3% |
| Italiano | 10.5% | 11.7% |
| Português | 8.1% | 8.1% |
| Russo | 19.8% | 19.6% |
| Francês | 8.2% | 8.4% |
| Hindi (WER rom.) | 63.1% | 116.9% |

### E5 · Pesos do TTS int8 (17,4 MB) vs. int4 (8,8 MB)

| Idioma | WER int8 | WER int4 | RTF int8 | RTF int4 |
|---|---|---|---|---|
| Inglês | 3.8% | 4.0% | 0.040 | 0.035 |
| Alemão | 13.9% | 16.2% | 0.031 | 0.031 |
| Espanhol | 7.3% | 6.5% | 0.031 | 0.031 |
| Italiano | 10.5% | 10.4% | 0.030 | 0.031 |
| Português | 8.3% | 7.5% | 0.030 | 0.030 |
| Russo | 19.5% | 19.6% | 0.030 | 0.031 |
| Francês | 8.1% | 8.1% | 0.031 | 0.030 |

Total (7 idiomas, sem Hindi): int4 WER 10.1%, int8 WER 10.0%

### E6 · Estresse de normalização de texto: WER por categoria (todas as vozes)

| Categoria | Alemão | Inglês | Espanhol | Francês | Italiano | Português |
|---|---|---|---|---|---|---|
| plain | 9.0% | 0.0% | 3.4% | 27.4% | 8.7% | 2.7% |
| cardinal | 19.1% | 0.0% | 1.4% | 8.3% | 5.6% | 6.6% |
| year | 7.0% | 0.0% | 9.2% | 5.3% | 5.9% | 0.0% |
| date | 1.3% | 4.5% | 12.0% | 0.0% | 17.5% | 6.5% |
| currency | 0.0% | 18.0% | 0.0% | 7.2% | 10.5% | 31.2% |
| percent | 7.3% | 0.0% | 5.4% | 15.9% | 11.4% | 0.0% |
| time | 3.8% | 0.0% | 4.8% | 16.7% | 17.6% | 15.2% |
| abbrev | 25.0% | 6.2% | 13.2% | 38.9% | 20.8% | 30.4% |
| acronym | 6.2% | 0.0% | 13.9% | 0.0% | 12.5% | 16.2% |
| ordinal | 0.0% | 0.0% | 7.1% | 16.7% | 11.7% | 2.6% |
| decimal | 6.8% | 0.0% | 5.3% | 16.9% | 9.1% | 11.2% |
| phone | 13.3% | 6.4% | 6.2% | 22.4% | 19.7% | 29.3% |
| web | 27.6% | 39.4% | 40.8% | 35.1% | 48.1% | 25.0% |
| names | 60.3% | 49.4% | 52.9% | 40.0% | 65.3% | 67.2% |

### E10 · Mesmos itens, TTS lendo a forma falada ideal (escrito → falado)

Quanto o erro cai quando o texto já chega verbalizado: o que sobra é limite da voz/ASR.

| Categoria | Alemão (escrito → falado) | Inglês (escrito → falado) | Espanhol (escrito → falado) | Francês (escrito → falado) | Italiano (escrito → falado) | Português (escrito → falado) |
|---|---|---|---|---|---|---|
| plain | 9.0% → 11.0% | 0.0% → 0.0% | 3.4% → 5.2% | 27.4% → 26.2% | 8.7% → 5.8% | 2.7% → 3.6% |
| cardinal | 19.1% → 26.4% | 0.0% → 0.0% | 1.4% → 0.0% | 8.3% → 8.3% | 5.6% → 5.8% | 6.6% → 5.3% |
| year | 7.0% → 13.8% | 0.0% → 0.0% | 9.2% → 5.0% | 5.3% → 4.2% | 5.9% → 11.8% | 0.0% → 0.0% |
| date | 1.3% → 5.3% | 4.5% → 8.7% | 12.0% → 1.0% | 0.0% → 2.8% | 17.5% → 6.2% | 6.5% → 0.0% |
| currency | 0.0% → 0.0% | 18.0% → 0.0% | 0.0% → 2.8% | 7.2% → 4.3% | 10.5% → 4.5% | 31.2% → 5.4% |
| percent | 7.3% → 8.6% | 0.0% → 0.0% | 5.4% → 1.1% | 15.9% → 16.4% | 11.4% → 8.0% | 0.0% → 0.0% |
| time | 3.8% → 0.0% | 0.0% → 0.0% | 4.8% → 4.5% | 16.7% → 21.1% | 17.6% → 16.2% | 15.2% → 14.6% |
| abbrev | 25.0% → 8.0% | 6.2% → 6.2% | 13.2% → 7.9% | 38.9% → 40.4% | 20.8% → 2.8% | 30.4% → 1.4% |
| acronym | 6.2% → 3.8% | 0.0% → 0.0% | 13.9% → 20.8% | 0.0% → 0.0% | 12.5% → 18.8% | 16.2% → 27.5% |
| ordinal | 0.0% → 3.1% | 0.0% → 0.0% | 7.1% → 0.0% | 16.7% → 10.0% | 11.7% → 5.0% | 2.6% → 2.6% |
| decimal | 6.8% → 6.8% | 0.0% → 0.0% | 5.3% → 5.3% | 16.9% → 16.9% | 9.1% → 9.1% | 11.2% → 11.2% |
| phone | 13.3% → 30.0% | 6.4% → 15.4% | 6.2% → 7.3% | 22.4% → 17.9% | 19.7% → 26.6% | 29.3% → 25.8% |
| web | 27.6% → 19.3% | 39.4% → 12.7% | 40.8% → 32.0% | 35.1% → 22.8% | 48.1% → 42.9% | 25.0% → 19.4% |
| names | 60.3% → 61.8% | 49.4% → 46.2% | 52.9% → 54.4% | 40.0% → 45.0% | 65.3% → 61.1% | 67.2% → 65.6% |

### E6 · Exemplos de falhas (pior voz por item)

| Idioma | Categoria | Escrito | Ouvido | Voz | WER |
|---|---|---|---|---|---|
| Português | names | Siobhan conheceu Joaquín em Cracóvia. | Se o banco conheceu o joaquinho em Krakóvia. | Gustavo | 120% |
| Português | abbrev | A Sra. Costa chegou às 6h. | Aza, conste-se boa cizara. | Gustavo | 100% |
| Italiano | web | Usa l'hashtag #gratitudine. | Uza la staggia, cancellato, gratitudine. | Francesca | 100% |
| Italiano | names | Čajkovskij e Dvořák scrissero sinfonie. | Kadkovski ed Borak skrissero simfonie. | Francesca | 100% |
| Alemão | names | Siobhan hat Joaquín in Krakau kennengelernt. | Zio Pan hat Jo Akvin in Kakau kennengelearnnt. | Anna | 100% |
| Espanhol | names | Nguyen y Xiaoling volaron a Reikiavik. | En Guyen y Seolín volaron a Rey Chabic. | Elena | 83% |
| Francês | abbrev | M. Dupont habite av. Foch. | M du pont habitave, foche. | Juliette | 80% |
| Inglês | names | Siobhan met Joaquín in Kraków. | Shalban met Waqine and Crocco. | Edith | 80% |
| Italiano | acronym | Lavora all'ONU a Ginevra. | Lavora a Lono a Ginebra. | Giorgio | 75% |
| Italiano | web | Scrivi a anna@esempio.it. | Scribi Anna Chioccola esempio 1. | Alessandro | 71% |
| Italiano | names | Nguyen e Xiaoling sono volati a Reykjavík. | Wien Xiao Ling, sono volata a Ricciabic. | Alessandro | 71% |
| Espanhol | web | Escríbeme a ana@ejemplo.com. | Escribe me a Ana a Roba ejemplo.com. | Pablo | 71% |
| Inglês | currency | Lunch was £8.50. | Lunch was pounds eight point five zero. | Serena | 71% |
| Português | web | Acesse www.exemplo.org para detalhes. | Assisse e www.exampleorg para detalhes. | Juliana | 67% |
| Português | names | Nguyen e Xiaoling voaram para Reykjavík. | Mengieng e Xioling vouaram para Hekshavik. | Juliana | 67% |
| Português | currency | O almoço custou R$ 8,50. | O almóso costou há de 8,50. | Caio | 67% |
| Inglês | names | Nguyen and Xiaoling flew to Reykjavík. | Nuyen and Xiao Ling flew to Recuvic. | Iris | 67% |
| Alemão | names | Nguyen und Xiaoling flogen nach Reykjavík. | En Guyien und Xiaoling floben nach Reichewick. | Lukas | 67% |
| Francês | web | Envoyez un e-mail à anne@exemple.org. | Envoyez un email à AnaRobasexempleorg. | Nicolas | 62% |
| Português | names | Tchaikovsky e Dvořák escreveram sinfonias. | Shikovsky e Vorak escreveram synfonias. | Caio | 60% |

### E11 · `eco lint`: reescrita automática avaliada contra o gabarito

O linter escolhe a reescrita só com o próprio critério (ida e volta); a coluna "melhor possível" é o oráculo que conhece o gabarito.

| Idioma | Itens | WER original | WER com lint | Melhor possível | Reescritos | Melhoraram | Pioraram |
|---|---|---|---|---|---|---|---|
| Alemão | 42 | 12.3% | 11.7% | 11.7% | 1 | 1 | 0 |
| Inglês | 42 | 8.5% | 6.5% | 6.5% | 3 | 3 | 0 |
| Espanhol | 42 | 11.7% | 11.1% | 11.1% | 3 | 3 | 0 |
| Francês | 42 | 17.6% | 17.2% | 17.2% | 3 | 3 | 0 |
| Italiano | 42 | 20.2% | 19.3% | 19.1% | 3 | 3 | 0 |
| Português | 42 | 16.7% | 14.9% | 14.9% | 4 | 4 | 0 |
| Total | 252 | 14.5% | 13.4% | 13.4% | 17 | 17 | 0 |

| Categoria | WER original | WER com lint |
|---|---|---|
| currency | 11.5% | 2.7% |
| year | 4.3% | 2.2% |
| percent | 6.1% | 4.7% |
| web | 35.7% | 34.3% |
| phone | 14.3% | 13.8% |
| acronym | 8.3% | 7.9% |
| abbrev | 22.9% | 22.7% |
| decimal | 7.9% | 7.6% |
| plain | 8.4% | 8.4% |
| cardinal | 5.5% | 5.5% |
| date | 6.0% | 6.0% |
| time | 9.2% | 9.2% |
| ordinal | 7.5% | 7.5% |
| names | 55.6% | 55.6% |

### E7 · Contexto do ASR com os nomes próprios da frase

| Idioma | WER sem contexto | WER com nomes | Erro em nomes (sem) | Erro em nomes (com) | Erro no resto (sem) | Erro no resto (com) |
|---|---|---|---|---|---|---|
| Inglês | 3.8% | 2.9% | 15.8% | 10.5% | 1.6% | 1.4% |
| Espanhol | 7.2% | 6.6% | 37.1% | 30.6% | 3.8% | 3.8% |
| Italiano | 10.5% | 9.9% | 24.2% | 22.6% | 7.6% | 7.3% |
| Português | 8.1% | 6.9% | 41.8% | 25.4% | 3.5% | 3.7% |
| Russo | 19.6% | 18.9% | 58.2% | 50.9% | 13.7% | 13.5% |
| Francês | 8.2% | 7.8% | 37.1% | 30.6% | 4.7% | 4.4% |

#### E7 · WER com o contexto automático do `--auto-names` (D19)

| Idioma | Sem contexto | Nomes (heurística E1) | Nomes automáticos (D19) |
|---|---|---|---|
| Inglês | 3.8% | 2.9% | 2.8% |
| Alemão | 14.1% | 13.2% | 13.4% |
| Espanhol | 7.2% | 6.6% | 6.5% |
| Italiano | 10.5% | 9.9% | 9.6% |
| Português | 8.1% | 6.9% | 6.4% |
| Russo | 19.6% | 18.9% | 18.9% |
| Francês | 8.2% | 7.8% | 7.8% |

### E8 · Tamanho do TTS × inteligibilidade (mesmas frases, 2 vozes por idioma)

| Idioma | Pico (7M) | Nano (17M) | Mini (82M) |
|---|---|---|---|
| Inglês | 3.7% | 3.9% | 5.4% |
| Alemão | 18.0% | 14.1% | 14.8% |
| Espanhol | 8.3% | 7.1% | 8.7% |
| Italiano | 14.0% | 10.6% | 12.1% |
| Português | 8.0% | 8.0% | 9.8% |
| Russo | 17.7% | 20.0% | 19.4% |
| Francês | 9.7% | 8.6% | 9.1% |
| Hindi (CER rom.) | 27.1% | 21.3% | 20.6% |
| **Média (7)** | **11.4%** | **10.3%** | **11.3%** |
| TTS RTF (menor = mais rápido) | 0.017 | 0.029 | 0.173 |

### E9 · Os 7 idiomas extras do Kitten‑TTS 2 Mini

| Idioma | Frases | WER | CER | Frases perfeitas |
|---|---|---|---|---|
| Holandês | 40 | 20.2% | 6.1% | 2% |
| Sueco | 40 | 38.2% | 12.7% | 0% |
| Finlandês | 40 | 53.5% | 15.5% | 0% |
| Dinamarquês | 40 | 47.7% | 19.9% | 0% |
| Turco | 40 | 99.1% | 29.7% | 0% |
| Coreano (rom.) | 40 | – | 37.3% | 0% |
| Japonês (rom.) | 40 | – | 40.2% | 0% |

Japonês e coreano: o ASR responde em alfabeto latino, então o CER é calculado sobre a romanização da referência, sem espaços (aproximado; ver D18).

### E12 · Nomes estrangeiros: grafia fonética para o TTS e contexto para o ASR

Cada célula: % dos nomes escritos certo (sem contar acentos) · WER da frase, sempre contra a grafia original. 10 frases × 4 vozes por idioma.

| Idioma | Grafia original | Grafia fonética | Original + contexto | Fonética + contexto | Escolha por frase (validada) |
|---|---|---|---|---|---|
| Inglês | 16% · 59.8% | 6% · 69.1% | 38% · 45.1% | 30% · 54.4% | 40% · 39.7% |
| Português | 10% · 81.4% | 4% · 76.5% | 32% · 60.8% | 19% · 63.7% | 38% · 54.9% |
| Espanhol | 14% · 62.3% | 10% · 60.9% | 40% · 47.3% | 23% · 52.7% | 39% · 45.9% |

### E13 · Reprodutibilidade: o mesmo áudio, entregue ao ASR de jeitos diferentes

Primeira voz de cada idioma, 40 frases por idioma. O TTS gerou áudio bit a bit idêntico em 0% das frases.

| Como o áudio chega ao ASR | WER (7 idiomas) | Transcrição idêntica ao lote | Frases com nº de erros diferente |
|---|---|---|---|
| Lote de 8 (como no benchmark) | 10.0% | 100% | 0 |
| O mesmo lote de novo | 10.0% | 100% | 0 |
| Lote em ordem inversa | 10.0% | 100% | 0 |
| Uma frase por vez | 10.0% | 98% | 6 |
| Áudio sintetizado de novo, em lote | 10.0% | 93% | 10 |

| Idioma | Lote de 8 (como no benchmark) | O mesmo lote de novo | Lote em ordem inversa | Uma frase por vez | Áudio sintetizado de novo, em lote | Amplitude |
|---|---|---|---|---|---|---|
| Inglês | 3.9% | 3.9% | 3.9% | 3.9% | 3.9% | 0.0 pp |
| Alemão | 14.2% | 14.2% | 14.2% | 14.1% | 14.2% | 0.1 pp |
| Espanhol | 6.5% | 6.5% | 6.5% | 6.4% | 6.3% | 0.2 pp |
| Italiano | 12.0% | 12.0% | 12.0% | 12.0% | 12.1% | 0.1 pp |
| Português | 7.9% | 7.9% | 7.9% | 8.0% | 7.9% | 0.1 pp |
| Russo | 18.4% | 18.4% | 18.4% | 18.5% | 18.0% | 0.5 pp |
| Francês | 8.7% | 8.7% | 8.7% | 8.6% | 8.8% | 0.2 pp |
