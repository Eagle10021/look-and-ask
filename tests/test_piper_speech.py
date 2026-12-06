"""Contract tests; use CLI smoke test for real model inference."""
import io
import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch
from services.tts import speech


class FakeVoice:
    def synthesize_wav(self, text, wav):
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(22050)
        wav.writeframes(b'\0\0' * 2205)


class PiperSpeechTests(unittest.TestCase):
    def test_blank_and_large_inputs_rejected(self):
        for text in ('   ', 'a' * (speech.MAX_CHARS + 1)):
            with self.assertRaises(ValueError):
                speech.synthesize(text)

    def test_missing_model_reports_setup_problem(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ, LOOKASK_PIPER_MODEL=str(Path(folder)/'missing.onnx')):
                with self.assertRaisesRegex(RuntimeError, 'voice is missing'):
                    speech.synthesize('Hello')

    def test_voice_cached_and_valid_wave_returned(self):
        try:
            from piper import PiperVoice
        except ImportError:
            self.skipTest("piper-tts is not installed (requirements/piper.txt)")
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder)/'test.onnx'
            model.touch()
            Path(str(model)+'.json').touch()
            with patch.dict(os.environ, LOOKASK_PIPER_MODEL=str(model)), \
                 patch.object(speech, '_voice', None), \
                 patch.object(speech, '_voice_path', None), \
                 patch.object(PiperVoice, 'load', return_value=FakeVoice()) as loader:
                for text in ('First answer', 'Different answer'):
                    data = speech.synthesize(text)
                    with wave.open(io.BytesIO(data), 'rb') as wav:
                        self.assertEqual(wav.getnchannels(), 1)
                        self.assertGreater(wav.getnframes(), 0)
                loader.assert_called_once_with(str(model.resolve()), use_cuda=False)


if __name__ == '__main__':
    unittest.main()
