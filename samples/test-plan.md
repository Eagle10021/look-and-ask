Look & Ask – Test Plan
Prepared by: Yasar Yalcin
Purpose
Check whether Look & Ask reads an uploaded image, understands a recorded
or typed question, and answers using the image. Also check what happens
when no image is provided and when a recorded question has background noise.
Sources
- tcp-connection.png: Cisco, Module 14: Transport Layer, page 28.
- tcp-termination.png: Cisco, Module 14: Transport Layer, page 29.
- computer-system.png: Supplied computer-system diagram. Original creator and source could not be verified.
- ice-cream-table.png: Matches the Ice Cream Sales vs Temperature table in Math Is Fun, Scatter (XY) Plots: https://www.mathsisfun.com/data/scatter-xy-plots.html (accessed December 6, 2026). The original download location was not recorded.
- ghg-table.png and ghg-chart.png: Yasar Yalcin, Reducing Greenhouse Gas Emissions in Canada: A Polynomial Model Forecast, PDF pages 2 and 3, respectively. The report credits Environment and Climate Change Canada for the emissions data.
- computer-lab-straight.jpeg and computer-lab-angled.jpeg: Original handwritten note and photos by Yasar Yalcin. The angled file was replaced with a newly taken photo on December 6, 2026; earlier results refer to the earlier image.
- Eight original MP3 audio questions: AI-generated using ElevenLabs, Roger voice.
- computer-lab-own-voice.mp3: Recorded by Yasar Yalcin on an iPhone in a quiet environment, using his natural accent, and converted to MP3.
- computer-lab-noisy.mp3: Recorded by Yasar Yalcin on an iPhone with background noise, using the same question, and converted to MP3.
Current Coverage
- Eight images and ten audio files.
- Diagrams, tables, and a graph.
- Two current photos of the same handwritten note: straight and angled. The original angled photo was taken in dim light; its replacement has different framing and lighting.
- AI-generated speech and recordings of a human speaker using his natural accent.
- Quiet and noisy recordings of the same question.
- A typed question and a missing-image validation test.
- Thirteen test cases.
Final Results — December 6, 2026
All thirteen planned cases were exercised. All twelve image-question cases
returned the expected answer in meaning, and TC05 displayed the required
missing-image warning. All eleven audio cases produced transcripts matching
the recorded question in meaning.

All thirteen cases now have a passing observed result for their applicable
criteria across the recorded runs. TC11 initially failed its OCR check. A new
photo and a ruled-paper OCR enhancement subsequently recovered the required
third step. The earlier failure remains documented below. This does not mean
every word on every page was recognized perfectly.

These are results for this sample set, not a general accuracy benchmark.
Test Conditions
Run the integrated audio tests when the OCR, vision, speech-to-text,
and text generation services are connected and processing actual inputs.

TC04 uses a typed question and does not require speech-to-text.
TC05 can be run as soon as the web interface is available.

Start the model server and the application before testing. During the
December 5 test, Ollama was started with ollama serve and Look & Ask
with .\run.ps1 in separate terminals. Both terminals remained open.

Different wording is acceptable if the answer has the same meaning.
Use Not run for pending integrated checks and N/A when a check
does not apply.

For completed checks, enter Pass or Fail and record the actual
transcript or typed question, answer, test date, and any error in Notes.

An OCR pass means the text needed to answer the test question was read
correctly. Record other OCR errors separately.

