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

## E2 · Ruído (20 frases × 8 idiomas, primeira voz de cada idioma)

Três tipos de degradação aplicados ao áudio do TTS antes do ASR. Tabelas completas no fim.

### 7. Ruído branco: degrada devagar até 10 dB
Na média dos 7 idiomas, o WER vai de 10,1% (limpo) para 11,5% a 20 dB, 15,5% a 10 dB, 26,3% a 5 dB e 47,7% a 0 dB. Quase todo o aumento vem de **substituições**. O ASR não inventa palavras com ruído branco (inserções ≤ 7%).
O **espanhol é de longe o mais robusto**: 20,6% a 0 dB, contra 48–64% nos outros. Hipótese não testada: o inventário de cinco vogais do espanhol deixa as palavras mais distantes entre si.

### 8. Canal telefônico: custo zero
Reamostrar para 8 kHz e voltar não muda nada (10,4% contra 10,1%, dentro do ruído amostral em todos os idiomas). Para este par de modelos, a informação acima de 4 kHz é dispensável.

### 9. Vozes concorrentes: o ASR transcreve quem não devia, e às vezes entra em loop
"Babble" aqui são três outras frases do mesmo idioma, faladas por outras vozes, somadas ao alvo. É o pior caso: fala inteligível competindo.
- A 10 dB, ainda vai bem (18,1%).
- A 5 dB, o WER de corpus pula para 63,7%, mas a **mediana por frase é 40%**. A diferença vem de **3 frases em 140 em que o decodificador entra em loop**. Exemplo em português: "uma cidade que não tem" repetido dezenas de vezes, 445 palavras para uma referência de 28. Sem essas três, o WER é 42,6%.
- A 0 dB (alvo tão alto quanto a soma das outras três), 22 de 140 frases entram em loop. Mesmo sem elas, o WER passa de 100%: o ASR **transcreve as vozes concorrentes**, e as inserções chegam a 141% do tamanho da referência.

Consequência prática: um ASR minúsculo não separa falantes. Num app de verdade, vale detectar o loop (`eco.metrics.is_runaway`: hipótese bem maior que o esperado e com um trigrama repetido 3 vezes) e descartar ou repetir a transcrição.

O Hindi segue o mesmo padrão em CER romanizado (23% → 43% a 5 dB de ruído branco). O ponto de 20 dB (37%) fica acima do de 10 dB (29%): com 20 frases, uma ou duas frases ruins mudam muito a média.

## E3 · Velocidade da fala (20 frases × 7 idiomas, primeira voz)

### 10. Até 1,25× é de graça; a 1,5× o erro dobra ou triplica
Entre 0,7× e 1,25× o WER fica praticamente parado em todos os idiomas (inglês 3,8–4,3%, espanhol 6,9–7,2%). A 1,5× há um precipício: inglês 9,5%, espanhol 23%, italiano 36%, russo 41%. A 2,0× quase metade das palavras se perde.
A duração também não escala linearmente: de 1,25× para 1,5× o áudio encurta 26% (10,6 s → 7,8 s), mais do que a razão nominal de 17%. Hipótese: acima de 1,25× o TTS comprime pausas e vogais de forma desproporcional.
Desacelerar (0,7×) não ajuda o ASR, só alonga o áudio em 45%. Uso prático: para economizar tempo de escuta, 1,25× é o limite seguro.

## E4 · Idioma forçado vs. detecção automática (20 frases × 8 idiomas)

### 11. Nos 7 idiomas latinos e cirílico, tanto faz
O WER é idêntico em inglês, alemão, espanhol e português, com diferenças de 0,2 ponto em russo e francês. A exceção é o italiano (10,5% → 11,7%), onde uma frase curta foi detectada como espanhol: "Adetto di aver costruito un campanello Wi‑Fi" virou "Adentro de haber construido un campanelo WiFi".
### 12. Em Hindi, a detecção automática se perde
O WER romanizado dobra (63% → 117%). Sem o idioma, o ASR mistura inglês no meio da frase ("Swedish Academy made a Nobel Summit..."). Em idiomas com pouco treino, vale sempre forçar o idioma.

