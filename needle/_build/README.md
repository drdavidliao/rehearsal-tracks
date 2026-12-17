# needle/_build

Scripts that check `milestones.py`.

- `replay_eta.py STEPS.json FROM UNTIL [STEP_MIN]`: replays a steps file at each moment from FROM to UNTIL and prints the
  estimate and band from the committed `milestones.py` (git HEAD) beside the working copy's, to see how a change to the
  estimate would have read on a real run.
- `replay_backup_0310.txt`, `replay_steps_current.txt`: that replay, 2026-12-12, on the Joey vignette's
  `work/steps_through_2026-12-12_0310.json` and `_build/steps.json` (farplay-kb `_video-drafts/2026-1121/joey-vignette`),
  before and after the change that stops an overrun step's estimate sliding with the clock.
