# Task 6

I researched **Linear Temporal Logic (LTL)** and wrote a short tutorial notebook: [`ltl_tutorial.ipynb`](ltl_tutorial.ipynb). I tested each operator on manually written request/grant traces and it worked as intended.

## Setup

```bash
cd task_6
uv venv
source .venv/bin/activate
uv pip install flloat
```

## Issues Encountered

- I started with pyModelChecking which does proper LTL model checking over Kripke structures, but the G operator always seemed to return "no states satisfy this" even when it shouldn't have. I switched to `flloat`.
- `flloat` traces are finite which is different from typical LTL which goes on infinitely. Other than that, the logic should be the same. 

### Github

https://github.com/chiyan-loo/aiea_onboarding
