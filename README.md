# GHC Multi-AI

## Propósito do projeto

GHC Multi-AI é o aplicativo para Windows do projeto **General Harness Core (GHC)**.
Ele reúne o chat do GitHub Copilot, arquivos, skills e ferramentas locais para
auxiliar em tarefas de desenvolvimento em computadores novos e antigos.

## Versões do Windows compatíveis

Versões desktop, conforme testes relatados:

- Windows Vista SP2 — 32 e 64 bits
- Windows 7
- Windows 8
- Windows 8.1
- Windows 10
- Windows 11
- Windows Server (requer validação específica).

## Softwares adicionais necessários

Para usar o chat, são necessários conexão com o GitHub e uma conta com acesso
ao GitHub Copilot. Os modelos e recursos disponíveis dependem da conta e do
serviço. O instalador, quando disponível, fica na página de
[releases](https://github.com/azevedosgustavo/GHC/releases).

## Recursos existentes na versão atual

- **Conta e chat:** login no GitHub por código de dispositivo, respostas em
  streaming e seleção manual ou automática de modelos disponíveis na conta.
- **Conversas:** histórico local, conversas temporárias, arquivamento,
  desarquivamento e exclusão.
- **Anexos:** texto, imagens PNG/JPEG/GIF/WebP, PDF com texto, DOCX e XLSX;
  colagem de imagens com Ctrl+V e remoção de anexos. PDFs de até 20 MiB;
  demais arquivos de até 2 MiB cada e 4 MiB no total. Limite combinado:
  20 MiB por mensagem.
- **Pasta de trabalho:** leitura de arquivos e pastas para auxiliar nas
  tarefas; pasta configurável para cópias de anexos permanentes.
- **Skills:** instruções padrão e locais, descoberta e carregamento sob
  demanda; gerenciamento de ativação e parâmetros de skills adicionadas.
  Inclui a skill `sys-installed-apps`, que consulta e mantém um inventário
  local de ferramentas instaladas.
- **Documentos:** skills para orientar a criação de PDF, Word e Excel sem
  exigir Microsoft Office, sujeita às permissões de execução.
- **Painel de conversa:** visualização de texto extraído de anexos e de
  páginas web após confirmação, com opção de copiar o conteúdo para o chat.
- **Comandos:** execução de código e scripts Python, CMD e PowerShell;
  modos **Somente bate-papo**, **Manual** e **Piloto automático**.
- **Interface:** temas claro, escuro e sistema, cor de destaque Aero quando
  disponível, bandeja do sistema, operação em segundo plano.
- **Idiomas:** interface disponível em português do Brasil e inglês.
- **Sobre e ajuda:** o botão `? Sobre` mostra as versões do Windows e do GHC,
  consulta a última release no GitHub e reúne links para o manual, suporte, site
  e repositório. O link de licença só é habilitado quando um `License.md` com
  conteúdo estiver publicado no GitHub.
- **Chat multilíngue:** escreva em qualquer idioma; o modelo é orientado a responder no idioma configurado. As instruções internas são em inglês.
- **Configurações:** modelo, idioma da interface (com aviso de reinício ao
  alterar), instruções pessoais, limite de contexto, fontes, navegador, pasta
  de arquivos e modo de permissão.
- **Instalador:** requer Windows Vista SP2 ou superior, cria um inventário
  inicial de aplicativos instalados e oferece, a partir do Windows 8.1, um
  runtime Python mais recente como opção experimental. Na branch v0.2.0, o
  setup e o desinstalador também usam português ou inglês; no Vista SP2 e
  Windows 7, o setup pode oferecer o download opcional do Supermium.
- **Terminal:** cliente de linha de comando como alternativa à interface gráfica.
- **Atualizações:** consulta manual de releases e download do instalador pelo
  tray; o instalador é executado manualmente. Após instalar uma atualização,
  o setup apresenta o changelog da release do GitHub quando disponível. Se não
  conseguir acessar o GitHub ou não houver changelog, a instalação continua
  normalmente e informa que o GHC foi atualizado, junto de eventuais avisos.

Comandos não são isolados: no modo Manual exigem confirmação e no Piloto
automático podem executar sem confirmação individual. O modo Somente bate-papo
ainda permite ler arquivos da pasta de trabalho.

Consulte o [guia do GHC](app/guia.md) para detalhes de uso, permissões,
privacidade, instalação, compilação e testes.

## Origem do nome

Nas primeiras versões, GHC significava *GitHub Copilot Harness*. Com a v0.2.0,
o projeto mantém a sigla e adota o nome **General Harness Core**. O nome do
aplicativo, **GHC Multi-AI**, reflete o plano de integrar outros motores de IA
em versões futuras. Na v0.2.0, a integração continua sendo com o GitHub Copilot.