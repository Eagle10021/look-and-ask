# Look & Ask – Test Plan

Prepared by: Yasar Yalcin

## Purpose

Check whether Look & Ask reads an uploaded image, understands a recorded
or typed question, and answers using the image. Also check what happens
when no image is provided and when a recorded question has background noise.

## Sources

- `tcp-connection.png`: Cisco, Module 14: Transport Layer, page 28.
- `tcp-termination.png`: Cisco, Module 14: Transport Layer, page 29.
- `computer-system.png` and `ice-cream-table.png`: Source details pending.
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

## Test Conditions

Run the integrated audio tests when the OCR, vision, speech-to-text,
and text generation services are connected and processing actual inputs.

TC04 uses a typed question and does not require speech-to-text.
TC05 can be run as soon as the web interface is available.

Start the model server and the application before testing. During the
December 5 test, Ollama was started with `ollama serve` and Look & Ask
with `.\run.ps1` in separate terminals. Both terminals remained open.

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
| TC01: `tcp-connection.png` + `tcp-connection.mp3` | What does computer A send to computer B in step three? | A sends ACK to B. | Not run | Not run | Not run | Initial run returned unrelated circuit-lab output. Integrated retest pending. |
| TC02: `tcp-connection.png` + `tcp-step2.mp3` | What does computer B send to computer A in step two? | B sends SYN and ACK to A. | Not run | Not run | Not run | Both flags must be identified. |
| TC03: `tcp-termination.png` + `tcp-termination.mp3` | What does computer B send to computer A in step three? | B sends FIN to A. | Not run | Not run | Not run | Check the flag and direction. |
| TC04: `tcp-connection.png`, typed question | What does computer A send to computer B in step one? | A sends SYN to B. | Pass | N/A | Pass | PASS on December 5, 2026. Typed question accepted without audio. The answer correctly identified SYN but included an extra “(O)” from the OCR output. Initial successful run: 80.596 seconds. Two repeats: 4.150 and 4.833 seconds. See detailed results below. |
| TC05: No image or audio, typed question | What happens in step one? | Request an image without generating an answer. | N/A | N/A | N/A | PASS on November 24, 2026. The app displayed “Upload a photo first.” No answer was generated. |
| TC06: `computer-system.png` + `computer-system.mp3` | What connects the CPU to the memory? | A bus. | Not run | Not run | Not run | Check the connection between the CPU and memory. |
| TC07: `ice-cream-table.png` + `ice-cream-table.mp3` | What are the ice cream sales at 25.1 degrees Celsius? | $614. | Not run | Not run | Not run | Check the correct table row. |
| TC08: `ghg-table.png` + `ghg-table.mp3` | According to the table, what were Canada's greenhouse gas emissions in 1990? | 606 Mt CO₂ equivalent. | Not run | Not run | Not run | Check the year, value, and unit. |
| TC09: `ghg-chart.png` + `ghg-chart.mp3` | What does the horizontal axis represent? | Year. | Not run | Not run | Not run | Check the horizontal axis label. |
| TC10: `computer-lab-straight.jpeg` + `computer-lab.mp3` | Which website should you visit in step three? | Brightspace. | Not run | Not run | Not run | Straight photo of the handwritten note in good light. |
| TC11: `computer-lab-angled.jpeg` + `computer-lab.mp3` | Which website should you visit in step three? | Brightspace. | Not run | Not run | Not run | Angled photo of the same handwritten note taken in dim light. Compare with TC10. |
| TC12: `computer-lab-straight.jpeg` + `computer-lab-own-voice.mp3` | Which website should you visit in step three? | Brightspace. | Not run | Not run | Not run | Human voice recorded in a quiet environment with the speaker's natural accent. Audio upload and playback checked on December 5, 2026. Integrated test pending. |
| TC13: `computer-lab-straight.jpeg` + `computer-lab-noisy.mp3` | Which website should you visit in step three? | Brightspace. | Not run | Not run | Not run | Same speaker, question, and image as TC12, with background noise in a separate recording. Audio upload and playback checked on December 5, 2026. Integrated test pending. |

## Audio Test Procedure

Use this procedure for TC01–TC03 and TC06–TC13.

1. Open Look & Ask and clear the previous inputs.
2. Upload the image and audio file listed for the test.
3. Leave the typed question field empty and click **Ask**.
4. Check whether **Question used (transcript)** matches the recorded question in meaning.
5. Check whether **Text on the page (OCR)** reads the text needed for the question.
6. Compare **Answer** with the expected answer and record the actual output in **Notes**.
7. Record any upload, transcription, or service error instead of marking the test as passed.

## Photo Comparison (TC10 and TC11)

1. Use `computer-lab.mp3` for both tests.
2. Run TC10 with the straight photo in good light.
3. Run TC11 with the angled photo in dim light.
4. Check whether OCR reads the third step and whether the answer identifies Brightspace in both photos.
5. Record any differences. Both angle and lighting change, so the comparison cannot isolate the effect of either one.

## Voice and Background Noise Comparison (TC12 and TC13)

1. Use `computer-lab-straight.jpeg` for both tests.
2. Run TC12 with `computer-lab-own-voice.mp3`.
3. Record the transcript and answer before clearing the inputs.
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
- The answer correctly identified SYN as the message sent by computer A.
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
This was a request that included model loading, so the total time
should not be treated as a typical response time for an already-loaded model.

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

This confirms audio upload and playback only. It does not confirm
correct transcription or answer generation. TC12 and TC13 remain
pending for integrated testing.

## Initial TC01 Observation

On November 24, 2026, the app returned the transcript “What does step 3
want me to measure?” and answered about measuring voltage across
resistor R2. The OCR and image description also referred to a circuit
lab. These outputs did not match the TCP image or question.
The integrated TC01 result is pending.