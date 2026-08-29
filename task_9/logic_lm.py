"""Logic-LM from task_8 reimplemented in LangGraph with a Prolog symbolic solver

From two modules of the original repo (task_5/Logic-LLM):
  1. Problem Formulator (models/logic_program.py) LLM turns the problem and question into symbolic program plus a query.
  2. Symbolic Reasoner (models/symbolic_solvers/*) runs that program with janus

The paper's Self-Refiner is left out for simplicity.

Added using LangGraph to judge relevancy of retrieved context. It uses additional retrieval if judged irrelevant.
"""

import re, sys
from typing import TypedDict
from dotenv import load_dotenv, find_dotenv
import janus_swi as janus
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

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

FORMULATOR_SYSTEM = SystemMessage("""
You are given a problem description in Prolog and a question. Write a self-contained SWI-Prolog program that answers the question, then state the query.

Reply with exactly this, and nothing else -- no markdown, no explanation:
<the facts and rules the query needs, one clause per line, each ending with a period>
Query: <a single goal, ending with a period>

Constants are lowercase atoms, variables uppercase. Copy every fact and rule of the problem the query may depend on.""")




# ------------------------------------------- Graph state -------------------------------------------

class State(TypedDict):
    question: str
    context: str   # the retrieved (and dependency-closed) KB clauses
    program: str   # the Prolog program the formulator wrote
    query: str     # the goal to prove
    answer: bool
    trace: list[str]
    relevant: bool   # the judge's verdict on the retrieved context
    widened: bool    # whether we already fell back to the whole KB
    error: str



class LogicLM:

    def __init__(self, kb_file=KB_FILE, model="gpt-5.6-luna", k=8):
        self.clauses = [l for l in open(kb_file).read().splitlines()
                        if l.strip() and not l.lstrip().startswith("%")]
        self.retriever = BM25Retriever.from_documents(
            [Document(page_content=c) for c in self.clauses], k=k,
            preprocess_func=lambda t: re.findall(r"\w+", t.lower()))  # default splits on whitespace,

        self.llm = ChatOpenAI(model=model)
        
        self.graph = self.build_graph()

    def build_graph(self):
        graph = StateGraph(State)

        graph.add_node("retrieve", self.retrieve)
        graph.add_node("judge", self.judge)
        graph.add_node("widen", self.widen)
        graph.add_node("formulate", self.formulate)
        graph.add_node("solve", self.solve_program)

        graph.add_edge(START, "retrieve")
        graph.add_edge("retrieve", "judge")
        graph.add_conditional_edges("judge",
                                    self.route_judgement,
                                    {
                                        "formulate": "formulate",
                                        "widen": "widen",
                                        END: END,
                                    })
        graph.add_edge("widen", "judge")   # re-judge the wider context
        graph.add_conditional_edges("formulate",
                                    lambda s: END if s.get("error") else "solve",
                                    {"solve": "solve", END: END})
        graph.add_edge("solve", END)

        return graph.compile()

    # ------------------------------------------- RAG -------------------------------------------

    @staticmethod
    def head(clause):
        return clause.split("(")[0].strip()

    @staticmethod
    def body_predicates(clause):
        return re.findall(r"(\w+)\(", clause.split(":-")[1]) if ":-" in clause else []

    def expand(self, retrieved):
        """A retrieved rule is useless without the clauses its body depends on, so close the
        retrieved set over predicate dependencies before handing it to the formulator."""
        selected, frontier = list(retrieved), list(retrieved)
        while frontier:
            needed = {p for c in frontier for p in self.body_predicates(c)}
            frontier = [c for c in self.clauses if self.head(c) in needed and c not in selected]
            selected += frontier
        return [c for c in self.clauses if c in selected]

    @staticmethod
    def parse_program(text):
        """The reply is the program followed by a Query line"""
        program, _, query = re.sub(r"```(?:prolog)?", "", text).rpartition("Query:")
        program, query = program.strip(), query.strip().rstrip(".")
        if not program or not query:
            raise ValueError(f"could not read the generated program:\n{text}")
        return program, query



    # ------------------------------------------- Symbolic Reasoner: Runs prolog -------------------------------------------

    @staticmethod
    def run_program(program, query):
        """Consult the program + meta-interpreter, prove the query, return (answer, trace)."""
        janus.consult("generated", program + META)
        r = janus.query_once(
            "term_string(_G, Q), (prove(_G, _Steps) -> Ok = true ; Ok = false, _Steps = []), "
            "maplist(term_string, _Steps, Trace)", {"Q": query})  # _-vars stay in Prolog
        return r["Ok"], r["Trace"]


    # ------------------------------------------- Nodes and graph -------------------------------------------

    def retrieve(self, state: State) -> State:
        docs = self.retriever.invoke(state["question"])

        state["context"] = "\n".join(self.expand([d.page_content for d in docs]))

        return state

    def judge(self, state: State) -> State:
        messages = [
            SystemMessage("""You are given a question and a piece of retrieved context. Your task is to judge the relevancy of the retrieved context in relation to the question.
            Reply with a relevance score of 0 or 1. 0 for if the context is irrelevant, and 1 for if the context is relevant. Return the score within <score>...</score> tags"""),
            HumanMessage(f"""Judge the relevancy of this context in relation to this question. 

            Question: {state["question"]}
            
            Context: {state["context"]}""")
        ]

        response = self.llm.invoke(messages).content
        score = re.search(r"<score>\s*([01])\s*</score>", response)
        if not score:
            return {"error": f"could not read a relevance score:\n{response}"}

        state["relevant"] = bool(int(score.group(1)))

        return state

    def route_judgement(self, state: State) -> str:
        """Relevant context goes straight to the formulator. Irrelevant context gets one
        wider retrieval before we hand the formulator something it cannot work with."""
        if state.get("error"):
            return END
        if state["relevant"] or state.get("widened"):
            return "formulate"
        return "widen"

    def widen(self, state: State) -> State:
        """BM25 missed, so stop retrieving and hand over the whole KB instead."""
        state["context"] = "\n".join(self.clauses)
        state["widened"] = True

        return state

    def formulate(self, state: State) -> State:
        try:
            messages = [FORMULATOR_SYSTEM,
                        HumanMessage(f"Problem:\n{state['context']}\nQuestion:\n{state['question']}")]
            program, query = self.parse_program(self.llm.invoke(messages).content)
        except Exception as e:
            return {"error": str(e)}

        state["program"] = program
        state["query"] = query
        
        return state

    def solve_program(self, state: State) -> State:
        try:
            answer, trace = self.run_program(state["program"], state["query"])
        except Exception as e:
            return {"error": str(e)}

        state["answer"] = answer
        state["trace"] = trace

        return state


    # ------------------------------------ Core ----------------------------------------

    def answer(self, question):
        print(f"\nQuestion: {question}")
        state = self.graph.invoke({"question": question})
        if state.get("error"):
            print(f"Error: {state['error']}")
            return None
        print(f"Relevant context: {state['relevant']}"
              + (" (widened to the whole KB)" if state.get("widened") else "")
              + f"\nQuery: {state['query']}\nTrace:\n  "
              + ("\n  ".join(state["trace"]) or "(nothing derivable)")
              + f"\nAnswer: {state['answer']}")
        return state["answer"]


if __name__ == "__main__":
    logic_lm = LogicLM()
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
        logic_lm.answer(q)
