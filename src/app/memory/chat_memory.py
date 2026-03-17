from langgraph.checkpoint.memory import MemorySaver

def get_checkpointer():

    """Sistema nativo de LangGraph"""
    
    checkpointer = MemorySaver()

    return checkpointer