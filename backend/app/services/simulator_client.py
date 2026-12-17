import httpx
from app.core.config import settings


ALERT_ENDPOINT = "/api/v1/ops/scenarios/active"


async def fetch_active_scenarios() -> list[dict]:
    """Fetch currently active scenarios from the external simulator."""

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            f"{settings.simulator_url}{ALERT_ENDPOINT}"
        )
        response.raise_for_status()

        data = response.json()
        return data.get("active_scenarios", [])
