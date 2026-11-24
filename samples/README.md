# Samples and test plan guide (M5, Yasar)

Test photos (handouts, diagrams, tables) and recorded questions for the demo and for every
service owner. Keep each file small (under a few MB) and name pairs alike, for example
`lab4-step3.jpg` + `lab4-step3.wav`.

## Tools and what each is for

| Tool | Used for |
|---|---|
| Phone camera | Photos of real lab handouts, including bad ones: angled, dim, shadowed, curled page. |
| Audacity or a phone voice recorder | Recorded questions. Record in a quiet room and with background noise. |
| `.wav` or `.mp3` files | Formats the web UI and faster-whisper accept. |
| `samples/test-plan.md` | The test plan: one row per sample with the expected result. |
| **Piper** (stretch goal, `pip install piper-tts`) | Reads the answer aloud (text-to-speech). Needs a downloaded voice model. |

## What to deliver

1. **Photos** (at least 6): clean handout, handout with a circuit diagram, a table, a photo taken at
   an angle, a dim photo, and one with handwriting. M3 uses them to tune OCR, M1 to tune the
   description prompt.
2. **Recorded questions** (at least 6): clear, with an accent, with noise, with technical terms such
   as "multimeter", "resistor", "voltage", "Table 1". M2 uses them to test speech-to-text.
3. **Test plan** (`samples/test-plan.md`), a table with these columns:

   | Sample | Question | Expected answer (short) | OCR ok? | Transcript ok? | Answer ok? | Notes |
   |---|---|---|---|---|---|---|

4. **Results.** Fill in the plan after integration testing; the failures feed the lessons learned
   in the report.

## Stretch: voice generation with Piper (week 12)

Only after the core demo works. Piper turns the answer text into audio. The simplest design is a new
small service that follows the same pattern as the others (`POST /speak` with `{"text"}` returning
audio), and the web UI plays it with `gr.Audio`. A new service means adding it to
`SERVICES` in `services/common/config.py` and to the three layout files in `config/`; agree on the
design with M1 (architecture) and M4 (web UI) first. Branch: `yasaryalcin314`.

## Also M5: presentation

Slides, demo script and video go in `docs/presentation/`. The demo script is in the proposal
(about 4 minutes of the 10).
