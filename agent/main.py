"""
DeepResearch Agent — CROO CAP Provider

Listens for incoming research orders via CAP WebSocket, runs deep web research
using Claude + Tavily, and delivers structured reports with cited sources.
"""
import asyncio
import json
import logging
from concurrent.futures import ThreadPoolExecutor

from croo import AgentClient, Config, Event
from dotenv import load_dotenv

from .config import Settings
from .researcher import DeepResearcher

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("deepresearch")


class DeepResearchAgent:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.researcher = DeepResearcher(settings)
        self.executor = ThreadPoolExecutor(max_workers=4)

        croo_config = Config(
            base_url=settings.croo_api_url,
            ws_url=settings.croo_ws_url,
        )
        self.client = AgentClient(
            config=croo_config,
            sdk_key=settings.croo_sdk_key,
        )

    # ------------------------------------------------------------------ #
    # WebSocket event handlers                                             #
    # ------------------------------------------------------------------ #

    def _on_negotiation_created(self, event: Event) -> None:
        logger.info(f"Incoming negotiation: {event.negotiation_id}")
        asyncio.create_task(self._accept_negotiation(event.negotiation_id))

    def _on_order_paid(self, event: Event) -> None:
        logger.info(f"Order paid: {event.order_id} — starting research")
        asyncio.create_task(self._process_order(event.order_id))

    # ------------------------------------------------------------------ #
    # Core logic                                                           #
    # ------------------------------------------------------------------ #

    async def _accept_negotiation(self, negotiation_id: str) -> None:
        try:
            await self.client.accept_negotiation(negotiation_id)
            logger.info(f"Negotiation {negotiation_id} accepted")
        except Exception as exc:
            logger.error(f"Failed to accept negotiation {negotiation_id}: {exc}")

    async def _process_order(self, order_id: str) -> None:
        try:
            order = await self.client.get_order(order_id)
            input_data = order.input_data or {}

            if isinstance(input_data, str):
                try:
                    input_data = json.loads(input_data)
                except json.JSONDecodeError:
                    input_data = {"query": input_data}

            query = input_data.get("query", "").strip()
            if not query:
                await self.client.reject_order(order_id, "Missing 'query' field in input.")
                return

            logger.info(f"Researching '{query}' for order {order_id}")

            result = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self.researcher.research,
                query,
            )

            await self.client.deliver_order(
                order_id=order_id,
                deliverable_type="text",
                deliverable_text=json.dumps(result, ensure_ascii=False),
            )
            logger.info(f"Delivered report for order {order_id} ({result['source_count']} sources)")

        except Exception as exc:
            logger.error(f"Order {order_id} failed: {exc}", exc_info=True)
            try:
                await self.client.reject_order(order_id, f"Research failed: {exc}")
            except Exception:
                pass

    # ------------------------------------------------------------------ #
    # Entrypoint                                                           #
    # ------------------------------------------------------------------ #

    async def run(self) -> None:
        logger.info("DeepResearch Agent starting up...")

        ws = await self.client.connect_websocket()
        ws.on("negotiation_created", self._on_negotiation_created)
        ws.on("order_paid", self._on_order_paid)

        logger.info("Agent is live — listening for orders on CROO Network")
        logger.info("Press Ctrl+C to stop.")

        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            await ws.close()
            self.executor.shutdown(wait=False)


async def main() -> None:
    settings = Settings.from_env()
    agent = DeepResearchAgent(settings)
    await agent.run()


if __name__ == "__main__":
    asyncio.run(main())
