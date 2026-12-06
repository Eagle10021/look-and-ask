# Final delivery audit — 6 December 2026

Sources checked: instructor's CST8327 Group Assignment F26 instructions, Proposal - Look and Ask 3,
repository snapshot, the test evidence shared in chat. This is a status audit, not a full-mark guarantee.

| Requirement | Evidence / remaining verification |
| --- | --- |
| Text recognition + text generation + image and voice recognition | Working examples supplied for OCR, Gemma vision/answers and real Whisper. Handwriting OCR still has errors; do not claim perfect transcription. |
| Piper reads the answer aloud (proposal stretch; now requested by team) | Integration supplied. Real model synthesis tested in preparation environment. Final Windows UI listening tests remain required. |
| Sample inputs and testing | 13 cases documented across runs. Later changes require focused regression checks; do not imply all 13 ran on the final commit. |
| Presentation/demo, maximum 10 minutes | Slides prepared. A live demo OR recorded presentation is required; slides alone do not complete this. Rehearse and time it. |
| Presentation background, especially Git | Explain individual branches, commits, pull requests/merging, folder structure and professor access during narration. Show repository briefly. |
| Final MS Word report using instructor template | Team report not supplied for final verification. Confirm with report owner Syed. Include solution/results screenshots, planned AND actual effort, lessons learned, references. Typical template length 20–30 pages. |
| Referenced external material | Cisco and GHG sources recorded. Computer-system diagram original source remains unverified: supply a valid attribution or replace with an original diagram. Confirm voice/sample credits. |
| GitHub, separate member branches and professor access | Personal branch activity shown. Verify professor access and final integration branch contains real STT, OCR fix, dependencies, presentation and Piper. |
| Team integration | Local real STT changes were previously excluded from Yasar's commit; team must merge the real STT implementation. Main must not retain the fixed-question stub. |
| Push and submission | Commit 1fa72ba was shown. Successful push receipt and Brightspace submission receipt were not shown. Verify both; do not assume submitted. |
| Multi-laptop comparison | Proposal stretch goal, not demonstrated in available evidence. Report as not evaluated unless team provides actual results. |

Required next sequence: install Piper, run real Windows speech tests, capture one screenshot/audio,
update test results and the presentation's Piper status, commit all intended files, push, verify team
integration and report, then rehearse/record and submit the agreed deliverables.
