---
name: ghc-development
description: Desenvolver, corrigir, testar, revisar, compilar, buildar ou gerar o instalador do GHC, harness desktop do GitHub Copilot para Windows, preservando sua arquitetura, experiência e compatibilidade.
---

# Especialista em desenvolvimento do GHC

Use esta skill ao trabalhar no código, na interface, no instalador, na
documentação ou na distribuição do GHC. Antes de agir, confira o estado atual
do repositório, os requisitos do pedido e as instruções aplicáveis. Consulte
as fontes indicadas abaixo: detalhes podem mudar entre versões.

## Direção do produto

- O GHC é um harness desktop para GitHub Copilot, voltado também a tarefas de
  desenvolvimento. Priorize uma experiência de assistente de código inteligente,
  não um harness genérico.
- Preserve chat, arquivos, skills, modos de permissão e operação em segundo
  plano. Diferencie recursos implementados de ideias e issues futuras.
- O usuário relatou funcionamento do Windows Vista SP2 ao Windows 11; Windows
  Server precisa de validação específica. Não transforme esse relato em prova
  de que uma alteração ou dependência funciona em todos os sistemas.
- Capturas fornecidas pelo usuário mostram, em Windows 7 de 32 bits, Somente
  bate-papo recusando uma ação local e Manual executando um comando PowerShell.
  Registre isso apenas como validação manual desses fluxos nessa configuração;
  não infira compatibilidade geral do GHC, de outros recursos ou de outras
  versões/arquiteturas.
- O alvo de build documentado é Python 3.8 x86 e PyInstaller 5.13.2. Confira
  as versões atuais no projeto. Python 3.8 e Windows antigos estão fora de
  suporte; avalie riscos, TLS, certificados e dependências no destino.
- Confirme compatibilidade real do Python e das dependências com cada Windows.
  Suporte do aplicativo não deve ser inferido apenas do suporte do Python.

## Onde procurar

- `README.md`: apresentação e recursos; `app/guia.md`: uso, limitações,
  segurança, build e testes; `app/README.md`: execução e dados locais.
- `app/harness/gui.py`, `theme.py`, `tray.py`: interface Tkinter, temas,
  adaptação visual e bandeja. Preserve a experiência e teste mudanças visuais.
- `agent.py`, `tools.py`, `client.py`, `model_router.py`: ciclo do agente,
  ferramentas, serviço Copilot e seleção/fallback de modelos.
- `attachments.py`, `managed_files.py`, `canvas.py`: anexos, cópias
  gerenciadas e painel textual de conversa.
- `skills.py` e `app/skill/`: descoberta e carregamento de skills do GHC.
  `.github/skills/` contém skills de desenvolvimento para o Copilot no VS Code;
  não confunda os dois mecanismos.
- `auth.py`, `storage.py`, `settings.py`: autenticação, histórico e preferências.
- `installer/build.py`, `installer/installer/`, `installer/tests/`: montagem,
  instalação e testes do setup. `app/harness/__init__.py` define a versão.
- `installer/installer/python_runtime.py`, quando presente na branch: detecção
  do Windows e preparação do runtime Python experimental. Confira seu estado
  no código e no PR antes de descrevê-lo como disponível em release.
- `app/tests/test_harness.py` contém testes de interface, agente, anexos,
  skills, modelos, armazenamento e outros componentes.

## Invariantes de desenvolvimento

- Faça alterações pequenas e coerentes com os padrões existentes. Leia os
  pontos de entrada, os consumidores e testes antes de alterar comportamento.
  Não sobrescreva mudanças do usuário nem corrija problemas fora do escopo.
- Sempre que incluir um recurso novo, atualize a lista de recursos do
  `README.md` principal e, quando necessário, o guia com detalhes e limitações.
- A Wiki pública de uso do GHC fica em
  https://github.com/azevedosgustavo/GHC/wiki. Sempre que um novo recurso ficar
  disponível para os usuários, atualize a Wiki para explicar o que ele faz e
  como utilizá-lo, mantendo o conteúdo alinhado à versão atual do GHC. A Wiki
  é documentação de uso para a comunidade, não um relatório de testes: não
  inclua checklists de validação manual ou resultados de testes nela, salvo se
  o usuário pedir explicitamente.
- Preserve os três modos: **Somente bate-papo** bloqueia comandos, mas permite
  leitura na pasta de trabalho; **Manual** confirma comandos; **Piloto
  automático** executa comandos permitidos sem confirmação individual.
  Comandos não são sandbox e podem acessar recursos fora da pasta de trabalho.
