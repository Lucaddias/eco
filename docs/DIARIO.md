# Diário de experimentos

Linha do tempo do projeto, **incluindo o que deu errado**. Horários no fuso de Brasília (UTC−3).
As decisões que saíram daqui estão justificadas em [DECISOES.md](DECISOES.md); os números finais, em [RESULTADOS.md](RESULTADOS.md).

Máquina: Mac Apple Silicon (arm64), 24 GB de RAM, macOS 27.2. Python 3.12 (uv), `kittenml` 0.9.9, PyTorch 2.15, onnxruntime 1.32.

---

## 2026‑12‑01

### 19:36 · Ponto de partida
Pedido: "um projeto com IA pequena, usando como exemplo os modelos da Stellon Labs". Pesquisa no site: a Stellon Labs é o laboratório por trás da marca **KittenML**. Modelos públicos no Hugging Face: Kitten‑TTS 2 (1,7B, licença comunitária restritiva), **Nano (17M, Apache‑2.0)**, Mini (82M), Pico (7M) e **Kitten‑ASR Tiny (~470M)**.
Ideia escolhida: ligar TTS→ASR e usar a ida e volta como juiz automático (D1).

### 19:40 · Primeiro contato, primeira falha
- `uv venv --python 3.12` + `uv pip install kittenml` → instalou `transformers` 5.25.
- TTS Nano funcionou na primeira tentativa.
- ✗ **ASR quebrou ao carregar**: `KeyError: 'default'` em `ROPE_INIT_FUNCTIONS`, porque a transformers 5.x mudou a API de RoPE.
- ✓ `transformers<5` (4.57.6) resolveu. A frase "Hello there, this is a quick test of a tiny speech model." voltou **idêntica**. (D2)

### 19:44 · Velocidade
- TTS: a 1ª chamada leva **13–15 s** (carrega o fonemizador e aquece o ONNX). Depois, **0,26 s para 4 s de áudio** (RTF ≈ 0,065, ~15× mais rápido que tempo real).
- ASR (80 s de áudio, 8 frases): CPU 16,6 s sequencial / 17,8 s em lote. MPS 9,8 s / **8,1 s em lote**. O lote ajuda no MPS e atrapalha na CPU. (D6)
- Primeiro achado qualitativo: "4‑month‑old" voltou como **"form‑unthold"**.

### 19:46 · Corpus
- ✗ `openlanguagedata/flores_plus` e `facebook/flores`: exigem login no HF.
- ✗ `gsarti/flores_101`: só um script que aponta para o tarball oficial.
- ✓ Tarball oficial do FLORES‑101 (13 MB), copiados 8 idiomas. (D3)

### 19:47 · Métricas
WER/CER com normalização multilíngue e números por extenso, 21 testes. Um teste documenta a limitação dos anos ("1990" ≠ "nineteen ninety").

### 19:48 · Piloto: 10 frases × 1 voz × 8 idiomas
| Idioma | WER |
|---|---|
| en | 5,8% |
| fr, pt | 9,2% |
| es | 9,9% |
| it | 10,3% |
| de | 13,7% |
| ru | 18,0% |
| **hi** | **103%** ✗ |

- Os erros se concentram em **nomes próprios**: "Ehud Ur" → "Eudur", "Siminoff" → "Simonov", "Danius" → "Daniels".
- ✗ **Hindi a 103%**. Investigando: o ASR responde "Unho ne kaha, ki ap hamare pas char mahine…", ou seja, Hindi **romanizado**, mesmo com o idioma forçado. O conteúdo estava quase todo certo.
- ✓ Transliterador Devanágari→latim + chave frouxa (D5).
  - ✗ O primeiro teste falhou: "हैं" virava "hen" e o ASR escreve "hai". A nasal final é nasalização da vogal, que a romanização informal omite. Corrigido.
  - Resultado: Hindi com **CER romanizada ≈ 18,6%**, um número que conta uma história bem diferente de "103%".

### 19:49 · Disparo de todos os experimentos (E1–E5) em segundo plano

### 19:52 · ✗ Lentidão e conflito de porta
- O benchmark rodava a **~10 frases/min**, 3× mais lento que o piloto.
- Diagnóstico com `ps`: (1) **outras duas sessões do Claude** rodando benchmarks de fala na mesma máquina (projetos vizinhos) e disputando a GPU; (2) **`fileproviderd` do iCloud a 118% de CPU**, sincronizando o `.venv` de 1 GB dentro de Documents.
- ✓ Interrompi o run (nada se perdeu, o JSONL é retomável), movi para `.venv.nosync` com symlink (D8) e reiniciei: ~18–23 frases/min, variando com a carga das outras sessões.
- ✗ O preview do app abriu o servidor de *outra* sessão: a `launch.json` da pasta‑mãe é compartilhada e a porta 8765 estava ocupada. ✓ Acrescentei uma configuração própria na porta 8790, sem mexer na existente.

