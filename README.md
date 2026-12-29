# RankBench daily videos

Makes the two daily RankBench guide videos (and vertical reels) that are posted to the RankBench Facebook Page and YouTube channel.

- `tools/daily-guides/` — topic picking (`hot.py`, `plan.py`), Kokoro voice (`voice.py`), HyperFrames scenes (`build.py`, `film-template.html`), music and mix.
- `.github/workflows/daily-guides.yml` — renders both videos every night and saves them as a GitHub release `clips-YYYY-MM-DD-guides`.
- `.github/workflows/remake.yml` — renders a given scenes file or remakes a video.

Secrets needed: `GROQ_API_KEY` (and optionally `GEMINI_API_KEY`). No keys are stored in this code.

Site: https://therankbench.com/
