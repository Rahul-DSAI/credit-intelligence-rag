# Credit Intelligence RAG Assistant

![Credit Intelligence RAG Assistant project banner](assets/project-banner.png)


A retrieval-augmented conversational AI application for credit-related questions. The implementation combines LangChain and LangGraph orchestration with vector retrieval, a Neo4j knowledge graph workflow, and MongoDB-backed conversation history.

> **Portfolio note:** This repository contains the application code and selected documentation assets. Original source documents, database dumps, environment files, and exploratory notebooks were intentionally excluded. Configure your own services and provide data you are authorized to use.

## Capabilities represented in the source

- **Query routing:** routes personal-credit, general-credit, chat-history, bot-specific, and non-credit queries through different processing paths.
- **RAG retrieval:** retrieves relevant context from a vector database for general credit questions.
- **Knowledge-graph QA:** builds/queries credit-related graph context through Neo4j and Cypher.
- **Conversation history:** stores chat messages and session metadata using MongoDB.
- **Workflow orchestration:** uses LangGraph to coordinate query processing and response generation.
- **API layer:** exposes chat and chat-history functionality through a Flask application.

## Architecture

```mermaid
flowchart TD
    A[User query] --> B[Flask API]
    B --> C[LangGraph workflow]
    C --> D{Query router}
    D -->|General credit| E[Vector retrieval]
    D -->|Personal credit| F[Array API / Neo4j KG]
    D -->|History reference| G[Chat history context]
    D -->|Other query| H[Direct LLM path]
    E --> I[Response generation]
    F --> I
    G --> I
    H --> I
    I --> J[MongoDB conversation history]
    I --> K[API response]
```

## Repository layout

```text
.
├── app/
│   ├── controller/       # Chat API controller
│   ├── llm/              # Routing, retrieval, prompts and graph workflow
│   ├── models/           # Chat-history and knowledge-graph support
│   └── routes/           # Flask routes
├── config.yaml
├── docker-compose.yml
├── Dockerfile
├── docs/                 # Selected workflow diagrams
├── requirements.txt
└── README.md
```

## Technology

- Python
- Flask
- LangChain and LangGraph
- ChromaDB
- Neo4j
- MongoDB / PyMongo
- OpenAI API

The dependency versions are retained from the supplied project requirements file.

## Setup

### 1. Clone and create an environment

```bash
git clone https://github.com/<your-username>/credit-intelligence-rag-rag.git
cd credit-intelligence-rag-rag

python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a local `.env` file based on `.env.example` and supply your own credentials. Never commit `.env`.

Required integrations may include:
- OpenAI API key
- MongoDB connection details
- Neo4j URI and credentials
- Array API credentials and endpoint
- Application/Docker configuration values

### 3. Configure supporting services

Review `config.yaml` and `docker-compose.yml`. Start and configure the required MongoDB, Neo4j, and vector-store services according to your environment.

### 4. Run

The Flask entry point is `app/main.py`. Check the configuration and service dependencies before launching:

```bash
python -m app.main
```

The exact runtime command and required environment variables may need adjustment for your deployment environment.

## API workflow

The original project documentation identifies two principal operations:
- `askCreditAssistant` — accepts a user query and session/user context.
- `getChatHistory` — retrieves prior conversation messages.

Inspect `app/routes/` and `app/controller/` for the implemented request schemas and route registration.

## Security and data handling

- Keep API keys and database credentials in environment variables.
- Do not upload credit reports, personal financial information, customer records, or private training documents.
- Use synthetic or properly licensed data for demonstrations.
- Apply authentication, authorization, rate limiting, and data-retention controls before exposing an instance publicly.

## Limitations

This repository is a cleaned portfolio snapshot, not a verified production deployment. External services, credentials, data sources, and runtime configuration must be supplied independently. No claim is made that the application can run without those integrations.

## License

Add a license only after confirming that you have the right to publish the source code and included assets.
