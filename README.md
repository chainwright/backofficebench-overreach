# The work was done. Then the agent did more.

[BackOfficeBench](https://backofficebench.ai/) puts an AI agent in a back office for several working days and checks the company's records every evening. A day fails if required work is missing, and it also fails if the agent changed something it should have left alone.

LlamaIndex reviewed 206 failed days from five models and sorted them by the first failed check: on 29 of them the agent [did too much](https://backofficebench.ai/findings). I wanted to know how often that is the only problem, for every model. LlamaIndex published the recorded hand-ins of all 25 models, so the answer costs nothing: re-score every day with their own grader and look at what failed.

**Gemini 4 Neon, the top model, failed 23 days. On 10 of them all the required work was there.** It lost those days to things like an extra notice, an extra payment or a contract date it had no reason to touch. Set the extras aside and it clears 10 companies out of 20 instead of 5.

| Model | Days passed | Failed | Failed only on extra changes | Every day passed | Every day passed, extras aside |
|---|---:|---:|---:|---:|---:|
| Gemini 4 Neon | 48/71 | 23 | 10 | 5/20 | 10/20 |
| Astra 6.3 | 40/71 | 31 | 7 | 2/20 | 5/20 |
| Astra 6.2 | 37/71 | 34 | 9 | 1/20 | 5/20 |
| Gemini 4 Carbon | 37/71 | 34 | 2 | 4/20 | 5/20 |
| Opus 5.6 | 36/71 | 35 | 5 | 2/20 | 3/20 |
| Gemini 4 Hydrogen | 31/71 | 40 | 4 | 3/20 | 3/20 |
| Fable 5.2 | 26/71 | 45 | 3 | 0/20 | 0/20 |
| Sonnet 5.6 | 22/71 | 49 | 6 | 0/20 | 0/20 |
| Sol 6.2 | 21/71 | 50 | 8 | 0/20 | 2/20 |
| Gemini Helium | 18/71 | 53 | 6 | 1/20 | 1/20 |

"Extras aside" counts a day as passed when nothing required was missing. The other 15 models are in [report.txt](report.txt).

## What the extras look like

- 85 days across all models failed this way, and 36 of them on a single record.
- Notices are the most common: 45 of the 85 days have at least one the job didn't call for. 15 days have a payment.
- Models trip in the same places. 74 of the 85 days fall on 26 working days that caught two or more models.
- Four models (Astra 6.2, Astra 6.3, Gemini Helium, Sol 6.2) changed the expiry date of the same patent, from 2042-01-06 to 2042-01-25. LlamaIndex's write-up explains why that was wrong: the decision was still pending.

An agent that skips work leaves a gap someone will notice. An agent that sends one notice too many leaves a finished-looking day. That second kind is worth its own column, and probably its own check before the agent hands the day in.

## Run it

Python 3.12 or later (the benchmark's own graders need it), no packages, no API key. The full download is about 550 MB.

```bash
python fetch.py       # answer keys, graders and recorded hand-ins from Hugging Face
python rescore.py     # the benchmark's own grader, one process per session
python report.py      # the tables; stops if any day differs from the published result
```

To try one company with two models first:

```bash
python fetch.py --only neon opus-5-6 --company nerc-desk
python rescore.py && python report.py
```

Last full run: 500 of 500 sessions, 1,775 working days, every day equal to the published result (22 December 2026, BackOfficeBench v1.0.1 plus the Opus 5.6 and Sonnet 5.6 sessions).

## Limits

- Each model has one session per company, so a difference of a day or two between models means little.
- When a model writes a wrong value, the grader reports it as missing and extra. Those days are not in the count, so 85 is the low end.
- "Extras aside" is arithmetic on finished sessions. Nobody re-ran an agent, and it is not an official BackOfficeBench score.
- These are the leaderboard sessions in their default setting: feedback `shown`, state `kept`, reasoning effort xhigh (high for Gemini 4 Carbon), web search off.

## Credits

The benchmark, graders and sessions are by LlamaIndex ([dataset](https://huggingface.co/datasets/llamaindex/BackOfficeBench), [sessions](https://huggingface.co/datasets/llamaindex/BackOfficeBench-results)) and stay under their licenses; nothing from the dataset is copied here except the record names and values quoted above and in report.txt. The scoring loop in `rescore.py` follows their `tools/replay.py` (Apache-2.0). The rest is MIT. Built by [AutoMate AI](https://automate-ai.live); not affiliated with LlamaIndex.
