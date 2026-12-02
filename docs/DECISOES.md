# Decisões de projeto

Cada decisão traz o contexto, a escolha, as alternativas descartadas e o motivo.
Ordem aproximadamente cronológica. A linha do tempo completa está em [DIARIO.md](DIARIO.md).

---

## D1 · O projeto: um laboratório de "ida e volta" de fala

**Contexto.** O pedido era um projeto com modelos de IA *pequenos*, tomando como exemplo os da Stellon Labs (KittenML). A Stellon publica dois tipos de modelo minúsculo: TTS (texto→fala) e ASR (fala→texto).

**Escolha.** Ligar um no outro: texto → **Kitten‑TTS 2 Nano** → áudio → **Kitten‑ASR Tiny** → texto, e medir a diferença. A máquina vira o próprio juiz. Em cima disso, um app de treino de pronúncia que usa a mesma régua com a voz humana.

**Alternativas descartadas.**
- *Só um app de TTS bonito*: seria uma demo, sem nada a aprender ou medir.
- *Assistente de voz completo (ASR → LLM → TTS)*: o LLM dominaria o tamanho e a latência, e o foco deixaria de ser os modelos minúsculos.
- *Benchmark com áudio humano (FLEURS/Common Voice)*: avalia só o ASR. A ida e volta avalia os dois e cria um juiz automático para o TTS, que costuma depender de ouvintes humanos (MOS).

**Por quê.** Rende resultado mensurável (WER/CER por idioma, voz, ruído, velocidade, tamanho do modelo) e produto utilizável. Tudo roda offline num notebook.

---

## D2 · `transformers<5`

**Contexto.** O `kittenml` 0.9.9 declara `transformers>=4.55`. O resolvedor instalou a 5.25, e o ASR quebrou ao carregar com `KeyError: 'default'` em `ROPE_INIT_FUNCTIONS`: a 5.x removeu a entrada `"default"` do dicionário de RoPE.

**Escolha.** Fixar `transformers>=4.55,<5` (testado com 4.57.6).

**Alternativas descartadas.** *Corrigir o código do kittenml localmente*: frágil, quebraria a cada atualização. *Esperar uma correção upstream*: bloqueante.

---

## D3 · Corpus: FLORES‑101 (frases paralelas)

**Escolha.** Usar os splits `devtest` (avaliação) e `dev` (frases de treino do app) do FLORES‑101, **as mesmas 1.012 frases traduzidas para todos os idiomas**.

**Alternativas descartadas.**
- *Tatoeba*: frases curtas e simples demais, nem sempre paralelas entre os 8 idiomas e com qualidade irregular.
- *FLORES+ / `facebook/flores` no Hugging Face*: exigem login (dataset "gated"). O espelho `gsarti/flores_101` depende de script. Baixamos o tarball oficial direto.
- *Frases escritas por mim*: viés de autor e não comparáveis entre idiomas.

**Por quê.** Frases paralelas tornam a comparação entre idiomas justa: o conteúdo é o mesmo, só a língua muda. Licença CC BY‑SA 4.0 permite redistribuir.

**Efeito colateral conhecido.** O FLORES vem de notícias e da Wikipédia, cheio de nomes próprios (Siminoff, Danius, Ehud Ur). Em vez de esconder isso, medimos separadamente (ver D9).

---

## D4 · Métrica: WER/CER sobre a forma *falada*

**Escolha.** Normalizar a referência e a hipótese do mesmo jeito: NFKC, minúsculas, sem pontuação, apóstrofos colados ("l'homme" = "lhomme"), `ё→е` em russo, siglas com ponto juntadas ("U.S." = "US") e **números por extenso** via `num2words` ("4" e "four" são iguais).

**Alternativas descartadas.**
- *Comparar o texto cru*: "4‑month‑old" vs "four month old" contaria como erro do sistema, quando é só formatação.
- *`jiwer`*: implementamos Levenshtein com backtrace (~40 linhas) porque precisamos do alinhamento palavra a palavra para o diff colorido do app, e isso evita uma dependência.
- *Normalizador do Whisper*: é focado em inglês, e precisávamos de 15 idiomas.

**Limitação documentada.** Anos são expandidos como cardinais ("1990" → "one thousand nine hundred ninety"), e o ASR pode escrever "nineteen ninety". O E6 trata isso aceitando várias formas faladas.

**Métrica agregada.** WER de *corpus* (soma dos erros / soma das palavras), não a média das WER por frase, que superestima o peso de frases curtas. Intervalos de confiança de 95% por *bootstrap* sobre frases (1.000 reamostragens).

---

## D5 · Hindi: o ASR escreve em alfabeto latino

