# Foundry Chat App

A minimal Python terminal chat app that connects to your existing Microsoft
Foundry agent — the one you already built in the portal, with your
knowledge base (`ks-file-279`) attached. It doesn't re-implement retrieval;
it just talks to the agent, which already knows to pull only from your
uploaded documents.

## Setup (in VS Code)

1. **Open this folder in VS Code.**

2. **Create a virtual environment** (Terminal in VS Code):
   ```bash
   python -m venv venv
   ```
   Activate it:
   - Windows: `venv\Scripts\activate`
   - Mac/Linux: `source venv/bin/activate`

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install the Azure CLI** if you don't have it, then log in:
   ```bash
   az login
   ```
   Make sure you select the same subscription your Foundry project is in.

5. **Get your project endpoint and agent ID:**
   - In the Foundry portal, open your project → **Overview** → copy the
     **Project endpoint**
   - Go to **Agents** → open `AI102` → **Details** tab → copy the **Agent ID**
     (not the display name)

6. **Set up your `.env` file:**
   ```bash
   cp .env.example .env
   ```
   Paste in your project endpoint and agent ID.

7. **Run it:**
   ```bash
   python chat_app.py
   ```

## Keeping answers restricted to your dataset

Your agent's **Instructions** field (in the Foundry portal, on the agent's
config page) controls this — it's not something this script controls.
To make sure it only answers from your knowledge base instead of general
knowledge, update the Instructions field in the portal to something like:

```
You are an assistant that answers questions using only the connected
knowledge base. If the answer is not found in the knowledge base, say
"I don't have that information in my dataset" instead of guessing or
using general knowledge.
```

Save the agent after editing this, then re-test — this is what stops it
from giving generic answers like the return-policy example earlier.

## Troubleshooting

- **`DefaultAzureCredential` errors** — re-run `az login`, and confirm
  `az account show` displays the right subscription.
- **404 / agent not found** — double check you used the Agent ID (a long
  ID string), not the display name "AI102".
- **Permission errors calling the agent** — your Azure identity needs the
  **Azure AI User** role (or higher) on the Foundry project. Check this
  under the project's **Access control (IAM)** in the Azure Portal.
- **Empty / generic responses** — this usually means the knowledge base
  tool isn't actually attached to the agent, or the Instructions field
  isn't restricting it to dataset-only answers. Check both in the portal.
