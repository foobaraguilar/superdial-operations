# Writing guide

The reader is the Adonis team and the SuperDial account owner. They read the TL;DR and the to-dos.
Write plainly. Put the answer first. Give a number for every claim.

## TL;DR (4-5 bullets, in this order)

1. **Headline per account.** `<b>Adonis fell 1.8 pts to 76.9%</b> on 37,648 calls (...)`. Add the context
   that matters: a volume change, a holiday, the 4-week rate.
2. **Why the bigger mover moved.** Name the payer, line or script, and give the points it cost or added.
   Say the mechanism: what the rep rejects, what the IVR does, what changed.
3. **Why it is still high (or low).** The 3-5 biggest payers with their rates.
4. **The other account.** Same pattern: headline, then the 2-3 payers that moved it, and human touch if it moved.
5. **What we need from Adonis.** Concrete asks, each with its to-do number.

## Drivers table

- Start from the driver candidates. Rate effect = the payer's own rate change. Mix effect = the payer's share changed.
- Merge the rows that have one cause, e.g. two lines of the same payer. Use `"(in Aetna)"` for a row that is part of a row above it.
- `detail` gives the rate change with call counts, and the cause in a few words.
- 6-11 rows for Adonis and 5-9 for Robo, UP and DOWN. The pts should explain most of the WoW change.

## Went well / went badly

- 4-7 well and 4-6 badly rows. Each is one sentence with rates and call counts.
- Count a to-do as done when its old line got 0 calls. List it under went well.

## To-dos (4-5)

- Bold the first words: the payer or line and the action. Then give the evidence in 1-2 sentences.
- The owner is `SuperDial`, `SuperDial -> Adonis` (Adonis must act) or `SuperDial; Adonis OKs`.
- The gain is in points or successes per 4 weeks. Use only gains you can compute from the data.
- Carry an open to-do forward and say how long it has been open.
- Never ask Adonis to change aliases.

## Notes

- Status colors (computed): green = up WoW and above the prior 3-week average; red = down and below; amber = mixed.
- If you did not verify something, write "I did not verify ...". Do not hedge with "probably" or "maybe".
- Phone numbers: write them as `800-264-4000`.
