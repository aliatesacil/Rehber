# REHBER — English one-page summary and 2-minute pitch

For the final stage, where projects are selected for international fairs (ISEF, EUCYS). It must match the Turkish report. Numbers come only from `sekiller/SAYILAR.md`. Fill the `⟦…⟧` placeholders after Experiments A–C.

## Title

**REHBER: A Wearable Wristband That Reads Critical Label Information to Blind Users Only When Two Readings Agree**

## Abstract (≈ 230 words)

Blind and low-vision people often need help to read the dose and expiry date on medicine boxes. Phones occupy one hand. AI assistants can misread numbers and still speak them confidently: in a two-week diary study, 22.2 % of an assistant's follow-up answers contained wrong information, including a 100 mg vs 200 mg dose error. We designed REHBER, a low-cost wristband with a camera. It reads Turkish labels hands-free and is built never to speak an unverified critical number. We followed the engineering design process: requirements, a weighted decision matrix of four camera placements, a proof-of-concept designed around off-the-shelf modules, and a 16.9 g wearable body (CAD) sized by wrist curvature. We contribute three things. (1) A dual reader: a critical value (dose, expiry, price, banknote) is spoken only if two readings on our own computer agree: a vision-language model and an OCR engine for open questions, two passes of the OCR engine for direct label questions; otherwise the device stays silent and asks for a retake. (2) A framing coach that turns OCR word boxes into "turn your wrist right" cues. (3) A rhythm-coded vibration vocabulary that a perceptual model checks for confusable pairs. We tested on held-out synthetic labels with a real OCR engine and simulated model errors. Only 10 of 67,500 wrong readings reached the user, and 98.4 % of correct values were still spoken. Even if both readers always made the same error, the risk could not exceed the OCR engine's own error rate (0.24–1.07 %). The framing coach gave the correct direction in 96.2 % of cut-off images and no false cue in 600 well-framed ones. Sizing by wrist curvature raised the number of modelled wrists under the 4.3 kPa comfort limit from 20/45 to 45/45. ⟦Experiment A: one sentence on real photos.⟧

## Key numbers (with evidence class)

| Claim | Number | Evidence |
|---|---|---|
| Wrong critical value reaches the user | 10 / 67,500 (0.015 %); replication 0 / 22,500 | Computational (real OCR, synthetic images, simulated model errors) |
| Worst-case bound (readers fully correlated) | risk ≤ OCR error rate, 0.24–1.07 % | Analysis |
| Correct values still spoken | 98.4 % (95 % CI 98.3–98.6) | Computational |
| Framing coach: correct direction / false cue | 96.2 % / 0 of 600 | Computational |
| Comfort: wrists under 4.3 kPa, curvature-sized vs one size | 45/45 vs 20/45 | Model |
| Parts cost of proof-of-concept | 3,737.93 TRY (not a retail price) | Live store prices, Nov 2026 |
| Real photos, bench data | ⟦…⟧ | Physical |

## Honest limitations (say these before the judges ask)

- The images are synthetic and the vision-language model's errors were simulated. Experiment A is designed to measure both readers on 270 real photos. ⟦State what was actually measured.⟧
- Without the vision-language model, numbers are checked by two passes of the same OCR engine, and the two can share an error: over six computational runs, 11 of 48 wrong answers got through (5 wrong numbers, 6 missing strengths that were not announced).
- The local vision-language model (Gemma 4 E4B, about 6.6 GB) needs a computer with an 8 GB graphics card. That computer is not in the parts cost, and the wristband must reach it over a network. No internet or cloud service is needed.
- The proof-of-concept has been assembled (case printed, camera board reading inside it), but it has not been measured yet. ⟦After Experiment A, say how the photos were taken: "the same camera board on a bench rig" or "the assembled prototype".⟧
- The comfort result is a model and depends on its assumptions: with stiffer tissue (25 kPa/mm) 37 of 45 wrists stay under the limit, and with a tight strap (3 N) only 3.
- No user study yet. It will run only after ethics permissions are granted.
- Obstacle warning with a single-zone distance sensor failed its target (48.9 % vs 95 %), so the device does not replace the white cane.

## 2-minute pitch (speaker notes)

1. **(0:00) Problem.** "Imagine holding a medicine box and a white cane. You can't see the expiry date, and your phone needs a free hand. AI apps can read it, but one study found 22 % of their follow-up answers were wrong. Its mistakes included mixing up 100 mg and 200 mg."
2. **(0:20) Idea.** "REHBER reads from your wrist. But it has a rule: it never says a dose, date or price unless two separate readings agree. If they disagree, it stays silent and asks you to try again."
3. **(0:45) Demo.** Hand the judge a random empty box. Read it, then read a crumpled one: *"I couldn't verify the dose, so I won't say it."*
4. **(1:05) Evidence.** "On 4,500 held-out labels, 10 of 67,500 wrong readings got through. Even in the worst case, the risk can't exceed the OCR's own error rate. Our framing coach finds the cut-off side 96 % of the time."
5. **(1:30) Design for the body.** Hand over the size comb. "Users choose their size without sight. Sizing by wrist curvature keeps pressure under the comfort limit for all 45 wrist shapes we modelled, versus 20 with one size."
6. **(1:45) Next.** "Real-photo results: ⟦…⟧. Next comes a user study with blind adults, run with permission."
