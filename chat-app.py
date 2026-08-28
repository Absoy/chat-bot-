import os
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

load_dotenv()

def get_env(var_name):
    value = os.getenv(var_name)
    if not value:
        raise RuntimeError(
            f"Missing environment variable '{var_name}'. "
            "Copy .env.example to .env and set this value."
        )
    return value

PROJECT_ENDPOINT = get_env("AZURE_AI_PROJECT_ENDPOINT")
if not PROJECT_ENDPOINT.startswith("https://"):
    raise RuntimeError(
        f"Environment variable AZURE_AI_PROJECT_ENDPOINT must start with 'https://'. Got: {PROJECT_ENDPOINT!r}"
    )
AGENT_IDENTIFIER = get_env("AZURE_AI_AGENT_ID")
print(f"DEBUG: AGENT_IDENTIFIER = {AGENT_IDENTIFIER!r}")
MODEL_DEPLOYMENT = get_env("MODEL_DEPLOYMENT")
print(f"DEBUG: MODEL_DEPLOYMENT = {MODEL_DEPLOYMENT!r}")


def resolve_agent_name(project_client, agent_identifier):
    agents = project_client.agents.list()
    for agent in agents:
        if getattr(agent, "id", None) == agent_identifier or getattr(agent, "name", None) == agent_identifier:
            return agent.name

    available = []
    for agent in project_client.agents.list():
        agent_id = getattr(agent, "id", None)
        agent_name = getattr(agent, "name", None)
        available.append(f"{agent_name} (id={agent_id})")

    raise RuntimeError(
        f"Agent '{agent_identifier}' not found in the project. "
        f"Available agents: {', '.join(available)}"
    )


def main():
    credential = DefaultAzureCredential()
    project_client = AIProjectClient(
        endpoint=PROJECT_ENDPOINT,
        credential=credential,
        allow_preview=True,
    )

    agent_name = resolve_agent_name(project_client, AGENT_IDENTIFIER)
    openai_client = project_client.get_openai_client(agent_name=agent_name)

    prompt = (
        "You are a helpful AI assistant that answers questions and provides information. "
        "If the user asks to exit, say goodbye and stop."
    )

    print("Connected to agent via Azure AI Project OpenAI client.\n")
    print("Type your question below. Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue

        response_stream = openai_client.responses.create(
            model=MODEL_DEPLOYMENT,
            input=user_input,
            stream=True,
        )

        for event in response_stream:
            if event.type == "response.output_text.delta":
                print(event.delta, end="")
            elif event.type == "response.completed":
                print()


if __name__ == "__main__":
    main()
