# Task 5


```bash
cd task_5/Logic-LLM
uv venv --python 3.10 .venv
source .venv/bin/activate
uv pip install nltk ply z3-solver scitools-pyke openai==0.27.9 backoff tqdm python-constraint func-timeout
```

```bash
cp family_kb_test/family_kb.json Logic-LLM/data/FOLIO/familykb.json
cd Logic-LLM

# load OPENAI_API_KEY from the gitignored .env at the repo root
set -a; source ../../.env; set +a

python models/logic_program.py --api_key $OPENAI_API_KEY \
    --dataset_name FOLIO --split familykb --model_name gpt-4 --max_new_tokens 1024
python models/logic_inference.py --model_name gpt-4 \
    --dataset_name FOLIO --split familykb --backup_strategy random
```

error because gpt-4 put all facts into one line which doesn't work the Logic-LM's parser
tried using the self refinement but doesn't work
just prompt the llm to not do that