Do not mark a test as passed based only on the service status or
successful audio playback.
Test Summary
Sample	Question	Expected answer (short)	OCR ok?	Transcript ok?	Answer ok?	Notes
TC01: tcp-connection.png + tcp-connection.mp3	What does computer A send to computer B in step three?	A sends ACK to B.	Pass	Pass	Pass	December 6, 2026. Transcript matched the question. Answer: According to the image description, in step three, computer A sends an ACK response to computer B. Initial total 11.344 s. Post-change repeat passed at 4.326 s.
TC02: tcp-connection.png + tcp-step2.mp3	What does computer B send to computer A in step two?	B sends SYN and ACK to A.	Pass	Pass	Pass	December 6, 2026. Transcript matched the question. Answer: According to the image, in step two, computer B sends a SYN, ACK message to computer A. Total 11.580 s.
TC03: tcp-termination.png + tcp-termination.mp3	What does computer B send to computer A in step three?	B sends FIN to A.	Pass	Pass	Pass	December 6, 2026. Correct transcript and FIN from B to A. Total 4.899 s. Image description repeated the final ACK.
TC04: tcp-connection.png, typed question	What does computer A send to computer B in step one?	A sends SYN to B.	Pass	N/A	Pass	PASS on December 5, 2026. Typed question accepted without audio. The answer correctly identified SYN but included an extra “(O)” from the OCR output. Initial successful run: 80.596 seconds. Two repeats: 4.150 and 4.833 seconds. See detailed results below.
TC05: No image or audio, typed question	What happens in step one?	Request an image without generating an answer.	N/A	N/A	N/A	PASS on November 24, 2026. The app displayed “Upload a photo first.” No answer was generated.
TC06: computer-system.png + computer-system.mp3	What connects the CPU to the memory?	A bus.	Pass	Pass	Pass	December 6, 2026. Correct transcript. Answer identified buses but described the whole system and two buses rather than only the CPU-memory connection. Total 5.890 s. OCR captured Bus but omitted CPU and Memory labels.
TC07: ice-cream-table.png + ice-cream-table.mp3	What are the ice cream sales at 25.1 degrees Celsius?	$614.	Pass	Pass	Pass	December 6, 2026. Correct transcript. OCR read 25.1 and 614. Answer: According to the table, the ice cream sales at 25.1°C are $614. Total 10.915 s.
TC08: ghg-table.png + ghg-table.mp3	According to the table, what were Canada's greenhouse gas emissions in 1990?	606 Mt CO₂ equivalent.	Pass	Pass	Pass	December 6, 2026. Correct transcript. OCR read 1990 and 606. Answer identified 606 million tonnes of CO2 equivalent. Total 6.348 s.
TC09: ghg-chart.png + ghg-chart.mp3	What does the horizontal axis represent?	Year.	Pass	Pass	Pass	December 6, 2026. Correct transcript and answer: The horizontal axis of the graph represents the year, ranging from 1990 to 2030. Full OCR text confirmed Year. Initial total 5.845 s, repeat 7.501 s.
TC10: computer-lab-straight.jpeg + computer-lab.mp3	Which website should you visit in step three?	Brightspace.	Pass	Pass	Pass	December 6, 2026. AI-generated audio, correct transcript. OCR read 3. Visit Brightspace. Answer: According to the page, you should visit Brightspace in step 3. Initial total 10.150 s. Post-change repeat passed at 5.588 s.
TC11: computer-lab-angled.jpeg + computer-lab.mp3	Which website should you visit in step three?	Brightspace.	Pass	Pass	Pass	PASS on December 6, 2026 after photo replacement and OCR enhancement. Transcript correct; OCR: 3. Visit. Brightspace; answer identifies Brightspace. Total 20.579 s. Earlier photo and baseline OCR failed the OCR step check; see retest history.
TC12: computer-lab-straight.jpeg + computer-lab-own-voice.mp3	Which website should you visit in step three?	Brightspace.	Pass	Pass	Pass	December 6, 2026. Quiet human voice. Transcript: Which website should you visit in step 3? Answer: According to the page, you should visit Brightspace in step 3. Required OCR line read correctly. Total 14.012 s.
TC13: computer-lab-straight.jpeg + computer-lab-noisy.mp3	Which website should you visit in step three?	Brightspace.	Pass	Pass	Pass	December 6, 2026. Noisy human voice. Same correct transcript and answer as TC12. Required OCR line read correctly. Total 4.321 s.


