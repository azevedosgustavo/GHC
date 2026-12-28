---
name: ghc-development

description: Use ao desenvolver, corrigir, testar, revisar ou compilar o GHC Multi-AI, aplicativo Windows do projeto General Harness Core (GHC), gerar seu instalador ou avaliar a segurança das dependências.
---

# Especialista em desenvolvimento do GHC

Use esta skill ao trabalhar no código, na interface, no instalador, na
documentação ou na distribuição do GHC. Antes de agir, confira o estado atual
do repositório, os requisitos do pedido e as instruções aplicáveis. Consulte
as fontes indicadas abaixo: detalhes podem mudar entre versões.

## Direção do produto

- Na v0.2.0, **General Harness Core (GHC)** é o projeto e **GHC Multi-AI** é o
  aplicativo para Windows. **GitHub Copilot** é a integração atual, não o nome
  do produto. Não anuncie motores planejados como disponíveis nem renomeie
  identificadores técnicos como `GHC.exe`, `C:\GHC` e `ghc.sqlite3` ao atualizar a marca.
- Preserve chat, arquivos, skills, modos de permissão e operação em segundo
  plano. Diferencie recursos implementados de ideias e issues futuras.
- O usuário confirmou o funcionamento do build oficial com PythonVista 3.15.3
  x86 no Windows Vista SP2 de 32 bits. Registre essa configuração específica;
  não infira validação de outros Windows, arquiteturas, funcionalidades ou
  dependências a partir desse resultado. Windows Server requer validação própria.
- O usuário também relatou fluxos do GHC no Windows 7 x86; não converta esses
  fluxos manuais em compatibilidade geral. A issue #66 ainda pede validação no
  Windows 7 e 11 e testes das dependências e APIs enumeradas nela.
- PythonVista 3.15.3 x86 é a versão oficial do interpretador de desenvolvimento
  e build do GHC e dos runtimes que o setup inclui. O build oficial usa
  PyInstaller 6.22.3 com bootloader adaptado e Universal CRT x86. Não rotule
  PythonVista como experimental ou em homologação. O runtime Python.org
  opcional do instalador, disponível a partir do Windows 8.1, é uma função
  separada e continua experimental.
- PythonVista não é recomendação para substituir o Python global do usuário.
  Para desenvolver outras aplicações, recomende uma instalação oficial
  Python.org compatível com o Windows de destino, conforme o README e a matriz
  da issue #66 (Python 3.7 no Vista, 3.8 no Windows 7/8, 3.11 no 8.1 e a mais
  recente compatível no Windows 10/11); confirme suporte e dependências.
- Confirme compatibilidade real do Python e das dependências com cada Windows.
  Suporte do aplicativo não deve ser inferido apenas do suporte do Python.

## Onde procurar

- `README.md`: apresentação e recursos; `app/guia.md`: uso, limitações,
  segurança, build e testes; `app/README.md`: execução e dados locais;
  `installer/README.md`: empacotamento e artefatos do instalador.
- `app/harness/gui.py`, `theme.py`, `tray.py`, `uiTranslations.py`: interface
  Tkinter, temas, adaptação visual, bandeja e traduções da UI carregadas de
  `app/locales/ui/` (`pt-BR.json` e `en-US.json`). Preserve a experiência e
  teste mudanças visuais e de idioma.
- `agent.py`, `tools.py`, `client.py`, `model_router.py`: ciclo do agente,
  ferramentas, serviço Copilot e seleção/fallback de modelos.
- `attachments.py`, `managed_files.py`, `canvas.py`: anexos, cópias
  gerenciadas e painel textual de conversa.
- `skills.py` e `app/skill/`: descoberta e carregamento de skills do GHC.
  `.github/skills/` contém skills de desenvolvimento para o Copilot no VS Code;
  não confunda os dois mecanismos.
- `auth.py`, `storage.py`, `settings.py`, `resources.py`: autenticação,
  histórico, preferências e resolução de caminhos (incluindo `locale_path`).
- `installer/build.py`, `installer/installer/`, `installer/tests/`: montagem,
  instalação e testes do setup. `app/harness/__init__.py` define a versão.
- `installer/installer/python_runtime.py`, quando presente na branch: detecção
  do Windows e preparação do runtime Python.org opcional e experimental.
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
  `app/skill/sys-criacao-de-skills.md` antes de mudar esse comportamento.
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
  o idioma ativo na inicialização para economizar RAM e disco. Na branch
  `v0.2.0`, a interface e o tray já usam `app/harness/uiTranslations.py` com
  `app/locales/ui/{pt-BR,en-US}.json` (fallback *lazy* para `en-US`, chave
  `language` em `settings.json`, aviso de reinício ao alterar). A implementação
  da #38 usa `app/harness/sysTranslations.py` com um único catálogo interno
  `app/locales/system_prompts/en-US.json`; não duplique prompts por idioma da UI.
  GUI e CLI aceitam pedidos em qualquer idioma e orientam o modelo a responder
  no configurado. Aplique a política na requisição, sem migrar o histórico nem
  traduzir instruções pessoais, conteúdo citado, caminhos ou argumentos de ferramentas.
  Mantenha idioma e permissões no harness; procedimentos ficam nas skills `Sys`
  carregadas por intenção e ID exato. Nenhuma skill autoriza execução. No modo
  Somente bate-papo, diferencie ler texto no workspace de abri-lo em outro aplicativo.
  Use o aviso localizado do harness, sem fixar a resposta na língua da skill.
  Preserve valores internos persistidos (como
  `AUTO_MODEL` `"Automático (GHC)"`, chaves de tema/permissão e prefixos de
  anexos no SQLite). Novas skills do GHC devem ser escritas preferencialmente
  em inglês conciso, preservando as skills existentes até validação individual.