**Descoberta.** Mesmo com `language="Hindi"` forçado, o Kitten‑ASR Tiny transcreve Hindi em **romanização informal** ("Unho ne kaha, ki ab hamare pas…"), e não em Devanágari. Comparando os sistemas de escrita diretamente, o WER fica em ~103%, o que mede ortografia, não inteligibilidade.

**Escolha.** Um transliterador Devanágari→latim próprio (`eco/translit.py`) com apagamento do schwa final e nasalização final omitida. Depois, uma "chave frouxa" que funde variações de grafia comuns (aa/a, ee/i, w/v, aspiradas). Relatamos o Hindi **separado**, com WER/CER romanizados e o aviso de que são aproximações.

**Alternativas descartadas.**
- *Excluir o Hindi*: perderia um achado real sobre o comportamento do ASR.
- *Pacote `indic_transliteration`*: produz romanização acadêmica (IAST/ITRANS), que não casa com o "Hinglish" do ASR, e seriam mais dependências.
- *Somar o Hindi à média geral*: misturaria métricas incomparáveis.

---

## D6 · Execução: ASR em MPS com lote de 8, TTS em CPU (ONNX)

**Medição** (80 s de áudio, M‑series): ASR em CPU 16,6 s sequencial / 17,8 s em lote. Em **MPS, 9,8 s / 8,1 s**. O TTS Nano em ONNX/CPU gera 4 s de áudio em 0,26 s depois do aquecimento (a primeira chamada leva ~13 s).

**Escolha.** MPS automático quando disponível e lote de 8 no benchmark.

---

## D7 · Benchmark retomável em JSONL

**Escolha.** Um registro por linha (idioma, voz, frase, condição, ref, hyp, contagens, tempos), com `flush` a cada lote e chaves já feitas puladas ao reiniciar.

**Por quê.** As rodadas levam horas e a máquina é compartilhada. Interromper (o que aconteceu, ver DIARIO) não pode custar o trabalho feito. Guardar `ref` e `hyp` permite **recalcular as métricas** quando a normalização melhora, sem rodar os modelos de novo (`summarize.py` recalcula em memória).

**Cuidado aprendido.** Nunca reescrever um JSONL que ainda recebe append: o processo continua escrevendo no inode antigo e as linhas se perdem. Por isso o `rescore` em disco é separado do `summarize`.

---

## D8 · `.venv` fora do iCloud (`.venv.nosync`)

**Contexto.** A pasta Documents é sincronizada com o iCloud Drive. Com o venv (~1 GB) lá dentro, o `fileproviderd` chegou a 118% de CPU e o benchmark caiu para ~10 frases/min.

**Escolha.** Renomear para `.venv.nosync` (o macOS não sincroniza nomes com esse sufixo) e manter um symlink `.venv`. Também está no `.gitignore`.

---

## D9 · Separar erros em "nomes próprios" e "o resto"

**Escolha.** Heurística transparente: um token com inicial maiúscula fora do início de frase é nome (siglas também). Erros (substituições e deleções) são atribuídos à classe da palavra de referência.

**Alternativa descartada.** *NER com spaCy*: o pacote vem como dependência do kittenml, mas exigiria modelos por idioma (mais downloads) e não existe para todos os 15 idiomas. A heurística erra pouco nos idiomas com caixa e não se aplica ao Hindi (sem caixa), que fica de fora.

---

## D10 · Teste de estresse com frases autorais e várias formas faladas (E6)

**Escolha.** 42 frases por idioma (en/pt/es), escritas para o projeto, em 14 categorias (números, anos, datas, moeda, %, horas, abreviações, siglas, ordinais, decimais, telefones, web, nomes estrangeiros, frases simples de controle). Cada uma traz uma ou mais formas faladas aceitas, e o erro é o **mínimo** entre a forma escrita e as faladas.

**Por quê.** Separar "o TTS leu errado" de "o ASR escreveu diferente". "R$ 25" pode voltar como "25 reais" ou "vinte e cinco reais", e as duas formas estão certas.

**Limitação.** Só 3 idiomas, porque não confio na minha escrita de russo, hindi etc. para gerar formas faladas corretas.

---

## D11 · App sem framework (stdlib `http.server` + JS puro)

**Escolha.** `ThreadingHTTPServer` com um lock nas inferências, front‑end em HTML/CSS/JS sem dependências e áudio gravado no navegador a 16 kHz e enviado como WAV.

**Alternativas descartadas.**
- *FastAPI/Gradio*: mais dependências e menos controle do visual.
- *Enviar WebM/Opus do MediaRecorder*: exigiria ffmpeg no servidor. Codificar WAV no navegador tem ~15 linhas.

