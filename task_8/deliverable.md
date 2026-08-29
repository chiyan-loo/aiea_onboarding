# Task 8

I reimplemented Logic-LM in langchain.

## Implementation

I took the KB from task 4. Then, I set up LangChain in my environment in requirements.txt. 

I reimplemented the main two steps of Logic-LM using langchain.

**Problem Formulator** (`models/logic_program.py` in the original): the LLM turns the question and retrieved context into a Prolog program

**Symbolic Reasoner** (`models/symbolic_solvers/*`): `PrologProgram` parses those sections in SWI-Prolog.

I left out the paper's Self-Refiner and backup answer to keep things simple.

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
