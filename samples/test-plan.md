# Look & Ask – Test Plan

Prepared by: Yasar Yalcin

## Purpose

Check whether Look & Ask reads an uploaded image, understands a recorded
or typed question, and answers using the image. Also check what happens
when no image is provided and when a recorded question has background noise.

## Sources

- `tcp-connection.png`: Cisco, Module 14: Transport Layer, page 28.
- `tcp-termination.png`: Cisco, Module 14: Transport Layer, page 29.
- `computer-system.png`: Supplied computer-system diagram. Original creator and source could not be verified.
- `ice-cream-table.png`: Matches the Ice Cream Sales vs Temperature table in Math Is Fun, Scatter (XY) Plots: https://www.mathsisfun.com/data/scatter-xy-plots.html (accessed December 6, 2026). The original download location was not recorded.
- `ghg-table.png` and `ghg-chart.png`: Yasar Yalcin, *Reducing Greenhouse Gas Emissions in Canada: A Polynomial Model Forecast*, PDF pages 2 and 3, respectively. The report credits Environment and Climate Change Canada for the emissions data.
- `computer-lab-straight.jpeg` and `computer-lab-angled.jpeg`: Original handwritten note and photos by Yasar Yalcin.
- Eight original MP3 audio questions: AI-generated using ElevenLabs, Roger voice.
- `computer-lab-own-voice.mp3`: Recorded by Yasar Yalcin on an iPhone in a quiet environment, using his natural accent, and converted to MP3.
- `computer-lab-noisy.mp3`: Recorded by Yasar Yalcin on an iPhone with background noise, using the same question, and converted to MP3.

## Current Coverage

- Eight images and ten audio files.
- Diagrams, tables, and a graph.
- Two photos of the same handwritten note: a straight photo in good light and an angled photo in dim light.
- AI-generated speech and recordings of a human speaker using his natural accent.
- Quiet and noisy recordings of the same question.
- A typed question and a missing-image validation test.
- Thirteen test cases.

## Verified Results

All thirteen test cases have been run. Every answer was correct. TC11 is the one partial
failure: its OCR check failed (see below).

TC01–TC03 and TC06–TC11 were run on December 6, 2026 on one laptop with Whisper on the CPU. TC11 shows OCR failing on the dim angled photo while the vision step still produced the right answer.
OCR passes apply to the text needed for each question, not perfect
recognition of every word or symbol on the page.

## Test Conditions

Run integrated audio tests when the OCR, vision, speech-to-text,
and text generation services are connected and processing actual inputs.

TC04 uses a typed question and does not require speech-to-text.
TC05 can be run as soon as the web interface is available.

Start the model server and the application before testing.
Ollama was started with `ollama serve` and Look & Ask with
`.\run.ps1` in separate terminals. Both terminals remained open.

The successful TC12 and TC13 tests used the real STT implementation
from the `origin/stt` branch in the local working directory.
The model was faster-whisper small, running on CUDA with float16.

An initial audio-decoding error involved the unsupported
`metadata_errors` argument. PyAV was changed to a version below 19,
the services were restarted, and transcription then succeeded.

Different wording is acceptable if the answer has the same meaning.
Use `Not run` for pending integrated checks and `N/A` when a check
does not apply.

For completed checks, enter `Pass` or `Fail` and record the actual
transcript or typed question, answer, test date, and any error in Notes.

An OCR pass means the text needed to answer the test question was read
correctly. Record other OCR errors separately.

Do not mark a test as passed based only on the service status or
successful audio playback.

## Test Summary

