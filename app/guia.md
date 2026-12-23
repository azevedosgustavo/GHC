# Guia do GHC Multi-AI

Para uma apresentação rápida do projeto, consulte o [README principal](../README.md).

Cliente desktop para conversar com o GitHub Copilot no Windows, com interface
Tkinter, cliente de terminal e instalador. O usuário confirmou que o build
PythonVista funciona no Windows Vista SP2 de 32 bits. A issue #66 ainda pede
validação específica em outras versões e dos componentes e fluxos listados nela;
o funcionamento da API atual do Copilot e de modelos específicos também depende
do ambiente de destino.

## Funcionalidades

- Login GitHub por código de dispositivo e histórico local em SQLite; conversas
  podem ser arquivadas, desarquivadas ou excluídas com confirmação. A tela
  inicial permite começar uma conversa permanente ou temporária; as temporárias
  existem apenas em memória durante a sessão. A opção temporária é escolhida
  antes da primeira mensagem e não aparece dentro de uma conversa iniciada.
- Chat com respostas em streaming, seleção de modelo e leitura de arquivos e
  pastas da pasta de trabalho.
- O padrão na interface é **Automático (GHC)**: uma heurística local escolhe
  modelos conforme a presença de imagens, extensão e termos associados a
  tarefas de código, usando o catálogo disponível. Não é o Copilot Fusion e
  não garante a escolha do melhor modelo; é possível escolher outro modelo
  manualmente. O modelo selecionado e mudanças posteriores aparecem na conversa;
  no modo automático a decisão ocorre ao enviar a mensagem. A disponibilidade
  depende da conta e da API.
- O catálogo é consultado após o login para a conta atual e salvo por provedor.
  São apresentados modelos de chat que anunciam suporte ao endpoint usado pelo
  GHC, sem bloqueio explícito de política ou ferramentas. Há uma exceção para
  o GPT-4o quando o catálogo o oculta e omite os endpoints, mas informa suporte
  a ferramentas: uma conta Free testada aceitou chat nesse formato. O teste de
  chat não comprova o funcionamento de ferramentas. Modelos exclusivos de
  outras APIs do Copilot não são suportados pelo GHC. A consulta usa uma API
  interna não documentada; disponibilidade e custos dependem da conta.
  Se a API recusar explicitamente um modelo como indisponível ou incompatível,
  o GHC tenta outros modelos do catálogo e informa a troca. Não repete comandos
  executados nem tenta novamente erros gerais de autenticação ou rede. Pode não
  haver alternativa disponível, e não há garantia de que o modelo alternativo
  seja mais recente ou tenha o mesmo custo.
- Anexos de texto UTF-8, imagens PNG/JPEG/GIF/WebP, PDF com texto, Word DOCX
  e Excel XLSX. Cada PDF pode ter até 20 MiB; os demais arquivos, até 2 MiB
  cada e 4 MiB no total. O conjunto de anexos pode ter até 20 MiB por mensagem;
  há limites adicionais de extração. PDFs digitalizados precisam de
  OCR, não disponível; `.doc` e `.xls` antigos não são suportados. Imagens
  exigem suporte multimodal pelo modelo e pela API. Os anexos podem ser
  removidos da conversa; o original selecionado não é alterado. No Windows,
  cole imagens ou arquivos de imagem no campo de texto com Ctrl+V. A imagem
  colada é anexada em PNG e obedece aos mesmos limites; colar texto continua
  funcionando normalmente.
- Configurações de tema, modo padrão, modelo preferido, instruções pessoais
  para novas conversas, limite de contexto em caracteres serializados
  (0 = sem limite), fontes e navegador usado pelo GHC. A escolha de navegador
  não altera o padrão do Windows. As opções ficam em páginas de **Configurações**.
  Clique com o botão direito numa conversa para arquivar, desarquivar ou excluir.
  O botão **? Sobre**, no cabeçalho principal, abre a janela com as versões do
  Windows e do GHC e consulta a release mais recente no GitHub. Se não houver
  conexão ou a consulta falhar, o Sobre informa que não foi possível obter essa
  versão. A janela também reúne links para o manual na Wiki, dúvidas e problemas
  na Discussion #57, o site e o repositório. O link de licença só é habilitado
  quando `License.md` com conteúdo estiver publicado no GitHub; nenhum arquivo
  local é usado como fonte da licença. A página **Conta** mantém um acesso ao
  Sobre.