## E5 · Pesos int4 vs. int8 do TTS (20 frases × 7 idiomas)

### 13. Metade do tamanho, mesma inteligibilidade
O total dos 7 idiomas fica em 10,0% (int8) contra 10,1% (int4), com 8,8 MB em vez de 17,4 MB. O único idioma com diferença visível é o alemão (13,9% → 16,2%), mas os intervalos de 95% se sobrepõem (10,9–17,3% contra 13,3–19,3%). A velocidade não muda (RTF ~0,03 nos dois): na CPU, o int4 economiza disco e memória, não tempo.

## E6 e E10 · Frases difíceis: números, siglas, nomes (42 itens × 6 idiomas, todas as vozes)

Cada item tem a forma escrita ("R$ 25") e as formas faladas aceitas ("vinte e cinco reais"). No E6 o TTS recebe a forma escrita; no E10, a falada. A diferença mostra quanto do erro é do **front‑end de texto** do TTS e quanto é limite da voz ou do ouvido.

### 14. Correção de método: o gabarito aceita qualquer leitura válida
Na primeira contagem, o E10 dizia que dar o texto já verbalizado **piorava** o português em moeda (31% → 44%). Olhando as hipóteses, o ASR ouvia perfeitamente "vinte e cinco reais" e escrevia "25 reais.", e o gabarito estrito, que não expande números, contava isso como erro. Agora uma transcrição vale se casar com a forma escrita **ou** com uma forma falada, com números e dinheiro escritos do mesmo jeito dos dois lados (`eco.stress.gold_match`). Com isso, moeda em português fica 31% → 5%.

### 15. O que o front‑end de texto estraga
Dar o texto verbalizado reduz muito o erro em:
- **moeda**: português 31% → 5%, inglês 18% → 0% ("£8.50" era lido "pounds eight point five zero");
- **abreviações** em português: 30% → 1% ("A Sra. Costa chegou às 6h." virou "Aza, conste-se boa cizara");
- **endereços web** em inglês: 39% → 13%.

### 16. O que não depende do texto
- **Nomes estrangeiros** ficam em 46–67% com qualquer entrada (Siobhan, Nguyen, Dvořák, Reykjavík). É limite do par voz/ouvido, coerente com o E1.
- **Soletrar siglas piora**: português 16% → 28%, espanhol 14% → 21%. O ASR reconhece "ONU" melhor do que "O. N. U.". O mesmo apareceu no `eco lint` com IBGE.
- **Telefones em português** seguem ruins (29% → 26%): é a sequência longa de dígitos, não a formatação.

### 27. Francês, alemão e italiano: cada idioma erra num lugar diferente
Os mesmos 42 fenômenos, escritos à mão para fr/de/it (`data/stress/`, CC0), com todas as vozes:
- **Francês** já erra 27% em frases sem número nenhum ("le quai nord" → "le Kénor", "vert vif" → "ver vivre", e o ASR troca "qu'il fasse" por "qu'ils fassent", que soa igual). Dar o texto verbalizado não ajuda em abreviações (39% → 40%) nem em horários (17% → 21%): no francês, o limite é a voz e o ouvido, não o front‑end.
- **Alemão** acerta moeda nas duas formas (0%), mas piora quando recebe números por extenso: cardinais 19% → 26%, anos 7% → 14%. Palavras compostas longas ("dreitausendzweihundertfünfzig") saem embaralhadas ("drei aus ein 250"); com dígitos, o front‑end do TTS lê melhor.
- **Italiano** é o oposto: abreviações caem de 21% para 3% e datas de 17% para 6% com o texto verbalizado. É o idioma em que o front‑end mais atrapalha.
- Correção de método (D20): em alemão o gabarito tem "siebenundvierzig" numa palavra, e o ASR às vezes escreve "sieben und vierzig". Isso contava 3 erros. Agora as partes de número são juntadas dos dois lados antes de comparar.

## E7 · Contexto do ASR com os nomes da frase (20 frases × 7 idiomas)