### 19:55 · App Eco Coach funcionando
Treino de pronúncia, Estúdio de eco e Resultados. Testado no navegador embutido: "Dr. Ehud Ur said the 4‑month‑old mice…" volta como "Dr. Ahud Ur said the form‑unthled mice…", com o diff palavra a palavra mostrando exatamente onde o eco se distorce.
- Melhoria: o Estúdio chamava o TTS duas vezes (`/roundtrip` + `/speak`). Agora o roundtrip devolve o áudio em base64.

### 19:57 · E6 e E7 desenhados
- E6: 126 frases autorais (en/pt/es) de estresse de normalização, com várias formas faladas aceitas (D10).
- E7: o ASR aceita `context`. Passar os nomes próprios da frase corrige os nomes?

### 19:59 · ✗ Artefatos de normalização descobertos nos dados parciais
A tabela de "trocas mais frequentes" mostrou `one → eleven` (15×) e `us → s` (6×). Os dois casos eram **erros da minha métrica, não do sistema**:
- "802.11n" virava "oitocentos e dois *vírgula um um*", e o ASR escreveu "802‑11N", que está certo.
- A referência tem "US" e o ASR escreveu "U.S.".
- ✓ Regras para identificadores pontuados (com cuidado para "2.4Ghz" continuar sendo decimal; há teste para isso) e siglas com ponto.
- ✓ `summarize.py` passou a **recalcular as métricas em memória** a partir de ref/hyp.
  - ✗ Quase usei o `rescore` em disco no arquivo que o benchmark ainda escrevia, o que perderia linhas (D7). Ficou registrado.

### 20:02 · Descoberta: Pico e Mini também funcionam
O cache do HF tinha Mini e Pico (baixados por outra sessão). Os três carregam pelo mesmo SDK:

| Modelo | Vozes | Idiomas | Tempo p/ ~4 s de áudio |
|---|---|---|---|
| Pico (7M) | 30 | 8 | 0,13 s |
| Nano (17M) | 37 | 8 | 0,25 s |
| Mini (82M) | 118 | 16 | 2,05 s* |

\*medido com a GPU/CPU disputada.
Nasceram o E8 (tamanho × inteligibilidade) e o E9 (7 idiomas extras do Mini). (D12)

### 20:04 · Testes
93 testes: 86 rápidos (sem modelos; API HTTP com modelo falso) + 7 de integração com os modelos reais, todos passando. Um dos de integração documenta o achado do Hindi romanizado.

### 20:05 · ✗ Pipeline morto de fora
O shell do `run_all.sh` e o `caffeinate` foram encerrados (exit 144) sem eu ter mandado. O Python ficou órfão (pai = launchd). Causa provável: um `pkill` de outra sessão ou o próprio ambiente. ✓ Reiniciado com `nohup`, encadeando as duas baterias e o resumo (`scripts/run_everything.sh`). O JSONL retomável evitou qualquer perda.

### 20:06 · CLI
`python -m eco echo "…" --all-voices` mostrou que as **4 vozes em português** fazem "campainhas" voltar como "campanhias"/"campaninhas". Um erro igual em todas as vozes aponta para o fonemizador do TTS (o "nh" depois do ditongo), não para uma voz específica.

### 21:05 · ✗ ASR 8× mais lento: swap
O E1 caiu para ~7 frases/min. O RTF do ASR subiu de **0,26** (primeiras 100 frases) para **2,07** (últimas 100), enquanto o do TTS ficou estável (0,08).
- Primeira suspeita: GPU disputada com a sessão vizinha (`ouvido`, 441% de CPU). ✗ **Refutada**: um processo *novo* no mesmo momento mediu RTF 0,12 no MPS (e 0,28 na CPU).
- Causa real: **swap de 16 GB / 17 GB**. Três sessões carregando modelos de fala em 24 GB de RAM, e o processo de longa duração foi paginado para disco (RSS de 15 MB).
- ✓ `Eco.hear` passou a chamar `torch.mps.empty_cache()` depois de cada chamada, e o processo foi reiniciado.
- ✓ **Escopo reduzido** para caber numa máquina compartilhada: E1 com 30 frases/voz (o resumo usa as mesmas 30 em todos os idiomas, inclusive no inglês, que já tinha 50) e experimentos secundários com 20 frases.

