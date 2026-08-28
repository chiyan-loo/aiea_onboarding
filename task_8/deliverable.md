# Task 8

I reimplemented Logic-LM in langchain.

## Implementation

- **Knowledge base** (`family.pl`): 20 facts and 10 rules
- **RAG**: the KB clauses go into a BM25 retriever, and the question retrieves the clauses that become the "Problem" for the prompt
- **Problem Formulator** (`models/logic_program.py` in the original): the LLM turns the question and retrieved context into a Prolog program
- **Symbolic Reasoner** (`models/symbolic_solvers/*`): `PrologProgram` parses those sections in SWI-Prolog.
- left out the paper's Self-Refiner and backup answer to keep things simple

## Setup

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python logic_lm.py
```

## Tests I ran

Ten questions covering every rule. All ten produced the correct Prolog query and the correct answer, on two separate runs.


### Github

https://github.com/chiyan-loo/aiea_onboarding
