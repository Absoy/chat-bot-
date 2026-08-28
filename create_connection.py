import os
import requests
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

load_dotenv()


def get_env(var_name):
    value = os.getenv(var_name)
    if not value:
        raise RuntimeError(
            f"Missing environment variable '{var_name}'. "
            "Copy .env.example to .env and set this value."
        )
    return value


# --- Values pulled from .env instead of being hardcoded ---
SUBSCRIPTION_ID = get_env("AZURE_SUBSCRIPTION_ID")
RESOURCE_GROUP = get_env("AZURE_RESOURCE_GROUP")
FOUNDRY_ACCOUNT_NAME = get_env("AZURE_AI_RESOURCE_NAME")
FOUNDRY_PROJECT_NAME = get_env("AZURE_AI_PROJECT_NAME")
SEARCH_SERVICE_NAME = get_env("AZURE_SEARCH_SERVICE_NAME")
SEARCH_KB_NAME = get_env("AZURE_SEARCH_KB_NAME")
PROJECT_CONNECTION_NAME = os.getenv("PROJECT_CONNECTION_NAME", "search-kb-mcp-connection")

project_resource_id = (
    f"/subscriptions/{SUBSCRIPTION_ID}"
    f"/resourceGroups/{RESOURCE_GROUP}"
    f"/providers/Microsoft.CognitiveServices/accounts/{FOUNDRY_ACCOUNT_NAME}"
    f"/projects/{FOUNDRY_PROJECT_NAME}"
)

mcp_endpoint = (
    f"https://{SEARCH_SERVICE_NAME}.search.windows.net"
    f"/knowledgebases/{SEARCH_KB_NAME}/mcp?api-version=2026-05-01-preview"
)

credential = DefaultAzureCredential()
bearer_token_provider = get_bearer_token_provider(credential, "https://management.azure.com/.default")
headers = {"Authorization": f"Bearer {bearer_token_provider()}"}

response = requests.put(
    f"https://management.azure.com{project_resource_id}/connections/{PROJECT_CONNECTION_NAME}?api-version=2025-10-01-preview",
    headers=headers,
    json={
        "name": PROJECT_CONNECTION_NAME,
        "type": "Microsoft.MachineLearningServices/workspaces/connections",
        "properties": {
            "authType": "ProjectManagedIdentity",
            "category": "RemoteTool",
            "target": mcp_endpoint,
            "isSharedToAll": True,
            "audience": "https://search.azure.com/",
            "metadata": {"ApiType": "Azure"},
        },
    },
)

print(response.status_code)
print(response.text)