- Para novas telas secundárias e redução de RAM, prefira *lazy import* estático
  validado no build com PyInstaller 6.22.3, recursos/imagens locais à janela com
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
- Em testes que comparam mensagens traduzidas, selecione o idioma esperado e
  restaure o catálogo anterior ao terminar. Para testar a detecção, simule o
  idioma na API do Windows, não na função cuja decisão está sendo verificada.
  Ao alterar saídas de ferramentas ou erros em `app/locales/system_prompts/` ou
  `app/locales/ui/`, revise asserções tanto em `app/tests/` quanto em
  `installer/tests/` (ex.: `test_installer.py` verifica diretamente a saída de
  `tools.run_python_script`). Em testes que chamam `cli.main()`, inclua
  `"language"` nas configurações simuladas e restaure o catálogo ativo com
  `addCleanup`, pois `init_from_settings()` redefine o idioma global para
  `en-US` quando a chave está ausente.
- Em execuções locais dos testes (`app/tests` e `installer/tests`), monitore
  periodicamente (ex.: a cada 60s): no Windows, o processo do `unittest` pode
  permanecer aberto após imprimir o resumo final. `GuiPromptTest` também grava
  em `settings.json.tmp` no perfil do usuário quando `USERPROFILE` não é
  isolado.
- Para homologar a #38, use dados fictícios, entrada e idioma configurado
  diferentes, e verifique a seleção da skill, a confirmação Manual e a recusa
  sem execução. Testes simulados não comprovam seleção pelo modelo real nem
  economia de tokens; compare o mesmo modelo, contexto e tarefa antes de alegá-la.
- Em testes do CI Windows, evite nomes de arquivo reservados do Windows
  (`AUX`, `CON`, `NUL`, `PRN`, `COM1`–`COM9`, `LPT1`–`LPT9`), inclusive quando
  houver extensão; por exemplo, `aux.txt` não é um nome seguro. Testes de
  codificação OEM devem considerar a página de código do runner e não presumir
  que caracteres acentuados possam ser codificados por `"oem"` em toda máquina.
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
- O PythonVista dentro de `GHC.exe` e o runtime `python-runtime` são cópias
  distintas, originadas do ambiente de build e com propósitos diferentes.
  O segundo executa scripts; confirme seu `PYTHONHOME`, imports e execução
  real em ambiente temporário. A opção Python.org do setup não substitui o
  Python embutido no executável.