Audio Test Procedure
Use this procedure for TC01–TC03 and TC06–TC13.
1. Open Look & Ask and clear the previous inputs.
2. Upload the image and audio file listed for the test.
3. Leave the typed question field empty and click Ask.
4. Check whether Question used (transcript) matches the recorded question in meaning.
5. Check whether Text on the page (OCR) reads the text needed for the question.
6. Compare Answer with the expected answer and record the actual output in Notes.
7. Record any upload, transcription, or service error instead of marking the test as passed.
Photo Comparison (TC10 and TC11)
1. Use computer-lab.mp3 for both tests.
2. Run TC10 with the straight photo in good light.
3. Run TC11 with the angled photo in dim light.
4. Check whether OCR reads the third step and whether the answer identifies Brightspace in both photos.
5. Record any differences. Both angle and lighting change, so the comparison cannot isolate the effect of either one.
Voice and Background Noise Comparison (TC12 and TC13)
1. Use computer-lab-straight.jpeg for both tests.
2. Run TC12 with computer-lab-own-voice.mp3.
3. Record the transcript and answer before clearing the inputs.
4. Run TC13 with computer-lab-noisy.mp3.
5. Check whether both transcripts preserve the meaning of the question.
6. Check whether both answers identify Brightspace.
7. Record missing or incorrect words and any difference in the answers.
These are separate recordings by the same speaker. Differences may
come from background noise or small changes in delivery.
This comparison does not measure noise effects under controlled conditions.
Typed Question Procedure (TC04)
1. Clear the previous inputs and upload tcp-connection.png.
2. Leave the audio field empty.
3. Enter: “What does computer A send to computer B in step one?”
4. Click Ask.
5. Check the OCR and answer. The answer should say that computer A sends SYN to computer B in step one.
Missing Image Procedure (TC05)
1. Clear both the image and audio fields.
2. Type “What happens in step one?” and click Ask.
3. Check that the app requests an image and does not generate an answer.
TC04 Actual Result
Date: December 5, 2026
Layout: Single device
Image: tcp-connection.png
Audio: None
Question Used
What does computer A send to computer B in step one?
Actual Answer
“According to the page, in step one, computer A sends a SYN (O)
message with SEQ=100 and CTL=SYN.”
Observations
- The application accepted the typed question without audio.
- The displayed question matched the typed question.
- The answer correctly identified SYN as the message sent by computer A.
- OCR captured the required SYN text but misread some numbers and symbols.
- The answer repeated the extra “(O)” found in the OCR output.
- Speech-to-text was not used in this test.
Displayed Timings
Stage	Time
OCR	272 ms
Vision	79,610 ms
LLM answer generation	656 ms
Total	80,596 ms


The Ollama log reported that model startup took 30.68 seconds.
This was a request that included model loading, so the total time
should not be treated as a typical response time for an already-loaded model.
Initial Error and Retest
The earlier attempt returned HTTP 502 from the LLM and vision service.
A direct request to the Ollama endpoint also failed to connect.

After starting Ollama with ollama serve, the test was repeated
and produced the answer above.
Result
PASS for the defined TC04 criteria: the application accepted a typed
question without audio and correctly identified SYN.

The extra “(O)” and other OCR symbol errors remain recorded as
output-quality issues.
TC04 Repeat Measurements
On December 5, 2026, TC04 was repeated twice using the same image
and typed question, with no audio.
Run	OCR	Vision	LLM	Total
Repeat 1	319 ms	2,590 ms	1,158 ms	4,150 ms
Repeat 2	304 ms	3,581 ms	837 ms	4,833 ms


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
Audio Upload and Playback Check
On December 5, 2026, both computer-lab-own-voice.mp3 and
computer-lab-noisy.mp3 were uploaded and played successfully in
the Look & Ask web interface.

This confirms audio upload and playback only. It does not confirm
correct transcription or answer generation. Integrated TC12 and TC13
checks subsequently passed on December 6, 2026.
Initial TC01 Observation
On November 24, 2026, the app returned the transcript “What does step 3
want me to measure?” and answered about measuring voltage across
resistor R2. The OCR and image description also referred to a circuit
lab. These outputs did not match the TCP image or question.
The integrated TC01 retest passed on December 6, 2026. The earlier
STT service returned a fixed stub question. The earlier OCR and vision
mismatch was not independently diagnosed.
Final Test Environment and Setup Findings
- Layout: single-device, Windows laptop.
- LLM and vision: Gemma 3 4B through Ollama.
- OCR: Tesseract.
- STT: faster-whisper small, CUDA, float16.
- Real STT implementation: copied from origin/stt into the local working tree.
- This STT file was not included in Yasar's test-documentation commits.
- PyAV was constrained below version 19 to resolve the metadata_errors decoding error.
- Ollama and the application ran in separate terminals throughout testing.
The shared repository must include the real STT implementation and compatible
requirements to reproduce the audio results. A running health endpoint alone
was insufficient: the old service returned a fixed transcript, and the real
service initially loaded its model but failed during audio decoding.
December 6 Displayed Timings
All values are milliseconds. The total is the application's displayed total.
Parallel stages overlap, so the total is not the sum of the stage times.
Test	OCR	STT	Vision	LLM	Total
TC01	487	1622	8941	1473	11344
TC02	457	1270	9201	1403	11580
TC03	435	2216	2649	1462	4899
TC06	434	1915	3230	1662	5890
TC07	390	908	8797	1300	10915
TC08	644	2769	3791	1600	6348
TC09 initial	441	1769	3524	1451	5845
TC09 repeat	441	1730	4962	1573	7501
TC10	683	1430	8249	1113	10150
TC11	929	1878	2330	1504	4787
TC12	1070	1230	11616	1158	14012
TC13	799	1717	1788	1649	4321


