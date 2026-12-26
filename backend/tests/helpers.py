from fastapi.testclient import TestClient

from app.services.telegram import TelegramSendError


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class FakeTelegram:
    def __init__(self) -> None:
        self.codes: list[str] = []
        self.fail = False

    def send_auth_code(self, code: str) -> None:
        if self.fail:
            raise TelegramSendError()
        self.codes.append(code)


def set_code_sequence(monkeypatch, env, codes: list[str]) -> None:
    iterator = iter(codes)
    monkeypatch.setattr(env.service, "_generate_code", lambda: next(iterator))


def request_code(client: TestClient, resend: bool = False):
    return client.post("/api/auth/request", json={"resend": resend})


def verify_code(client: TestClient, code: str):
    return client.post("/api/auth/verify", json={"code": code})


def login(env, monkeypatch, code: str = "48291", client=None):
    client = client or env.client
    set_code_sequence(monkeypatch, env, [code])
    request_response = request_code(client)
    assert request_response.status_code == 200
    verify_response = verify_code(client, code)
    assert verify_response.status_code == 200
    return verify_response, code