### 21:12 · Hipótese refutada: "o TTS corta o fim de frases longas"
Uma transcrição parecia terminar cedo ("…throughout the late"). Contei os registros do E1 em que a transcrição perde 2 ou mais palavras finais: **0 de 620**. O "corte" era meu `print` truncando em 160 caracteres.

### 21:13 · E10 e uma rede de segurança para o resumo
- E10: os mesmos itens do E6, com o TTS lendo a forma falada ideal. Isola o front‑end de texto.
- ✗ Bug meu no `summarize.py`: o bloco do E10 reaproveitava a variável `rows`, e a tabela do E6 sairia com os números do E10. Corrigido e coberto por `tests/test_summarize.py`, que roda o resumo inteiro sobre JSONLs sintéticos de todos os experimentos.

### 21:14 · Amostras de áudio
Pico (7M) e Mini (82M) leem "4‑month‑old" certo; **só o Nano erra** ("form‑unthled"). Então o defeito não acompanha o tamanho do modelo.

### 21:15 · `eco lint`
Um linter de TTS: gera reescritas, faz a ida e volta de cada uma e recomenda a melhor (D15).
- Inglês: as frases testadas já voltavam perfeitas.
- Português: apontou "IBGE" como palavra de risco.
- ✗ Primeira versão: em "R$ 8,50", venceu a reescrita *errada* "R$ oito vírgula cinco". Duas causas: o `num2words` lê 8,50 como 8,5, e o ASR escreve "8,50 reais", que não casava com "oito reais e cinquenta centavos".
- ✓ Verbalizador de moeda próprio, dinheiro canonizado nos dois lados e a regra de números sem tocar em valores monetários. Resultado:
  - "R$ 8,50": **79% → 17%** (o que sobra é "custou" ouvido como "costou" em todas as vozes);
  - "R$ 25": 19% → 0%;
  - "€ 1,5 milhão": 38% → 0%.
- E11 criado para medir o linter contra o gabarito, sem que ele veja o gabarito.

### 21:35 · E1 completo (1.350 idas e voltas, 37 vozes)
- Ranking: en 4,0% < es 6,8% < pt 8,0% < fr 8,5% < it 12,5% < de 14,1% < ru 20,7%.
- Nomes próprios: ~60% dos erros em en/pt.
- A voz quase não importa (1,0–1,2×), salvo no russo (1,3×).
- ✗ **Falha da minha heurística**: o alemão aparecia com "31,5% de nomes", porque todo substantivo alemão é maiúsculo. Saiu da análise de nomes.
- Três hipóteses testadas nos próprios dados:
  - ✓ **Consoantes dobradas no italiano**: 14% das trocas (contra 0–8% nos outros idiomas, quase só em nomes).
  - ✗ "ASR prefere grafia de Portugal": só comitê → comité.
  - ✗ "O russo erra pelas terminações de caso": 26% das trocas, igual aos outros idiomas.
- Achado extra: 16% (es) e 11% (pt) das trocas são só de acento.

### 21:45 · Causa provável do "exit 144" das 20:05
A nota de conhecimento compartilhada no vault (escrita por uma das sessões vizinhas) avisa que `pkill -f run_all.sh` foi usado lá e mata processos de outras sessões. O meu `scripts/run_all.sh` casa com esse padrão: muito provavelmente foi isso que derrubou meu pipeline.
Conferi o caminho inverso: os `pkill` que eu rodei usavam `scripts/run_all.sh` e `run_experiments.py`, que **não** casam com nenhum script das sessões vizinhas (a delas é `telefone-sem-fio/run_all.sh`). Lição para máquinas compartilhadas: nomes de script únicos e encerramento por PID, nunca por nome.

### 21:40 · `eco lint` no app: rápido o bastante?
- ✗ A busca exaustiva (até 16 combinações × 3 vozes) passou de 50 s sem responder no app.
- ✓ Busca gulosa (original + cada reescrita sozinha + combinação das que ajudaram): até 6 candidatos, **20 s** com a máquina carregada.
- No exemplo "O ingresso custa R$ 25 e o IBGE divulgou 15% de alta.", "moeda" levou de 29% para 7%. **Soletrar a sigla piorou** ("I. B. G. E.", 36%), e o linter descartou isso sozinho.

### 22:47 · E2 (ruído) terminou
- ✓ Ruído branco degrada devagar até 10 dB (10% → 15%). O espanhol aguenta 0 dB com 21%.
- ✓ Canal telefônico (8 kHz) não custa nada.
- ✗ Surpresa: com vozes concorrentes a 5 dB, o WER de corpus deu 215% em português. Fui olhar: uma única frase virou 445 palavras de "uma cidade que não tem uma cidade que não tem...". O decodificador entrou em loop. Um par de loops destrói a média de corpus.
- Correção de método: a tabela agora mostra mediana por frase, inserções e WER sem loops, com um detector de loop testado (`is_runaway`).
- A 0 dB, mesmo sem loops, o ASR transcreve as vozes concorrentes (inserções de 141%).