These measurements reflect individual runs. Request order, model readiness,
repeated context and system load may affect performance. The noisy recording's
shorter total does not demonstrate that noise improves performance.
Quiet and Noisy Voice Results
Both human recordings displayed the transcript:
Which website should you visit in step 3?

Both returned:
According to the page, you should visit Brightspace in step 3.

OCR read the required line, 3. Visit Brightspace, in both cases.
Other OCR errors on the handwritten page remained visible.
TC12 and TC13 passed all applicable checks.
Photo Comparison Results
TC10 and TC11 used the same AI-generated audio question.
Both transcripts preserved the question, and both answers identified Brightspace.
- Straight photo: OCR read 3. Visit Brightspace.
- Angled photo in dim light: OCR captured Brightspace but lost the step structure.
- Vision described the handwritten instructions correctly in both runs.
The original TC11 run passed the transcript and answer checks but failed the
OCR check for the third step. A later retest with a replacement photo and OCR
enhancement passed that check. The original and replacement images must not
be treated as the same input. Angle and lighting changed together; the later
retest also changed preprocessing, so these effects cannot be isolated.
Output-Quality Limitations
- TCP OCR misread circled numbers and symbols. TC04 repeated an extra (O).
- TC03's image description repeated the final ACK.
- TC06 answered more broadly than necessary by describing both buses.
- TC07's image description gave an incomplete temperature range, although
  the answer and required table row were correct.
- TC09 OCR misread parts of the equation and legend but preserved Year.
- Handwritten OCR contained unrelated characters and incomplete lines.
- The CPU image original source remains unverified. A matching ice-cream table was located on Math Is Fun; the original download location was not recorded.
All findings above are based on the supplied screenshots and copied TC09 OCR
text. Successful answers do not imply perfect OCR or image descriptions.
Final OCR Enhancement and Retests
Date: December 6, 2026.
Change
The OCR service retains the previous default path for ordinary inputs.
For blue-ruled notebook photos, it detects paper and text regions, creates
thresholded and deskewed line candidates, and ranks them by Tesseract confidence.
It uses the new candidate only when it recovers at least two numbered text lines
and more list structure than the original result. No expected question, answer,
filename, fixed crop coordinates or word replacements are embedded in the code.

Additional dependency: opencv-python-headless==5.1.0.95.
Existing STT compatibility constraint: av>=11,<19.
The user's python -m pip check reported no broken requirements before these
constraints were written into the requirements files; rerun it after saving them.
TC11 retest history
1. Original angled photo: correct answer, but OCR lost third-step structure.
2. Replacement photo with baseline OCR: correct answer, but required text absent.
   Total 9.385 s.
3. Replacement photo with enhanced OCR: required third step and answer correct.
   Direct OCR request: 4.079 s. Integrated request: 20.579 s.
Final displayed OCR:
Computer Labs
ZL. Turn_on the computer.
2. Open the Browser
3. Visit. Brightspace
Final transcript:
Which website should you visit in step 3?

Final answer:
According to the page, you should visit Brightspace in step 3.

The extra period after Visit does not change the meaning. The header and first
step still have character errors. The required third-step criterion now passes.
This result is a successful retest with changed input and software, not a claim
that the original failure never occurred.
Integrated regression checks on Windows
Retest	OCR	STT	Vision	LLM	Total
TC11 replacement angled photo	14288	2203	5353	2178	20579
TC10 original straight photo	4358	463	1797	780	5588
TC01 TCP connection diagram	818	743	2406	1145	4326


All values are displayed milliseconds. All three transcripts and answers met
their expected criteria. TC10 preserved 3. Visit Brightspace. TC01 preserved
required ACK context and returned ACK from A to B in step three.

Local development checks used the newly supplied photo plus the eight original
sample images from the repository snapshot. The new photo recovered the required
third step; the other eight images retained their original OCR outputs. The local
FastAPI checks also verified valid upload handling and HTTP 400 for empty uploads,
unreadable images and unsupported segmentation modes. Windows integrated checks
above provide separate confirmation on the user's machine.

The remaining sample cases were not all rerun end-to-end after this OCR change.
Their earlier successful results remain valid observations for the versions tested.
The local OCR regression checks provide additional evidence, not a replacement for
an entire final-version integration suite.