- Skills automáticas do GHC são arquivos Markdown em `skill` na instalação,
  inclusive em subpastas; o prefixo `Sys` (case-insensitive, cobrindo `Sys-*` e
  `sys-*`) identifica skills de sistema. As demais skills
  locais têm aprovação e configuração próprias. Consulte
  `app/skill/Sys-criacao-de-skills.md` antes de mudar esse comportamento.
- Na reinstalação, o setup preserva skills que já existem, inclusive as
  fornecidas pelo pacote. Uma mudança em `app/skill/` chega a instalações
  novas, mas não atualiza automaticamente uma cópia existente; não a
  sobrescreva sem autorização e informe essa limitação na entrega.
- O catálogo de skills é enviado ao modelo e suas instruções são carregadas
  sob demanda. A seleção depende do modelo. Preserve as verificações de
  confiança, o ciclo de vida do conteúdo e os modos de permissão.
- Para anexos, preserve os limites existentes, a cópia gerenciada em conversas
  permanentes e a não persistência de anexos temporários. Não altere o
  clipboard real do usuário em testes.
- Proteja credenciais e dados de conversas; não registre nem compartilhe
  segredos. Não descreva o armazenamento atual como criptografado sem
  verificar a implementação.
- Siga a linguagem e a localização existentes na interface. Considere tamanhos
  de fonte, temas, bandeja, acessibilidade e Windows antigos em mudanças visuais.
- Investigue o consumo de memória com medições comparáveis antes de otimizar;
  não invente metas nem declare resolvida uma melhoria sem medições.
- Adote nomes claros e descritivos em inglês para novos módulos (evitando siglas
  pouco intuitivas como `i18n.py`; preferir nomes como `uiTranslations.py`,
  `sysTranslations.py`).
- Mantenha preferências simples do usuário em `settings.json` (sem que o setup
  sobrescreva escolhas já configuradas) e dados históricos/estruturados do usuário
  (conversas, credenciais e memórias) no `ghc.sqlite3`.
- Mantenha textos de interface separados dos prompts de sistema, carregando apenas
  o idioma ativo na inicialização para economizar RAM e disco. Novas skills do
  GHC devem ser escritas preferencialmente em inglês conciso, preservando as
  skills existentes até validação individual.
- Para novas telas secundárias e redução de RAM, prefira *lazy import* estático
  (detectável pelo PyInstaller 5.13.2), recursos/imagens locais à janela com
  limpeza ao fechar e APIs Win32 estáveis do Windows Vista SP2 (32 bits) ao 11
  (ex.: `kernel32.SetProcessWorkingSetSize` em vez de `psapi.EmptyWorkingSet`).

## Validação

- Execute primeiro testes direcionados ao comportamento alterado e amplie
  quando necessário. No PowerShell, na raiz, os testes existentes podem ser
  executados com o Python apropriado ao ambiente:

  ```powershell
  $env:PYTHONPATH = "app"
  python -m unittest discover -s app\tests -v
  python -m unittest discover -s installer\tests -v
  ```

- Testes automatizados não provam integração real com Copilot, aparência da
  interface, instalador ou compatibilidade de todos os sistemas. Informe o
  que foi efetivamente testado e o que permanece sem validação.
- Em mudanças de interface ou instalador, valide também o executável final no
  sistema e arquitetura de destino quando disponíveis. Não confunda build
  bem-sucedido ou processo ativo com GUI funcional.
- Para build, siga `installer/build.py` e o guia; preserve os setups anteriores
  em `installer\dist`, com nomes distintos. O `--verify-package` verifica o
  pacote, mas não substitui testes reais de instalação, GUI e rede.
- Ao alterar a seleção de runtime, teste a matriz de versões do Windows e
  service packs, a opção desativada, o download, a integridade, as dependências
  e o fallback. Teste o executável empacotado com o runtime efetivamente
  selecionado, incluindo execução de scripts e criação de documentos, em
  ambiente temporário sem alterar a instalação do usuário.
- Ao verificar um Python externo mais recente a partir do GHC empacotado,
  atenção ao diretório de trabalho e ao ambiente: módulos nativos do Python
  3.8 do aplicativo podem entrar em conflito com outro interpretador. Teste
  imports e execução real; não trate uma verificação isolada de download como
  prova de integração.