**Segurança.** Escuta só em `127.0.0.1`. Valida idioma, voz, velocidade e tamanho do texto/upload, e bloqueia path traversal. O áudio nunca sai da máquina.

---

## D12 · Comparar tamanhos: Pico (7M) × Nano (17M) × Mini (82M)

**Contexto.** Durante o trabalho descobrimos que as variantes Pico e Mini também carregam pelo `kittenml`. O Mini fala 16 idiomas (118 vozes).

**Escolha.** E8 com as mesmas frases e as 2 primeiras vozes de cada idioma nos três tamanhos, e E9 com os 7 idiomas extras do Mini que o ASR também entende. Japonês e coreano são medidos por **CER**: o japonês não separa palavras por espaço, e as "palavras" do coreano (eojeol) são unidades aglutinadas longas.

---

## D13 · Documentação e commits desde o início

**Pedido do Luca.** Documentar para publicar no GitHub e commitar cedo, porque o ambiente pode ser temporário.

**Escolha.** Um commit por etapa, desde o esqueleto. Os resultados brutos (`results/*.jsonl`) também vão para o repositório, porque são a evidência das métricas e permitem recalcular tudo sem os modelos.

---

## D14 · Liberar o cache do MPS e reduzir o escopo

**Contexto.** Depois de ~1 h, o ASR ficou 8× mais lento. Não era disputa de GPU: um processo novo media RTF 0,12. A máquina estava com 16 GB de swap (três sessões com modelos de fala em 24 GB), e o processo longo foi paginado para disco.

**Escolha.** `torch.mps.empty_cache()` depois de cada chamada do ASR, e escopo menor: E1 com 30 frases por voz, experimentos secundários com 20.

**Alternativas descartadas.**
- *ASR na CPU*: 2,3× mais lento que o MPS saudável.
- *Parar as outras sessões*: não são minhas.
- *Manter 50 frases*: o pipeline levaria mais de 12 h.

**Custo.** Intervalos de confiança mais largos. O resumo usa as mesmas 30 frases em todos os idiomas, inclusive no inglês, que tinha 50, para a comparação continuar paralela.

---

## D15 · `eco lint`: reescrever o texto e deixar a ida e volta escolher

**Contexto.** E6/E10 mostram que boa parte do erro em números, moeda e siglas vem do **front‑end de texto** do TTS: com a forma falada na entrada, o erro cai.

**Escolha.** Para cada frase, gerar candidatos (moeda, números, símbolos e siglas, em todas as combinações), fazer a ida e volta de cada um com 3 vozes e ficar com o que o ASR entende melhor. Em empate, fica o original.

**Detalhes que importaram.**
- **Pontuação "melhor referência equivalente"**: "R$ 25" e "vinte e cinco reais" são a mesma coisa, então a hipótese é comparada com a referência mais próxima entre os candidatos.
- **Dinheiro canonizado nos dois lados**: o ASR escreve "8,50 reais". Sem canonizar, a versão correta perdia para uma reescrita errada ("R$ oito vírgula cinco"), um bug pego no teste manual.
- **A regra "números" não toca em dinheiro**, que fica para a regra "moeda", porque o `num2words` lê 8,50 como 8,5 e perde os centavos.
- **Verbalizador de moeda próprio**: o `num2words` não tem `to_currency` para pt_BR e lê o inteiro 25 como "zero dollars, twenty‑five cents".

**Avaliação honesta (E11).** O linter escolhe sem ver o gabarito. Depois, a escolha é julgada contra as formas faladas de referência do E6, e o relatório mostra quantos itens melhoraram **e quantos pioraram**, além do "melhor possível" (oráculo).

## D16 · O juiz de ida e volta precisa de guarda‑corpos

**Contexto.** A primeira rodada do E11 mostrou que o `eco lint` **piorava** 9 itens de 126. Em quase todos, a reescrita mudava o sentido: "3rd" virou "three rd", "14:45" virou "catorce: cuarenta y cinco", "século XXI" virou "X. X. I." e o telefone "3456‑0142" foi lido como "três mil, quatrocentos e cinquenta e seis menos cento e quarenta e dois". O juiz aceitou tudo isso porque compara o que o ASR ouviu com o texto reescrito: mede fidelidade à reescrita, não ao sentido original.

**Escolha.** As regras só propõem reescritas que preservam o sentido. Números colados a letras (ordinais, unidades), horas, números com hífen ou barra e sequências de 5 ou mais dígitos não viram cardinais, e numerais romanos não são soletrados como sigla. Cada caso virou teste.

**Descartado.** Confiar só no juiz automático e deixar ele filtrar. Ele não tem como saber que "three rd" não é "third", porque o erro está antes dele.

## D17 · Gabarito: vale qualquer leitura aceitável

