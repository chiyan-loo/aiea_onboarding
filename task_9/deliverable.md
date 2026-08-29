# Task 9

## Implementation

I ported the code from task 8 and my KB from task 4. Then, I set up LangGraph in my environment in requirements.txt. 

For the migration, I converted the function and chain based approach into a LogicLM class where I built the graph. 

I added an additional step that prompts an llm to judge relevancy of retrieved context, and I integrated it into the graph with a conditional block. 

To refine my solution further, if the judge found the context to be irrelevant, I did additional retrieval (in this case it just returns the full KB since it is very small anyways).

## Tests I ran

Ten questions covering every rule. All produced the correct Prolog query and the correct answer.


## Setup

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python logic_lm.py
```

### Github

https://github.com/chiyan-loo/aiea_onboarding