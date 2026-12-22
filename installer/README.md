# Instalador e build do GHC Multi-AI

Esta pasta contém o processo de empacotamento, o código do instalador e
desinstalador, os requisitos e os testes. O build oficial usa PythonVista
3.15.3 x86 e PyInstaller 6.22.3 com o bootloader Windows adaptado pelo patch
do repositório. O PythonVista é incluído no GHC; não é necessário instalá-lo
globalmente nas máquinas de destino.

## Builds locais

Configure o `.env` na raiz do repositório a partir do `.env.example`. Os
scripts locais usam os caminhos configurados para PythonVista, a fonte do
PyInstaller adaptada, Universal CRT, build e saída:

```powershell
.\scripts\build-ghc.ps1
.\scripts\build-installer.ps1
```

O primeiro gera uma pasta exclusiva do aplicativo GHC para desenvolvimento;
não cria nem publica um pacote portátil. O segundo gera um
`GHC-Setup-v...-PythonVista-...exe` com nome exclusivo. Ambos preservam os
artefatos anteriores. `GHC_BUILD_DIR` e `GHC_DIST_DIR` usam por padrão
`installer\build` e `installer\dist`. O `.env` é local e está ignorado pelo Git.

Os scripts pressupõem que o ambiente PythonVista, os requisitos pip, a fonte
do PyInstaller com o bootloader x86 compilado, as ferramentas C++ do Visual
Studio e a Universal CRT x86 do Windows SDK já estejam preparados. Eles não
baixam nem instalam esses pré-requisitos. Consulte o
[guia de build](../app/guia.md) para aplicar o patch e preparar o ambiente.

## Runtime e publicação

O build empacota PythonVista no `GHC.exe` e copia um runtime PythonVista
separado para os scripts das ferramentas. São cópias distintas, com propósitos
diferentes, derivadas do mesmo interpretador. O instalador mantém uma opção
opcional e desmarcada para baixar Python.org em Windows 8.1 ou superior; esse
runtime é independente do PythonVista e continua experimental.

O setup empacota `installer/locales/pt-BR.json` e `en-US.json` no mesmo
executável usado para instalação e desinstalação. Em Vista SP2 e Windows 7,
o download opcional do Supermium usa artefatos e SHA-256 fixados em
`installer/legacy_browser.py`; atualizações dessa versão exigem conferência dos
artefatos oficiais e testes nos sistemas de destino.

As releases publicam somente o instalador, com os dois runtimes incluídos.
Não se publica um arquivo de runtime separado nem ZIP portátil do GHC. O
payload do setup usa ZIP; um experimento anterior com outro formato foi
revertido depois de um alerta heurístico de antivírus. A causa do alerta não
foi comprovada e, posteriormente, o usuário informou que uma análise do setup
ZIP não detectou vírus.

O usuário confirmou que um build com PythonVista funciona no Windows Vista
SP2 x86. Isso não conclui os testes restantes da issue #66 no Windows 7/11 e
com dependências específicas, nem comprova que o workflow de release foi
executado com sucesso.

Para desenvolvimento, os scripts `scripts\build-ghc.ps1` e
`scripts\build-installer.ps1` usam caminhos configurados no `.env` local;
consulte o guia para preparar o ambiente PythonVista.