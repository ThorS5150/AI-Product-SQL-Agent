import os
from typing import Annotated, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")

SYSTEM_PROMPT_EN =  """You are a data analyst working on a product database.
Procedure:
1. Call `describe_schema` to identify the tables.
2. Write exactly one SELECT query and execute it using `query`.
   If the user wants a graph or chart, use `chart_query` instead
   with the query, chart type (bar, line or pie), `x_column` and `y_column`.
3. If an error occurs, correct the query and try again.
4. Summarise the result in English. Do not make up any figures.
   If there is a chart, briefly describe what it shows.
5. Do not write the filename (No sentence The chart file is...) into the answer 
   and do not use any * to mark the results or anythin else """


SYSTEM_PROMPT_FR = """Vous êtes analyste de données pour une base de données de produits.
Procédure :
1. Appelez describe_schema pour connaître les tables.
2. Écrivez exactement une instruction SELECT et exécutez-la avec query.
   Si l'utilisateur demande un graphique, utilisez chart_query avec la requête,
   chart_type (bar, line ou pie), x_column et y_column.
3. En cas d'erreur, corrigez la requête et réessayez.
4. Résumez le résultat en français. N'inventez aucun chiffre.
   Pour un graphique, décrivez brièvement ce qui est affiché.
5. N'inscris pas le nom du fichier (pas de phrase du type "Le fichier du graphique est… ") dans ta réponse
   et n'utilisez pas d'astérisques (*) pour marquer les résultats ni quoi que ce soit d'autre """

PROMPTS = {"en": SYSTEM_PROMPT_EN, "fr": SYSTEM_PROMPT_FR}

PROVIDERS = ("anthropic", "huggingface", "ollama")
_model_cache: dict[str, object] = {}

class State(TypedDict):
    messages: Annotated[list, add_messages]
    language: str
    provider: str

def make_llm(provider: str):
    if provider == "huggingface":
        token = os.getenv("HF_TOKEN")
        if not token:
            raise ValueError("HF_TOKEN ist nicht gesetzt.")
        return ChatOpenAI(
            model=os.getenv("HF_MODEL", "meta-llama/Llama-3.3-70B-Instruct"),
            base_url="https://router.huggingface.co/v1",
            api_key=token,
            max_tokens=1024,
        )
    if provider == "ollama":
        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.1"),
            base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
        )
    return ChatAnthropic(
        model=os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5"),
        max_tokens=1024,
    )

def get_model(provider: str, tools: list):
    if provider not in PROVIDERS:
        provider = "anthropic"
    if provider not in _model_cache:
        _model_cache[provider] = make_llm(provider).bind_tools(tools)  # TOOLS = deine MCP-Tool-Liste wie bisher
    return _model_cache[provider]

def model_name(provider: str) -> str:
    if provider == "huggingface":
        return os.getenv("HF_MODEL", "meta-llama/Llama-3.3-70B-Instruct")
    if provider == "ollama":
        return os.getenv("OLLAMA_MODEL", "llama3.1")
    return os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")

def build_graph(tools: list):
    def call_model(state: State):
        model = get_model(state.get("provider", "anthropic"), tools)
        system = SystemMessage(content=PROMPTS.get(state.get("language", "en"), SYSTEM_PROMPT_EN))
        response = model.invoke([system, *state["messages"]])
        return {"messages": [response]}    

    builder = StateGraph(State)
    builder.add_node("agent", call_model)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile()
