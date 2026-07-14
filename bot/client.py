"""This file strictly handles HTTP requests, auth, retry logic, rate-limit tracking. 
This file does not care if you are buying Bitcoin or Ethereum; 
it only cares about successfully delivering a payload."""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import httpx

log = logging.getLogger("trading_bot")

MAX_RETRIES = 3
BACKOFF_BASE = 0.5  # seconds


class BinanceAPIError(Exception):
    def __init__(self, code: int, msg: str):
        self.code, self.msg = code, msg
        super().__init__(f"[{code}] {msg}")


class BinanceClient:
    """Async Binance Futures testnet client with HMAC-SHA256 signing."""

    def __init__(self, api_key: str, api_secret: str, base_url: str):
        self._key = api_key
        self._secret = api_secret.encode()
        self._base = base_url.rstrip("/")
        self._offset: int = 0  # server time offset ms
        self._rate_weight: int = 0
        self._http: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "BinanceClient":
        self._http = httpx.AsyncClient(
            base_url=self._base,
            headers={"X-MBX-APIKEY": self._key},
            timeout=10.0,
        )
        await self._sync_time()
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._http:
            await self._http.aclose()

    #sync with the server
    async def _sync_time(self) -> None:
        t0 = int(time.time() * 1000)
        resp = await self._http.get("/fapi/v1/time")  # type: ignore[union-attr]
        rtt = (int(time.time() * 1000) - t0) // 2
        server_time = resp.json()["serverTime"]
        self._offset = server_time - t0 - rtt
        log.info("Time synced  offset=%dms  rtt=%dms", self._offset, rtt)

    def _timestamp(self) -> int:
        return int(time.time() * 1000) + self._offset

    #crypto signature
    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        params["timestamp"] = self._timestamp()
        qs = urlencode(params)
        params["signature"] = hmac.new(self._secret, qs.encode(), hashlib.sha256).hexdigest()
        return params

    #implementing exponential backoff (resilience)
    async def _request(
        self, method: str, path: str, params: dict[str, Any], *, signed: bool = True
    ) -> dict[str, Any]:
        if signed:
            params = self._sign(params)

        last_exc: Exception | None = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = await self._http.request(method, path, params=params)  # type: ignore[union-attr]

                # Track rate-limit weight
                weight = resp.headers.get("X-MBX-USED-WEIGHT-1M")
                if weight:
                    self._rate_weight = int(weight)
                    log.debug("Rate weight: %s/1200", weight)

                data = resp.json()

                if resp.status_code >= 400:
                    raise BinanceAPIError(data.get("code", resp.status_code), data.get("msg", "Unknown"))

                return data

            except httpx.TransportError as exc:
                last_exc = exc
                wait = BACKOFF_BASE * (2 ** (attempt - 1))
                log.warning("Network error (attempt %d/%d): %s — retrying in %.1fs", attempt, MAX_RETRIES, exc, wait)
                import asyncio
                await asyncio.sleep(wait)

        raise ConnectionError(f"Failed after {MAX_RETRIES} retries: {last_exc}")

    async def place_order(self, params: dict[str, Any]) -> dict[str, Any]:
        log.info("POST /fapi/v1/order  params=%s", params)
        return await self._request("POST", "/fapi/v1/order", params)

    @property
    def rate_weight(self) -> int:
        return self._rate_weight
