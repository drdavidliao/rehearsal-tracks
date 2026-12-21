# _build/

Checks on the method files (`SKILL.md` and `steps/`), and on files the scripts write.

- `skill_check.py`: run after editing `SKILL.md` or adding a file or section: every section heading is in the index under its own file, every index entry and every file named in the job table exists, `SKILL.md` is under 500 lines.
- `skill_split_proof.py`: shows that the split of 18 Dec 2026 lost nothing: every line of `SKILL.md` at `ec1e092` is in exactly one file, apart from the wording edits it lists. It tests the split as pushed (`572f7ab`); `--rev` names another commit, or `worktree` for the files as they are now, which later edits make differ.
- `times_check.py`: checks a timing file saved by `score_video.py` (`steps/10-video-timing.md`, "Timings are saved"): its bars join up, its hashes are the audio's and score's, and its times equal another file's.
