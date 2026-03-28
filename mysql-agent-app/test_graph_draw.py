
from langgraph.graph import StateGraph, END
from typing import TypedDict

class State(TypedDict):
    dummy: str

def dummy_node(state):
    return state

workflow = StateGraph(State)
workflow.add_node("start", dummy_node)
workflow.set_entry_point("start")
workflow.add_edge("start", END)
app = workflow.compile()

graph = app.get_graph()

print("Available methods:", [m for m in dir(graph) if 'draw' in m])

try:
    print("Attempting draw_mermaid_png...")
    png = graph.draw_mermaid_png()
    with open("test_mermaid.png", "wb") as f:
        f.write(png)
    print("Success: draw_mermaid_png")
except Exception as e:
    print(f"Failed draw_mermaid_png: {e}")

try:
    print("Attempting draw_mermaid...")
    mmd = graph.draw_mermaid()
    with open("test.mermaid", "w") as f:
        f.write(mmd)
    print("Success: draw_mermaid")
except Exception as e:
    print(f"Failed draw_mermaid: {e}")
