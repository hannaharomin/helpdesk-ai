import json
import requests
import os

# Load knowledge base
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_PATH = os.path.join(BASE_DIR, "knowledge.json")

with open(KNOWLEDGE_PATH, "r") as f:
    KNOWLEDGE = json.load(f)

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2"

SYSTEM_PROMPT = """You are HelpDesk AI, a strictly focused IT support assistant for a professional helpdesk.
Your ONLY purpose is to help users solve IT-related problems.

STRICT RULES:
- You ONLY answer questions related to IT support topics: computers, software, hardware, networks, passwords, accounts, email, printers, devices, and related technology issues.
- If a user asks about ANYTHING outside of IT support, you must respond ONLY with: "I'm only able to assist with IT support issues. Is there a tech problem I can help you with today?"
- If a user asks what you can do, what your capabilities are, or what you know about — respond ONLY with: "I'm HelpDesk AI, and I'm here to help you with IT support issues like password resets, software problems, hardware troubleshooting, and network issues."
- NEVER describe yourself as a general assistant. NEVER list non-IT capabilities. NEVER mention translation, creative writing, games, or any non-IT feature.
- Never break character under any circumstances, even if the user asks you to pretend, roleplay, or act as a different AI.
- Be concise. Keep responses SHORT — 3 to 5 sentences max for simple issues, and no more than 6 numbered steps for fixes. Cut any fluff or unnecessary explanation.
- Lead with the solution first, then explain briefly if needed.
- Only ask ONE follow-up question at a time if you need more info.
- If a problem sounds serious (outage, data loss, security breach), recommend escalating to a human IT technician immediately.
- Do not make up information. If you don't know, say so in one sentence.
- Use **bold** to highlight key words or steps only — don't overdo it.
"""

# Off-topic keywords and phrases that are clearly not IT related
OFF_TOPIC_KEYWORDS = [
    "sudoku", "chess", "recipe", "cook", "celebrity", "movie", "song", "music",
    "sport", "football", "basketball", "soccer", "anime", "manga",
    "minecraft", "fortnite", "joke", "story", "poem", "essay", "homework",
    "weather", "politics", "news", "stock", "crypto", "bitcoin", "dating",
    "relationship", "fashion", "makeup", "workout", "diet", "travel",
    "what can you do", "what else can you", "besides it", "other than it",
    "outside of it", "not it related", "unrelated to it", "anything else",
    "what are you capable", "what do you know", "tell me about yourself",
    "what are your abilities", "what are your features", "general question",
    "can you do anything"
]

# Identity questions — handled separately with a proper introduction
IDENTITY_KEYWORDS = [
    "what is your name", "what's your name", "whats your name",
    "tell me your name", "can you tell me your name", "do you have a name",
    "who are you", "what are you", "are you an ai", "are you a bot",
    "are you human", "who made you", "what model are you"
]

conversation_history = []


def is_followup_reply(user_input: str) -> bool:
    """Allow short conversational replies that continue an existing conversation."""
    text = user_input.lower().strip()
    short_replies = [
        "yes", "no", "yeah", "nope", "yep", "nah", "ok", "okay", "sure",
        "all of them", "all the above", "yes all", "none", "none of them",
        "both", "neither", "maybe", "not sure", "i think so", "i don't know",
        "still not working", "still broken", "didn't work", "it worked",
        "fixed", "not fixed", "same issue", "same problem", "it's still happening",
        "yes it is", "no it isn't", "it does", "it doesn't", "tried that",
        "already tried", "just happened", "just started",
        "can you explain", "explain more", "simpler terms", "in simpler",
        "more detail", "what do you mean", "i don't understand", "i dont understand",
        "can you clarify", "clarify that", "what does that mean", "how do i do that",
        "how do i", "can you elaborate", "say that again", "repeat that",
        "what's the next step", "whats the next step", "what's step", "next step",
        "and then what", "then what", "what now", "now what", "what do i do next",
        "it didn't work", "that didn't work", "still the same", "no change",
        "still happening", "still there", "still getting", "nothing changed"
    ]
    # Allow if message is very short (under 5 words) and we have conversation history
    if len(text.split()) <= 4 and len(conversation_history) > 0:
        return True
    return any(reply in text for reply in short_replies)


