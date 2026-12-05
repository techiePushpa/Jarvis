# Jarvis – Phase 1: Core AI Assistant

**Jarvis** is a **local-first, privacy-focused AI assistant** built with a modular, production-ready architecture. It combines conversational AI, intelligent tool calling, memory, and Retrieval-Augmented Generation (RAG) to create a capable personal assistant while keeping user data local whenever possible.

This repository contains **Phase 1**, which focuses on the core assistant. Advanced features like voice interaction, computer vision, and multi-agent orchestration are planned for future phases to ensure they are implemented thoroughly rather than as incomplete prototypes.

---

## ✨ Features

### 🧠 Intelligent Assistant

* FastAPI backend with Ollama or OpenAI-compatible LLMs
* Context-aware conversations with real tool-calling
* Automatic intent detection and tool routing

### 🛠 Built-in Tools

* System monitoring (CPU, RAM, processes)
* File search, read, rename, and move
* Notes, TODOs, and reminders
* Web search, weather, and Wikipedia

### 🔒 Safety

* Confirmation required for destructive actions (delete, restart, shutdown, shell commands)
* Tool validation, permission checks, and audit logging

### 🧠 Memory & RAG

* **Short-term memory:** SQLite conversation history
* **Long-term memory:** ChromaDB + Sentence Transformers
* Upload and query **PDF, DOCX, TXT, and Markdown** documents using RAG

### 💻 User Interface

* Streamlit chat interface
* Conversation history
* Document upload
* Confirmation dialogs for sensitive actions

### 🧪 Testing & Deployment

* Pytest-based test suite
* Docker support for one-command setup

---
## Key Features

- **AI-Powered Conversations:** Interact with an AI assistant using natural language.
- **Long-Term Memory:** Maintain useful conversational context.
- **Retrieval-Augmented Generation (RAG):** Retrieve relevant information from connected knowledge sources.
- **Tool Integration:** Extend assistant capabilities through external tools and APIs.
- **FastAPI Backend:** Provide structured API endpoints for assistant functionality.
- **Streamlit Interface:** Offer a simple and interactive user experience.

## Project Goals

The goal of Jarvis is to create a modular, extensible AI assistant that combines language models, memory, retrieval, and tool execution into one application.
## 🏗 Architecture


```text
Streamlit UI
      │
      ▼
 FastAPI Backend
      │
      ▼
 Orchestrator
(Context + Memory + RAG + Tool Loop)
      │
 ┌────┴────┐
 ▼         ▼
LLM      Tool Registry
 │           │
 ▼           ▼
Memory    System / File / Web Tools
(SQLite + ChromaDB)
```

---

## 🚀 Quick Start

```bash
cd jarvis
cp .env.example .env

# Local Ollama
ollama serve
ollama pull llama3.1

./run_dev.sh
```

Or run everything with Docker:

```bash
docker-compose up --build
```

Open the UI at:

```text
http://localhost:8501
```

---

## 💬 Example Commands

* "What's my CPU and memory usage?"
* "Create a note: Renew car insurance."
* "Search my Downloads folder for invoices."
* "What's the weather in Hyderabad?"
* Upload a PDF and ask, "Summarize this document."

---

## 🚧 Roadmap

Future phases will add:

* 🎤 **Voice Assistant** – Speech-to-Text, Text-to-Speech, wake word, and push-to-talk.
* 👁 **Vision AI** – OCR, image understanding, screenshot analysis, and multimodal reasoning.
* 🤖 **Multi-Agent System** – Planner, Memory, Vision, Tool, and Reasoning agents using LangGraph.
* 🖥 **Advanced Desktop Automation** – Volume, brightness, lock/sleep, and richer OS integration.
* 🌐 **Production Enhancements** – Streaming responses, authentication, monitoring, plugins, and packaged installers.

Jarvis is designed to evolve into a **fully featured, privacy-first AI assistant** with multimodal capabilities, long-term memory, intelligent automation, and a scalable agent-based architecture.
