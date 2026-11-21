import json
from io import BytesIO

from src.verification_resender import InfraiClient, ResendRequest, VerificationResender


class Reply:
    def __init__(self, payload):
        self.status = 200
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return BytesIO(json.dumps(self.payload).encode()).read()


def test_resend_then_event_state_is_reported():
    calls = []
    replies = iter(
        [
            Reply({"ok": True, "data": {"message_id": "m-2"}, "metadata": {}}),
            Reply({"ok": True, "data": {"status": "delivered"}, "metadata": {}}),
        ]
    )

    def opener(request):
        calls.append((request.method, request.full_url, request.headers))
        return next(replies)

    result = VerificationResender(InfraiClient("test-key", opener=opener, sleep=lambda _: None)).run(
        ResendRequest("m-1")
    )

    assert result.message_id == "m-2"
    assert result.status == "delivered"
    assert calls[0][0:2] == ("POST", "https://api.infrai.cc/v1/sms/resend/m-1")
    assert calls[1][0:2] == ("GET", "https://api.infrai.cc/v1/sms/events/m-1")
    assert "Authorization" in calls[0][2]
    assert any(name.lower() == "idempotency-key" for name in calls[0][2])
