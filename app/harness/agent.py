"""Model/tool loop shared by the CLI and the GUI."""
import sys

from . import tools
from .skills import LOAD_SKILL_SCHEMA, load_skill
from .sysTranslations import prompt
from .uiTranslations import t

MAX_STEPS = 10
READ_ONLY_TOOLS = frozenset(("read_file", "list_dir"))


def windows_execution_instruction():
    if sys.platform != "win32":
        return None
    version = sys.getwindowsversion().platform_version
    name = {(6, 0): "Windows Vista", (6, 1): "Windows 7"}.get(tuple(version[:2]))
    if name:
        return prompt("windows") + " " + prompt("legacy_windows", name=name)
    return prompt("windows")


def run_agent(client, messages, root, on_text=None, on_tool=None, should_stop=lambda: False,
              mode="chat", confirm=None):
    """Appends assistant/tool messages until the model answers without tool calls.

    Returns False if the step limit was hit or the run was cancelled.
    """
    if mode not in ("chat", "manual", "auto"):
        raise ValueError("Modo de permissao invalido: %s" % mode)
    catalog = getattr(client, "skill_catalog", None)
    if not isinstance(catalog, dict):
        catalog = {}
    if mode == "chat":
        refusal = t("permissions.chat_refusal")
        execution_instruction = prompt("chat", refusal=refusal)
    else:
        execution_instruction = windows_execution_instruction()
    loaded_results = []
    try:
        for _ in range(MAX_STEPS):
            if should_stop():
                return False
            schemas = tools.schemas(mode != "chat")
            if catalog:
                schemas.append(LOAD_SKILL_SCHEMA)
            request_messages = list(messages)
            if execution_instruction:
                system_count = 0
                while system_count < len(request_messages) and request_messages[system_count].get("role") == "system":
                    system_count += 1
                request_messages.insert(system_count, {"role": "system", "content": execution_instruction})
            msg = client.complete(request_messages, schemas, on_text=on_text)
            if should_stop():
                return False
            messages.append(msg)
            calls = msg.get("tool_calls")
            if not calls:
                return True
            if mode == "chat" and any(tools.is_mutating(c["function"]["name"]) for c in calls):
                for c in calls:
                    messages.append({"role": "tool", "tool_call_id": c["id"],
                                     "content": "Erro: ferramenta bloqueada pelo modo de permissao."})
                messages.append({"role": "assistant", "content": refusal})
                if on_text:
                    on_text(refusal)
                return True
            loading = any(c["function"]["name"] == "load_skill" for c in calls)
            external_read_blocked = False
            for c in calls:
                if should_stop():
                    return False
                if external_read_blocked:
                    messages.append({"role": "tool", "tool_call_id": c["id"],
                                     "content": "Erro: chamadas interrompidas pelo modo Somente bate-papo."})
                    continue
                fn = c["function"]
                name = fn["name"]
                defer_tool_notice = mode == "chat" and name in READ_ONLY_TOOLS
                if on_tool and name != "load_skill" and not defer_tool_notice:
                    on_tool(name, fn["arguments"])
                if name == "load_skill":
                    result = load_skill(catalog, fn["arguments"])
                elif loading and tools.is_mutating(name):
                    result = "Erro: aguarde o carregamento da skill antes de executar comandos."
                else:
                    allowed = mode == "auto"
                    if mode == "manual" and tools.is_mutating(name):
                        allowed = bool(confirm and confirm(name, fn["arguments"]))
                    if should_stop():
                        return False
                    try:
                        result = tools.execute(root, name, fn["arguments"], allow_mutating=allowed,
                                               raise_outside=defer_tool_notice)
                    except tools.OutsideWorkspace:
                        external_read_blocked = True
                        result = "Workspace access denied."
                if defer_tool_notice and not external_read_blocked and on_tool:
                    on_tool(name, fn["arguments"])
                response = {"role": "tool", "tool_call_id": c["id"], "content": result}
                messages.append(response)
                if name == "load_skill" and not result.startswith("Erro ao carregar skill:"):
                    loaded_results.append(response)
            if external_read_blocked:
                messages.append({"role": "assistant", "content": refusal})
                if on_text:
                    on_text(refusal)
                return True
        return False
    finally:
        for response in loaded_results:
            response["content"] = "Skill carregada no turno anterior; consulte o catálogo para carregá-la novamente."