- Pasta de arquivos configurável (padrão `~/.copilot-harness/files`): cópias
  dos anexos de conversas permanentes ficam em `attachments/<id-da-conversa>`.
  Alterar a pasta não move arquivos anteriores. Anexos temporários não são
  copiados para disco. Ao excluir anexo ou conversa, o GHC tenta excluir as
  cópias associadas e informa falhas; pode ser necessário removê-las manualmente.
  A pasta também é informada ao modelo como destino sugerido para downloads e
  documentos, mas comandos não são obrigados a usá-la e não há ferramenta
  específica de download ou geração de documentos.
- Temas claro, escuro e sistema; no Windows, a cor de destaque acompanha o Aero
  quando disponível e também colore suavemente a barra lateral e a seleção.
  A moldura da janela permanece nativa; o conteúdo não usa transparência
  Aero Glass. No Windows 7, o tema de sistema é claro.
- Bandeja do sistema no Windows: fechar a janela a oculta; use o menu do ícone
  para abrir ou sair. A bandeja usa o ícone próprio do GHC com fundo transparente.
  `--minimized` inicia oculto se a bandeja estiver disponível.
  **Verificar atualizações** consulta a última release estável do repositório;
  se houver versão maior com `GHC-Setup.exe`, oferece download para o caminho
  escolhido, sem executar o instalador. A comparação exige versões `x.y.z`
  ou `vx.y.z`. A consulta e o download exigem conexão e TLS compatível. Não
  há verificação de assinatura ou checksum: confira a procedência antes de executar.
  Ao executar o setup sobre uma instalação existente, ele busca as notas da
  release correspondente à versão instalada e as apresenta após a atualização.
  Essa busca é opcional: se não houver internet, o GitHub estiver inacessível
  ou bloqueado, ocorrer outra falha na consulta ou não houver changelog, a
  atualização continua normalmente e a única mensagem sobre esse resultado é
  **GHC foi atualizado.**
- Três modos de permissão para comandos: **Somente bate-papo**, **Manual** e
  **Piloto automático**. O padrão inicial é Somente bate-papo; definir Piloto
  automático como padrão exige confirmação explícita.
- Execução de código Python e arquivos `.py`, além de CMD e PowerShell.
  Em todas as versões do Windows, o agente é orientado a preferir o runtime
  Python do GHC quando adequado, usando PowerShell e CMD quando apropriados.
  No Vista e Windows 7, essa preferência é reforçada pelas limitações do
  PowerShell; no Windows 10 e 11, PowerShell pode ser mais adequado para
  comandos e administração do Windows. A escolha depende do modelo e não é um
  fallback automático.
  A habilidade padrão de seleção de execução orienta o modelo a escolher a
  ferramenta apropriada para cada tarefa; é uma orientação ao modelo, não uma
  garantia de que ele sempre escolherá a melhor ferramenta.
- Habilidades padrão especializadas orientam a geração de PDF, documentos
  Word `.docx` e planilhas Excel `.xlsx` com ReportLab, python-docx e openpyxl.
  Elas orientam o modelo e não substituem a confirmação de execução. Para criar
  arquivos é necessário o modo Manual ou Piloto automático. A geração não
  exige Microsoft Office; `.doc` e `.xls` antigos não são produzidos. O openpyxl
  grava fórmulas, mas não calcula seus resultados.
- **Descoberta de skills:** a pasta `skill` dentro da instalação do GHC é criada
  pelo instalador. Na inicialização, cada arquivo `.md` não vazio, em UTF-8 e
  com até 100 KiB, diretamente nessa pasta ou em qualquer subpasta, é cadastrado
  em `settings.json`, exceto arquivos de dados que começam com
  `<!-- GHC-SKILL-DATA -->`. Skills com prefixo `Sys`, sem distinção entre
  maiúsculas e minúsculas, são ativadas automaticamente, têm seu digest
  atualizado na inicialização e não aparecem no gerenciador. Outras skills
  começam inativas; o aplicativo notifica uma vez sobre novas descobertas e
  oferece abrir **Configurações > Skills** para revisão e aprovação. Skills já
  cadastradas não geram novos avisos. Durante o chat, somente skills ativas
  e com digest válido ficam disponíveis, sem nova descoberta da pasta.
  Confie apenas em fontes revisadas: suas instruções podem influenciar comandos
  executados sem confirmação ou isolamento no piloto automático.
  A habilidade de criação de skills orienta o GHC a usar essa pasta e respeita
  os modos de permissão.
  Arquivos de skills criados pelo usuário são preservados na reinstalação e
  desinstalação. A skill de desenvolvimento Python para Windows vem no pacote;
  arquivos de skills já existentes não são sobrescritos nem atualizados pelo
  instalador. A skill `sys-installed-apps` consulta e mantém
  `skill/sys-installed-apps/inventory.md`; o setup cria uma fotografia inicial
  dos aplicativos do Windows, filtrando redistribuíveis, hotfixes e drivers.
  Antes de usar uma ferramenta listada, a skill valida seu caminho porque o
  inventário pode estar desatualizado. As habilidades padrão ficam nessa mesma
  pasta em arquivos com prefixo `Sys-`; também são descobertas automaticamente
  e podem ser editadas
  ou desativadas retirando seus arquivos.
