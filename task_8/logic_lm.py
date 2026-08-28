"""Logic-LM reimplemented in LangChain with a Prolog symbolic solver

From two modules of the original repo (task_5/Logic-LLM):
  1. Problem Formulator (models/logic_program.py) LLM turns the problem and
     question into symbolic program plus a query.
  2. Symbolic Reasoner (models/symbolic_solvers/*) runs that program with janus

The paper's Self-Refiner is left out for simplicity.

One more thing added: the KB clauses are indexed in a BM25 retriever, so the "Problem" the formulator sees is retrieved (RAG).
"""

import re, sys
from dotenv import load_dotenv, find_dotenv
import janus_swi as janus
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

load_dotenv(find_dotenv())
KB_FILE = "family.pl"

# Appended to every generated program. A plain Prolog query only answers true/false; this
# meta-interpreter re-implements Prolog's resolution in Prolog (clause/2 fetches the rule
# bodies) so it can also hand back P, the list of goals proved along the way = the trace.
META = """
prove(true, []) :- !.
prove((A, B), P) :- !, prove(A, PA), prove(B, PB), append(PA, PB, P).
prove(G, []) :- predicate_property(G, built_in), !, call(G).
prove(G, P) :- clause(G, Body), prove(Body, PB), append(PB, [G], P).
"""

FORMULATOR_PROMPT = ChatPromptTemplate.from_messages([("human", """
You are given a problem description in Prolog and a question. Write a self-contained SWI-Prolog program that answers the question, then state the query.

Reply with exactly this, and nothing else -- no markdown, no explanation:
<the facts and rules the query needs, one clause per line, each ending with a period>
Query: <a single goal, ending with a period>

Constants are lowercase atoms, variables uppercase. Copy every fact and rule of the problem the query may depend on. 
------
Problem:
{context}
Question:
{question}""")])



# ------------------------------------------- Problem Formulator and RAG -------------------------------------------

def head(clause):
    return clause.split("(")[0].strip()

def body_predicates(clause):
    return re.findall(r"(\w+)\(", clause.split(":-")[1]) if ":-" in clause else []

def expand(clauses, retrieved):
    """A retrieved rule is useless without the clauses its body depends on, so close the
    retrieved set over predicate dependencies before handing it to the formulator."""
    selected, frontier = list(retrieved), list(retrieved)
    while frontier:
        needed = {p for c in frontier for p in body_predicates(c)}
        frontier = [c for c in clauses if head(c) in needed and c not in selected]
        selected += frontier
    return [c for c in clauses if c in selected]

def build_chain():
    """Problem Formulator: BM25 retrieval over the KB + prompt + LLM."""
    clauses = [l for l in open(KB_FILE).read().splitlines()
               if l.strip() and not l.lstrip().startswith("%")]
    retriever = BM25Retriever.from_documents(
        [Document(page_content=c) for c in clauses], k=8,
        preprocess_func=lambda t: re.findall(r"\w+", t.lower()))  # default splits on whitespace,
        # which leaves tokens like "father(X," and never matches the word "father"
    llm = ChatOpenAI(model="gpt-5.6-luna")
    context = retriever | (lambda ds: "\n".join(expand(clauses, [d.page_content for d in ds])))
    return ({"context": context, "question": lambda q: q}
            | FORMULATOR_PROMPT | llm | StrOutputParser())



# ------------------------------------------- Symbolic Reasoner: Runs prolog -------------------------------------------

def parse_program(text):
    """The reply is the program followed by a Query line"""
    program, _, query = re.sub(r"```(?:prolog)?", "", text).rpartition("Query:")
    program, query = program.strip(), query.strip().rstrip(".")
    if not program or not query:
        raise ValueError(f"could not read the generated program:\n{text}")
    return program, query


def run_program(program, query):
    """Consult the program + meta-interpreter, prove the query, return (answer, trace)."""
    janus.consult("generated", program + META)
    r = janus.query_once(
        "term_string(_G, Q), (prove(_G, _Steps) -> Ok = true ; Ok = false, _Steps = []), "
        "maplist(term_string, _Steps, Trace)", {"Q": query})  # _-vars stay in Prolog
    return r["Ok"], r["Trace"]


# ------------------------------------ Core ----------------------------------------

def solve(question, chain):
    print(f"\nQuestion: {question}")
    try:
        program, query = parse_program(chain.invoke(question))
        answer, trace = run_program(program, query)
    except Exception as e:
        print(f"Error: {e}")
        return None
    print(f"Query: {query}\nTrace:\n  " + ("\n  ".join(trace) or "(nothing derivable)")
          + f"\nAnswer: {answer}")
    return answer


if __name__ == "__main__":
    chain = build_chain()
    questions = sys.argv[1:] or [
        "Is john a grandparent of alice?",
        "Is john an ancestor of frank?",
        "Are mary and peter siblings?",
        "Is peter an uncle of alice?",
        "Is mary an aunt of carol?",
        "Are alice and carol cousins?",
        "Is frank a descendant of john?",
        "Is susan a father of mary?",
        "Is alice a grandparent of john?",
        "Is emma an ancestor of john?",
    ]
    for q in questions:
        solve(q, chain)
