# Travel & Tourism Customer Support Multi-Agent System

## 1. Project Overview

We are building an AI-powered customer support application for the travel and tourism industry using LangGraph, FastAPI, Anthropic Claude, Ateve Web Search, NVIDIA NeMo Guardrails and Pinecone.

The system helps travellers access current travel information, receive personalized assistance, resolve booking-related queries and request sensitive operations through human approval.

## 2. Problem Statement

- Traditional chatbots may provide outdated travel information.
- LLMs alone cannot reliably access current visa rules, flight disruptions or travel advisories.
- Customer support teams spend time answering repetitive questions.
- Chatbots may forget previous conversations.
- Sensitive operations such as cancellations and refunds require human oversight.
- Sending entire web pages to an LLM can increase token consumption.

## 3. Key Features

| Feature | Purpose |
|---|---|
| Multi-agent system | Route requests to specialized agents |
| Anthropic Claude | Reason about requests and generate responses |
| Ateve Web Search | Retrieve current travel information |
| Pinecone memory | Retrieve relevant conversation history |
| NeMo Guardrails | Validate inputs and generated outputs |
| Human-in-the-Loop (HITL) | Require approval for sensitive operations |
| Highlights | Reduce unnecessary LLM input |
| Source citations | Provide verifiable source links |

## 4. System Architecture

![Travel and Tourism Customer Support multi-agent architecture](Travel-Support-AI-Architecture.svg)

```mermaid
flowchart TD
    U[Customer Chat Interface] --> F[FastAPI Backend]
    F --> G[NeMo Input Guardrails]
    G -->|Unsafe| X[Blocked Response]
    G -->|Safe| M[Retrieve Conversation Memory]
    M <--> P[(Pinecone - OpenAI embeddings)]
    M --> S[LangGraph Supervisor Agent - Claude Haiku 5.5]
    S --> A[Support Agent]
    S --> B[Booking Agent]
    S --> R[Research Agent]
    S --> H[Approval Node]
    R --> W[Ateve Web Search]
    W --> E[Highlights and Sources]
    E --> L[Response Agent - Claude Sonnet 5.5]
    A --> L
    B --> L
    H --> D{Human Approval}
    D -->|Approve| C[Approval Confirmation]
    D -->|Reject| J[Request Declined]
    L --> O[NeMo Output Guardrails]
    O -->|Safe| V[Save Conversation]
    O -->|Unsafe| X
    C --> V
    J --> V
    V --> P
    V --> Z[Final Response]
    Z --> U
    X --> U
```

The supervisor determines which agent should handle each request. General questions go to the Support Agent, booking guidance to the Booking Agent, current information to the Research Agent, and sensitive actions to the Approval Node. Generated responses undergo output safety checks; predefined approval confirmations follow a separate path.

### Models

| Role | Model | Used for |
|---|---|---|
| Main LLM | Anthropic Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Response Agent: writes the final answer |
| Fast LLM | Anthropic Claude Haiku 5.5 (`claude-haiku-5-5`) | Supervisor routing and NeMo safety checks, which run on every message |
| Embeddings | OpenAI `text-embedding-3-small` | Pinecone conversation memory; Anthropic has no embeddings API |

Each role's model is set by its own variable in `.env` (`ANTHROPIC_MODEL_MAIN`, `ANTHROPIC_MODEL_FAST`, `ANTHROPIC_MODEL_DEEP`). `ANTHROPIC_MODELS` is an optional allow-list of approved models.
Sources for model IDs and prices:

- [Claude models overview](https://platform.claude.com/docs/en/about-claude/models/overview): the official list of models and headline prices.
- [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing): the source of truth for cost per million tokens, including cache, batch and long-prompt rates.
- [LangChain `ChatAnthropic`](https://docs.langchain.com/oss/python/integrations/chat/anthropic): the integration this project uses. It passes the `model` string to the Anthropic API and points to the overview page above for supported names.
- `anthropic.Anthropic().models.list()` returns the IDs your own API key can call.

Per-file specifications are in [specs/](specs/README.md).

## 5. Why Ateve Web Search?
https://ateve.ai/

## What is Ateve?
Ateve is a search platform built for AI agents. It gives an agent a way
to find relevant information from the live web and bring that
information into its response.

An LLM is the agent's reasoning engine, but its built-in knowledge may
be outdated. Ateve helps the agent look up current external information
when needed.

In simple terms: Ateve gives AI agents a window into what's
happening on the web right now.

Travel information changes frequently. Ateve provides web search and extracted evidence for AI applications, allowing the Research Agent to retrieve current information and pass relevant Highlights and source URLs to the LLM.

| Traditional link-based search workflow | Ateve Web Search workflow |
|---|---|
| Links and short snippets | Structured evidence and Highlights |
| May require additional scraping | Extracted content available for processing |
| Full pages may consume more tokens | Focused passages can reduce input tokens |
| Additional source processing may be needed | Source metadata supports citations |

**Key advantages:** freshness, relevance, focused evidence, potential token savings and verifiable sources. The application optionally compares actual LLM input token usage for full text versus Highlights.