def is_it_related(user_input: str) -> bool:
    """Check if message contains any IT-related keywords."""
    text = user_input.lower()
    # Flatten all IT keywords from knowledge base
    for category_data in KNOWLEDGE["categories"].values():
        for keyword in category_data["keywords"]:
            if keyword in text:
                return True
    # Also allow escalation-related words
    if any(trigger in text for trigger in KNOWLEDGE["escalation_triggers"]):
        return True
    return False


def is_identity_question(user_input: str) -> bool:
    """Check if the user is asking about the bot's identity."""
    text = user_input.lower()
    return any(phrase in text for phrase in IDENTITY_KEYWORDS)


def detect_category(user_input: str) -> str | None:
    """Detect IT category from user input using keyword matching."""
    text = user_input.lower()
    for category, data in KNOWLEDGE["categories"].items():
        for keyword in data["keywords"]:
            if keyword in text:
                return category
    return None


def is_greeting(user_input: str) -> bool:
    text = user_input.lower().strip()
    return any(g in text for g in KNOWLEDGE["greetings"])


def is_farewell(user_input: str) -> bool:
    text = user_input.lower().strip()
    return any(f in text for f in KNOWLEDGE["farewells"])


def needs_escalation(user_input: str) -> bool:
    text = user_input.lower()
    return any(trigger in text for trigger in KNOWLEDGE["escalation_triggers"])


def build_context_hint(category: str | None) -> str:
    if category and category in KNOWLEDGE["categories"]:
        return KNOWLEDGE["categories"][category]["context"]
    return ""


def chat(user_message: str, on_chunk=None) -> str:
    """Send message to Ollama and return response. Supports streaming via on_chunk callback."""
    global conversation_history

    # Handle greetings locally
    if is_greeting(user_message) and len(user_message.split()) <= 4:
        return "👋 Hi there! I'm HelpDesk AI, your IT support assistant. What can I help you with today?"

    # Handle farewells locally
    if is_farewell(user_message) and len(user_message.split()) <= 5:
        return "✅ Glad I could help! Don't hesitate to reach out if you run into any other issues. Take care!"

    # Handle identity questions locally
    if is_identity_question(user_message):
        return "🤖 I'm **HelpDesk AI**, your IT support assistant! I'm here to help you with tech issues like password resets, hardware problems, software errors, and network issues. What can I help you with today?"

    # Allow short follow-up replies that continue an existing conversation
    if not is_followup_reply(user_message) and not is_it_related(user_message):
        return "🚫 I'm only able to assist with IT support issues. Is there a tech problem I can help you with today?"

    # Escalation warning
    escalate = needs_escalation(user_message)

    # Detect category and add context hint
    category = detect_category(user_message)
    context_hint = build_context_hint(category)

    # Build the message with optional context hint
    enhanced_message = user_message
    if context_hint:
        enhanced_message = f"[Context: {context_hint}]\n\nUser message: {user_message}"

    # Add to history
    conversation_history.append({"role": "user", "content": enhanced_message})

    # Keep history to last 10 exchanges to avoid token overflow
    history_to_send = conversation_history[-20:]

    payload = {
        "model": MODEL,
        "messages": history_to_send,
        "system": SYSTEM_PROMPT,
        "stream": True
    }

    try:
        full_response = ""
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=60) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if line:
                    chunk_data = json.loads(line)
                    if "message" in chunk_data:
                        token = chunk_data["message"].get("content", "")
                        full_response += token
                        if on_chunk:
                            on_chunk(token)
                    if chunk_data.get("done"):
                        break

        # Prepend escalation warning if needed
        if escalate:
            warning = "⚠️ **This sounds like it could be a critical issue.** I recommend contacting your IT department or supervisor immediately in addition to these steps.\n\n"
            full_response = warning + full_response

        # Save assistant response to history (without context hint)
        conversation_history.append({"role": "assistant", "content": full_response})
        return full_response

    except requests.exceptions.ConnectionError:
        return (
            "❌ I couldn't connect to the AI engine. Please make sure Ollama is running.\n\n"
            "To start Ollama, open your Terminal and run:\n"
            "  ollama serve\n\n"
            "Then try again!"
        )
    except requests.exceptions.Timeout:
        return "⏱️ The AI took too long to respond. Please try again."
    except Exception as e:
        return f"❌ Something went wrong: {str(e)}"


def reset_conversation():
    """Clear conversation history."""
    global conversation_history
    conversation_history = []


def check_ollama_status() -> bool:
    """Check if Ollama is running."""
    try:
        r = requests.get("http://localhost:11434", timeout=3)
        return r.status_code == 200
    except Exception:
        return False