**Contexto.** No E10, dar ao TTS "vinte e cinco reais" parecia pior do que dar "R$ 25" (português, moeda: 31% → 44%). As hipóteses eram perfeitas ("O ingresso custa 25 reais."): o ASR escreve dígitos, e o gabarito estrito não expandia números para não esconder erros do front‑end.

**Escolha.** `gold_match` = o menor erro entre a comparação estrita e uma comparação com números e dinheiro escritos do mesmo jeito dos dois lados. Expandir sozinho também falhava ("3:30 PM" expande mal), por isso o mínimo das duas. As tabelas do E6, do E10 e do E11 usam essa regra. O E11 também guarda a nota estrita (`gold_wer_strict`).

## D18 · Japonês e coreano comparados por romanização sem espaços

**Contexto.** O E9 mostrou que o ASR escreve japonês e coreano em alfabeto latino. Contra a escrita nativa, o CER passava de 160% e não dizia nada.

**Escolha.** Romanizar a referência (japonês: leitura em kana pelo `pyopenjtalk`, convertida pelo `jaconv`; coreano: romanização revisada sílaba a sílaba, com números escritos pelo `num2words`), juntar tudo sem espaços (a divisão de palavras em romaji é arbitrária) e comparar chaves frouxas (`loose_key`, mais g/k, d/t, b/p, r/l e eo/o no coreano). É uma aproximação, como no Hindi (D9), e por isso aparece marcada como "(rom.)".

**Descartado.** WER nesses idiomas: sem espaços confiáveis, não há "palavra" para comparar.

## D19 · Nome no início da frase: decidir pelo vocabulário do FLORES

**Contexto.** A heurística de nomes (D10) ignora a primeira palavra da frase, porque ela sempre tem maiúscula. No `--auto-names`, isso perdia exatamente o nome que abre a frase ("Wojciech moved from Gdańsk...").

**Escolha.** Com o idioma informado, uma palavra inicial com maiúscula conta como nome se a forma em minúscula nunca aparece no texto do FLORES‑101 daquele idioma (dev + devtest, ~2.000 frases). No conjunto de nomes do E12, o recall vai de 18/28 para 28/28, sem falsos positivos.

**Custo conhecido.** Em 200 frases do FLORES, cerca de um terço das palavras iniciais marcadas são palavras comuns que só aparecem no começo de frase ("Historians", "Asimismo", "Concordamos"). Para o contexto do ASR, o custo provável é pequeno, mas o efeito de nomes falsos no contexto não foi medido. As análises do E1 e do E7 continuam com a heurística antiga, para não mudar números já publicados.

**Medido depois (E7, condição `names_auto`).** Os nomes falsos não pioraram nada visível, mas listas longas sim: com 6 ou mais nomes, o ASR às vezes copia o contexto como transcrição (alemão, 3 de 20 frases, WER 13% → 36%). Por isso o contexto automático tem no máximo 5 nomes e, no alemão, não usa a regra da palavra inicial (`eco.names.context_names`).

## D20 · Siglas que se falam como palavra não são soletradas; números alemães juntados no gabarito
**Contexto.** Ao estender o `eco lint` e o teste de estresse para francês, alemão e italiano, apareceram dois problemas:
- o linter trocou "all'ONU" por "all'O. N. U." em italiano, e piorou contra o gabarito;
- em alemão, "sieben und vierzig" contava 3 erros contra "siebenundvierzig".

**Decisão.**
1. `rewrite_acronyms` só soletra siglas sem vogal ou com duas consoantes seguidas (FBI, SNCF, IBGE, TV). As que alternam consoante e vogal (NASA, ONU, UNO, ADAC, CAP) são ditas como palavra e ficam como estão.
2. `gold_match` junta, em alemão, as partes de número consecutivas ("sieben und vierzig" → "siebenundvierzig") dos dois lados. Um "und" no fim da sequência volta a ser palavra da frase.
3. O resumo recalcula o gabarito do E11 a partir das transcrições guardadas, para mudanças de pontuação valerem sem rodar os modelos de novo.

**Por quê.** Nas 18 siglas dos 6 idiomas, soletrar uma sigla pronunciável piorou em 9 e melhorou em 2. A ida e volta não serve de juiz aqui, porque mede fidelidade à reescrita (D16). A regra pela forma da sigla é simples e explica a maioria dos casos.

**Alternativas descartadas.**
- Lista de siglas por idioma: não generaliza.
- Continuar testando cada caso pela ida e volta: é justamente o juiz que errou.
- Juntar números no `normalize` global: mudaria o WER do E1 em alemão sem necessidade; o FLORES quase não tem números por extenso.

**Custo.** O português perde a pequena melhora em "ONU" (E11 14,8% → 14,9%).