- **Outras skills locais:** em **Skills**, adicione `SKILL.md` ou descubra arquivos
  na pasta escolhida e em suas subpastas imediatas. Revise o conteúdo e ative
  apenas fontes confiáveis; é possível definir parâmetros de texto por skill
  e ativar ou desativar cada uma. As instruções e parâmetros podem ser
  enviados ao modelo quando usados; não inclua segredos. Alterações no
  `SKILL.md` adicionados por esse gerenciador exigem nova aprovação. Outros arquivos da skill, incluindo scripts,
  não são verificados e podem mudar sem aviso. Scripts não são executados pelo
  gerenciador: o modelo pode solicitá-los pelas ferramentas de comando, sujeitas
  ao modo selecionado. No piloto automático eles podem executar sem confirmação
  e sem isolamento. O suporte atual não instala skills nem implementa todas as
  funcionalidades de outros harnesses.
- A cada solicitação, tanto no chat gráfico quanto no terminal, o GHC envia
  somente o catálogo de nomes e descrições das skills automáticas e habilitadas.
  O modelo é orientado a carregar instruções e parâmetros das skills relevantes
  sob demanda. A escolha depende do modelo e não é garantida; carregar uma
  skill pode exigir uma chamada adicional. O texto carregado não é mantido no
  histórico após o turno, e as permissões de execução continuam em vigor.
  Inclua frontmatter YAML com `name` e `description` claros para facilitar
  a seleção; arquivos sem esses metadados continuam disponíveis pelo nome.
- **Painel de conversa:** anexos textuais, PDF com texto, DOCX e XLSX podem
  ser abertos como texto extraído ao lado do chat. Cartões propostos na conversa
  também podem abrir URLs HTTP/HTTPS após confirmação; scripts, estilos e outros
  conteúdos ativos não são executados. O painel permite copiar o conteúdo para o rascunho do
  chat antes de enviá-lo. Não reproduz layout, imagens, gráficos ou edição de
  documentos; PDF digitalizado precisa de OCR. O conteúdo baixado da web é
  transitório, a menos que seja enviado na conversa.
- O modelo e as skills podem propor cartões na linha do tempo usando blocos
  `ghc-canvas` com JSON versão 1: `{"version":1,"title":"Título","content":"Texto"}`
  ou `{"version":1,"title":"Título","url":"https://exemplo.com"}`. Esses blocos
  permanecem na mensagem e abrem conteúdo textual no painel; links propostos
  precisam de confirmação antes do acesso. A apresentação não permite executar
  código nem alterar o histórico, e depende de o modelo seguir esse formato.

### Permissões e riscos

Somente bate-papo bloqueia as ferramentas de comandos, mas ainda permite que o
modelo leia arquivos dentro da pasta de trabalho. No modo Manual, cada comando
solicitado pelo modelo exige confirmação dentro da conversa. No Piloto automático, a ativação é
confirmada uma vez e os comandos seguintes são executados sem nova confirmação.
As mesmas regras valem para código e scripts Python. Na confirmação de um
arquivo `.py`, confira o caminho, os argumentos e o conteúdo do arquivo; o
conteúdo não é exibido automaticamente e pode mudar antes da execução.
Comandos `cmd` e PowerShell também podem iniciar instalações, mas não há
gerenciador de aplicativos nem automação de instaladores interativos.