- Ao revisar dependências (issue #75), confira os marcadores de versão do Python
  em `app/requirements.txt`, os pacotes de `installer/requirements.txt` e o que
  o setup efetivamente distribui ou instala. Lembre-se de que o runtime opcional
  em `installer/installer/python_runtime.py` instala `PACKAGES` sem pin direto
  do PyPI (não reflete os pins de `app/requirements.txt`). Cruze as versões com
  avisos do PyPI/GitHub e distinga pacote afetado de funcionalidade usada pelo
  aplicativo. Como o Dependabot Alerts avalia a branch padrão (`main`) e não
  branches de desenvolvimento, use a API em lote do OSV
  (`https://api.osv.dev/v1/querybatch`) para auditar os pins de uma branch
  antes do merge. Valide correções nos runtimes e Windows envolvidos; não
  extrapole uma análise da branch para um instalador publicado sem verificar
  seu conteúdo.
- Antes de instalar software, alterar o sistema ou encerrar processos, obtenha
  a autorização necessária e identifique precisamente o alvo. Não altere o
  runtime privado do GHC para preparar o ambiente de desenvolvimento.

## Compilação e instalador

Para builds locais PythonVista, use `scripts\build-ghc.ps1` para gerar o GHC
com runtime e skills, ou `scripts\build-installer.ps1` para gerar o setup
completo. Ambos leem `.env` local (modelo `.env.example`), incluindo os caminhos
de build e dist; não exponha nem versione esse arquivo. Confirme que PythonVista
3.15.3 x86, o código-fonte do PyInstaller com bootloader adaptado e a Universal
CRT x86 configurados ainda existem. Os scripts não instalam dependências nem
compilam o bootloader. O caminho `OK:` identifica o resultado exclusivo do build.
O primeiro gera uma pasta local do aplicativo; não cria um ZIP portátil. O
segundo gera o setup completo.

Quando o usuário solicitar um build, use os scripts da raiz e o ambiente
PythonVista configurado no `.env`. Antes, confirme os caminhos, versão e
arquitetura do interpretador, `pip check`, PyInstaller, patch aplicado e
bootloader x86. Se uma ferramenta estiver ausente, procure um ambiente já
preparado e valide-o; não instale software nem altere runtimes sem autorização.

```powershell
.\scripts\build-ghc.ps1
.\scripts\build-installer.ps1
```

O script de build produz artefatos com nomes exclusivos nos diretórios `build`
e `dist` configurados. Confira o caminho `OK:` e o código de saída; não selecione
um instalador antigo por engano e não substitua nem remova builds anteriores.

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

## PythonVista, runtime e issue #66

- O setup inclui PythonVista 3.15.3 x86 como runtime padrão, além da cópia
  Python usada pelo `GHC.exe`. Não altere o Python global do usuário.
- O instalador mantém uma opção desmarcada que baixa Python.org para scripts
  em sistemas selecionados a partir do Windows 8.1. Essa alternativa tem
  versões e hashes fixados, exige TLS/pacotes disponíveis e continua
  experimental; preserve download verificado, ativação após teste e rollback.
- A issue #66 trata a migração de runtime, arquitetura x86, Universal CRT,
  dependências, APIs e atualização KB3063858/KB2533623. O usuário confirmou
  funcionamento de um build no Vista SP2 x86. Windows 7/11 e os outros itens
  da matriz da issue não devem ser considerados validados por essa confirmação.
  Itens pendentes incluem imports e recursos de Tkinter, Pillow, SSL/TLS,
  PDF/DOCX/XLSX, SQLite e DPAPI; redirecionamento WOW64/inventário de apps;
  sandbox por AppContainer ou Job Objects e APIs de Aero/DWM. A atualização
  do Windows é pré-requisito, não algo que o GHC deva instalar.
- A motivação de desempenho, segurança e RAM é uma hipótese da issue, não
  resultado medido. Não afirme ganho de desempenho ou redução de memória sem
  medições comparáveis.
- O payload do setup é ZIP. Um teste anterior com outra compressão gerou um
  alerta heurístico do Kaspersky; a causa não foi comprovada e o usuário
  informou resultado limpo em uma varredura posterior do setup ZIP. Não
  apresente nenhum desses relatos como prova conclusiva e não mude a compressão
  sem pedido.
- O GitHub Actions publica somente o setup; não publique runtime separado nem
  ZIP portátil. A pasta de build local do GHC não é um artefato portátil de
  release.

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
- Para homologar uma branch de milestone sem mesclá-la à `main`, confirme o
  gatilho de branch no workflow e mantenha a validação separada da publicação:
  no fluxo atual, o push em `v0.2.0` roda build/testes e publica um artefato do
  Actions, enquanto um tag como `v0.2.0-rc.1` também aciona a publicação da
  release como pré-release. A versão em `app/harness/__init__.py` precisa
  corresponder à parte `X.Y.Z` do tag.
- Um commit local ou `git pull` não dispara esse workflow. Após um push autorizado,
  confira a execução pelo SHA enviado. Em caso de falha, identifique a primeira
  etapa que falhou; um aviso de runtime Node.js de uma action não é, por si só,
  falha do build nem vulnerabilidade do aplicativo distribuído.
- No fluxo atual, o workflow `build` roda em `push` de tags `v*`; aprovação ou
  merge de PR, por si só, não inicia a publicação. Após o merge da versão,
  confirme que `vX.Y.Z` ainda não existe, crie-o no commit mesclado e envie-o
  para iniciar testes, build, smoke test e publicação automática. `workflow_dispatch`
  pode executar o build, mas a etapa de publicação só roda para refs de tag.
  A configuração publica somente `GHC-Setup.exe`, com runtime incluído.
- Após enviar o tag, acompanhe a execução na aba **Actions** e só declare a
  release concluída quando o workflow terminar com sucesso e a página **Releases**
  mostrar o tag e os assets esperados. PR aprovado/mesclado e tag enviado não
  são, por si só, evidência de release publicada.
- A API `/releases/latest` e o teste manual confirmaram que o atualizador não
  oferece uma pré-release enquanto a última release estável continua anterior.
  Remover uma release no GitHub remove seu asset de instalador, mas não remove
  o tag. Builds de branch também podem deixar o instalador disponível em
  **Actions artifacts**; se o pedido for impedir novos downloads, remova os
  artefatos dos runs de teste além da release e verifique ambos os locais.
- Ao anexar capturas a issues, confira cada imagem para dados pessoais,
  conversas ou documentos antes do upload; prefira recortes que mostrem apenas
  a evidência necessária. Se o usuário pedir encerramento com critérios ainda
  pendentes, registre explicitamente esses limites no comentário e não declare
  homologação integral.
- Consulte as issues atuais antes de assumir prioridades ou implementar
  melhorias futuras. Planejamento de automação visual, otimização de RAM e
  acesso ao Sobre deve ser distinguido do que já foi entregue.
