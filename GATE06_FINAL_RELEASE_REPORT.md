# Gate 06 — Porto ETA Planner V2

Default branch: main. The release branch preserves the Porto history (93939f0, dd44e6e), Khoa's two commits via the Gate 05 merge a9d7712, and PR #5's merge commit 49b2eef. V1 code remains available and its README is archived under docs. Thinh's and Lai's prior branches remain accessible.

The official application is Antigravity's Streamlit app at v2/app/app.py. Gate 06 adds the repository landing page, a screenshot, CI, explicit observation warnings and a three-date regression test. Requirements still use Streamlit 1.67.0, Altair 6.3.0 and pandas 3.1.1. Verification uses Python 3.13.12 on Windows.

Model: v2/inference/assets/HistoricalMedian.joblib. Expected and verified SHA-256: 4b3503384746936bc46c4f66431e088f5ce284704b541764eddf718fed836996. The frozen model uses the OD, the weekday/weekend flag and the Lisbon departure hour. No future observations are used.

| OD_MAIN at 08:00, horizon 30 minutes | ETA | Arrival | Interpretation |
|---|---:|---|---|
| 2014-05-14 | 21.25 min | 08:21:15 WEST | Within the observation era |
| 2014-08-15 | 21.25 min | 08:21:15 WEST | After the final observation |
| 2026-12-10 | 21.25 min | 08:21:15 WET | Outside the historical era |

The frozen calendar inputs coincide for these departures. Retrospective MAE does not establish performance on later dates. Raw taxi trips are needed only for reconstruction, retraining and optional historical verification.

Commands: see README.md. GitHub Actions installs v2/app/requirements.txt, runs pip check, verifies the model hash, and runs inference and application tests. Release verification also uses the live local Streamlit UI and a new GitHub clone. GitHub PRs and Action runs record the published commit and the CI conclusions.
