# Look & Ask – Test Plan

Prepared by: Yasar Yalcin

## Purpose

Check whether Look & Ask reads an uploaded image, understands a recorded
or typed question, and answers using the image. Also check what happens
when no image is provided.

## Sources

- `tcp-connection.png`: Cisco, Module 14: Transport Layer, page 28.
- `tcp-termination.png`: Cisco, Module 14: Transport Layer, page 29.
- `computer-system.png` and `ice-cream-table.png`: Source details pending.
- `ghg-table.png` and `ghg-chart.png`: Yasar Yalcin, *Reducing Greenhouse Gas Emissions in Canada: A Polynomial Model Forecast*, PDF pages 2 and 3, respectively. The report credits Environment and Climate Change Canada for the emissions data.
- `computer-lab-straight.jpeg` and `computer-lab-angled.jpeg`: Original handwritten note and photos by Yasar Yalcin.
- Audio questions: AI-generated using ElevenLabs, Roger voice.

## Current Coverage

- Eight images and eight audio files.
- Diagrams, tables, and a graph.
- Two photos of the same handwritten note: a straight photo in good light and an angled photo in dim light.
- A typed question and a missing-image validation test.
- Audio examples with different accents or background noise are still pending.

## Test Conditions

Run the integrated tests when the OCR, vision, speech-to-text, and text
generation services are connected and processing actual inputs. TC05
can be run as soon as the web interface is available.

Different wording is acceptable if the answer has the same meaning.
Use `Not run` for pending integrated checks and `N/A` when a check
does not apply.

## Test Summary

| Sample | Question | Expected answer (short) | OCR ok? | Transcript ok? | Answer ok? | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| TC01: `tcp-connection.png` + `tcp-connection.mp3` | What does computer A send to computer B in step three? | A sends ACK to B. | Not run | Not run | Not run | Initial run returned unrelated circuit-lab output. Integrated retest pending. |
| TC02: `tcp-connection.png` + `tcp-step2.mp3` | What does computer B send to computer A in step two? | B sends SYN and ACK to A. | Not run | Not run | Not run | Both flags must be identified. |
| TC03: `tcp-termination.png` + `tcp-termination.mp3` | What does computer B send to computer A in step three? | B sends FIN to A. | Not run | Not run | Not run | Check the flag and direction. |
| TC04: `tcp-connection.png`, typed question | What does computer A send to computer B in step one? | A sends SYN to B. | Not run | N/A | Not run | Leave audio empty. |
| TC05: No image or audio, typed question | What happens in step one? | Request an image without generating an answer. | N/A | N/A | N/A | PASS on November 24, 2026. The app displayed “Upload a photo first.” No answer was generated. |
| TC06: `computer-system.png` + `computer-system.mp3` | What connects the CPU to the memory? | A bus. | Not run | Not run | Not run | Check the connection between the CPU and memory. |
| TC07: `ice-cream-table.png` + `ice-cream-table.mp3` | What are the ice cream sales at 25.1 degrees Celsius? | $614. | Not run | Not run | Not run | Check the correct table row. |
| TC08: `ghg-table.png` + `ghg-table.mp3` | According to the table, what were Canada's greenhouse gas emissions in 1990? | 606 Mt CO₂ equivalent. | Not run | Not run | Not run | Check the year, value, and unit. |
| TC09: `ghg-chart.png` + `ghg-chart.mp3` | What does the horizontal axis represent? | Year. | Not run | Not run | Not run | Check the horizontal axis label. |
| TC10: `computer-lab-straight.jpeg` + `computer-lab.mp3` | Which website should you visit in step three? | Brightspace. | Not run | Not run | Not run | Straight photo of the handwritten note in good light. |
| TC11: `computer-lab-angled.jpeg` + `computer-lab.mp3` | Which website should you visit in step three? | Brightspace. | Not run | Not run | Not run | Angled photo of the same handwritten note taken in dim light. Compare with TC10. |

## Audio Test Procedure

Use this procedure for TC01–TC03 and TC06–TC11.

1. Open Look & Ask and clear the previous inputs.
2. Upload the image and audio file listed for the test.
3. Leave the typed question field empty and click **Ask**.
4. Check whether **Question used (transcript)** matches the recorded question.
5. Check whether **Text on the page (OCR)** reads the text needed for the question.
6. Compare **Answer** with the expected answer and record the actual output in **Notes**.
7. For TC10 and TC11, use the same audio file. Check whether OCR reads the third step and whether the answer identifies Brightspace in both photos. Treat any difference as an observation about the combined change in angle and lighting.

## Typed Question Procedure (TC04)

1. Clear the previous inputs and upload `tcp-connection.png`.
2. Leave the audio field empty.
3. Enter the TC04 question and click **Ask**.
4. Check the OCR and answer. The answer should say that computer A sends SYN to computer B in step one.

## Missing Image Procedure (TC05)

1. Clear both the image and audio fields.
2. Type “What happens in step one?” and click **Ask**.
3. Check that the app requests an image and does not generate an answer.

## Initial TC01 Observation

On November 24, 2026, the app returned the transcript “What does step 3 want me to measure?” and answered about measuring voltage across resistor R2. The OCR and image description also referred to a circuit lab. These outputs did not match the TCP image or question. The integrated TC01 result is pending.