### 23:20 · E3 (velocidade) terminou
- ✓ 0,7× a 1,25× não muda o WER. ✗ A 1,5× o erro dobra ou triplica (precipício, não rampa).

### 00:22 · Pipeline terminou, com um buraco
- ✗ O E9 morreu no japonês: o front‑end do Kitten‑TTS Mini precisa de `pyopenjtalk`, `fugashi`, `unidic-lite`, `jaconv` e `mojimoji`, nenhum deles instalado pelo `kittenml`. Coreano, holandês, sueco e turco nem chegaram a rodar.
- Correção: as dependências viraram o extra `ja` do `pyproject.toml`, e o E9 passou a pular, com aviso, um idioma cujo front‑end falha, em vez de abortar tudo.

### 06:00 · Revisão dos resultados E4–E11
- ✗ **E11: o `eco lint` piorava mais do que melhorava em português** (2 melhoraram, 5 pioraram). Abri item por item: as reescritas mudavam o sentido ("3rd" → "three rd", "XXI" → "X. X. I.", telefone lido como cardinal), e o juiz de ida e volta aceitava. Corrigido com guarda‑corpos nas regras (D16). A primeira rodada fica em `results/e11_lint_v1.jsonl`, e o E11 roda de novo.
- ✗ **E10 parecia dizer que verbalizar moeda piora o português** (31% → 44%). Era o gabarito: o ASR escrevia "25 reais" e o gabarito estrito não aceitava. Corrigido com `gold_match` (D17): agora 31% → 5%.
- ✗ O E4 e o E5 misturavam o Hindi em escrita devanágari na conta (WER de ~100% e 146%). Agora o E4 mostra o Hindi romanizado e o total do E5 é só dos 7 idiomas.
- ✗ O E7 incluía o alemão na análise de nomes, o mesmo erro já corrigido no E1. Removido.
- ✓ Achados: o modelo maior (Mini, 82M) não é mais inteligível que o Nano; int4 é de graça; o contexto com nomes reduz o erro em nomes sem piorar o resto; a detecção automática de idioma se perde em Hindi.

### 07:10 · E9 e E11 refeitos
- ✓ E9 com os 7 idiomas. ✗ O CER do japonês (234%) e do coreano (163%) não fazia sentido: o ASR escreve os dois em alfabeto latino, como no Hindi. Com romanização da referência, fica em 40% e 37% (D18).
- ✓ **E11 rodada 2: 12 melhoram, 0 pioram**, e o `eco lint` empata com o oráculo (10,6%). A rodada 1 tinha 11 melhoras e 9 pioras.

### 08:00 · E11 rodada 3
- "Dial 911" virava "nine hundred and eleven" e contava como melhora. Números de discagem agora ficam como estão. A rodada 3 tem 11 melhoras, 0 pioras e WER 10,8%, ainda empatando com o oráculo. Prefiro um ponto a menos e a leitura certa.
- README ganhou a seção "Limitações".

### 09:00 · E12: grafia fonética para nomes
- Hipótese: escrever "Shivawn" no lugar de "Siobhan" ajuda o TTS. ✗ Sozinha, piora: o ASR escreve o que ouve.
- ✓ O contexto do ASR com os nomes multiplica os acertos por 2–3.
- ✓ Escolher entre original e fonética frase a frase, ambas com contexto, reduz o WER 5–6 pontos em inglês e português. A escolha foi validada com vozes separadas, porque a primeira conta, com as mesmas vozes, era otimista.

### 09:30 · Contexto de nomes no Estúdio
- O achado do E12 virou recurso no app: campo "Nomes para o ASR". Conferido no navegador: "Wojciech… Gdańsk… Worcester" passou de WER 50% para 17%.

### 10:30 · Nome no início da frase e o ASR que copia o contexto
- ✓ O vocabulário do FLORES acha os nomes que abrem a frase: recall de 18/28 para 28/28 no conjunto do E12.
- ✗ No E7, o alemão foi de 13% para 36% de WER: com listas de 6 ou mais "nomes", o ASR copiava o contexto como transcrição ("Lary, Nassar, Veränderungen, Lary, Nassar..."). Limite de 5 nomes e alemão fora da regra nova: 13,4%, e os outros idiomas melhoram um pouco (8,69% → 8,50%).