**Comandos não são isolados na pasta de trabalho**: executam com as permissões
do usuário, podem acessar ou alterar outros arquivos, usar a rede e iniciar
outros processos. Revise cuidadosamente cada comando no modo Manual; conteúdo
de páginas, arquivos e anexos pode influenciar as respostas do modelo.
O botão Parar cancela entre etapas: não interrompe imediatamente uma chamada de
rede ou comando já iniciado. Comandos têm tempo limite de 120 segundos; processos
filhos iniciados por eles podem continuar em execução.
O Python executa em processo separado, mas **não é uma sandbox**. Não há entrada
interativa: código enviado ao Python usa a entrada para o próprio código e
scripts recebem entrada fechada. Bibliotecas adicionais além das incluídas não
são instaladas automaticamente.

O token GitHub salvo pelo GHC é protegido pelo DPAPI do Windows e vinculado ao
usuário local; após trocar de perfil ou restaurar dados em outro contexto,
pode ser necessário entrar novamente. O DPAPI não protege o token contra
código executado pelo mesmo usuário enquanto o GHC está em uso. Conversas e
catálogo continuam no SQLite sem criptografia e incluem o conteúdo e os dados
de imagens anexadas. Proteja o acesso ao perfil do usuário. `GITHUB_TOKEN` e
`GH_TOKEN` são fontes externas ao armazenamento DPAPI do GHC. Anexos e mensagens
são enviados ao serviço Copilot.
O antigo `chats.json`, quando existe, é importado uma vez e preservado: excluir
conversas ou anexos no GHC não remove conteúdo dessa cópia legada. Apague-a
manualmente se não precisar dela. A exclusão no SQLite ou em disco não garante
apagamento seguro de backups, cópias anteriores ou dados recuperáveis.
O cliente usa uma API interna não documentada, sujeita a mudanças, e não há
garantia de acesso ou de disponibilidade dos modelos.

## Executar a partir do código

Requer Python com Tkinter. O interpretador oficial de desenvolvimento e build
do GHC é PythonVista 3.15.3 x86. PythonVista é usado pelo build e não precisa
ser instalado globalmente nas máquinas de destino. O uso de um sistema
operacional sem suporte apresenta riscos de segurança e pode impedir conexões
TLS ou instalações.
É necessária uma conta com acesso ao Copilot e conexão com o GitHub.

No PowerShell, na raiz do repositório, usando o PythonVista instalado:

```powershell
cd app
$py = "C:\Python\PythonVista-3.15.3\python.exe"
& $py -m pip install -r requirements.txt
& $py -m harness --root C:\projeto
& $py -m harness --cli --root C:\projeto
```

Ajuste o caminho do interpretador conforme a instalação. O manifesto seleciona
as versões de bibliotecas para Python 3.15; ele não instala o PythonVista.

No terminal, `--mode manual` exige aprovação por comando e `--mode auto`
ativa execução automática; o padrão é `--mode chat`. Comandos do chat de
terminal: `/help`, `/clear`, `/model <nome>` e `/exit`. Anexos pelo seletor
estão disponíveis na interface gráfica. Mais detalhes em [app/README.md](README.md).

## Instalação e compilação

Quando disponível, baixe `GHC-Setup.exe` na página de releases do repositório.
O instalador oferece diretório (padrão `C:\GHC`), atalhos, tentativa de fixação
na barra de tarefas e inicialização com o Windows. A pasta escolhida precisa
ser gravável pelo usuário; `C:\GHC` pode exigir permissões adicionais. A
fixação automática pode não funcionar em todas as versões do Windows.
O setup bloqueia Windows anterior ao Vista SP2. Se não conseguir identificar a
versão do sistema, informa a falha e não instala.
Na branch v0.2.0, o setup detecta o idioma de exibição do Windows: usa português para idiomas
portugueses e inglês para os demais. Ele registra o idioma inicial em
`~/.copilot-harness/settings.json` sem substituir uma preferência existente.
O desinstalador usa a preferência salva, quando disponível. O aplicativo GHC
carrega os textos da interface e do tray a partir de `locales/ui/` (apenas o
idioma ativo na inicialização, com fallback seguro para `en-US` se faltar
alguma chave ou se não houver `settings.json`). É possível alterar o idioma em
**Configurações → Geral → Idioma**, reiniciando o GHC para aplicar a mudança.
No chat gráfico e no terminal, você pode escrever em qualquer idioma. A cada
envio, inclusive em conversas existentes, o GHC pede ao modelo que responda
no idioma configurado. As instruções do aplicativo usam um único catálogo em
inglês; não há tradução automática de histórico, skills, caminhos ou argumentos
de comandos. A escolha de idioma não altera as confirmações nem as permissões.
Isso inclui as skills `Sys` do próprio GHC: o modelo consulta o catálogo por
intenção e carrega a skill relevante pelo identificador, sem exigir que o
pedido esteja no idioma da skill. O prefixo não concede permissão de execução.
Skills existentes não são reescritas na reinstalação.
Por exemplo, em **Somente bate-papo**, “abra o relatório de texto e resuma”
permite ler o arquivo da pasta de trabalho. “Abra o relatório no Bloco de Notas”
exige iniciar um aplicativo e é bloqueado, independentemente do idioma do pedido.

