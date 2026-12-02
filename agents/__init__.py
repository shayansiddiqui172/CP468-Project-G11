"""Agent registry. Each owner adds ONE file with ONE class using exactly these names:

    agents/minimax_agent.py         class MinimaxAgent          (Person B)
    agents/alphabeta_agent.py       class AlphaBetaAgent        (Person B)
    agents/expectiminimax_agent.py  class ExpectiminimaxAgent   (Person C)
    agents/gemini_agent.py          class GeminiAgent           (Person D)

Constructors must work with no arguments. The game picks them up automatically with
--x / --o / --ai <name>. Extra options are passed as keyword arguments (see make_agent).
"""
import importlib

REGISTRY = {
    "random": ("agents.random_agent", "RandomAgent", "Person A"),
    "human": ("agents.human_agent", "HumanAgent", "Person A"),
    "minimax": ("agents.minimax_agent", "MinimaxAgent", "Person B"),
    "alphabeta": ("agents.alphabeta_agent", "AlphaBetaAgent", "Person B"),
    "expectiminimax": ("agents.expectiminimax_agent", "ExpectiminimaxAgent", "Person C"),
    "gemini": ("agents.gemini_agent", "GeminiAgent", "Person D"),
}


def make_agent(name, **kwargs):
    if name not in REGISTRY:
        raise SystemExit(f"Unknown agent '{name}'. Choose from: {', '.join(REGISTRY)}")
    module_name, class_name, owner = REGISTRY[name]
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as err:
        if err.name == module_name:
            raise SystemExit(f"Agent '{name}' is not written yet ({owner} adds {module_name.replace('.', '/')}.py).")
        raise
    return getattr(module, class_name)(**kwargs)


def available_agents():
    found = []
    for name, (module_name, _, _) in REGISTRY.items():
        try:
            importlib.import_module(module_name)
            found.append(name)
        except ModuleNotFoundError as err:
            if err.name != module_name:
                raise
    return found
