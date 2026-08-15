import datetime
from google.adk.agents import LlmAgent
import config

def get_current_time() -> str:
    """
    Returns the current time.
    It should be used if the date or time is required.
    """
    now = datetime.datetime.now()
    report = (
        f'The current time is {now.strftime("%Y-%m-%d %H:%M:%S")}'
    )
    return(report)

main_agent = LlmAgent(
    model = config.get_model_backend(),
    name = "assistant_agent",
    instruction= "You are a helpful assistant, answer questions and use tools when appropriate",
    tools = [get_current_time]
)
# Main agent definition to be called when needed. Tools are also defined and connected to the agent