### 17. Dar os nomes ao ASR ajuda, e só nos nomes
O `context` do Kitten‑ASR, preenchido com os nomes próprios da frase, reduz o erro **nos nomes** em todos os idiomas, sem piorar o resto (variação de ±0,7 ponto). O maior ganho é em português, de 41,8% para 25,4%. O WER total cai pouco (por exemplo, português 8,1% → 6,9% e inglês 3,8% → 2,9%), porque nomes são poucas palavras.
O alemão fica fora desta tabela, pelo mesmo motivo do E1: todo substantivo alemão começa com maiúscula. Ressalva: aqui o contexto vem do próprio gabarito. Num uso real, viria de uma agenda, de uma lista de produtos ou do texto da tela.

### 26. Contexto automático: mais nomes ajudam, lista longa demais é copiada
O `--auto-names` passou a incluir o nome que abre a frase (D19). No mesmo protocolo, a primeira versão melhorou ou empatou em 6 idiomas, mas **o alemão foi de 13,2% para 35,7%**. Com todo substantivo marcado como nome, o contexto virava uma lista longa, e quando ela começava com as mesmas palavras do áudio ("USA, Gymnastics, …"), o ASR **copiava a lista como transcrição** e às vezes entrava em loop. Isso só aconteceu com 6 ou mais nomes no contexto (3 de 70 frases; 0 de 210 com menos).
Correção: no máximo 5 nomes, e sem a regra da palavra inicial no alemão. Resultado: alemão 13,4% e, nos outros 6 idiomas, WER médio de 8,69% (heurística do E1) para 8,50%. A rodada sem limite está em `results/e7_names_vocab_uncapped.jsonl`.

## E8 · Tamanho do TTS: Pico 7M, Nano 17M, Mini 82M (20 frases × 8 idiomas, 2 vozes)

### 18. O modelo maior não é mais inteligível
| Modelo | WER (7 idiomas) | IC 95% | Velocidade (RTF) |
|---|---|---|---|
| Pico (7M) | 11,4% | 10,1–12,2% | 0,017 |
| Nano (17M) | 10,3% | 9,1–11,2% | 0,029 |
| Mini (82M) | 11,3% | 10,1–12,1% | 0,173 |

O Mini é 5× maior e 6× mais lento que o Nano, e não é mais claro para o ASR. O Pico, com 7M, fica a 1 ponto do Nano. Ressalva: cada modelo tem vozes próprias (2 por idioma) e "inteligível para um ASR" não é "agradável para um humano". O Mini pode soar mais natural, e isso este benchmark não mede.
No Hindi, o Pico perde mais (CER romanizado 27% contra 21% do Nano).

## E9 · Os 7 idiomas extras do Kitten‑TTS 2 Mini (20 frases × 2 vozes)

### 19. Fora do núcleo de idiomas, o par se degrada rápido
O holandês ainda funciona (WER 20%, CER 6%). O sueco (38%), o dinamarquês (48%) e o finlandês (54%) já perdem metade das palavras, embora o CER (13–20%) mostre que a maior parte das letras chega certa: os erros são de grafia, não de som perdido.
### 20. O ASR "translitera" o que não sabe escrever
Assim como no Hindi, o Kitten‑ASR Tiny escreve **japonês e coreano em alfabeto latino** ("Warewarega kattei siego..." para 我々が飼っている生後...). Contra a escrita nativa, o CER passava de 160%. Com a referência romanizada (japonês via `pyopenjtalk` + `jaconv`; coreano pela decomposição do hangul) e as duas chaves sem espaços, o CER é **40% no japonês e 37% no coreano**.
O turco mostra o mesmo fenômeno de forma mais sutil: a frase sai em grafia "inglesa" e com palavras grudadas ("diyabetik olup şimdi" → "diabetikulupshindi"). Por isso o WER é 99% e o CER 30%.
Para usar estes idiomas de verdade, o gargalo é o ASR, não o TTS. Um ouvinte humano seria o próximo teste.

## E11 · `eco lint`: reescrita automática (42 itens × 6 idiomas, 3 vozes)

O linter escolhe a reescrita só pela ida e volta, sem ver o gabarito. Depois, cada escolha é julgada contra as formas faladas do E6 (`gold_match`).

