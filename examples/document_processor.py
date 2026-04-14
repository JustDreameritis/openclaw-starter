"""Example: Document processing workflow with multiple agents."""

import asyncio
import os
from typing import Any

from openclaw import Agent, AgentConfig, Workflow, Constraint, Memory


class DocumentExtractor(Agent):
    """Agent that extracts structured data from documents."""

    name = "document_extractor"

    constraints = [
        Constraint("max_size", lambda doc: len(doc.get("content", "")) < 100000),
        Constraint("has_content", lambda doc: bool(doc.get("content"))),
    ]

    def __init__(self):
        config = AgentConfig(
            name=self.name,
            system_prompt="""You are a document extraction specialist.
            Extract key information from documents into structured JSON.
            Always return valid JSON with keys: title, date, amount, vendor, items.""",
        )
        super().__init__(config)

    async def process(self, document: dict) -> dict:
        prompt = f"""Extract structured data from this document:

{document.get('content', '')}

Return JSON with: title, date, amount, vendor, line_items"""

        response = await self.think(prompt)

        # Parse response (in production, add proper JSON parsing)
        return {
            "original": document,
            "extracted": response,
            "agent": self.name,
        }


class DataValidator(Agent):
    """Agent that validates extracted data."""

    name = "data_validator"

    constraints = [
        Constraint("has_extracted", lambda data: "extracted" in data),
    ]

    def __init__(self):
        config = AgentConfig(
            name=self.name,
            system_prompt="""You are a data validation specialist.
            Check extracted data for completeness and accuracy.
            Flag any issues or missing required fields.""",
        )
        super().__init__(config)

    async def process(self, data: dict) -> dict:
        prompt = f"""Validate this extracted data:

{data.get('extracted', '')}

Check for:
1. Required fields present (date, amount, vendor)
2. Valid date format
3. Numeric amount
4. Reasonable values

Return: {{"valid": true/false, "issues": [], "confidence": 0-100}}"""

        response = await self.think(prompt)

        return {
            **data,
            "validation": response,
            "agent": self.name,
        }


class DataExporter(Agent):
    """Agent that exports validated data."""

    name = "data_exporter"

    def __init__(self):
        config = AgentConfig(
            name=self.name,
            system_prompt="You format data for export to various systems.",
        )
        super().__init__(config)

    async def process(self, data: dict) -> dict:
        # In production, this would write to a database or API
        return {
            **data,
            "exported": True,
            "export_format": "json",
            "agent": self.name,
        }


async def main():
    # Initialize memory
    memory = Memory("state/document_processor.json")

    # Create workflow
    workflow = Workflow("document_processing")

    # Add stages
    workflow.add_stage("extract", DocumentExtractor())
    workflow.add_stage("validate", DataValidator())
    workflow.add_stage(
        "export",
        DataExporter(),
        approval_required=True,  # Human must approve before export
    )

    # Sample document
    sample_doc = {
        "filename": "invoice_001.pdf",
        "content": """
        INVOICE #12345
        Date: 2024-03-15

        From: Acme Corp
        To: Client Inc

        Items:
        - Widget A x 10 @ $5.00 = $50.00
        - Widget B x 5 @ $10.00 = $50.00

        Subtotal: $100.00
        Tax: $10.00
        Total: $110.00
        """,
    }

    # Run workflow
    print("Starting document processing workflow...")
    print(f"Processing: {sample_doc['filename']}")
    print("-" * 50)

    results = await workflow.run(
        input_data=sample_doc,
        approval_gates=["export"],
    )

    # Display results
    print("\nWorkflow Results:")
    print("-" * 50)
    for result in results:
        status = "✓" if result.success else "✗"
        print(f"{status} {result.agent_name}: {result.duration_ms}ms")
        if result.error:
            print(f"  Error: {result.error}")

    # Update memory
    memory.increment("documents_processed")
    memory.append("processed_files", sample_doc["filename"])

    print(f"\nTotal documents processed: {memory.get('documents_processed')}")


if __name__ == "__main__":
    asyncio.run(main())
