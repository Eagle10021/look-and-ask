# Look & Ask – Test Plan

Prepared by: Yasar Yalcin

## Purpose

Check whether the application answers recorded and typed questions
correctly using an uploaded image and warns the user when no image
is provided.

## Sources

- Images: Cisco, Module 14: Transport Layer, pages 28–29.
- Audio: AI-generated using ElevenLabs, Roger voice.

## Test Conditions

Run TC01–TC04 when the real OCR, vision, speech-to-text,
and text generation services are connected.
TC05 can be checked as soon as the web interface is running.

Expected answers are based on the source image.
Actual answers must be recorded after running the application.
Different wording is acceptable if the meaning is correct.

## TC01 – TCP Connection Establishment

### Input Files

- Image: tcp-connection.png
- Audio: tcp-connection.mp3

### Recorded Question

What does computer A send to computer B in step three?

### Expected Answer

Computer A sends an ACK to computer B.

### Steps

1. Open the Look & Ask web page.
2. Upload tcp-connection.png.
3. Upload tcp-connection.mp3.
4. Leave the typed question field empty so the audio is used.
5. Click Ask.
6. Check the transcript and answer.

### Pass Criteria

- The transcript matches the recorded question in meaning.
- The answer identifies ACK as the message sent from A to B
  in step three.

### Actual Answer

Not recorded yet.

### Result

Not run yet.

## TC02 – TCP Server Response

### Input Files

- Image: tcp-connection.png
- Audio: tcp-step2.mp3

### Recorded Question

What does computer B send to computer A in step two?

### Expected Answer

Computer B sends SYN and ACK to computer A.

### Steps

1. Open the Look & Ask web page.
2. Upload tcp-connection.png.
3. Upload tcp-step2.mp3.
4. Leave the typed question field empty so the audio is used.
5. Click Ask.
6. Check the transcript and answer.

### Pass Criteria

- The transcript matches the recorded question in meaning.
- The answer identifies both SYN and ACK as the flags sent
  from B to A in step two.

### Actual Answer

Not recorded yet.

### Result

Not run yet.

## TC03 – TCP Session Termination

### Input Files

- Image: tcp-termination.png
- Audio: tcp-termination.mp3

### Sources

- Image: Cisco, Module 14: Transport Layer, page 29.
- Audio: AI-generated using ElevenLabs, Roger voice.

### Recorded Question

What does computer B send to computer A in step three?

### Expected Answer

Computer B sends a FIN to computer A.

### Steps

1. Open the Look & Ask web page.
2. Upload tcp-termination.png.
3. Upload tcp-termination.mp3.
4. Leave the typed question field empty so the audio is used.
5. Click Ask.
6. Check the transcript and answer.

### Pass Criteria

- The transcript matches the recorded question in meaning.
- The answer identifies FIN as the flag sent from B to A
  in step three.

### Actual Answer

Not recorded yet.

### Result

Not run yet.

## TC04 – Typed Question

### Input Files

- Image: tcp-connection.png
- Audio: None

### Typed Question

What does computer A send to computer B in step one?

### Expected Answer

Computer A sends a SYN to computer B.

### Steps

1. Open the Look & Ask web page.
2. Upload tcp-connection.png.
3. Leave the audio input empty.
4. Enter the question in the typed question field.
5. Click Ask.
6. Check the answer.

### Pass Criteria

The application accepts the typed question without audio
and correctly identifies SYN as the flag sent from A to B
in step one.

### Actual Answer

Not recorded yet.

### Result

Not run yet.

## TC05 – Missing Image

### Inputs

- Image: None
- Audio: None
- Typed question: What happens in step one?

### Expected Result

The application asks the user to upload an image.

### Steps

1. Open the Look & Ask web page.
2. Ensure the image and audio inputs are empty.
3. Type: What happens in step one?
4. Click Ask.
5. Check the warning message.

### Pass Criteria

The application displays a warning requesting an image
and does not generate an answer.

### Actual Result

The application displayed "Upload a photo first."
No answer was generated.

### Result

PASS – November 24, 2026.