### 21. Primeira versão: piorava tanto quanto melhorava
Na rodada 1 (`results/e11_lint_v1.jsonl`), 11 itens melhoraram e 9 pioraram, e o português ficou pior no total. As reescritas que pioravam mudavam o sentido ("3rd" → "three rd", "século XXI" → "X. X. I.", "14:45" → "catorce: cuarenta y cinco"), e o juiz de ida e volta as aceitava porque o ASR ouvia exatamente o texto reescrito (D16).

### 22. Com guarda‑corpos: 11 melhoram, 0 pioram, empata com o oráculo
| Idioma | WER original | WER com lint | Melhor possível |
|---|---|---|---|
| Inglês | 8,5% | 6,5% | 6,5% |
| Espanhol | 11,7% | 11,1% | 11,1% |
| Português | 16,7% | 14,8% | 14,8% |
| **Total** | **12,3%** | **10,8%** | **10,8%** |

O ganho está quase todo em **moeda** (16% → 2%): "R$ 25" → "vinte e cinco reais", "£8.50" → "eight pounds and fifty pence". O resto vem de ano, porcentagem, e‑mail e siglas curtas. Nomes (57%) não mudam: nenhuma reescrita de texto conserta um nome que o par voz/ouvido não conhece.
Histórico: a rodada 2 (`results/e11_lint_v2.jsonl`) tinha 12 melhoras porque reescrevia "Dial 911" como "nine hundred and eleven". O ASR entendia melhor, mas a leitura certa é "nine one one". Números logo depois de "dial/disque/llame al" passaram a ficar como estão, e esta rodada 3 perde esse item de propósito.

### 28. Em seis idiomas: 17 melhoram, 0 pioram
Com moeda e números em francês, alemão e italiano (anos alemães lidos como ano, "ein Euro", "d'euros"; telefones com espaço, datas com ponto e números com zero à esquerda ficam como estão):

| Idioma | WER original | WER com lint | Melhor possível |
|---|---|---|---|
| Alemão | 12,3% | 11,7% | 11,7% |
| Inglês | 8,5% | 6,5% | 6,5% |
| Espanhol | 11,7% | 11,1% | 11,1% |
| Francês | 17,6% | 17,2% | 17,2% |
| Italiano | 20,2% | 19,3% | 19,1% |
| Português | 16,7% | 14,9% | 14,9% |
| **Total (252 itens)** | **14,5%** | **13,4%** | **13,4%** |

Moeda segue sendo quase todo o ganho (11,5% → 2,7% nos seis idiomas).
A primeira rodada em seis idiomas teve 1 piora: "Lavora all'ONU" → "all'O. N. U.". A ida e volta aprovou (o ASR ouviu "allo N u", parecido com a própria reescrita), mas contra o gabarito ficou pior. É a armadilha do D16 de novo. Olhando as 18 siglas nas 6 línguas, soletrar uma sigla que se fala como palavra (NASA, ONU, UNO, ADAC, SNCF não) piorou contra o gabarito em 9 casos e melhorou em 2 (ONU em português e UNO em alemão, por pouco). Agora só se soletra sigla sem vogal ou com duas consoantes seguidas (FBI, SNCF, IBGE, TV), D20. O português perde a melhora do "ONU" (14,8% → 14,9%) e ninguém mais piora. A rodada anterior está em `results/e11_lint_v3.jsonl`.

## E12 · Nomes estrangeiros: grafia fonética e contexto (10 frases × 4 vozes × 3 idiomas)

Nomes são a maior fonte de erro que sobrou (57% no E11, ~60% dos erros no E1). Montei um conjunto próprio (`data/names/`) com 30 nomes difíceis (Siobhan, Nguyen, Wojciech, Llandudno, Szczęsny...) e, para cada frase, uma **grafia fonética** escrita à mão na ortografia do idioma ("Shivawn", "Xivón", "Shivón"). É o "dicionário de pronúncia" que produtos de voz usam. A nota é sempre contra a **grafia original**: o que conta é o nome voltar escrito certo.