| Sample | Question | Expected answer (short) | OCR ok? | Transcript ok? | Answer ok? | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| TC01: `tcp-connection.png` + `tcp-connection.mp3` | What does computer A send to computer B in step three? | A sends ACK to B. | Pass | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “What does computer A send to computer B in step three?” Answer: “In step three, computer A sends an ACK response to computer B.” The OCR line “A sends ACK response to B” matched the question. Total: 6.148 seconds. |
| TC02: `tcp-connection.png` + `tcp-step2.mp3` | What does computer B send to computer A in step two? | B sends SYN and ACK to A. | Pass | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “What does computer B send to computer A in step two?” Answer: “Step two shows that B sends a SYN and ACK message to A.” OCR read “SYN, ACK”. The answer named both flags. Total: 2.105 seconds. |
| TC03: `tcp-termination.png` + `tcp-termination.mp3` | What does computer B send to computer A in step three? | B sends FIN to A. | Pass | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “What does computer B send to computer A in step three?” Answer: “According to the image description, in step three, computer B sends a FIN message to computer A.” OCR read the FIN text but garbled the arrows. Direction and flag were correct. Total: 3.018 seconds. |
| TC04: `tcp-connection.png`, typed question | What does computer A send to computer B in step one? | A sends SYN to B. | Pass | N/A | Pass | PASS on December 5, 2026. Typed question accepted without audio. The answer identified SYN but included an extra “(O)” from OCR. Initial successful run: 80.596 seconds. Two repeats: 4.150 and 4.833 seconds. |
| TC05: No image or audio, typed question | What happens in step one? | Request an image without generating an answer. | N/A | N/A | N/A | PASS on November 24, 2026. The app displayed “Upload a photo first.” No answer was generated. |
| TC06: `computer-system.png` + `computer-system.mp3` | What connects the CPU to the memory? | A bus. | Pass | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “What connects the CPU to the memory?” Answer: “According to the page, buses connect the processor (CPU) to other components like memory. The image shows buses connecting the CPU to memory and I/O components.” OCR read “Processor / Bus”. The answer said buses connect the CPU to memory. Total: 2.892 seconds. |
| TC07: `ice-cream-table.png` + `ice-cream-table.mp3` | What are the ice cream sales at 25.1 degrees Celsius? | $614. | Pass | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “What are the ice cream sales at 25.1 degrees Celsius?” Answer: “According to the page, the ice cream sales at 25.1°C are $614.” OCR read the 25.1° row and 614. The answer gave $614. Total: 2.954 seconds. |
| TC08: `ghg-table.png` + `ghg-table.mp3` | According to the table, what were Canada's greenhouse gas emissions in 1990? | 606 Mt CO₂ equivalent. | Pass | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “According to the table, what were Canada's greenhouse gas emissions in 1990?” Answer: “According to the table, Canada’s greenhouse gas emissions in 1990 were 606 Mt CO₂eq.” OCR read the 1990 row and 606. The answer gave 606 Mt CO₂eq. Total: 3.247 seconds. |
| TC09: `ghg-chart.png` + `ghg-chart.mp3` | What does the horizontal axis represent? | Year. | Pass | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “What does the horizontal axis represent?” Answer: “The horizontal axis represents the year, ranging from 1990 to 2030. The graph shows Canada’s GHG emissions plotted against this timeline.” OCR read the “Year” axis label. The answer said the axis is the year, 1990 to 2030. Total: 3.610 seconds. |
| TC10: `computer-lab-straight.jpeg` + `computer-lab.mp3` | Which website should you visit in step three? | Brightspace. | Partial | Pass | Pass | PASS on December 6, 2026 (single device, Whisper on CPU). Transcript: “Which website should you visit in Step 3?” Answer: “According to the page, in Step 3 you should visit Brightspace.” OCR read “Visit Prightspace” and missed step numbering. The answer still named Brightspace. Total: 2.813 seconds. |
| TC11: `computer-lab-angled.jpeg` + `computer-lab.mp3` | Which website should you visit in step three? | Brightspace. | Fail | Pass | Pass | PASS (answer) on December 6, 2026 (single device, Whisper on CPU). Transcript: “Which website should you visit in Step 3?” Answer: “According to the page, Step 3 instructs you to visit Brightspace.” OCR output was mostly noise (“Brightseace” among fragments). The answer still named Brightspace, so the vision step carried this test. Total: 3.000 seconds. |
| TC12: `computer-lab-straight.jpeg` + `computer-lab-own-voice.mp3` | Which website should you visit in step three? | Brightspace. | Pass | Pass | Pass | PASS on December 6, 2026. Transcript: “Which website should you visit in step 3?” Answer: “According to the page, you should visit Brightspace in step 3.” OCR read the required third step. Total: 14.012 seconds. |
| TC13: `computer-lab-straight.jpeg` + `computer-lab-noisy.mp3` | Which website should you visit in step three? | Brightspace. | Pass | Pass | Pass | PASS on December 6, 2026. Transcript: “Which website should you visit in step 3?” Answer: “According to the page, you should visit Brightspace in step 3.” OCR read the required third step. Total: 4.321 seconds. |

## Audio Test Procedure

Use this procedure for TC01–TC03 and TC06–TC13.

1. Open Look & Ask and clear the previous inputs.
2. Upload the image and audio file listed for the test.
3. Leave the typed question field empty and click **Ask**.
4. Check whether **Question used (transcript)** matches the recorded question in meaning.
5. Check whether **Text on the page (OCR)** reads the text needed for the question.
6. Compare **Answer** with the expected answer and record the actual output in **Notes**.
7. Record displayed timings and any upload, transcription, or service error.

## Photo Comparison (TC10 and TC11)

