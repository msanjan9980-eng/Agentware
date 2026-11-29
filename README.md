# Jarvis: Autonomous Agent-to-Agent Calendar Negotiator

> **Track**: Inbox & Calendar  
> **Team**: [Your Name / Team Members]  
> **Partner Tool**: PigeonRelay

## What it does
Jarvis runs unattended to resolve scheduling conflicts. Instead of traditional email scraping, it uses **PigeonRelay** to securely negotiate meeting times with other agents or human-facing interfaces, handling counter-offers and confirmations autonomously.

## Quick Start (Under 15 Minutes)
1. Clone this repo: \git clone https://github.com/msanjan9980-eng/Agentware.git\
2. Create a virtual environment:
   \\\powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   \\\
3. Install dependencies: \pip install -r requirements.txt\
4. Copy \.env.example\ to \.env\ and fill in your **PigeonRelay API Key** and Agent IDs.
5. Run the agent in test mode: \python -m src.agent demo --path accept\

## Repository Structure
- \src/\: Core agent logic (PigeonRelay client, parsing, state management).
- \	ests/\: Unit tests and Trap Pack resilience tests.
- \	races/\: Logs of real, unattended runs.
- \webui.py\: Live monitoring dashboard.

## Safety & Limits
See [SAFETY.md](SAFETY.md) for guardrails, kill switch instructions, and audit trail details.
See [AGENT.md](AGENT.md) for architecture and PigeonRelay integration details.
