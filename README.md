# OpenClaw Starter

Production-ready template for building AI agent fleets with Claude. OpenClaw is an architecture pattern for deploying multiple AI agents that work together on complex tasks with human oversight and safety constraints.

## What is OpenClaw?

OpenClaw is a multi-agent AI operations framework that enables:

- **Fleet Management** — Multiple AI agents coordinating on tasks
- **Hard Constraints** — Safety rules that override AI judgment
- **Memory Persistence** — State survives across sessions
- **Human-in-the-Loop** — Critical decisions require approval
- **Automated Verification** — AI work is validated independently

### Use Cases

| Use Case | Description | Agents |
|----------|-------------|--------|
| **Business Automation** | Invoice processing, report generation, data entry | Document Agent, Data Agent, Export Agent |
| **Content Operations** | Research, writing, editing, publishing | Research Agent, Writer Agent, Editor Agent |
| **Customer Support** | Ticket triage, response drafting, escalation | Triage Agent, Response Agent, Escalation Agent |
| **Development Ops** | Code review, testing, deployment | Review Agent, Test Agent, Deploy Agent |
| **Data Pipeline** | Collection, cleaning, analysis, reporting | Collector Agent, Cleaner Agent, Analyst Agent |

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys:
# ANTHROPIC_API_KEY=your_key_here
```

### 3. Run Example Workflow

```bash
python examples/document_processor.py
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     OPENCLAW CONTROLLER                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Agent 1   │  │   Agent 2   │  │   Agent 3   │         │
│  │  (Research) │  │  (Process)  │  │  (Validate) │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
│         │                │                │                 │
│         └────────────────┼────────────────┘                 │
│                          │                                  │
│                  ┌───────▼───────┐                         │
│                  │  Task Queue   │                         │
│                  └───────┬───────┘                         │
│                          │                                  │
│         ┌────────────────┼────────────────┐                │
│         │                │                │                │
│  ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐        │
│  │   Memory    │  │ Constraints │  │  Watchdog   │        │
│  │   Store     │  │   Engine    │  │   Monitor   │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Agent Definition

```python
from openclaw import Agent, Constraint

class DocumentAgent(Agent):
    name = "document_processor"

    constraints = [
        Constraint("max_file_size", 10_000_000),  # 10MB
        Constraint("allowed_types", [".pdf", ".docx", ".txt"]),
        Constraint("require_approval", lambda doc: doc.size > 5_000_000),
    ]

    async def process(self, document):
        # Agent logic here
        return result
```

### 2. Workflow Orchestration

```python
from openclaw import Workflow, Pipeline

workflow = Workflow("invoice_processing")

workflow.add_stage("extract", DocumentAgent())
workflow.add_stage("validate", ValidationAgent())
workflow.add_stage("export", ExportAgent())

# Run with human approval gates
result = await workflow.run(
    input_data=invoices,
    approval_gates=["export"]  # Human must approve before export
)
```

### 3. Memory Persistence

```python
from openclaw import Memory

# State persists across sessions
memory = Memory("fleet_state.json")

memory.set("last_processed", document_id)
memory.set("total_count", memory.get("total_count", 0) + 1)

# Automatic save on context exit
```

### 4. Constraint Engine

```python
from openclaw import ConstraintEngine

engine = ConstraintEngine()

# Hard constraints that cannot be overridden
engine.add_hard_constraint(
    "no_production_deletes",
    lambda action: not (action.type == "delete" and action.env == "prod")
)

# Soft constraints that trigger warnings
engine.add_soft_constraint(
    "large_batch_warning",
    lambda batch: len(batch) < 1000,
    warning="Processing large batch, consider chunking"
)
```

## Project Structure

```
openclaw-starter/
├── README.md
├── requirements.txt
├── .env.example
├── openclaw/
│   ├── __init__.py
│   ├── agent.py          # Base agent class
│   ├── workflow.py       # Workflow orchestration
│   ├── memory.py         # State persistence
│   ├── constraints.py    # Safety constraint engine
│   └── watchdog.py       # Monitoring and alerts
├── examples/
│   ├── document_processor.py
│   ├── content_pipeline.py
│   └── support_triage.py
├── workflows/
│   └── invoice_workflow.yaml
└── docs/
    ├── SOW-template.md
    └── legal/
```

## Safety First

OpenClaw is designed with safety as a core principle:

1. **Hard Constraints** — Rules that cannot be overridden by any agent
2. **Approval Gates** — Human approval required for critical actions
3. **Watchdog Monitor** — Continuous monitoring with alerts
4. **Audit Trail** — Every action logged for review
5. **Rollback Support** — Undo capability for recoverable actions

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `ANTHROPIC_API_KEY` | Claude API key | Yes |
| `OPENCLAW_MEMORY_PATH` | State file location | No (default: ./state/) |
| `OPENCLAW_LOG_LEVEL` | Logging verbosity | No (default: INFO) |
| `TELEGRAM_BOT_TOKEN` | Alert notifications | No |
| `SLACK_WEBHOOK_URL` | Alert notifications | No |

### Workflow YAML

```yaml
name: invoice_processing
version: 1.0

agents:
  - name: extractor
    type: DocumentAgent
    config:
      model: claude-sonnet-4-20250514
      max_tokens: 4096

  - name: validator
    type: ValidationAgent
    constraints:
      - require_amount
      - require_vendor

stages:
  - name: extract
    agent: extractor

  - name: validate
    agent: validator
    approval_required: false

  - name: export
    agent: exporter
    approval_required: true
```

## Pricing

| Package | Price | What's Included |
|---------|-------|-----------------|
| **Starter** | $200 | 2 agents, 1 workflow, basic constraints, 30-day support |
| **Standard** | $400 | 5 agents, 3 workflows, full constraint engine, Slack alerts, 60-day support |
| **Enterprise** | $800+ | Unlimited agents, custom workflows, priority support, on-call setup |

See [docs/SOW-template.md](docs/SOW-template.md) for detailed scope of work.

## License

MIT License — use freely, attribution appreciated.

## Author

Built by [Petr](https://github.com/JustDreameritis) — [Hire me on Upwork](https://www.upwork.com/freelancers/~0148cfddf4cbd7fe0c)
