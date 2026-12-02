# Testes

Os testes ficam em dois grupos:

| Arquivo | O que cobre | Precisa dos modelos? | Tempo |
|---|---|---|---|
| `test_metrics.py` | Normalização multilíngue, números por extenso, siglas, alinhamento de Levenshtein, WER/CER, diff palavra a palavra | não | < 1 s |
| `test_translit.py` | Transliteração Devanágari→latim e a chave frouxa usada para pontuar o Hindi | não | < 1 s |
| `test_names.py` | Heurística de nomes próprios e atribuição de erros por classe | não | < 1 s |
| `test_stress.py` | Integridade dos arquivos `data/stress/*.tsv` e a pontuação "melhor forma falada" | não | < 1 s |
| `test_bench_audio.py` | Degradações de áudio (SNR exato, babble, telefone), agregação de corpus, bootstrap, leitura do FLORES | não | ~2 s |
| `test_server.py` | API HTTP completa (rotas, validação, path traversal, Hindi romanizado) com um **modelo falso** | não | ~3 s |
| `test_summarize.py` | `scripts/summarize.py` de ponta a ponta sobre JSONLs sintéticos de todos os experimentos (E1–E10), mais o caso "sem resultados" | não | < 1 s |
| `test_cli.py` | Diff colorido do terminal e o parser da CLI | não | < 1 s |
| `test_models.py` | Integração real: TTS → ASR de ponta a ponta e `eco lint` com modelos (8 testes) | **sim** (marcado `models`) | ~30 s (+ download de ~1 GB na 1ª vez) |

## Como rodar

```bash
# instalar (uma vez)
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e ".[dev]"

# testes rápidos (padrão): pulam os que precisam dos modelos.
# Só eles: pip install numpy scipy soundfile num2words pytest  (sem torch; é o que o CI usa)
.venv/bin/python -m pytest

# incluir a integração com os modelos reais
.venv/bin/python -m pytest -m models

# tudo
.venv/bin/python -m pytest -m "models or not models"
```

Os testes rápidos não acessam a rede e não carregam PyTorch. Os de integração baixam os modelos do Hugging Face para `~/.cache/huggingface` na primeira execução.

## Convenções

- Um arquivo por módulo de `eco/`.
- Testes que dependem dos modelos levam `@pytest.mark.models` e são pulados por padrão (`addopts` em `pyproject.toml`).
- Toda correção de normalização vem com um teste do caso que a motivou, por exemplo "802.11n" e "U.S." em `test_metrics.py`.
