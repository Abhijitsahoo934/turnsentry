# Independent pilot

Recruit three Python developers who maintain an agent that can change business data. Ask each to try their own synthetic workflow before demonstrating yours. Do not ask for stars or imply existing adoption.

Suggested invitation

> I'm testing a small offline Python tool for catching duplicate actions and missed approvals. Would you try a synthetic workflow for 15 minutes and tell me where setup breaks? Please keep real logs and credentials private.

1. Time the first successful check. Observe installation difficulties.
2. Ask for a legitimate retry and a duplicate success for the same operation.
3. Have them create a failure and see whether the dashboard explains it.
4. Ask what they use today, what this misses and whether they would rerun it in CI.

Record the Python version, minutes to first result, missed cases, false positives and evidence of a second use. Collect permission before publishing any quote. Prioritize recurring blockers. If nobody returns, investigate the workflow before adding features.

## First cohort

| Session | Audience | Task | Success signal |
| --- | --- | --- | --- |
| A | Python developer | Run the pilot cold | Opens results without coaching |
| B | Support automation developer | Model a handoff in synthetic data | Catches an unwanted reply |
| C | Booking app developer | Compare a retry and duplicate | Explains both results correctly |

Send individual invitations only to willing contacts. After two days ask which test, if any, they kept. Record anonymized notes locally in a copy of feedback-template.csv outside the repository. Never publish participant identities or logs by default. Suggested decision rule: continue if at least two people complete setup and one uses a test again independently. This is an internal learning target, not a grant criterion.

Follow-up draft

> Which check did you try on a second workflow? If you stopped, where did you get stuck? A short description is enough. Please leave out customer data and secrets.
