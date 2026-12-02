# Amostras de áudio

Geradas com o equivalente a `python -m eco say`, voz padrão de cada idioma, 24 kHz. O que o Kitten‑ASR Tiny ouviu de cada uma:

| Arquivo | Texto | O ASR ouviu |
|---|---|---|
| [pico_en_4-month-old.wav](pico_en_4-month-old.wav) | We now have 4‑month‑old mice that are non‑diabetic. | We now have four‑month‑old mice that are non‑diabetic. ✓ |
| [nano_en_4-month-old.wav](nano_en_4-month-old.wav) | (mesmo) | We now have **form‑unthled** mice that are non‑diabetic. ✗ |
| [mini_en_4-month-old.wav](mini_en_4-month-old.wav) | (mesmo) | We now have four‑month‑old mice that are non‑diabetic. ✓ |
| [nano_en_siminoff.wav](nano_en_siminoff.wav) | Ring's CEO, Jamie Siminoff, remarked that the company started when his doorbell wasn't audible. | …Jamie **Simonov**… |
| [nano_pt_campainhas.wav](nano_pt_campainhas.wav) | A empresa surgiu quando ele não conseguia ouvir as campainhas. | …ouvir as **campanhas**. |
| [nano_hi_namaste.wav](nano_hi_namaste.wav) | नमस्ते, आप कैसे हैं? | *Namaste, apa kese hai?* (romanizado) |

Áudio sob Apache‑2.0 (licença dos modelos Kitten‑TTS 2 Pico/Nano/Mini).
