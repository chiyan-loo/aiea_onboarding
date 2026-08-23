# Task 5

I reproduced the Logic-LLM paper (https://arxiv.org/abs/2305.12295) and ran queries based on a kb I made.

## Setup

```bash
uv venv
source .venv/bin/activate
uv pip install nltk ply z3-solver scitools-pyke openai==0.27.9 backoff tqdm python-constraint func-timeout
```

```bash
cp family_kb_test/family_kb.json Logic-LLM/data/FOLIO/familykb.json # Copy the synthetic prompts into where the repo checks for problems
cd Logic-LLM


python3 models/logic_program.py --api_key $OPENAI_API_KEY \
    --dataset_name FOLIO --split familykb --model_name gpt-5.6-luna --max_new_tokens 1024
python3 models/logic_inference.py --model_name gpt-5.6-luna \
    --dataset_name FOLIO --split familykb --backup_strategy random
```

# Tests I ran
I had Claude generate synthetic question and answer data based on my KB from task 4. I evaluated the paper's method on those synthetic questions and it worked as intended.

## Issues Encountered
- error because gpt-4 put all facts into one line which doesn't work the Logic-LM's parser
- tried using the self refinement but doesn't work
- just used a newer and stronger model gpt-5.6-luna and it parsed correctly


### Github

https://github.com/chiyan-loo/aiea_onboarding
