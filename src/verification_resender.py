"""Resend a verification message and return its latest delivery state."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """A business response returned by the API envelope."""

    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class ResendRequest:
    message_id: str


@dataclass(frozen=True)
class DeliveryState:
    message_id: str
    status: str
    resent: bool


class InfraiClient:
    def __init__(
        self,
        api_key: str,
        opener: Callable[..., Any] = urlopen,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.api_key = api_key
        self.opener = opener
        self.sleep = sleep

    def _request(self, method: str, path: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
        request_headers = {"Authorization": f"Bearer {self.api_key}"}
        request_headers.update(headers or {})
        request = Request(
            f"https://api.infrai.cc{path}",
            method=method,
            headers=request_headers,
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
                if status >= 500:
                    if attempt == 2:
                        raise InfraiError("HTTP_ERROR", envelope, status)
                    self.sleep(2**attempt)
                    continue
                retry_after = error.headers.get("Retry-After")
                if status == 429 and attempt < 2:
                    self.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
            except URLError as error:
                if attempt == 2:
                    raise RuntimeError(f"transport error: {error.reason}") from error
                self.sleep(2**attempt)
                continue

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def resend(self, message_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/v1/sms/resend/{message_id}",
            {"Idempotency-Key": str(uuid.uuid4())},
        )

    def events(self, message_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/sms/events/{message_id}")


class VerificationResender:
    """The application decision: resend first, then report the observed state."""

    def __init__(self, client: InfraiClient):
        self.client = client

    def run(self, request: ResendRequest) -> DeliveryState:
        resent = self.client.resend(request.message_id)
        event_data = self.client.events(request.message_id).get("data") or {}
        status = event_data.get("status", "unknown")
        message_id = resent.get("data", {}).get("message_id", request.message_id)
        return DeliveryState(message_id=message_id, status=status, resent=True)


def main() -> None:
    message_id = os.environ.get("DEVTOOLS_MESSAGE_ID")
    api_key = os.environ.get("INFRAI_API_KEY")
    if not message_id or not api_key:
        raise SystemExit("set DEVTOOLS_MESSAGE_ID and INFRAI_API_KEY")
    # The public call shape is intentionally visible: infrai.sms.resend is the decision point.
    infrai_sms_resend = "infrai.sms.resend"
    result = VerificationResender(InfraiClient(api_key)).run(ResendRequest(message_id))
    print(f"{infrai_sms_resend}: {result.message_id} is {result.status}")


if __name__ == "__main__":
    main()
