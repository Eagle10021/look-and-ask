# Piper answer narration — M5 Yasar

Piper converts the generated answer into real English speech locally on the web UI laptop.
It is separate from Whisper, which recognizes the user's spoken question.

## Setup

`start.bat` / `./start.sh` install Piper and download the voice on first run; nothing else is
needed. To set it up by hand instead (Windows PowerShell, project folder, activated .venv):

    python -m pip install -r requirements/piper.txt
    python -m piper.download_voices --data-dir models/piper en_US-lessac-medium
    python -m services.tts.speech --output piper-smoke.wav
    python -m unittest discover -s tests -p test_piper_speech.py -v
    python -m pip check

The download requires internet once. Subsequent synthesis is local. Copy the model's
`.onnx` and `.onnx.json` together when installing offline. Files are excluded from Git;
other team members must perform setup. CPU inference avoids changing Whisper/Ollama CUDA settings.
Piper is pinned to 1.3.0, whose Python module is named `piper`.
`LOOKASK_PIPER_MODEL` can override the model file path.

Restart the web UI using the usual run.ps1 launcher after installing.
Ask a question, wait for the written answer, press **Read answer aloud**, and press Play
on **Spoken answer (Piper)**. Browser autoplay is deliberately not required.

The written answer is preserved if speech fails. Empty answers are refused; missing
models show setup guidance. The voice is loaded once and inference is serialized.
Each result is an independent WAV byte buffer managed by Gradio; no fixed shared WAV
filename is used in the UI. Changing an input or answer clears the previous recording.
Piper runs inside the web UI process, so no new port or layout entry is required.
Existing answer timings do not include the separately requested narration.

## Manual acceptance tests on the final Windows setup

1. With no answer, Read answer aloud gives guidance, no crash.
2. Computer Lab + spoken question -> written Brightspace answer -> audible matching speech.
3. TCP image + different question -> new answer -> new matching audio, not the old recording.
4. Play and download the WAV. Confirm intelligibility by listening.
5. Confirm Ask, Transcribe, and existing image/text outputs still work.

Record actual results in the test plan. Do not mark these Windows tests passed until run.

## Implementation and sources

- services/tts/speech.py: cached Piper voice, WAV generation, input validation, UI callback.
- services/webui/app.py: Read answer aloud button and audio player.
- requirements/piper.txt: reproducible optional dependency.
- tests/test_piper_speech.py: validation, missing model, WAV format and model caching.

Piper upstream: https://github.com/OHF-Voice/piper1-gpl
Python API: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md
Pinned release: https://github.com/OHF-Voice/piper1-gpl/releases/tag/v1.3.0
Voice: https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium
Voice model card: https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/lessac/medium/MODEL_CARD
Piper software is GPL-3.0; retain upstream attribution. Voice terms are documented
separately in its model card. The model is downloaded, not presented as team-trained.
