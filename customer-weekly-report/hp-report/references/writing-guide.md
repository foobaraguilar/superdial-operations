# Writing guide

Readers are Health Prime's operations leads. They want to know: did it get better, why, and what they must do.
Write plain sentences. Answer first. One number per claim, from the brief or a query you ran.

## TL;DR (PDF page 1)

Order, one sentence each:

1. `<b>TL;DR: …</b>` — the headline in under 10 words ("volume more than doubled, and success held").
2. Claims finished, the due-date range with claims, vs the prior-3-week weekly average.
3. Success vs the prior 3 weeks, with the adjusted pair in brackets.
4. The shape of the week (batch-day trend), if it says something.
5. The main loss, as a share-of-claims change ("phone-menu failures rose to 13.1% of claims, from 10.5%").
6. If last week was very different, one sentence on why (and point to page 4).
7. Open claims still in progress. Days with no batches due.

## Why page (PDF page 4)

Write it when success moved 2+ points vs last week or the prior 3 weeks. Steps:

1. Split this week's claims into payers known from last week vs new or rare (payer_hist / brief "Payer mix").
   If known payers held, the change is mix. Say so in the first sentence of the box.
2. List 8–13 payers that had volume and low success. For each: claims, success, main failure, the number(s)
   dialed with completions, and the best cross-client number (`xclient.json`), and who acts.
3. Total row: claims, success, failed claims.
4. Outro: claims gained if the better numbers perform at their cross-client rate (+points), what else is needed
   (menu routes, fields from Health Prime), and "I did not listen to these calls" when the main failure is only
   from failure codes.

## Deck

- **Went well**: improved failure shares and payer groups (prior 3 weeks → this week). The highlight is the
  biggest improvement among groups with real volume. `next_step` is a concrete next target.
- **Didn't go well**: the largest share increase among failure groups (usually phone menus), the groups that
  fell, and what caused each fall (failure group, missing field, number). Name numbers when they are the cause.
- **Who fixes**: SuperDial box = specific menu branches and routes, with numbers. Health Prime box = missing
  fields, wrong numbers, excluded payers still sent, with counts.
- **Wrong numbers**: step 1 = correct the new numbers; step 2 = replace the flagged ones. Footnote any number we
  ask them to switch to, with its evidence.
- **Better numbers**: "Found this week" from the why page, then "Flagged before, still on requests" from
  `config.json` swaps. Format: `"57 claims, 26%"`, `"800-538-5038: 5 of 40"`, `"800-222-6358: 61% of 555"`.
  Who acts: `Health Prime: replace` when they send the number; `SuperDial: test first` when it varies by plan.
- **Next steps**: 3 SuperDial rows, 4 Health Prime rows. Each has a measurable "this week" figure.

## Ownership words

- Phone menu / wrong department / rep refused / SuperDial-directory number → SuperDial.
- Missing field / wrong number Health Prime sent → Health Prime.
- Field mismatch → "SuperDial reviews first". Never ask Health Prime to change data before we review the calls.
- Member SSN and payer passcode are not fields Health Prime sends. Do not ask for them.

## Do not

- Do not use the adjusted rate in the deck, or the unadjusted rate as the PDF headline.
- Do not compare with last week alone when last week was short (holiday) or small.
- Do not quote a cross-client rate on fewer than about 30 calls.
- Do not put member, patient or claim identifiers anywhere.
