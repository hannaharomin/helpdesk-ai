# HelpDesk AI - IT Support Chatbot
A local, AI-powered IT support chatbot built with Python, PySide6, and Ollama.

## Requirements
- Python 3.10+
- PySide6
- Ollama with llama3.2 model
- requests library

## Setup

### 1. Install Python dependencies
```bash
pip install PySide6 requests
```

### 2. Install and run Ollama
- Download from https://ollama.com
- Pull the model:
```bash
ollama pull llama3.2
```
- Start Ollama (if not already running):
```bash
ollama serve
```

### 3. Run the chatbot
```bash
python main.py
```

## Features
- 💬 Real-time AI streaming responses
- 🔑 Password and account support
- 💻 Hardware troubleshooting
- 🛠️ Software and app issues
- 🌐 Network and connectivity help
- 📧 Email and storage support
- ⚠️ Critical issue escalation detection
- 🔄 New Chat / reset button
- 🔒 100% local, no data leaves your computer

## Project Structure
```
helpdesk-ai/
├── main.py          # App entry point
├── chatbot.py       # AI logic and Ollama integration
├── ui.py            # PySide6 chat interface
└── knowledge.json   # IT support knowledge base
```
