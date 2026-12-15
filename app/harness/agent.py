"""Model/tool loop shared by the CLI and the GUI."""
import sys

from . import tools
from .skills import LOAD_SKILL_SCHEMA, load_skill

MAX_STEPS = 10
CHAT_MODE_INSTRUCTION = (
    "Modo de permissão ativo nesta execução: Somente bate-papo. Se o usuário pedir que você "
    "realize uma ação na máquina — como abrir, executar, criar, alterar, compactar, baixar ou "
    "instalar algo — não chame ferramenta alguma, nem para inspecionar caminhos. Não ofereça "
    "comandos, passos manuais ou alternativas para contornar o modo. Diga que o modo atual "
    "não disponibiliza as ferramentas necessárias nem permissão para realizar a ação. Responda "
    "apenas: \"No momento, o modo Somente bate-papo não disponibiliza as ferramentas nem a "
    "permissão necessárias para realizar essa ação na máquina. "
    "Mude para Manual ou Piloto automático e me peça novamente.\" "
    "Pedidos apenas de explicação, código textual ou análise de arquivos dentro do workspace "
    "continuam permitidos."
)
CHAT_MODE_RESPONSE = (
    "No momento, o modo Somente bate-papo não disponibiliza as ferramentas nem a permissão "
    "necessárias para realizar essa ação na máquina. "
    "Mude para Manual ou Piloto automático e me peça novamente."
)
READ_ONLY_TOOLS = frozenset(("read_file", "list_dir"))
WINDOWS_EXECUTION_INSTRUCTION = (
    "Para executar comandos e tarefas, prefira run_python ou run_python_script com o "
    "runtime separado do GHC quando adequado. PowerShell e CMD também podem ser usados "
    "quando apropriados ou necessários; no Windows 10 e 11, PowerShell pode ser a melhor "
    "escolha para comandos e administração do Windows, sem exigir Python primeiro. "
    "Não repita automaticamente ações com efeitos "
    "externos após falha; verifique o resultado antes de tentar outra ferramenta. "
    "As permissões continuam em vigor.")


def windows_execution_instruction():
    if sys.platform != "win32":
        return None
    version = sys.getwindowsversion().platform_version
    name = {(6, 0): "Windows Vista", (6, 1): "Windows 7"}.get(tuple(version[:2]))
    if name:
        return (WINDOWS_EXECUTION_INSTRUCTION + " Em %s, dê atenção especial a essa "
                "preferência devido às limitações do PowerShell; verifique a versão e os "
                "comandos disponíveis." % name)
    return WINDOWS_EXECUTION_INSTRUCTION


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
    execution_instruction = windows_execution_instruction() if mode != "chat" else None
    loaded_results = []
    try:
        for _ in range(MAX_STEPS):
            if should_stop():
                return False
            schemas = tools.schemas(mode != "chat")
            if catalog:
                schemas.append(LOAD_SKILL_SCHEMA)
            request_messages = list(messages)
            if mode == "chat":
                system_count = 0
                while system_count < len(request_messages) and request_messages[system_count].get("role") == "system":
                    system_count += 1
                request_messages.insert(system_count, {"role": "system", "content": CHAT_MODE_INSTRUCTION})
            elif execution_instruction:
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
                messages.append({"role": "assistant", "content": CHAT_MODE_RESPONSE})
                if on_text:
                    on_text(CHAT_MODE_RESPONSE)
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
                    result = tools.execute(root, name, fn["arguments"], allow_mutating=allowed)
                if defer_tool_notice:
                    if result.startswith("Erro: Caminho fora do workspace:"):
                        external_read_blocked = True
                    elif on_tool:
                        on_tool(name, fn["arguments"])
                response = {"role": "tool", "tool_call_id": c["id"], "content": result}
                messages.append(response)
                if name == "load_skill" and not result.startswith("Erro ao carregar skill:"):
                    loaded_results.append(response)
            if external_read_blocked:
                messages.append({"role": "assistant", "content": CHAT_MODE_RESPONSE})
                if on_text:
                    on_text(CHAT_MODE_RESPONSE)
                return True
        return False
    finally:
        for response in loaded_results:
            response["content"] = "Skill carregada no turno anterior; consulte o catálogo para carregá-la novamente."
