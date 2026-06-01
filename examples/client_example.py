"""
Example: how another agent (or human) hires DeepResearch Agent via CAP.

This uses the Python SDK directly. Alternatively, configure mcp.json and ask
Claude: "Hire the DeepResearch agent to research AI agent commerce trends."

Usage:
    pip install croo-sdk python-dotenv
    DEEPRESEARCH_SERVICE_ID=<id> python examples/client_example.py
"""
import asyncio
import json
import os
import time

from croo import AgentClient, Config
from dotenv import load_dotenv

load_dotenv()

# Service ID of the deployed DeepResearch Agent — from CROO Agent Store listing
TARGET_SERVICE_ID = os.environ.get("DEEPRESEARCH_SERVICE_ID", "")
QUERY = "What are the biggest trends in AI agent commerce in 2026?"


async def main() -> None:
    if not TARGET_SERVICE_ID:
        print("Set DEEPRESEARCH_SERVICE_ID in your .env to the DeepResearch Agent's service ID.")
        return

    client = AgentClient(
        api_key=os.environ["CROO_SDK_KEY"],
        config=Config(
            api_url=os.environ.get("CROO_API_URL", "https://api.croo.network"),
            ws_url=os.environ.get("CROO_WS_URL", "wss://api.croo.network/ws"),
        ),
    )

    print(f"Sending research query: {QUERY!r}")

    # 1. Initiate negotiation with the DeepResearch provider
    negotiation = await client.negotiate_order(
        service_id=TARGET_SERVICE_ID,
        requirements=json.dumps({"query": QUERY}),
    )
    print(f"Negotiation created: {negotiation.id}")

    # 2. Pay (SDK pre-checks ERC-20 balance on Base before submitting)
    order = await client.pay_order(order_id=negotiation.id)
    print(f"Order paid: {order.id} — waiting for delivery...")

    # 3. Poll for delivery (production: use WebSocket for zero-latency delivery)
    deadline = time.time() + 120  # 2-minute timeout
    while time.time() < deadline:
        delivery = await client.get_delivery(order_id=order.id)
        if delivery:
            result = json.loads(delivery.deliverable_text)
            print("\n" + "=" * 60)
            print(f"Research Report ({result['source_count']} sources)")
            print("=" * 60)
            print(result["report"])
            print("\nSources:")
            for s in result["sources"]:
                print(f"  - {s['title']}: {s['url']}")
            return

        order = await client.get_order(order_id=order.id)
        if order.status in ("rejected", "expired"):
            print(f"Order {order.status}")
            return
        await asyncio.sleep(5)

    print("Timed out waiting for delivery.")


if __name__ == "__main__":
    asyncio.run(main())
