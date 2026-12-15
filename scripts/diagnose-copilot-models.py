"""List Copilot models and test chat after a device-code login, without saving tokens."""
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app")))
from harness import auth
from harness.client import parse_stream


def device_token(device):
    interval = int(device.get("interval", 5))
    deadline = time.monotonic() + int(device.get("expires_in", 900))
    while time.monotonic() < deadline:
        time.sleep(interval)
        result = auth._post_json("https://github.com/login/oauth/access_token", {
            "client_id": auth.CLIENT_ID,
            "device_code": device["device_code"],
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        })
        if "access_token" in result:
            return result["access_token"]
        error = result.get("error")
        if error == "slow_down":
            interval += 5
        elif error != "authorization_pending":
            raise RuntimeError("Autorização não concluída: %s" % error)
    raise RuntimeError("Código de autorização expirado.")


def list_models(session):
    token = session.token()
    request = urllib.request.Request(
        session.api_base + "/models",
        headers=dict(auth.EDITOR_HEADERS, Authorization="Bearer " + token,
                     Accept="application/json"))
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise ValueError("Resposta de modelos inválida.")
    return data["data"]


def test_chat(session):
    token = session.token()
    body = {"model": "gpt-4o",
            "messages": [{"role": "user",
                          "content": "Oi, você está funcionando? Responda sim ou não."}],
            "stream": True, "temperature": 0.1}
    headers = dict(auth.EDITOR_HEADERS)
    headers.update({"Authorization": "Bearer " + token, "Content-Type": "application/json",
                    "Accept": "text/event-stream", "Openai-Intent": "conversation-panel"})
    request = urllib.request.Request(session.api_base + "/chat/completions",
                                     data=json.dumps(body).encode("utf-8"), headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            answer = parse_stream(response)["content"]
    except urllib.error.HTTPError as error:
        try:
            detail = error.read(8192).decode("utf-8", "replace")
        finally:
            error.close()
        for secret in (token, session.github_token):
            if secret:
                detail = detail.replace(secret, "[removido]")
        raise RuntimeError("Chat HTTP %s: %s" % (error.code, detail)) from error
    if not answer:
        raise ValueError("A API não retornou uma resposta de texto.")
    return answer


def main():
    try:
        device = auth.device_start()
        print("Abra: %s" % device["verification_uri"], flush=True)
        print("Código: %s" % device["user_code"], flush=True)
        print("Aguardando autorização...", flush=True)
        token = device_token(device)
        session = auth.CopilotSession(token)
        models = list_models(session)
        print("\n--- MODELOS RETORNADOS ---")
        print("Total: %d" % len(models))
        for model in models:
            if not isinstance(model, dict):
                raise ValueError("Modelo retornado em formato inválido.")
            capabilities = model.get("capabilities") or {}
            policy = model.get("policy") or {}
            if not isinstance(capabilities, dict) or not isinstance(policy, dict):
                raise ValueError("Metadados de modelo inválidos.")
            supports = capabilities.get("supports") or {}
            if not isinstance(supports, dict):
                raise ValueError("Capacidades de modelo inválidas.")
            info = {"id": model.get("id"), "name": model.get("name"),
                    "type": capabilities.get("type"),
                    "supported_endpoints": model.get("supported_endpoints"),
                    "model_picker_enabled": model.get("model_picker_enabled"),
                    "policy": policy.get("state"), "tool_calls": supports.get("tool_calls")}
            print(json.dumps(info, ensure_ascii=False))
        print("--- FIM ---")
        print("\nTestando chat com gpt-4o...", flush=True)
        print("Resposta: %s" % test_chat(session))
        return 0
    except KeyboardInterrupt:
        print("\nTeste cancelado.")
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        print("Falha no teste: %s" % error)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
