# Look & Ask – Test Plan

Prepared by: Yasar Yalcin

## Purpose

Check whether the application understands a recorded question
and answers correctly using the uploaded image.

## Sources

- Image: Cisco, Module 14: Transport Layer, page 28.
- Audio: AI-generated using ElevenLabs, Roger voice.

## Test Conditions

Run these tests when the real OCR, vision, speech-to-text,
and text generation services are connected.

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