No Vista SP2 e no Windows 7, o setup procura Firefox ou Supermium registrados
no Windows. Se nenhum for encontrado, oferece baixar e iniciar o instalador
oficial do Supermium; a escolha e a conclusão desse instalador são opcionais.
Navegadores portáteis ou não registrados podem não ser encontrados. O download
usa versão e SHA-256 fixados, exige rede e TLS compatíveis e deixa o instalador
baixado em uma pasta temporária informada ao usuário. No modo `--silent`, não
há oferta nem download de navegador.
Ao instalar ou desinstalar, o instalador pode forçar o encerramento de
processos chamados `GHC.exe`; salve o trabalho antes de continuar.

```powershell
GHC-Setup.exe --silent --dir C:\GHC --startmenu --desktop --taskbar --autostart --launch
```

Desinstale pelo aplicativo de configurações do Windows ou execute
`C:\GHC\uninstall.exe`. O instalador compilado inclui Python, Tk e as demais dependências Python do
aplicativo; não é necessário instalar Python nem executar pip na máquina de
destino. Antes de concluir, o instalador verifica o carregamento dos módulos,
Tcl e SSL do executável instalado e informa uma falha se a verificação não
passar. Essa verificação não comprova o funcionamento da interface, da rede
ou de todos os componentes do sistema.

O pacote também inclui um interpretador Python separado e sua biblioteca padrão
para executar código e scripts; ele não altera o Python padrão do Windows.
Esse interpretador inclui as bibliotecas de PDF, Word e Excel e dependências.
Na execução a partir do código-fonte, é usado o Python que iniciou o GHC,
com as bibliotecas instaladas pelo `requirements.txt`. O autoteste verifica se
o interpretador inicia e importa as bibliotecas de documentos.

No Windows 8.1 ou superior, o setup oferece a opção desmarcada **Usar a
última versão do Python Runtime disponível para seu sistema operacional
(Experimental)**. Com ela ativada, o instalador baixa o Python oficial x86 e
instala suas bibliotecas em uma área temporária; o runtime só é substituído
após validação. Uma falha é informada e mantém o runtime incluído no pacote
(PythonVista 3.15.3 x86).
Em modo silencioso, ative a opção com `--experimental-runtime`; a opção não é
permitida em sistemas anteriores ao Windows 8.1. Isso não altera o Python
empacotado no GHC.exe nem o Python global.

| Sistema | Runtime separado |
| --- | --- |
| Vista SP2, Windows 7 e 8 | Runtime incluído no setup. |
| Windows 8.1, opção experimental | Python 3.13.17 x86. |
| Windows 10 e 11, opção experimental | Python 3.15.2 x86. |
| Windows 8.1 ou superior, opção desmarcada | Runtime incluído no setup. |

As versões experimentais e seus SHA-256 são fixados no instalador e precisam
ser atualizados com o projeto; não há consulta automática por novas versões.
Sistemas sem entrada na matriz usam o fallback após aviso. O download do Python
e do pip tem SHA-256 verificado; as bibliotecas são baixadas do PyPI por HTTPS.
Windows Server não tem runtime experimental selecionado nesta matriz.
O modo experimental exige rede e TLS compatíveis, pacotes binários disponíveis
e testes no Windows de destino; não é uma certificação de compatibilidade.
O runtime separado usa seu próprio diretório como `PYTHONHOME`, evitando que
outra instalação de Python registrada no Windows forneça bibliotecas
incompatíveis. Scripts ainda podem importar módulos de sua pasta de trabalho.
Esse runtime alternativo não substitui o runtime separado incluído no setup.