- Antes de instalar software, alterar o sistema ou encerrar processos, obtenha
  a autorização necessária e identifique precisamente o alvo. Não altere o
  runtime privado do GHC para preparar o ambiente de desenvolvimento.

## Compilação e instalador

Quando o usuário solicitar um build, execute na raiz do repositório, no
Windows, com a versão e arquitetura exigidas por `installer/build.py` e o
PyInstaller do projeto em um ambiente de desenvolvimento separado. Na branch
do PR #51, o script exige Python 3.8.10 de 32 bits; o build foi testado com
PyInstaller 5.13.2. Confira a branch atual antes de aplicar esses requisitos.
Antes de concluir que faltam ferramentas,
procure um ambiente já preparado: consulte `py -0p`, o ambiente selecionado
no VS Code e ambientes de build previamente usados. O launcher pode não listar
um Python portátil ou NuGet; a ausência em `py -0p` não prova que ele não existe.

Um ambiente de build pode ser fornecido pelo usuário ou existir em uma pasta de
sessão sob `%USERPROFILE%\.copilot\session-state\<id>\files\python-nuget\tools\python.exe`.
O `py -0p` pode não listar um Python portátil/NuGet. Não presuma que um caminho
ou identificador de sessão de uma execução anterior ainda existe: confirme o
caminho com `Test-Path` e valide o interpretador antes de usá-lo. Se o ambiente
for de outra sessão, não altere nem apague seus arquivos. Confirme versão,
arquitetura, PyInstaller e dependências no interpretador escolhido. Se faltarem
dependências ou ferramentas, identifique o Windows de desenvolvimento e os
requisitos do alvo, consulte fontes oficiais para escolher uma versão
compatível e peça autorização antes de instalar software. Informe o problema
real; não substitua o Python privado do GHC.

Use o caminho completo do interpretador confirmado:

```powershell
$py = 'C:\caminho\confirmado\python.exe'
Test-Path $py
& $py -c "import sys, struct; print(sys.executable, sys.version, struct.calcsize('P') * 8)"
& $py -m PyInstaller --version
& $py -m pip check
& $py installer\build.py --app app
```

O script compila o aplicativo e produz o setup versionado em
`installer\dist`, com nome exclusivo. Confira o caminho `OK:` informado pelo
build, a versão e o código de saída; não selecione um instalador antigo por
engano e não substitua nem remova builds anteriores.

Para verificar o setup gerado, passe seu caminho exato e um caminho novo para
o relatório. Como o setup é um executável sem console, invoque-o com
`Start-Process`; uma chamada direta do PowerShell pode retornar código zero sem
executar a verificação nem criar o relatório. Confirme o código de saída zero e
o conteúdo `OK` do relatório; código de saída isolado não comprova sucesso:

```powershell
$setup = "C:\caminho\para\GHC-Setup-vVERSAO-DATA.exe"
$report = Join-Path $env:TEMP ("ghc-verify-" + [guid]::NewGuid() + ".txt")
try {
    $process = Start-Process -FilePath $setup -ArgumentList '--verify-package', "`"$report`"" -Wait -PassThru
    $result = Get-Content -Raw -LiteralPath $report
    if ($process.ExitCode -ne 0 -or $result -ne 'OK') {
        throw "Falha na verificação do pacote (exit $($process.ExitCode)): $result"
    }
    'Pacote verificado: OK'
} finally {
    if (Test-Path -LiteralPath $report) {
        Remove-Item -LiteralPath $report
    }
}
```

Esse teste não substitui instalar e testar o aplicativo no Windows de destino.
Relate o caminho do setup, os resultados e qualquer validação não realizada.
Consulte `app/guia.md` e `installer/build.py` se o fluxo mudar.

## Runtime Python e compatibilidade do setup

- O Python empacotado no `GHC.exe` é parte do core. O `python-runtime` separado
  executa os scripts das ferramentas Python; selecioná-lo não deve substituir
  o Python interno nem o Python global do Windows. `installer/build.py` monta
  o pacote no ambiente de build, não na máquina após a instalação.
- Na implementação proposta no PR #51, o setup inclui Python 3.8.10 x86 como
  fallback, bloqueia sistemas anteriores ao Vista SP2 e oferece, a partir do
  Windows 8.1, uma opção experimental desmarcada por padrão para outro runtime.
  Verifique se o PR foi integrado antes de descrever isso como comportamento
  lançado. Respeite o escopo combinado para certificados, incluindo
  `cacert.pem`; não o altere por consequência indireta.
- A matriz experimental é fixada no código: consulte a documentação oficial,
  binários disponíveis, arquitetura, service pack e dependências antes de
  atualizá-la. Não confunda release apenas em código-fonte com instalador ou
  pacote Windows disponível; não chame a versão fixada de automaticamente
  mais recente. Sistemas sem entrada suportada devem ter o fallback informado.
- Preserve a verificação de integridade dos downloads, a preparação temporária,
  a validação antes da ativação e a restauração do fallback em caso de falha.
  Verifique também o manifesto de instalação, reinstalação e desinstalação.
  Um runtime compatível com o Windows não garante que as bibliotecas do GHC
  sejam compatíveis; registre os testes reais e suas limitações.

## GitHub e entrega

- Para cada novo desenvolvimento, procure uma issue existente ou crie uma
  antes de começar. Adicione ou mantenha a issue no projeto GitHub
  **GHC - Countinuos Improvement**
  (https://github.com/users/azevedosgustavo/projects/2) e atualize seu status
  conforme o andamento real, usando os campos e opções disponíveis. Se não for possível
  acessar ou atualizar o projeto, informe a limitação; não alegue que foi feito.
- Mantenha issue, PR e trabalho relacionado vinculados quando aplicável.
  Classifique a issue como Task, Bug ou Feature conforme seu objetivo.
- Verifique branch, alterações, PRs e releases antes de publicar; preserve
  alterações alheias. Use a integração autenticada do GitHub no VS Code quando
  disponível, sem pedir ou expor credenciais.
- Respeite as proteções da `main` e o fluxo de aprovação do usuário. Não
  afirme que um PR foi mesclado ou uma release publicada sem confirmação.
- O único executável a publicar no GitHub é o instalador da versão; não
  publique `GHC.exe` avulso. Confira a versão, o conteúdo e os assets antes de
  publicar e inclua notas de versão. Não substitua artefatos anteriores.
- Antes de abrir PR, confira alterações staged, unstaged e untracked. Pergunte
  se alterações preexistentes devem entrar no PR; prefira mantê-las fora quando
  não forem parte da tarefa. Não use `git add -A` em worktrees sujos; faça stage
  e commits com caminhos explícitos e confirme os arquivos incluídos antes de
  enviar a branch.
- Para a Wiki, confira a página e o histórico atuais e preserve imagens e
  outras seções. Se o usuário fornecer uma captura, verifique se pode ser
  publicada e se não contém dados sensíveis. Identifique funcionalidades ainda
  não lançadas como propostas, não como parte da release. Verifique a página
  publicada e o carregamento da imagem.
- A Wiki usa repositório Git separado. Nomes de páginas com caracteres inválidos
  no Windows podem impedir o checkout; não apague páginas nem force checkout
  destrutivo. Use uma cópia isolada e um método que preserve a árvore remota,
  confira o diff e evite sobrescrever alterações remotas concorrentes.
- Para releases, confira primeiro `.github/workflows/build.yml`, a versão em
  `app/harness/__init__.py`, os tags existentes e as releases já publicadas.
  Nunca mova/reutilize um tag existente nem publique um setup com versão/tag
  incompatíveis. Se precisar subir a versão, faça a mudança em branch e PR;
  respeite a proteção da `main` e aguarde o merge antes de criar o tag.
- No fluxo atual, o workflow `build` roda em `push` de tags `v*`; aprovação ou
  merge de PR, por si só, não inicia a publicação. Após o merge da versão,
  confirme que `vX.Y.Z` ainda não existe, crie-o no commit mesclado e envie-o
  para iniciar testes, build, smoke test e publicação automática. `workflow_dispatch`
  pode executar o build, mas a etapa de publicação só roda para refs de tag.
  A configuração atual publica `GHC-Setup.exe` e `GHC-portable.zip`.
- Após enviar o tag, acompanhe a execução na aba **Actions** e só declare a
  release concluída quando o workflow terminar com sucesso e a página **Releases**
  mostrar o tag e os assets esperados. PR aprovado/mesclado e tag enviado não
  são, por si só, evidência de release publicada.
- Consulte as issues atuais antes de assumir prioridades ou implementar
  melhorias futuras. Planejamento de automação visual, otimização de RAM e
  acesso ao Sobre deve ser distinguido do que já foi entregue.