1. Use `computer-lab.mp3` for both tests.
2. Run TC10 with the straight photo in good light.
3. Run TC11 with the angled photo in dim light.
4. Check whether OCR reads the third step and whether the answer identifies Brightspace in both photos.
5. Record any differences.

Both angle and lighting change, so this comparison cannot isolate
the effect of either one.

## Voice and Background Noise Comparison (TC12 and TC13)

1. Use `computer-lab-straight.jpeg` for both tests.
2. Run TC12 with `computer-lab-own-voice.mp3`.
3. Record the transcript, answer, and timings before clearing the inputs.
4. Run TC13 with `computer-lab-noisy.mp3`.
5. Check whether both transcripts preserve the meaning of the question.
6. Check whether both answers identify Brightspace.
7. Record missing or incorrect words and any difference in the answers.

These are separate recordings by the same speaker. Differences may
come from background noise or small changes in delivery.
This comparison does not measure noise effects under controlled conditions.

## Typed Question Procedure (TC04)

1. Clear the previous inputs and upload `tcp-connection.png`.
2. Leave the audio field empty.
3. Enter: “What does computer A send to computer B in step one?”
4. Click **Ask**.
5. Check the OCR and answer. The answer should say that computer A sends SYN to computer B in step one.

## Missing Image Procedure (TC05)

1. Clear both the image and audio fields.
2. Type “What happens in step one?” and click **Ask**.
3. Check that the app requests an image and does not generate an answer.

## TC04 Actual Result

Date: December 5, 2026  
Layout: Single device  
Image: `tcp-connection.png`  
Audio: None

### Question Used

What does computer A send to computer B in step one?

### Actual Answer

“According to the page, in step one, computer A sends a SYN (O)
message with SEQ=100 and CTL=SYN.”

### Observations

- The application accepted the typed question without audio.
- The displayed question matched the typed question.
- The answer identified SYN as the message sent by computer A.
- OCR captured the required SYN text but misread some numbers and symbols.
- The answer repeated the extra “(O)” found in the OCR output.
- Speech-to-text was not used in this test.

### Displayed Timings

| Stage | Time |
| --- | --- |
| OCR | 272 ms |
| Vision | 79,610 ms |
| LLM answer generation | 656 ms |
| Total | 80,596 ms |

The Ollama log reported that model startup took 30.68 seconds.
This request included model loading, so the total time should not
be treated as a typical response time for an already-loaded model.

### Initial Error and Retest

The earlier attempt returned HTTP 502 from the LLM and vision service.
A direct request to the Ollama endpoint also failed to connect.

After starting Ollama with `ollama serve`, the test was repeated
and produced the answer above.

### Result

PASS for the defined TC04 criteria: the application accepted a typed
question without audio and correctly identified SYN.

The extra “(O)” and other OCR symbol errors remain recorded as
output-quality issues.

## TC04 Repeat Measurements

On December 5, 2026, TC04 was repeated twice using the same image
and typed question, with no audio.

| Run | OCR | Vision | LLM | Total |
| --- | --- | --- | --- | --- |
| Repeat 1 | 319 ms | 2,590 ms | 1,158 ms | 4,150 ms |
| Repeat 2 | 304 ms | 3,581 ms | 837 ms | 4,833 ms |

Both repeats returned:

“According to the image, computer A sends a SYN (O) message to
computer B in step one.”

Both met the expected-answer criterion by identifying SYN.
The extra “(O)” remained an output-quality issue.

The average total time of these two repeats was approximately
4.492 seconds. These measurements apply only to this repeated image
and question; they do not establish average performance across all
test cases. The earlier request that included model loading took
80.596 seconds.

## Audio Upload and Playback Check

On December 5, 2026, both `computer-lab-own-voice.mp3` and
`computer-lab-noisy.mp3` were uploaded and played successfully in
the Look & Ask web interface.

This check confirmed upload and playback only.
Integrated transcription and answer checks were completed on
December 6, 2026, as recorded below.

## STT Setup Issues and Resolution

The initial local STT service returned the fixed question:

“What does step 3 want me to measure?”

Inspection of `services/stt/app.py` confirmed that this was a stub
response, not a transcription of the uploaded recording.

The real STT implementation was available on `origin/stt`.
That implementation was copied into the local working directory,
and the old STT process was stopped before restarting the application.

The real service initially returned HTTP 503 with:

“TypeError: open() got an unexpected keyword argument 'metadata_errors'.”

PyAV was changed to a version below 19 and the services were restarted.
A direct request using `computer-lab-own-voice.mp3` then returned:

“Which website should you visit in step 3?”

That direct STT check reported 550 ms for a 5.57-second recording,
using the small model on CUDA. It was a separate service check,
not the total time of an integrated test.

## TC12 and TC13 Actual Results

