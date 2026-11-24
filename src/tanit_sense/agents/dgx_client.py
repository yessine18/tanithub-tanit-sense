"""Resilient HTTP client to NVIDIA DGX Spark vLLM node over WireGuard VPN (INV-07)."""

from __future__ import annotations

import ipaddress
import logging
from urllib.parse import urlparse

import httpx

from tanit_sense.agents.prompt_templates import (
    NarrativeOutput,
    build_deterministic_template_narrative,
    build_reasoning_messages,
    narrative_uses_only_verified_numbers,
)
from tanit_sense.core.config import settings
from tanit_sense.core.exceptions import UpstreamSourcingException

logger = logging.getLogger(__name__)


def validate_dgx_endpoint_url(url: str) -> str:
    """Restrict DGX LLM target strictly to WireGuard VPN subnet (10.100.0.0/24) or loopback."""
    parsed = urlparse(url.strip())
    host = parsed.hostname or ""
    if parsed.scheme not in {"http", "https"} or not host:
        raise UpstreamSourcingException(f"Invalid DGX endpoint URL: {url!r}")
    if host == "localhost":
        return url.rstrip("/")
    try:
        ip_obj = ipaddress.ip_address(host)
        vpn_net = ipaddress.ip_network("10.100.0.0/24")
        loopback = ipaddress.ip_network("127.0.0.0/8")
        if ip_obj in vpn_net or ip_obj in loopback:
            return url.rstrip("/")
    except ValueError:
        pass
    raise UpstreamSourcingException(
        f"Blocked DGX endpoint outside WireGuard VPN 10.100.0.0/24: {url!r}"
    )


class DGXInferenceClient:
    """Calls DGX Spark vLLM for grounded narrative text, always falling back deterministically."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        model_name: str | None = None,
        timeout_ms: int | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        raw_url = base_url or settings.DGX_SPARK_VLLM_URL
        self._base_url = validate_dgx_endpoint_url(raw_url)
        self._model_name = model_name or settings.DGX_MODEL_NAME
        self._timeout_sec = (timeout_ms or settings.DGX_SPARK_TIMEOUT_MS) / 1000.0
        self._http_client = http_client

    async def generate_narrative(
        self,
        facts: dict[str, object],
    ) -> tuple[NarrativeOutput, bool]:
        """Request explanation JSON from DGX vLLM; return (NarrativeOutput, used_llm)."""
        messages = build_reasoning_messages(facts)
        payload = {
            "model": self._model_name,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 300,
        }
        try:
            if self._http_client is not None:
                resp = await self._http_client.post(
                    f"{self._base_url}/chat/completions",
                    json=payload,
                    timeout=self._timeout_sec,
                )
            else:
                async with httpx.AsyncClient(timeout=self._timeout_sec) as client:
                    resp = await client.post(
                        f"{self._base_url}/chat/completions",
                        json=payload,
                    )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            narrative = NarrativeOutput.model_validate_json(content)
            if not narrative_uses_only_verified_numbers(narrative, facts):
                raise ValueError("DGX narrative introduced an unverified numerical value")
            return narrative, True
        except Exception as exc:
            logger.warning("DGX Spark inference fallback triggered (%s)", exc)
            return build_deterministic_template_narrative(facts), False