O Windows precisa ter os pré-requisitos adequados à sua versão, incluindo
componentes de runtime e TLS; o instalador não instala atualizações do sistema
nem configura certificados ou conectividade. A issue #66 registra a necessidade
da KB3063858 (ou KB2533623) para Vista SP2, Windows 7 SP1 e versões Server
relacionadas; o usuário confirmou o funcionamento do GHC no Vista SP2 x86.
Não generalize esse resultado para Windows 7 ou Server. A issue também acompanha
testes pendentes de Tkinter, Pillow, SSL/TLS, PDF/DOCX/XLSX, SQLite, DPAPI,
WOW64/inventário de aplicativos, sandbox e APIs Aero/DWM.

O workflow de release compila com PythonVista e publica somente o setup, com os
dois runtimes incluídos. Não há publicação de ZIP de runtime nem da pasta
portátil do GHC. A execução configurada do workflow, por si só, não prova uma
release publicada; confirme a execução do Actions e os assets da release.

Use o [instalador oficial do PythonVista 3.15.3](https://github.com/adang1345/PythonVista/releases/tag/v3.15.3)
e sua [documentação de compilação](https://github.com/adang1345/PythonVista/blob/master/Notes.md).

O build oficial usa PyInstaller 6.22.3 com um bootloader x86 recompilado para usar
`PSAPI_VERSION=1` e `psapi.lib`, conforme o patch
`patches/pythonvista-pyinstaller-6.22.3.patch`, aplicado ao código-fonte
correspondente do PyInstaller. Compile o bootloader x86 com as ferramentas C++
do Visual Studio e `python waf all --target-arch=32bit` na pasta `bootloader`.
O build verifica as importações do bootloader; isso não comprova compatibilidade
com o Vista. Aponte `PYTHONPATH` para a raiz do código-fonte com o bootloader
adaptado antes de executar:

```powershell
$py = "C:\Python\PythonVista-3.15.3\python.exe"
$ucrt = "C:\Program Files (x86)\Windows Kits\10\Redist\10.0.22621.0\ucrt\DLLs\x86"
$env:PYTHONPATH = "C:\caminho\para\pyinstaller-6.22.3"
$env:PYYAML_FORCE_LIBYAML = "0"
& $py -m pip install -r installer\requirements.txt
& $py installer\build.py --app app --ucrt-dir $ucrt
```

Para builds locais, copie `.env.example` para `.env` na raiz e ajuste os
caminhos do PythonVista, do código-fonte do PyInstaller com bootloader adaptado
e da Universal CRT. O arquivo `.env` é local e não deve ser versionado;
`GHC_BUILD_DIR` e `GHC_DIST_DIR` aceitam caminhos absolutos ou relativos à raiz.
Por padrão usam `installer\build` e `installer\dist`. Os scripts não instalam
dependências nem compilam o bootloader; prepare-os conforme as instruções acima.

```powershell
.\scripts\build-ghc.ps1        # GHC com runtime e skills, sem setup
.\scripts\build-installer.ps1  # GHC e setup completo
```

O GHC é colocado em uma pasta exclusiva dentro de `dist`; o setup recebe nome
exclusivo. Ambos os comandos exibem o caminho final e preservam builds anteriores.
O setup final inclui o sufixo `PythonVista` no nome; verifique-o como indicado
nesta seção.

O build inclui a DLL de compatibilidade fornecida com PythonVista e as DLLs
redistribuíveis x86 da Universal CRT do Windows SDK em cada executável e no
runtime separado; o caminho do SDK pode variar. A adaptação de PyInstaller
direciona as chamadas de enumeração de módulos para `PSAPI.dll`, evitando
imports incompatíveis no Vista.
Esse patch é específico do PyInstaller 6.22.3 e não altera PythonVista.

## Testes

Na raiz do repositório:

```powershell
$env:PYTHONPATH = "app"
python -m unittest discover -s app\tests -v
python -m unittest discover -s installer\tests -v
```

Os testes do instalador usam uma pasta temporária e não exercitam a integração
real com o Registro, atalhos, bandeja ou inicialização do Windows. Também não
testam login, chat ou imagens contra o serviço real.


## Nome do aplicativo

GHC Multi-AI é o aplicativo do projeto **General Harness Core (GHC)**.
O executável continua sendo `GHC.exe`. Para o histórico do nome, consulte o
[README do projeto](../README.md#origem-do-nome).