Date: December 6, 2026  
Layout: Single device  
Image: `computer-lab-straight.jpeg`  
Typed question: Empty  
STT model: faster-whisper small  
STT device: CUDA, float16

### Input Files

- TC12: `computer-lab-own-voice.mp3`, recorded in a quiet environment.
- TC13: `computer-lab-noisy.mp3`, recorded with background noise.

### Actual Transcript

Both tests displayed:

“Which website should you visit in step 3?”

This preserves the meaning of the recorded question.

### Actual Answer

Both tests displayed:

“According to the page, you should visit Brightspace in step 3.”

### OCR and Vision Observations

- OCR read the required line: “3. Visit Brightspace”.
- OCR contained errors and unrelated characters elsewhere on the page.
- The image description identified the handwritten Computer Lab instructions.
- Both answers identified the expected website.
- The typed question field was left empty so the audio was used.

### Displayed Timings

| Test | OCR | STT | Vision | LLM | Total |
| --- | --- | --- | --- | --- | --- |
| TC12: quiet recording | 1,070 ms | 1,230 ms | 11,616 ms | 1,158 ms | 14,012 ms |
| TC13: noisy recording | 799 ms | 1,717 ms | 1,788 ms | 1,649 ms | 4,321 ms |

These are the timings displayed by the application.
The stages can overlap, so the total is not the sum of all stage times.

TC13 had a shorter total time but a longer STT time than TC12.
The difference cannot be attributed only to background noise.
Request order, model readiness, and other runtime conditions can
affect the measurements.

### Result

TC12: PASS. The quiet recording was transcribed correctly in meaning,
the required OCR line was readable, and the answer identified Brightspace.

TC13: PASS. The recording with background noise was transcribed correctly
in meaning, the required OCR line was readable, and the answer identified
Brightspace.

These results apply to the two recordings tested. They do not establish
accuracy across other speakers, accents, or noise conditions.

## Initial TC01 Observation

On November 24, 2026, the app returned the transcript “What does step 3
want me to measure?” and answered about measuring voltage across
resistor R2. The OCR and image description also referred to a circuit
lab. These outputs did not match the TCP image or question.

Later inspection confirmed that the STT stub returned that exact
question. The cause of the earlier OCR and image-description mismatch
was not established.

The integrated TC01 retest is pending.
## Second Run: Windows, CUDA (Yasar, December 6, 2026)

Yasar repeated the cases on a Windows laptop (single device, Gemma 3 4B through Ollama, Tesseract,
faster-whisper small on CUDA with float16). All answers matched the first run. Displayed timings
in milliseconds; the total is not the sum of the stages because they overlap.

| Test | OCR | STT | Vision | LLM | Total |
| --- | --- | --- | --- | --- | --- |
| TC01 | 487 | 1622 | 8941 | 1473 | 11344 |
| TC02 | 457 | 1270 | 9201 | 1403 | 11580 |
| TC03 | 435 | 2216 | 2649 | 1462 | 4899 |
| TC06 | 434 | 1915 | 3230 | 1662 | 5890 |
| TC07 | 390 | 908 | 8797 | 1300 | 10915 |
| TC08 | 644 | 2769 | 3791 | 1600 | 6348 |
| TC09 | 441 | 1769 | 3524 | 1451 | 5845 |
| TC10 | 683 | 1430 | 8249 | 1113 | 10150 |
| TC11 | 929 | 1878 | 2330 | 1504 | 4787 |
| TC12 | 1070 | 1230 | 11616 | 1158 | 14012 |
| TC13 | 799 | 1717 | 1788 | 1649 | 4321 |

Single runs; request order, model readiness and load affect these numbers.

## Output-Quality Limitations

- TCP OCR misreads circled numbers and symbols. TC04 repeats an extra "(O)".
- TC03's image description repeats the final ACK.
- TC06 answers more broadly than needed, describing both buses.
- TC09 OCR misreads parts of the equation and legend but keeps "Year".
- Handwritten OCR contains unrelated characters and incomplete lines. On the dim angled photo (TC11)
  the OCR output is mostly noise and only the vision step carries the answer.

## Not Merged: Ruled-Paper OCR Enhancement

Yasar's branch adds an OpenCV step for blue-ruled notebook pages and a replacement
`computer-lab-angled.jpeg`. On Windows it reportedly recovered "3. Visit Brightspace". On Linux,
with the repository's samples, it changed no output: the candidate text was rejected on both
handwritten photos, and OCR took about 2 s instead of 0.4 s. It also needs a new dependency
(`opencv-python-headless`). It stays on the `yasaryalcin314` branch until the result reproduces
on the repository's own photo. TC11 above therefore refers to the original angled photo.
