import os
from google.adk.models.lite_llm import LiteLlm
from dotenv import load_dotenv

load_dotenv()
APP_NAME = "spotify_discord_agent"


def get_env(name):
    # Basic fetch from env and return an error if not defined
    value = os.environ.get(name)
    if value is None:
        raise ValueError(f"Variable {name} is not defined")
    else:
        return(value)

def get_allowed_ids(name):
    return(set(map(int,get_env(name).split(",")))) 
    # Splits the allowed id's from env into a list of integers

def get_model_backend(): # have to identify if it is local litellm has to be used. everything else is universal for both models
    if get_env("MODEL_BACKEND") == "gemini":
        gemini_model = get_env("GEMINI_MODEL")
        return(gemini_model)
    elif get_env("MODEL_BACKEND") == "ollama":
        ollama_model = LiteLlm(f"ollama_chat/{get_env('OLLAMA_MODEL')}")
        return(ollama_model)
    else:
        raise ValueError("Backend is not gemini or ollama")


