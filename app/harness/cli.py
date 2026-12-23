import argparse
import os
import sys

from .agent import run_agent
from .auth import CopilotSession, device_login, load_github_token
from .client import ChatClient
from .model_router import AUTO_MODEL, DEFAULT_MODEL
from .resources import installation_dir
from .settings import load_settings, save_settings
from .skills import collect_skills, register_skills

from .sysTranslations import prompt
from .uiTranslations import init_from_settings, t


def run_turn(client, messages, root, out=sys.stdout, mode="chat"):
    """Runs the model/tool loop until the model answers without tool calls."""
    def emit(t):
        out.write(t)
        out.flush()

    def confirm(name, arguments):
        out.write("\n" + t("permissions.command_title", tool=name) + " " + arguments + "\n")
        out.flush()
        return input(t("permissions.cli_confirm") + " ").strip().lower() == t("permissions.cli_yes")

    ok = run_agent(client, messages, root, on_text=emit, mode=mode, confirm=confirm,
                   on_tool=lambda n, a: out.write("\n[tool] %s %s\n" % (n, a)))
    out.write("\n" if ok else "\n[limite de passos atingido]\n")
    return ok


def main(argv=None):
    p = argparse.ArgumentParser(prog="harness")
    p.add_argument("--model", default=None)
    p.add_argument("--root", default=os.getcwd(), help="workspace acessivel as ferramentas")
    p.add_argument("--login", action="store_true", help="autenticar via device flow e sair")
    p.add_argument("--cli", action="store_true", help="usar o chat no terminal em vez da GUI")
    p.add_argument("--minimized", action="store_true", help="iniciar oculto na bandeja")
    p.add_argument("--mode", choices=("chat", "manual", "auto"), default="chat",
                   help="permissoes de comandos no CLI; auto executa sem confirmacao")
    a = p.parse_args(argv)

    if not a.cli and not a.login:
        from .gui import run_gui
        run_gui(a.root, a.model or AUTO_MODEL, a.minimized)
        return 0

    if a.login:
        device_login()
        print("Login salvo.")
        return 0
    token = load_github_token()
    if not token:
        print("Sem credenciais; iniciando login.")
        token = device_login()

    a.model = a.model or DEFAULT_MODEL
    client = ChatClient(CopilotSession(token), a.model)
    settings = load_settings()
    init_from_settings(settings)
    client.files_dir = settings["files_dir"]
    automatic_dir = os.path.join(installation_dir(), "skill")
    registered, new_skills = register_skills(settings.get("skills", []), automatic_dir)
    if registered != settings.get("skills", []):
        settings = dict(settings, skills=registered)
        save_settings(settings)
    if new_skills:
        print(t("skills.new_skills_cli_notice", count=len(new_skills)))

    def fresh():
        return [{"role": "system", "content": prompt("system")}]

    messages = fresh()
    print("Harness (%s) | workspace: %s | /help para comandos" % (a.model, a.root))
    if a.mode == "auto":
        print("AVISO: piloto automatico pode executar comandos sem confirmacao.")
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        if line in ("/exit", "/quit"):
            return 0
        if line == "/clear":
            messages = fresh()
            continue
        if line.startswith("/model "):
            client.model = line.split(None, 1)[1]
            continue
        if line == "/help":
            print("/clear  /model <nome>  /exit")
            continue
        start = len(messages)
        messages.append({"role": "user", "content": line})
        try:
            client.skill_catalog = collect_skills(settings.get("skills", []), automatic_dir)
            if not run_turn(client, messages, a.root, mode=a.mode):
                del messages[start:]
        except Exception as e:  # keep the REPL alive on network/API errors
            del messages[start:]
            print("\n[erro] %s" % e)
