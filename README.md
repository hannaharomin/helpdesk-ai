# HelpDesk AI - IT Support Chatbot

Built an AI-powered IT support chatbot using Python, PySide6, and LLaMA 3.2 via Ollama. Runs completely offline with no internet required. Covers password resets, hardware, software, and network issues with smart filters to keep conversations on topic.

---

## Requirements

- Python 3.10+
- PySide6
- Ollama with LLaMA 3.2 model
- requests library

---

## What It Does

- 💬 Real-time AI streaming responses through a clean chat interface
- 🔑 Password and account support
- 💻 Hardware troubleshooting
- 🛠️ Software and app issues
- 🌐 Network and connectivity help
- 📧 Email and storage support
- ⚠️ Critical issue escalation detection
- 🔄 New Chat / reset button
- 🔒 100% local, no data leaves your computer

---

## Setup

### Step 1 — Install Python dependencies

```bash
pip install PySide6 requests
```

### Step 2 — Install and run Ollama

- Download from https://ollama.com
- Pull the model:

```bash
ollama pull llama3.2
```

- Start Ollama (if not already running):

```bash
ollama serve
```

### Step 3 — Run the chatbot

```bash
python main.py
```

---

## Files

| File | What it does |
|---|---|
| `main.py` | App entry point |
| `chatbot.py` | AI logic and Ollama integration |
| `ui.py` | PySide6 chat interface |
| `knowledge.json` | IT support knowledge base |

---

## Author

Hannah Aromin
[GitHub](https://github.com/hannaharomin) · [LinkedIn](https://linkedin.com/in/hannah-aromin)
