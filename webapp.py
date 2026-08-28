import os
from flask import Flask, request, jsonify, render_template_string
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
MODEL_DEPLOYMENT = get_env("MODEL_DEPLOYMENT")

app = Flask(__name__)

# --- Set up the agent connection once, when the app starts ---
credential = DefaultAzureCredential()
project_client = AIProjectClient(
    endpoint=PROJECT_ENDPOINT,
    credential=credential,
    allow_preview=True,
)


def resolve_agent_name(client, agent_identifier):
    agents = client.agents.list()
    for agent in agents:
        if getattr(agent, "id", None) == agent_identifier or getattr(agent, "name", None) == agent_identifier:
            return agent.name

    available = []
    for agent in client.agents.list():
        agent_id = getattr(agent, "id", None)
        agent_name = getattr(agent, "name", None)
        available.append(f"{agent_name} (id={agent_id})")

    raise RuntimeError(
        f"Agent '{agent_identifier}' not found in the project. "
        f"Available agents: {', '.join(available)}"
    )


agent_name = resolve_agent_name(project_client, AGENT_IDENTIFIER)
openai_client = project_client.get_openai_client(agent_name=agent_name)

# --- Simple HTML page with a chat box (no separate template file needed) ---
INDEX_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Chat with {{ agent_name }}</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 40px auto; padding: 0 20px; }
        h2 { margin-bottom: 4px; }
        #chat { border: 1px solid #ccc; border-radius: 8px; padding: 16px; height: 400px;
                overflow-y: auto; margin-bottom: 16px; background: #fafafa; }
        .msg { margin: 8px 0; padding: 8px 12px; border-radius: 8px; max-width: 80%; }
        .user { background: #d1e7ff; margin-left: auto; text-align: right; }
        .bot { background: #eee; }
        form { display: flex; gap: 8px; }
        input[type=text] { flex: 1; padding: 10px; border-radius: 6px; border: 1px solid #ccc; }
        button { padding: 10px 18px; border: none; border-radius: 6px; background: #0078d4;
                 color: white; cursor: pointer; }
        button:disabled { background: #999; }
    </style>
</head>
<body>
    <h2>Chat with {{ agent_name }}</h2>
    <div id="chat"></div>
    <form id="chat-form">
        <input type="text" id="message" placeholder="Type your question..." autocomplete="off" required />
        <button type="submit" id="send-btn">Send</button>
    </form>

    <script>
        const chatDiv = document.getElementById('chat');
        const form = document.getElementById('chat-form');
        const input = document.getElementById('message');
        const sendBtn = document.getElementById('send-btn');

        function addMessage(text, sender) {
            const div = document.createElement('div');
            div.className = 'msg ' + sender;
            div.textContent = text;
            chatDiv.appendChild(div);
            chatDiv.scrollTop = chatDiv.scrollHeight;
        }

        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const message = input.value.trim();
            if (!message) return;

            addMessage(message, 'user');
            input.value = '';
            sendBtn.disabled = true;
            addMessage('...', 'bot');
            const thinkingEl = chatDiv.lastChild;

            try {
                const res = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message })
                });
                const data = await res.json();
                thinkingEl.textContent = data.reply || ('Error: ' + data.error);
            } catch (err) {
                thinkingEl.textContent = 'Error: ' + err.message;
            } finally {
                sendBtn.disabled = false;
                input.focus();
            }
        });
    </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(INDEX_HTML, agent_name=agent_name)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    try:
        response = openai_client.responses.create(
            model=MODEL_DEPLOYMENT,
            input=user_message,
            stream=False,
        )
        reply_text = response.output_text
        return jsonify({"reply": reply_text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    # For local testing only. Azure App Service uses gunicorn instead (see startup command).
    app.run(host="0.0.0.0", port=5000, debug=True)
