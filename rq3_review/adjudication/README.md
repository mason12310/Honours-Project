# Adjudication

- `final_verdicts.csv`: final verdict for each of the 6,360 skills labelled MALICIOUS,
  with both reviewers' verdicts and the basis of the final verdict:
  agreed (5,390), adjudicated malicious-related disagreement (38),
  adjudicated random severity disagreement (100), Reviewer 1 for the
  remaining severity disagreements (830), and corrected in the RQ1 recheck (2).
- `adjudication_38_*`: all disagreements that change whether, or how, a skill
  is malicious. Blind sheet as completed by the adjudicator, plus the key
  mapping A/B to reviewers.
- `adjudication_100_*`: 10 random severity disagreements per batch
  (seed 20261215). Blind sheet as completed, plus key.

Results: on the 38, the adjudicator sided with Reviewer 1 in 21 and
Reviewer 2 in 17. On the 100, with Reviewer 1 in 45, Reviewer 2 in 52,
and chose a third verdict in 3.

RQ1 recheck: two skills also in the RQ1 sample of 140 were rechecked by the first
author, and their final verdict was changed: 3a76ad6d9f7760694b5611fa (risky ->
false positive) and ea9ffd335d0d1bf8bd3fc697 (false positive -> dual-use). Both were
severity disagreements that had kept Reviewer 1's verdict.

Final counts: false positive 4,532; research benchmark 1,136; risky 585;
test fixture 63; dual-use 42; in the wild 2 (total 6,360).