- O mesmo limite de 5 nomes vale agora para o campo do Estúdio (com aviso dos nomes ignorados) e para `--names` na CLI.

### 11:30 · `eco lint` ~40% mais rápido
- O ASR era chamado uma vez por candidato; agora transcreve todos os candidatos × vozes num lote só por rodada. Com o modelo aquecido: 11,7 → 7,3 s, 6,5 → 3,6 s e 2,9 → 1,7 s nas três frases de teste, com as mesmas notas e a mesma escolha.

### 12:00 · Treino sem nomes por padrão
- Nomes são ~60% dos erros do próprio ASR (E1), então o aluno perdia pontos em nomes que nem a máquina acerta. O Treino agora sorteia frases sem nomes próprios (há 50–260 por nível em cada idioma), com uma caixa "com nomes próprios". O alemão não é filtrado, porque a heurística marca todo substantivo.

### 12:30 · Revisão de código do pacote `eco/`
Uma revisão linha a linha achou 7 problemas, todos corrigidos e cobertos por teste:
- ✗ O guarda‑corpo do D16 deixava "2.4GHz" virar "two .4GHz": protegia só os dígitos colados à unidade. Agora protege o número inteiro.
- ✗ "US$ 2.5 bilhões" (ponto decimal num texto em português) **derrubava** o `eco lint` com ValueError, e o mesmo valia para uma transcrição do ASR como "custou 2.5 reais". Agora um separador isolado do "outro" padrão é entendido, e valores ambíguos ficam como estão.
- ✗ "$1.250" era lido como "one dollar and twenty-five cents"; "$0.99" como "zero dollars and ninety-nine cents"; siglas no fim da frase ganhavam "..".
- ✗ No servidor, um Content-Length negativo prendia a thread, e corpos JSON fora do formato davam 500 em vez de 400.
- Nenhuma frase do conjunto de estresse muda de candidato com as correções, então os números do E11 continuam valendo.

### 13:20 · Front-end: escape e acessibilidade

- Todo texto do usuário e do ASR já passava por `esc()`; faltavam o idioma do histórico (vem do localStorage) e as opções dos seletores. Testado com um histórico adulterado: aparece como texto.
- Abas com `tabpanel`, setas/Home/End e só a aba ativa no Tab; palavras da frase como botões (Enter e Espaço); status e resultado com `aria-live`; cada gráfico com um resumo em texto (`aria-label`); o diff ganhou texto oculto ("ouvido como", "faltou:", "sobrou:"), porque antes a diferença era só cor e risco.

### 13:40 · `eco lint` e estresse em francês, alemão e italiano

- Escrevi 42 frases de estresse para cada idioma (CC0) e as tabelas de moeda (fr/de/it), com anos alemães como ano ("neunzehnhundert…"), "ein Euro"/"un euro" e "d'euros".
- ✗ Os guarda‑corpos estavam na ordem errada: "9h30" virava "9h trinta" (também em português, desde sempre; o E11 tinha escolhido o original, então o número não muda) e "Chiamami al 347 123 4567" tinha os dois últimos grupos por extenso. Os padrões mais específicos agora vêm primeiro.
- Novos guarda‑corpos: datas com ponto (12.05.2001), dígitos em grupos separados por espaço, número com zero à esquerda, ordinal alemão ("am 3. März") e verbos de discar em fr/de/it.
- ✗ Primeira rodada em seis idiomas: 19 melhoram e 1 piora ("all'ONU" → "all'O. N. U."). Nas 18 siglas, soletrar as pronunciáveis piorou 9 e melhorou 2. Regra nova (D20); refiz só os itens de sigla.
- ✗ Alemão "sieben und vierzig" contava 3 erros: as partes de número agora são juntadas no gabarito (D20).
- Resultado: 17 de 252 melhoram, nenhum piora, empata com o oráculo (14,5% → 13,4%).

### 14:10 · E13: reprodutibilidade, e o repositório vai para o GitHub

- Publicado em https://github.com/Lucaddias/eco. Antes, tirei do git o link `.venv` e o `eco.egg-info`, e troquei caminhos locais num log.
- O "Lavora all'ONU" deu 42% numa rodada do E11 e 58% na outra. Para saber de onde vinha a variação, rodei 40 frases × 8 idiomas com o áudio entregue ao ASR de cinco jeitos.
- O ASR é determinístico no mesmo lote, e a ordem não importa. Frase a frase muda 2% das transcrições.
- O TTS nunca repete o áudio: o grafo ONNX tem `RandomNormalLike`. Uma nova síntese muda 7% das transcrições e até 0,4 ponto de WER por idioma. Diferenças de uma frase isolada entre rodadas são ruído.

<!-- continua -->