| Idioma | Original | Fonética | Original + contexto | Fonética + contexto | Escolha por frase |
|---|---|---|---|---|---|
| Inglês | 16% · 60% | 6% · 69% | 38% · 45% | 30% · 54% | **40% · 40%** |
| Português | 10% · 81% | 4% · 77% | 32% · 61% | 19% · 64% | **38% · 55%** |
| Espanhol | 14% · 62% | 10% · 61% | 40% · 47% | 23% · 53% | 39% · 46% |

(Cada célula: nomes reconhecidos · WER da frase.)

### 23. A grafia fonética sozinha piora
O TTS passa a pronunciar melhor, mas o ASR escreve o que ouve: "Shivawn", não "Siobhan". Os nomes certos caem para menos da metade (por exemplo, inglês 16% → 6%). Uma grafia fonética só faz sentido se quem ouve não precisar escrever o nome.

### 24. O contexto do ASR é a alavanca: 2–3× mais nomes certos
Dar ao ASR a lista de nomes (como no E7) leva os acertos de 10–16% para 32–40%. É o maior ganho isolado do projeto para nomes, e não exige mudar o texto.

### 25. Fonética + contexto ajuda em alguns nomes; escolher frase a frase captura isso
No total, "fonética + contexto" fica abaixo de "original + contexto", mas vence em nomes cuja grafia o TTS lê errado (Leicester e Worcester em português e espanhol, Mbappé, Zbigniew). Escolher, para cada frase, a versão cuja ida e volta erra menos contra o texto original não cai na armadilha do E11, porque a referência é o texto que se quer falar, não a reescrita.
Para não escolher e avaliar com as mesmas vozes, a escolha usa 2 vozes e a avaliação as outras 2, nos dois sentidos. Resultado: o WER cai de 45% para 40% em inglês e de 61% para 55% em português, e os nomes certos sobem 2–6 pontos. Em espanhol, fica igual.
Ressalvas: as grafias fonéticas são minhas, sem revisão de falantes nativos, e 30 nomes é pouco. Vários nomes (Siobhan, Nguyen, Saoirse, Llandudno, Szczęsny) não voltam certos em nenhuma condição.

## E13 · Reprodutibilidade (40 frases × 8 idiomas, primeira voz)

### 29. O ASR é determinístico; o TTS tem ruído próprio
Mesmo texto e voz, mudando só como o áudio chega ao ASR:
- **O mesmo lote, de novo ou em ordem inversa**: transcrição idêntica em 100% das frases. O ASR no MPS é determinístico, e a posição no lote não importa.
- **Uma frase por vez** em vez de lote de 8: 2% das transcrições mudam (6 de 280), sem mudar o WER do corpus (variação de até 0,2 ponto por idioma). O preenchimento (padding) do lote altera detalhes do decodificador.
- **Sintetizar o mesmo texto de novo**: o áudio **nunca** sai igual, porque o grafo ONNX do Kitten‑TTS 2 tem um gerador de ruído (`RandomNormalLike`, no vocoder). A diferença é pequena (mesmo comprimento, ~2% de RMS), mas muda 7% das transcrições: 10 de 280 frases mudam o número de erros, em até 2 palavras. O WER do corpus mexe até 0,4 ponto (russo).

Consequências:
- Diferenças de **WER de corpus** abaixo de ~0,5 ponto entre duas rodadas não significam nada. Os intervalos de confiança do bootstrap (que reamostram frases) já são mais largos que isso.
- Diferenças de **uma frase isolada** podem ser só ruído do TTS. Foi o que aconteceu com "Lavora all'ONU": 42% numa rodada e 58% em outra, com o mesmo texto e as mesmas vozes. Por isso o D20 se apoia nas 18 siglas juntas (9 pioras contra 2 melhoras), não num item.
- O `eco lint` compara candidatos com áudios sintetizados na hora, e esse ruído entra na escolha. Usar 3 vozes por candidato atenua o efeito. Com o critério atual, a escolha empata com o oráculo nos 6 idiomas.

## Tabelas

<!-- AUTO:BEGIN -->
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
<!-- AUTO:END -->
