# Registro de desenvolvimento

> **Repositório novo:** em 2026-12-20 o projeto recomeçou com um único commit, sem o histórico anterior. Os códigos de commit, branches, tags e releases citados até essa data pertencem ao repositório antigo. Os manuais em PDF da 0.29.0 também ficaram nele.

> **Capturas locais:** desde 2026-12-20, `logs/screenshots/` fica fora do Git. Os links históricos para capturas foram preservados e funcionam apenas onde a cópia local existe. Imagens selecionadas para o README ficam em `docs/images/`. O arquivo de `output/` também é local; backups externos foram conferidos antes da retirada do índice.

## 2026-12-20 · Organização extraordinária do repositório — início

- **Autorização:** itens 1–15 e requisitos complementares da mensagem do usuário nesta sessão; trecho literal e limites registrados em CURRENT_STATE. Nenhuma etapa numerada foi iniciada.
- **Git:** `.git` restaurado a partir de clone temporário do remoto público. 512 arquivos locais idênticos aos blobs de `35b542c`; cache do índice reconciliado sem alterar os arquivos e status limpo confirmado. Branch `chore/repo-cleanup`; identidade local Gabriel Maggioni / endereço noreply fornecido pelo usuário.
- **Preservação:** backup externo de 363 PNGs e um `.blend`, com contagens e SHA-256 conferidos antes de `git rm --cached`. Cópias locais mantidas e ignoradas. Imagem real do README copiada sem alteração para `docs/images/`. PDFs e GPL preservados.
- **Organização:** exemplos e instruções movidos para `agent/`; estado anterior arquivado integralmente em `agent/context/CURRENT_STATE_HISTORY.md`, mantendo o diretório e os links relativos. Guias atualizados para 0.39.3, exportação planejada explicitada, procedências desconhecidas registradas.
- **Validação inicial:** build validado no Blender 5.3.0; suíte parou na chamada de bake sem pasta. Matriz individual executada contra snapshot preservado, sem interromper nos erros. MCP inspecionou somente a sessão original vazia, não salva. Resultados finais serão registrados na entrega.

## 2026-12-09 · Etapa 01

- **Início.** `git status --short --branch` retornou ausência de repositório. Foram lidos `AGENTS.md`, `ROADMAP.md`, `prompts/01_preparacao.txt` e os modelos de documentação e logs. O pacote não trazia aprovações registradas.
- **Estrutura.** `git init --initial-branch=main`. Foram criados `.gitignore`, `README.md`, `CHANGELOG.md`, os documentos em `docs/`, os logs e a estrutura de código, scripts, testes e distribuição. As pastas vazias usam `.gitkeep` para aparecer no checkout.
- **Validação.** O MCP identificou a instalação e capturou a viewport. Uma instância Blender em segundo plano renderizou a cena de fábrica com Eevee e com Cycles configurado para CPU. Os procedimentos e resultados estão em [TEST_LOG.md](TEST_LOG.md).
- **Entrega.** A regra de liberação da etapa 02 foi explicitada em `AGENTS.md`. O roadmap e o log de aprovações registram **AGUARDANDO APROVAÇÃO**. Commit de preparação `e285aa3492bb3c1150032569e8031131f24279ae` em `main`.
- **Aprovação humana.** O usuário aprovou explicitamente a etapa 01 e solicitou a execução do prompt de fundação. A aprovação foi registrada em [APPROVALS.md](../agent/context/APPROVALS.md) e no [roadmap](../agent/context/ROADMAP.md).

## 2026-12-09 · Etapa 02

- **Início.** Consultados `git status --short --branch`, `git log`, `AGENTS.md`, `ROADMAP.md`, `prompts/02_fundacao.txt` e os logs. O commit `06115e5` registra a autorização da etapa 01.
- **Implementação.** Criados manifesto e licença da extensão, ciclo de registro e recarga, quatro painéis nativos informativos, scripts de build e teste, testes unitários e integração com o ZIP em perfis temporários.
- **Validação.** `scripts/build.py` validou fonte e pacote. `scripts/test.py --screenshots logs/screenshots/02_fundacao` validou o ciclo de vida, preservou os dados verificados da cena de teste e gerou evidências da interface. O MCP confirmou o estado da sessão ativa e leu os cabeçalhos das capturas gravadas no projeto. Os detalhes estão em [TEST_LOG.md](TEST_LOG.md).
- **Entrega.** `dist/texture_studio-0.1.0.zip`. SHA-256 `43d713777d0f2461a408e908119e8f51489552ad147f81910835eb2f51302a00`. Commit de implementação `82fceb90fbcadd9df7f7d5fbebed10a166496527`. Estado **AGUARDANDO APROVAÇÃO**.
- **Aprovação humana.** O usuário aprovou a etapa 02 e autorizou a etapa seguinte. A manifestação foi registrada em [APPROVALS.md](../agent/context/APPROVALS.md) e no [roadmap](../agent/context/ROADMAP.md).

## 2026-12-09 · Etapa 03

- **Início.** Foram conferidos o estado Git, o roadmap, o prompt, as regras do projeto e os logs. A aprovação da etapa 02 foi registrada no commit `e06636a`.
- **Implementação.** `materials.py` compõe o grupo PBR e gerencia atribuições. `operators.py` expõe criação e restauração. `ui.py` edita os canais do grupo no slot ativo. O manifesto passou à versão 0.2.0.
- **Validação.** `scripts/build.py` validou a fonte e o ZIP. `scripts/test.py --screenshots logs/screenshots/03_materiais_pbr` validou a fundação, os materiais, a persistência, os renders e a viewport em perfis isolados. Um teste separado reinstalou a versão 0.2.0 sobre a 0.1.0. O MCP conferiu a sessão ativa e leu os cabeçalhos dos PNGs do projeto.
- **Entrega.** `dist/texture_studio-0.2.0.zip`. SHA-256 `6554fd3e3cb55c76a3cdbc982b629998832bcc091016e67bf508d43295e4e237`. Commit de implementação `0e896561acb0e75a7cfaab3581fcbcae5ce9c0c5`. Estado **AGUARDANDO APROVAÇÃO**.
- **Aprovação humana.** O usuário aprovou a etapa 03 e autorizou a etapa 04. A manifestação foi registrada em [APPROVALS.md](../agent/context/APPROVALS.md) e no [roadmap](../agent/context/ROADMAP.md).

## 2026-12-09 · Etapa 04A

- **Início.** Consultados o estado Git, o roteiro exclusivo da etapa 04 e os logs. O commit `3c13843` registra a aprovação da 03. A etapa 04 foi dividida em Fill Layers e composição (04A) e grupos e cópia entre materiais (04B), com aprovação em cada entrega.
- **Implementação.** `layers.py` implementa a pilha nativa e a composição por canal. Operador com Undo e lista nativa expõem criação, exclusão, duplicação, ordenação, nomes, visibilidade, opacidade e seleção de canais.
- **Validação.** `scripts/build.py` validou o manifesto e o ZIP. `scripts/test.py --screenshots logs/screenshots/04a_fill_layers` exercitou regressão PBR, composição e persistência, além de Undo/Redo em instância gráfica separada. O teste de atualização partiu de um material criado na 0.2.0.
- **Entrega.** `dist/texture_studio-0.3.0.zip`. SHA-256 `cf50fe6076986c6d6c23244a01eef9f7947469a00c8a13efbd89b27bb63cdf82`. Commit de implementação `db389c565445ddb9f7b52b43174ca09f1d507cdb`. Estado da subetapa **AGUARDANDO APROVAÇÃO**.
- **Aprovação humana.** O usuário aprovou a entrega 04A e solicitou a 04B. A manifestação foi registrada no [roadmap](../agent/context/ROADMAP.md) e em [APPROVALS.md](../agent/context/APPROVALS.md).

## 2026-12-09 · Etapa 04B

- **Início.** Conferidos Git, regras, roadmap, logs e o roteiro `prompts/04_camadas.txt`. A aprovação da 04A foi registrada no commit `c8c43a5`.
- **Implementação.** `layers.py` implementa hierarquia com um nível de agrupamento, mistura por grupo, operações estruturais e cópia independente. `operators.py` e `ui.py` expõem criação de grupos, transferência de membros e diálogo de cópia para outro material.
- **Validação.** O build validou manifesto e ZIP. O teste incluiu atualização de um `.blend` da 0.3.0, regressões da 04A, composição e render dos grupos, cópia, persistência e interface em instância separada. Os resultados estão em [TEST_LOG.md](TEST_LOG.md).
- **Entrega.** `dist/texture_studio-0.4.0.zip`. SHA-256 `31f4ca8385694dc216c4dd9d1d3f3d0ad4b049525e2791c9e758271af2ebd004`. Commit de implementação `3d2f7fca21be9dbb6704a161957a5161973b5aac`. Estado **AGUARDANDO APROVAÇÃO**.
- **Aprovação humana.** O usuário autorizou a próxima etapa após a entrega da 04B. O roadmap e o log de aprovações registram a etapa 04 como aprovada.

## 2026-12-09 · Etapa 05A

- **Início.** Conferidos Git, regras, logs, roadmap e `prompts/05_mascaras.txt`. O commit `6bd1134` registra a aprovação da etapa 04. O trabalho foi dividido em máscaras (05A) e mesclagem por canal, normal e bump (05B).
- **Implementação.** `masks.py` mantém duas fontes por grupo nativo, com inversão, composição e controle de opacidade. Operadores de máscara e de carregamento ficam na aba Layers. A pilha preserva as máscaras na duplicação e na cópia. Preview Mask e Return to Material alternam a saída entre máscara e material composto.
- **Validação.** Build oficial, regressão da fundação ao sistema de camadas, atualização de um `.blend` 0.4.0, renders de máscara e persistência de imagens empacotadas. O fluxo gráfico em instância isolada registrou metal e ferrugem e a visualização em cinza. Consulte [TEST_LOG.md](TEST_LOG.md).
- **Entrega.** `dist/texture_studio-0.5.0.zip`. SHA-256 `b8e16b4d77a4fbac76aefafad3a8cca6c122da635b07ad5a229f516337a7715f`. Commit de implementação `a46f3de07584672cb04dd2708448e46250e04835`. Estado **AGUARDANDO APROVAÇÃO**.
- **Aprovação humana.** O usuário aprovou a 05A após a explicação da prévia de máscara e autorizou a continuação da etapa 05.

## 2026-12-09 · Etapa 05B

- **Início.** Conferidos Git, regras, logs, roadmap e `prompts/05_mascaras.txt`. O commit `bbfe46d` registra a aprovação da 05A.
- **Implementação.** `blends.py` diferencia cor, escalares e normais tangentes. A pilha mantém a contribuição de máscara e opacidade, enquanto a interface expõe os modos por canal da Fill Layer. O Bump nativo continua após a conversão Normal Map.
- **Validação.** Build oficial, regressões, atualização de um `.blend` mascarado da 0.5.0, amostras lineares de cor, escalares e normais, resposta do Bump e render após reabrir em Cycles CPU. A interface foi testada em instância separada, preservando a cena ativa.
- **Entrega.** `dist/texture_studio-0.6.0.zip`. SHA-256 `e7f49e9e948221f27514e1469712f2e68a4da0ed44995ff5efa9edc473f4f234`. Commit de implementação `5814392e059ce79de6c8446fd60d3a3b25ecd3cd`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-09 · Correção de desempenho da 05B

- **Reprodução.** O usuário relatou material branco temporário ao ocultar máscaras e ao adicionar camadas ou máscaras. A inspeção via MCP encontrou quatro camadas mascaradas no cubo de teste, com 56 a 60 nós em cada definição Fill. A mesma cena foi copiada para teste com `bpy.data.libraries.write`, mantendo a sessão ativa intacta.
- **Implementação.** As fontes podem ser desligadas sem refazer suas ligações. A saída isolada passa a usar uma chave numérica reutilizável. As novas camadas constroem RNM sob demanda e o sincronizador escreve somente propriedades alteradas. **Optimize Preview** adapta as árvores anteriores na pilha selecionada.
- **Validação.** `scripts/build.py`, `scripts/test.py` e `verify_preview_performance.py` compararam saídas e topologia. A cópia do cubo foi renderizada antes e após migrar quatro definições Fill e quatro máscaras. As amostras coincidiram. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.6.1.zip`. SHA-256 `50a776e66c05c46d3f5b31ed8f47eaef1678555bdfc66655ca992a752e205793`. Commit de implementação `13bdaf697eb597d3b5c0e2564440774092f102cf`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-09 · Otimização da viewport da 05B

- **Reprodução.** O usuário relatou que a demora persistia e autorizou otimizar. O Blender MCP identificou o Roundcube sem arquivo salvo, Eevee em Material Preview e o backend Vulkan na Radeon RX 6600. A cena ativa foi consultada. A edição e as capturas ocorreram em perfis descartáveis.
- **Implementação.** `layers.py` passa canais desativados direto entre camadas e preserva a conversão inicial de Normal. `operators.py` e `ui.py` ligam as caixas de seleção ao operador que atualiza as rotas. `masks.py` guarda a habilitação nos sockets da instância e migra controles anteriores no **Optimize Preview**.
- **Validação.** A suíte confirmou composição, cópia, persistência, máscaras, normal e relevo, além da migração com amostras idênticas. O teste isolado confirmou que Vulkan ainda apresenta espera semelhante entre as versões e que OpenGL apresentou a menor latência local. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.6.2.zip`. SHA-256 `f5761cf23667ee8dfb270e2c0e8d1eff7732e8cd6b3216dadd640e3fbd912914`. Commit de implementação `9d5f5fd55823ce8f1bb352aaa399d9ee76e5ee91`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-09 · Planejamento da etapa 19

- O usuário solicitou uma etapa incremental de presets após a última etapa do roadmap. A etapa 19 ficou planejada após o empacotamento final, com três entregas sujeitas a aprovação. O prompt detalha materiais PBR, acabamentos e máscaras, e padrões repetíveis. [Etapa 19](../agent/prompts/19-ETAPA.txt)
- Revisão documental de ordem, links e critérios de aceitação. Testes no Blender e geração de ZIP se aplicam às futuras entregas dos presets.

## 2026-12-10 · Etapa 06A · Texturas procedurais

- **Início.** A aprovação da 05B (0.6.2) e a autorização para executar `prompts/06_procedurais.txt` foram registradas no commit `2aafedd`.
- **Critérios.** Os oito padrões devem produzir variação visível em uma Fill Layer. As coordenadas e os controles devem ficar na barra N. Ajustar valores deve preservar as ligações, e os grupos copiados e salvos devem manter seu resultado.
- **Implementação.** `procedural.py` cria a fonte nativa e mantém o estado no grupo, associado ao UUID da camada. `layers.py` integra cópia e remoção. `operators.py` e `ui.py` permitem selecionar o tipo, ajustar parâmetros e controlar o relevo pela aba Procedural.
- **Validação.** `verify_procedurals.py` mede a composição em Eevee e a persistência em Cycles CPU. Na interface OpenGL, o roteiro recolhe Layers, ativa Relief por clique e abre Mapping e Color Ramp. A sessão ativa foi consultada pelo MCP em leitura. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.7.0.zip`. SHA-256 `1050b62cb6eea366516a6b08bc4a174f7bd97524ef23d3e395c961066709128a`. Commit de implementação `db56e1d4eaad9af04d8bba67e8c1328b46024965`. Estado **AGUARDANDO APROVAÇÃO**. [Teste manual](../docs/TESTING.md#etapa-06a--texturas-procedurais)

## 2026-12-10 · Workspace Texture Studio

- **Escopo.** Direção e implementação inicial autorizadas pelo usuário no registro `285220a`. A entrega usa a funcionalidade da 0.7.0 e mantém a barra N nos Workspaces convencionais. Pintura e presets seguem as etapas previstas.
- **Critérios.** Abrir o Workspace pelo botão da barra N sem trocar a cena, reutilizar o layout, editar o mesmo material nos dois painéis e preservar seleção e valores ao trocar de aba e reabrir o arquivo.
- **Implementação.** `workspace.py` acrescenta o operador de abertura. `assets/workspace.blend` contém o layout e `scripts/create_workspace_template.py` reproduz sua geração. Layers e Procedural compartilham o código de desenho e os operadores. O Asset Browser inferior usa a biblioteca do arquivo atual.
- **Validação.** `verify_workspace.py` abriu o layout por clique, conferiu redesenho simultâneo com a barra N, alternância para Layout e reabertura. A sessão ativa foi consultada pelo MCP somente em leitura. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.7.1.zip`. SHA-256 `c524d8f3900e2d3daedfc7659eea4f76639ccb823ca1bec2d9b8ce1745d90ed5`. Commit de implementação `206c8b0ce083c1ec6a1e2a1bd5ced9e2435f72ec`. Estado **AGUARDANDO APROVAÇÃO**. [Teste manual](../docs/TESTING.md#workspace-maggioni-texture-studio)
- **Aprovação.** O usuário aprovou a entrega do Workspace 0.7.1 em 2026-12-10 e perguntou qual é a próxima etapa. [Registro de aprovações](../agent/context/APPROVALS.md)
- **Diretriz para as próximas etapas.** A pedido do usuário, `AGENTS.md`, o roadmap e a arquitetura passaram a exigir a integração do Workspace nas entregas com interface. Os prompts da 06B e da etapa 07 incluem essa integração nos critérios de teste. Atualização documental, com revisão por `git diff --check`.

## 2026-12-10 · Etapa 06B1 · Combinação de padrões

- **Início.** Aprovação da 06A e autorização para avançar registradas em `45dec19`. A 06B foi dividida em combinação de padrões e em projeção triplanar com bake de prova.
- **Critérios.** Adicionar e trocar dois padrões na mesma Fill Layer, verificar os cinco modos por amostras de render, confirmar que o Amount preserva as ligações e testar a sincronização do Workspace com a barra N.
- **Implementação.** `procedural.py` acrescenta a combinação escalar opcional antes do tratamento de contraste, intensidade, rampa e relevo. `operators.py` e `ui.py` expõem os modos e o segundo padrão nas duas interfaces. Cópias conservam parâmetros independentes.
- **Entrega.** `dist/texture_studio-0.7.2.zip`. SHA-256 `c9afa991c3c64fb86f1013fb6705f82b3f1de84bd7a60ec30fbb6f222debf96c`. Commit de implementação `9f1beb609fea7750c4b5c60ed2d51037dcfaea29`. Estado **AGUARDANDO APROVAÇÃO**. [Roteiro de teste](../docs/TESTING.md#etapa-06b1--combinação-de-padrões)

## 2026-12-10 · Etapa 06B2 · Projeção triplanar e bake de prova

- **Início.** Aprovação da 06B1 (0.7.2) e autorização para a 06B2 registradas em `a9113d9`.
- **Critérios.** Conferir resposta nas direções X, Y e Z, preservação dos ajustes ao trocar a projeção, independência de cópias, sincronização Workspace e barra N e correspondência entre a cor procedural e a cor do mapa empacotado.
- **Implementação.** `triplanar.py` monta a amostragem nativa e `procedural.py` converte os padrões preservando os ajustes. `bake_proof.py` prepara o material de emissão temporário, chama o bake Cycles e guarda o resultado no material. `ui.py` compartilha a interface nos dois contextos.
- **Validação.** A regressão de integração comparou amostras por eixo e a cor do mapa com a do procedural, além de verificar a cena, cópias, compatibilidade com a 0.7.2 e reabertura. O ensaio gráfico conferiu a seleção sincronizada e inspecionou a imagem produzida. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.7.3.zip`. SHA-256 `876d52607db08f6b0797d03d38267bed2b05a65184c98f53454c6449e137c7aa`. Commit de implementação `aff6b6e5bb1fb66c5d9d11f096136711b3656bce`. Estado **AGUARDANDO APROVAÇÃO**. [Roteiro de teste](../docs/TESTING.md#etapa-06b2--projeção-triplanar-e-bake-de-prova)

## 2026-12-10 · Revisão da 06B2 · Fidelidade do bake

- **Reprodução.** O usuário mostrou o Brick triplanar com faixas no Image Editor. A consulta somente em leitura via Blender MCP confirmou o bake de 256 px, faces de 64 × 64 px no mapa UV e Scale 5.
- **Implementação.** `bake_proof.py` oferece 512, 1024 e 2048 px e usa 2048 px por padrão. `ui.py` exibe as dimensões da última imagem nos dois pontos de acesso.
- **Critério.** O bake de 2048 px reaplicado com as mesmas UVs deve reproduzir o Brick denso com erro RGB linear médio abaixo de 0,04, sem alterar a escala, a câmera ou a iluminação. As duas interfaces devem exibir a nova resolução.
- **Validação.** O erro médio caiu de 0,11096 para 0,01026 no ensaio com Brick triplanar em Scale 5. Os dois painéis exibiram 2048 × 2048 px após o bake padrão. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.7.4.zip`. SHA-256 `019fc9e88b91ed195372869613cf9ee8c80de4238211007effb2961f2244a9ae`. Commit de implementação `8575db2673d3e3d4c47bc25acc6a8ade68ad770a`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-10 · Planejamento de importação e exportação PBR

- O usuário pediu registrar a importação de pasta ou ZIP como material, Fill Layer ou máscara e a exportação de camadas isoladas em ZIP PBR. O roadmap, os prompts das etapas 13, 14 e 16 e o guia de exportação descrevem o fluxo e a reimportação de teste. Revisão documental por `git diff --check` e conferência dos critérios nos três prompts.

## 2026-12-10 · 07A · Pintura e borracha de Base Color

- **Autorização.** O usuário autorizou iniciar a etapa 07, executar somente `prompts/07_pintura.txt` e parar após a primeira entrega. A etapa 06 já estava aprovada em `e8a2c37`.
- **Critérios.** Criar imagem transparente com resolução selecionável, pintar e apagar no alvo ativo, manter as demais camadas, sincronizar Workspace e barra N e preservar imagens ao salvar e reabrir.
- **Implementação.** `painting.py` configura imagem, UV, composição de Base Color e empacotamento. `layers.py` usa a mesma pilha nas duas interfaces. `operators.py` e `ui.py` oferecem criação, pintura 3D e 2D e controles nativos. Nenhum template de Workspace foi substituído.
- **Validação.** O ensaio gráfico isolado aplicou pinceladas, mediu cobertura alfa antes e depois da borracha, pintou duas imagens independentes, abriu o editor 2D e reabriu o arquivo salvo. As capturas foram inspecionadas. O MCP confirmou o Blender 5.3.0 e Eevee em uma cena ativa sem arquivo salvo, em leitura. O primeiro comando no sandbox falhou na inicialização do auxiliar do Windows. As operações do projeto seguiram pelo executor com revisão automática.
- **Próxima entrega.** Paint Masks da 07B aguardam aprovação da primeira entrega e nova instrução.
- **Entrega.** `dist/texture_studio-0.8.0.zip`. SHA-256 `6dab7c7924bfc2192970f8f010740e65ddc105337014fa4d0671ab07236c0a9d`. Commit de implementação `a421daff986e920164863ea200553d19a3376536`. Estado **AGUARDANDO APROVAÇÃO**. [Roteiro](../docs/TESTING.md#etapa-07a--pintura-e-borracha-de-base-color)

## 2026-12-10 · 07A · Confirmações da v0.8.1

- O usuário pediu uma mensagem ao clicar em **Pack Image**, **Paint in 3D** e **Paint in 2D**. Os operadores existentes emitem a confirmação após cada ação concluída. Os dois pontos de acesso usam os mesmos operadores.
- O build e a regressão gráfica passaram no Blender 5.3.0. O ensaio com cliques registrou as três mensagens na barra de status. [Registro de testes](TEST_LOG.md)
- Entrega `dist/texture_studio-0.8.1.zip`. SHA-256 `c5bd02c33cddc7a58bc7451b4270bb1de0b3cc30836e51b0a70c4924ce92dd0f`. Commit `fbc5443e83a05fb86d95871d229e937f7007e7a9`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-10 · 07B · Máscaras pintáveis

- **Autorização.** A aprovação da 07A (0.8.1) e a autorização da 07B foram registradas em `91ccc58`.
- **Implementação.** Os slots A/B aceitam uma imagem pintável Non-Color. A máscara reutiliza o Texture Paint 3D e 2D, os controles comuns do Workspace e da barra N e o empacotamento no `.blend`. O alvo é compartilhado pela viewport e pelo Editor de Imagens.
- **Validação.** Confirmados branco para revelar, preto e borracha para ocultar, mudança de alvo, empacotamento, duplicação, combinação, compatibilidade com 0.8.1 e reabertura. A cena ativa do usuário ficou fora dos ensaios. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.9.0.zip`. SHA-256 `c46fcd1a697a94ad35d9daee20646808c61c7a1b7ba7aa957dc6fb37a3d7d056`. Commit `4087181a97085bea4e330beb7bbd91409bb60008`. Estado **AGUARDANDO APROVAÇÃO**.
- **Aprovação.** O usuário aprovou a 07B (0.9.0) em 2026-12-10. A próxima entrega depende da definição entre pintura em outros canais, prevista na etapa 07, e o Balde Seletivo da etapa 08.

## 2026-12-10 · 07C · Pintura nos canais PBR

- **Autorização.** O usuário autorizou a pintura nos demais canais da etapa 07. A aprovação da 07B foi registrada em `fe5f426`.
- **Implementação.** Uma Paint Layer guarda o canal escolhido, sua imagem e o UV associado. Os misturadores nativos usam o alfa da pintura como cobertura e recebem valores escalares, de cor ou normais tangentes conforme o canal. O Workspace e a barra N compartilham operadores e layout.
- **Validação.** Render linear, ensaio gráfico com pintura AO e Normal, isolamento, reabertura e compatibilidade com a 0.9.0. A sessão ativa do usuário ficou fora dos ensaios. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.10.0.zip`. SHA-256 `8cfe85a5aff2a59ae12b084f5c7949535d8496f362b710a6a44bed9d2a3fb11b`. Commit `f1f7cd8bf1cec14ba1d75eb2ad77007cad214f1b`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-10 · 08A · Balde Seletivo na viewport

- **Autorização.** O usuário aprovou a 07C e autorizou a etapa 08 em `49f224f`. A primeira entrega inclui preenchimentos geométricos. O Flood Fill 2D por tolerância fica na 08B.
- **Implementação.** `bucket.py` resolve conectividade e posse de texels usando os triângulos da malha. `bucket_tool.py` liga o raio da viewport à operação compartilhada pelas interfaces. A imagem empacotada suporta desfazer, refazer e persistência.
- **Validação.** Ensaio numérico dos cinco modos, margem, cor, máscara e sobreposição. Ensaio gráfico no Workspace confirmou o clique, desfazer e refazer. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.11.0.zip`. SHA-256 `2084933b44ee68b86252d075c9ad5c0b942a722d64c0176f11cee0920e06dbed`. Commit `9a985fe496771050b5d6c2b689f14a7e483e6c36`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-10 · Planejamento da biblioteca de materiais

- A pedido do usuário, o roadmap e o prompt da etapa 12 passaram a prever criação de presets próprios, prévia em esfera e arraste sobre o modelo para criar uma Fill Layer. O critério inclui preservar a pilha, editar a camada de forma independente e aplicar o preset pela barra N.

## 2026-12-10 · 08B · Flood Fill 2D

- **Autorização.** A aprovação da 08A e a autorização da 08B foram registradas em `3437783`.
- **Implementação.** O Balde Seletivo ganhou Flood Fill 2D por tolerância, com seleção conectada em quatro direções na imagem. Compartilha a escrita e o empacotamento das Paint Layers e Paint Masks. O Editor de Imagens reassocia o alvo ao desfazer e refazer.
- **Validação.** Ensaio numérico de tolerância, isolamento, transparência, remoção e persistência. Cliques e histórico nativos foram verificados em instância descartável do Blender. [Registro de testes](TEST_LOG.md)
- **Entrega.** `dist/texture_studio-0.12.0.zip`. SHA-256 `9bc66f25cbf4216c92ba2489af8f38fc8cc11d1e243d85cfc2c73be4d3b394a2`. Commit `0c6dc376316890cdbd61df8e763e9b49ccaa1f18`. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-11 · 09A · Decalques de Base Color

- **Autorização.** Aprovação da 08B e autorização para a primeira entrega de prompts/09_decalques.txt registradas em bd4b9bb.
- **Implementação.** decals.py acrescenta projeção localizada em coordenadas de objeto, com posição, rotação, tamanho, profundidade e opacidade. A imagem é empacotada ao importar. Layers reaproveita a pilha e o painel compartilhado entre Workspace e barra N.
- **Validação.** Cubo e cilindro passaram na medição da frente e do lado oposto, transparência, transformações, bake de prova e reabertura. A regressão visual do novo fluxo registrou os dois painéis e a mudança para Layout. [Registro de testes](TEST_LOG.md)
- **Entrega.** dist/texture_studio-0.13.0.zip. SHA-256 de3dbea2252a894f31bb1b7a713b73695767e7f610bdfae63dc5e6276189c292. Commit 5f189c1985fed54647a4bc80a4dd0b70c99d06c8. Estado **AGUARDANDO APROVAÇÃO**.
- **Sequência.** A 09B mantém planejados os demais canais PBR, o relevo e a avaliação de gizmos.

## 2026-12-11 · 09A · Revisão do posicionamento e do giro

- O usuário relatou distorção ao mover o decalque pela superfície e dificuldade para girar a imagem.
- Place on Surface posiciona o centro na face clicada e alinha o projetor à normal local. Spin Decal gira a imagem no plano. Os novos comandos funcionam no Workspace e na barra N e reusam os parâmetros da 0.13.0.
- Commit 1e11baa21353f8627e77c3f1a09511586aa069f9. ZIP dist/texture_studio-0.13.1.zip. SHA-256 7bf5693cab104e32d1aa1521d4f2c472361d4f676fe6de215b441e4aa6f29399. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-11 · 09A · Revisão da cobertura entre faces

- As capturas do usuário mostraram o decalque dividido entre o topo e a lateral do cubo. O teste refez a projeção com a inclinação em 28,1°.
- decals.py limita a incidência a menos de 45°. Fix Projection atualiza uma camada antiga pelo painel Layers sem refazer a importação.
- Commit 73bb047c21731a0e1001b4800713ab1e69fbf879. ZIP dist/texture_studio-0.13.2.zip. SHA-256 baace3faa54b04c8148f0cba3173e1a6a8fe714be4635d5f4ab997dac78dfb3c. Estado **AGUARDANDO APROVAÇÃO**.

## 2026-12-11 · Aprovação da 09A

- O usuário aprovou a versão 0.13.2 e adiou a revisão do recorte do decalque.
- A tentativa local da versão 0.13.3 (commit 94f0924) permanece registrada para eventual revisão, fora da aprovação da 09A.
- A 09B aguarda nova instrução.

## 2026-12-11 · Etapa 09B · 0.14.0

- O usuário autorizou a execução de prompts/09_decalques.txt para a 09B e manteve adiada a revisão de recorte.
- O painel Channels reaproveita controles e operadores de camadas nos dois Workspaces. Decals usa a luminância da imagem no canal Height e o mesmo alfa de projeção nos canais. A chave persistida de fontes escalares conserva a compatibilidade com as camadas de pintura.
- Implementação e capturas no commit 2553b4e0d0bc889ff476bf4c4c2d6df4a947168b. ZIP dist/texture_studio-0.14.0.zip. SHA-256 1026bd156bc831a3afee5c7b3355373a60fdc822ed256cfcc13b61318276d5b2.
- Estado **AGUARDANDO APROVAÇÃO**. Revisão de recorte e protótipo de gizmo adiados.

## 2026-12-11 · Aprovação da 09B

- O usuário aprovou a entrega 09B na versão 0.14.0 e manteve adiada a revisão do recorte do decalque.
- A etapa 09 foi marcada como aprovada no roadmap. A etapa 10 aguarda nova instrução.

## 2026-12-11 · Etapa 10 · 0.15.0

- O usuário autorizou a execução de prompts/10_textos.txt após a aprovação da etapa 09.
- text.py rasteriza glifos em uma imagem empacotada. Layers, decals e os operadores compartilham projeção, controles PBR e composição entre o Workspace e a barra N. A edição preserva o ID da camada e os ajustes de projeção.
- Implementação e evidências no commit 8b57610a3ff39fd8a60845a9e2638c29f34c31b1. ZIP dist/texture_studio-0.15.0.zip. SHA-256 07394c3e35a0a7cf1f2f191fb9bdde3ec9681bf04f62d8eae2c6feebb32b2362.
- Estado **AGUARDANDO APROVAÇÃO** da etapa 10.

## 2026-12-11 · Aprovação da etapa 10

- O usuário aprovou Textos personalizados na versão 0.15.0. O roadmap e o log de aprovações registram a entrega aprovada.
- A próxima etapa do roadmap é 11 — Filtros e efeitos.

## 2026-12-11 · Etapa 11A · 0.16.0

- O usuário autorizou prompts/11_filtros.txt após a aprovação da etapa 10. A etapa 11 foi dividida entre filtros por camada e máscaras de efeitos.
- filters.py processa canais compostos com nós nativos. Layers mantém parâmetros, máscaras, visibilidade e ordem. O mesmo operador Add Filter e os mesmos controles atendem o Workspace e a barra N.
- Implementação e evidências no commit 31c3d15d41824ad9bd78ad3522de1c395b3db61d. ZIP dist/texture_studio-0.16.0.zip. SHA-256 5e8fcae84b98f1f3f5034d2dd7a09169b9cd5bcb2ef2d84a4e42eafbc6c3037e.
- Estado **AGUARDANDO APROVAÇÃO** da 11A. As máscaras de efeitos ficam na 11B.

## 2026-12-11 · Aprovação da 11A

- O usuário aprovou a 11A na versão 0.16.0.
- O roadmap e o log de aprovações registram a entrega aprovada. A 11B aguarda nova instrução.

## 2026-12-11 · 11B · Máscaras de efeitos

- A instrução do usuário autorizou executar prompts/11_filtros.txt para a 11B, após a aprovação registrada da 11A.
- Integrados Edge Wear, Cavities, Height, Dust, Dirt, Rust e Scratches aos slots A e B. Os mesmos operadores e controles atendem o Workspace e a barra N. O roteiro manual e as limitações dos motores constam em docs/EFFECT_MASKS.md.
- Implementação e capturas em 1e18a7faa795668218604a873f589deeb539382d. ZIP dist/texture_studio-0.17.0.zip. SHA-256 7826cf750ccd196ffaeb197c50e02e55d858562eb1d3688bca00edb5c8b34da1.
- Build validado, regressão completa concluída e evidências inspecionadas. Estado **AGUARDANDO APROVAÇÃO** da 11B.

## 2026-12-11 · Aprovação da 11B

- O usuário aprovou a 11B na versão 0.17.0. O roadmap e o log de aprovações registram a conclusão da etapa 11.
- A etapa 12 aguarda nova instrução.

## 2026-12-11 · 12A · Biblioteca de presets de material

- A instrução do usuário autorizou a etapa 12. A primeira entrega cobre a gravação de uma Fill Layer como preset local, a prévia em esfera no Asset Browser e a aplicação pelos painéis do Workspace e da barra N.
- O addon persiste cada preset como um .blend de biblioteca no diretório de dados do usuário da extensão. Cada aplicação cria uma camada independente no topo da pilha. As próximas subetapas cobrem arraste, gerenciamento e a coleção inicial.
- Implementação e capturas em 8c7e94aaac7fbb131dc943e8a74f9274e57ddb78. ZIP dist/texture_studio-0.18.0.zip. SHA-256 8aae7b6fcdfee474b82b785f8d1faa14dee735a552c9ce9d70a58773774b9e12.
- Build e regressão passaram. Estado **AGUARDANDO APROVAÇÃO** da 12A.

## 2026-12-11 · Correção da 12A · Atualização da biblioteca

- O segundo preset era gravado, mas o Asset Browser podia continuar mostrando só a primeira miniatura. A atualização passou para um timer após a gravação. O formato local dos presets foi mantido.
- Correção e evidência em d03f6d357d2e719035b7fc8753cb05f1566025e4. ZIP dist/texture_studio-0.18.1.zip. SHA-256 9b8ddf5bf13293dce73a28c83d3b295b586a4f35a9ba25355bd64a2336f07c91.
- Build e regressão passaram. Versão 0.18.1 **AGUARDANDO APROVAÇÃO** na 12A.

## 2026-12-11 · Aprovação da 12A

- O usuário aprovou a 12A (0.18.1) e solicitou a execução da 12B.

## 2026-12-11 · 12B · Presets como Fill Layer por arraste

- A 12B foi autorizada após a aprovação explícita da 12A (0.18.1). Integrado o arraste da miniatura da biblioteca local com detecção da malha sob o cursor e aplicação no slot ativo. A atribuição existente, a pilha do material e a seleção são preservadas.
- Implementação e capturas em 940bee7bd02e57c2803f1fa375af0e6325070f3f. ZIP dist/texture_studio-0.19.0.zip. SHA-256 bdff8ac8b8ca78ac39506442e7f0822855dfdfbb4d6b869fae88614e3bed5f49.
- Build e regressão passaram. Estado **AGUARDANDO APROVAÇÃO** da 12B.
- 2026-12-11 · Aprovação da 12B registrada. Mesclar camadas entrou no escopo documentado da etapa 14 e segue planejada. A etapa 13 ainda está planejada. Nenhum teste de addon foi executado para esta alteração documental.
- 2026-12-11 · Apply Mask incluído no escopo planejado da etapa 14 a pedido do usuário. Alteração documental sem execução de testes do addon.

- 2026-12-11 · 12B, correção 0.19.1. A captura do pressionamento migrou para um operador modal por janela. Botão e arraste compartilham a aplicação e a recuperação do slot. Build validado pelo Blender 5.3.0. ZIP dist/texture_studio-0.19.1.zip, SHA-256 f18b64b191f813c048e223335f3c0ed51b7e5ac656588fb0560319d9d168ce67.
- Implementação em b2798ad3c9caf7e5aa5eda066191cf02f3e71e2f. Regressão completa passou. Estado da 0.19.1 **AGUARDANDO APROVAÇÃO**.

- 2026-12-11 · Usuário aprovou a 0.19.1 após teste e autorizou antecipar Apply Mask e Mesclar camadas. A primeira entrega implementa Apply Mask. A mesclagem aguarda validação dessa entrega.

- 2026-12-11 · Apply Mask 0.20.0 implementado em masks.py, layers.py, operators.py e ui.py. ZIP dist/texture_studio-0.20.0.zip, SHA-256 d5100321c4230d8ac52c83e2b6ef008b5b8b5934d279cec0dfc403f2b2e1b1a0. Restauração volta aos controles originais e mantém a opacidade atual.
- Implementação da 0.20.0 em 6c376ad22c70eb0b601cbbad87832ef9a3ecdcfc. Regressão completa passou. Estado **AGUARDANDO APROVAÇÃO**.

- 2026-12-11 · Aprovação da 0.20.0 registrada após o teste do usuário. Mesclar camadas entra em implementação antes da etapa 13.

- 2026-12-11 · Mesclar camadas 0.21.0 implementado antes da etapa 13. A nova camada mantém controles de visibilidade e opacidade. As originais ficam fora da composição ativa e preservam ajustes e IDs. ZIP dist/texture_studio-0.21.0.zip, SHA-256 cf1f15adead58277ef921a15891e0fd6e64572f66bb44b6384c9480346cf0b44.
- Implementação em ef1f8277296a9e7f5fa5a0dfd3ed31d76928314e. Regressão completa concluída. Estado da 0.21.0 **AGUARDANDO APROVAÇÃO**.

- 2026-12-11 · Mesclar camadas 0.21.1. O usuário corrigiu o modificador para Shift. A lista oferece seleção de intervalo e menu de contexto no Workspace e na barra N. A biblioteca salva e aplica camadas mescladas com originais restauráveis. ZIP dist/texture_studio-0.21.1.zip, SHA-256 b30b3ef430393a427c21e944641aff0ab7104a35bf2b3afde7eb3ba85f8d40b8.
- Implementação em 131c26712db731f1bd021521a2e720e908df1796. Regressão completa concluída. Estado da 0.21.1 **AGUARDANDO APROVAÇÃO**.

- 2026-12-11 · Revisão 0.21.2. Apply Merge finaliza a camada e remove as originais da pilha após confirmação. A exclusão pela lista recupera as originais de uma mesclagem pendente e remove a camada finalizada quando aplicada. ZIP dist/texture_studio-0.21.2.zip, SHA-256 5dfb7f69bba0d00e3a9a0c10db5a8a8baae9187d65a04870e137f604a0927390.
- 2026-12-11 · 0.21.2 aprovada após o usuário testar Apply Merge e a exclusão. Encerradas as entregas antecipadas. A etapa 13 aguarda nova instrução.

- 2026-12-11 · Etapa 17 antecipada a pedido do usuário. A primeira entrega, 17A, inclui medição antes e depois no NEXO 07, redução de leituras redundantes em layers.py e tratamento do contexto de seleção durante a inicialização em __init__.py. A referência foi o pacote 0.21.2. A sessão do usuário foi preservada e o cubo foi exercitado em uma cópia isolada.
- 2026-12-11 · Entrega 17A implementada em db8823363b71b0ae37f7d2c90b080a8eacc1a00d. ZIP dist/texture_studio-0.22.0.zip validado, SHA-256 3f5fd48bb598e1c1b3ed09c62425e55d7df418ec1aa00a5dbefa55b745cc84fa. Estado **AGUARDANDO APROVAÇÃO**.

- 2026-12-11 · 17A, investigação de resposta após cliques. Reproduzidos os dois fluxos do painel Layers em uma cópia do NEXO 07. Confirmado o quadro provisório de compilação após criar uma camada. No perfil OpenGL com quatro subprocessos, duas repetições chegaram a um quadro com o material atualizado em 328–338 ms ao ocultar e 536–568 ms ao criar. O perfil Thread registrou uma espera maior na criação. Foi testada a troca para Vulkan em instância isolada, mas o shader inicial não estabilizou a tempo para validar esse ajuste. A correção da latência permanece pendente na 17A.

- 2026-12-11 · 17A, correção de latência. Duas variantes foram experimentadas somente na cópia do NEXO 07. A poda de ligações internas inativas não trouxe ganho. Desviar o Bump comprometeu a aparência e continuou sujeito à compilação após criar uma camada. Os resultados não validam uma correção para o fluxo solicitado. A 17A permanece com a correção pendente.

- 2026-12-11 · Etapa 17A urgente. Implementação 0.22.1 em 7dfdfb43e12fc5758e33934f33b0d7eb6c92633e, com pause e retomada em Layers no Workspace e na barra N. Os operadores de camada continuam trabalhando na mesma pilha PBR. Revisão do diff concluída. ZIP dist/texture_studio-0.22.1.zip, SHA-256 b1b04e60865bf642f2c0042c851e025c359141a9d07131d33bcbd6f53b8f239a. Estado **AGUARDANDO APROVAÇÃO** para a edição em lote. A remoção da latência com a prévia contínua segue pendente na etapa 17A.

- 2026-12-12 · 17A, remoção solicitada após rejeição. A 0.22.2 retira a pausa e restaura a lógica de validação da versão aprovada 0.21.2. A correção de acesso ao contexto de seleção durante a inicialização permanece. Implementação em c73b7ac824dbe65dff9613b79658015ad5984e1b. ZIP dist/texture_studio-0.22.2.zip, SHA-256 f391c5b8f4709403cefd251841da740c55443e1e7c83417d24cef4d90c8202d3. A latência do Eevee permanece pendente.

- 2026-12-12 · O usuário aprovou a 0.22.2, que removeu as otimizações rejeitadas da etapa 17A. A investigação da latência do Eevee permanece pendente. A etapa 13 aguarda nova instrução.

- 2026-12-12 · 12C · v0.22.4. A primeira abertura do Asset Browser em Current File passa a mostrar os presets locais. A exclusão usa o menu de contexto da miniatura e os painéis Library. Alterados library.py, preset_drag.py, __init__.py, manifesto, verify_library.py e verify_workspace.py. O pacote foi montado sobre a revisão aprovada, com os arquivos desta entrega. As alterações locais preexistentes na interface de texto e em verify_text.py ficaram na árvore de trabalho. O ZIP dist/texture_studio-0.22.4.zip tem SHA-256 3a7703c680e37e0c1803ca807bf30b3983feefd6b5c3a8733f7af10a755fc9ed.

- 2026-12-12 · O usuário aprovou a v0.22.4 (commit 1450446) e pediu para encerrar nesta entrega. As tarefas seguintes aguardam nova instrução.

- 2026-12-12 · Migração documental V5. Fonte: `agent-project-v5.zip`, extraído para inspeção fora do repositório. Centralizados política, contexto, roadmap, changelog, aprovações e 19 especificações em `agent/`. Substituídos os modelos e instruções anteriores. Guias e evidências do produto preservados. Referência pré-migração: `f1e25e1`. Aguardar aprovação da migração e nova instrução antes de implementar.

- 2026-12-12 · 12C · 0.23.0. Adicionados presets de camada, coleção e máscara, categorias pesquisáveis por tags, duplicação, exclusão e transferência por arquivos Blender. Fluxos compartilhados entre Workspace e barra N. Alterados library.py, preset_drag.py, ui.py, __init__.py, manifesto e verify_library.py. O pacote dist/texture_studio-0.23.0.zip tem SHA-256 adb6538ceba64eb6a4585304bfb29e85d27f95ae70ac2dc369149c5722356b21. Aguardando aprovação.

- 2026-12-12 · 12D · 0.24.0. Produzidos dez materiais e três máscaras no Blender com gráficos de nós nativos e miniaturas em esfera. O gerador scripts/build_factory_presets.py reproduz as receitas. A coleção entra na biblioteca existente por uma subpasta dedicada e pode ser duplicada sem alterar os originais. Alterados library.py, preset_drag.py, manifesto, testes de assets e guias. ZIP dist/texture_studio-0.24.0.zip, SHA-256 9adf5151f599ab1fcbce75c8d1f7919fa19c76679d064221517b5ae2664a7687. Aguardando aprovação.

- 2026-12-12 · 13 · 0.25.0. Importador local de mapas em pasta ou ZIP com detecção de canais, revisão manual, destinos material, Fill Layer ou máscara, empacotamento e salvamento opcional como preset. O FileHandler do Blender aceita ZIP ou imagem com extensão para arraste. A pasta inteira é aberta pelo seletor. Alterados pbr_files.py, pbr_import.py, pbr_maps.py, materials.py, layers.py, merge.py, operators.py, ui.py, manifesto e testes. ZIP dist/texture_studio-0.25.0.zip com SHA-256 e12ebfddcdb31b1bf733f8cd7d264f7aeac1bfe9c7086fae93199767c0cc8cc0. Aguardando aprovação.

- 2026-12-12 · Revisão da etapa 13 · 0.25.1. Adicionados escala, projeção UV, Generated e Object Box e força por canal ao painel Procedural. Os controles são entradas nativas do grupo de mapas e persistem nas cópias. A ação Enable Map Controls atualiza importações da 0.25.0 com valores neutros e sinaliza coordenadas editadas manualmente. Normal tangente conserva UV. Alterados pbr_maps.py, operators.py, ui.py, manifesto, documentação e testes. ZIP dist/texture_studio-0.25.1.zip, SHA-256 2b666cedfa05003e75f30431fa172caaddbf9a650cf9fed4fb29a9de591d2ac5. Aguardando aprovação.

- 2026-12-12 · Correção da 13 · 0.25.2. A segunda importação automática da 0.25.1 atribuía um novo material ao slot, exibindo apenas a nova camada. A atribuição anterior e sua pilha eram recuperáveis por Restore Previous Material. O destino automático agora adiciona uma Fill Layer quando o material ativo é Texture Studio. A opção explícita New Material preserva a restauração anterior. Alterados pbr_import.py, manifesto, teste de integração e guias. ZIP dist/texture_studio-0.25.2.zip, SHA-256 44b327c7de66890877793abdf55185d8ecef3ff7bccbc7ff9e7b083234fcb953.

- 2026-12-12 · 14 · 0.26.0. Adicionado bake PBR da pilha e da camada selecionada com Cycles, com oito mapas selecionáveis, PNG/OpenEXR, opções de saída e material reconstruído com imagens empacotadas. O módulo bake_pbr.py trabalha em uma cena temporária com a malha avaliada e usa as entradas PBR do shader ou os misturadores da camada isolada. A exportação em ZIP PBR permanece na etapa 16. Apply Mask e Mesclar camadas já haviam sido aprovados e foram exercitados na regressão gráfica. Atualizados registro de operadores, painel Bake compartilhado, manifesto, testes e guia. O ZIP dist/texture_studio-0.26.0.zip tem SHA-256 58a24880ed1821cf436f2d691745fa2a5b55992b97329f987d8f972b6a630044.

- 2026-12-12 · Revisão experimental do Workspace · 0.26.1-alpha.1. A branch `codex/workspace-layout-test` parte de `558f39c`. Criado o Workspace opcional Texture Studio Lab com um Editor de Imagem ao lado da Viewport 3D, inspetor à direita e Asset Browser na faixa inferior. Reutilizados os operadores e dados da pilha no popover Layers e nos atalhos de preenchimento, pintura e bake. O gerador de template manteve a opção clássica. ZIP em `dist/texture_studio-0.26.1-alpha.1.zip`, SHA-256 `d354443770c0dc69a9ac9822290cf2f75622d6ca9773d9be88e7bb002411b82d`.

- 2026-12-12 · Revisão experimental do Lab · 0.26.1-alpha.2. Adicionada a ação Base Color Preview no Editor de Imagem. Reutiliza o bake da pilha a 512 px em Cycles e exibe a imagem empacotada no editor. O botão 2D de pintura mantém seu comportamento. O novo template reduz guias e elementos auxiliares da Viewport. ZIP `dist/texture_studio-0.26.1-alpha.2.zip`, SHA-256 `7a79cfda35f0a1abb25f041080b60f8d4063ace213755c89914bb866242a6ba1`.

- 2026-12-12 · Texture Studio Lab · 0.26.1. A revisão testada `98b6419` foi aprovada para a `main` com layout opcional e prévia 2D. Promoção do manifesto e documentação. ZIP `dist/texture_studio-0.26.1.zip`, SHA-256 `e560b5c77a1229c92fd54aa5475a49cf2809806392e665ffa3d881f582c572e7`.


## 2026-12-12 · Etapa 14A · Exportação de máscara PNG

- Implementado **Export Mask as PNG** no painel compartilhado de máscaras, com resolução de 512 a 8192 e profundidade de 8 ou 16 bits.
- O bake avalia a saída Mask da camada em cena temporária, com a combinação e as inversões. A opacidade da camada e os canais PBR ficam fora do PNG.
- Exercitados seleção de destino, exportação, reimportação e regressão do bake. A versão 0.27.0 foi empacotada para validação pelo usuário. As etapas seguintes permanecem suspensas.

## 2026-12-12 · Etapa 14B · Imagens e máscaras em Fill Layers

- **Import Image** usa mapas nativos empacotados no Base Color da Fill Layer indicada pelo menu de contexto. Ligações de outras fontes em Base Color são protegidas.
- **Mask to Fill Layer** cria uma camada branca no topo com a máscara copiada e editável. A imagem de Paint Mask é duplicada e os canais e Blend Modes da nova camada ficam disponíveis.
- A entrega 0.28.0 foi construída e validada em perfil Blender isolado. A aprovação da 14B e a retomada das etapas seguintes dependem de instrução do usuário.

## 2026-12-12 · Correção da etapa 14 · Relevo no bake PBR

- A pilha composta usa o passe Normal tangente do Cycles após o Bump. A camada isolada conserva os canais independentes.
- O arquivo `*_normal_with_height` identifica que o Normal contém o relevo. Ao reimportar o par com `*_height`, a força inicial do Height é zero e a imagem continua empacotada e editável. A identificação exige mesmo diretório, prefixo e extensão.
- Testes e evidências no [log de testes](TEST_LOG.md). A correção integra a versão 0.28.1.


## 2026-12-12 · Etapa 14C · Bucket Fill persistente

O operador mantém o método e as configurações durante cliques sucessivos.
O botão indica a seleção no inspetor e na barra N. Clicar novamente em
Bucket Fill ou pressionar Esc sai do modo. O operador atualiza sua referência
de imagem após cada preenchimento empacotado e registra um passo de desfazer
por alteração. Full Image e Selected Faces continuam de execução imediata.
A aprovação da 14B foi registrada em `3eac7b4`.


## 2026-12-12 · Etapa 14D · Ajuda contextual e Blend Modes

O Workspace e a barra N usam o mesmo menu de contexto. O operador resolve a
camada pelo identificador da linha clicada, preservando a seleção da pilha.
Grupos, filtros e resultados mesclados indicam que seus modos não são
editáveis. Foram acrescentadas descrições em inglês a operadores, menus,
painéis, opções de diálogo e sockets criados pela extensão. Os controles
nativos e sockets de materiais gravados em versões anteriores usam os textos
que o Blender e o arquivo fornecem, respectivamente.

## 2026-12-12 · Etapa 14 · Fixação UV de efeitos de oclusão

- Integrados Fix Effect in UV e Use Live Effect para Edge Wear e Cavities, em camadas comuns e em máscaras internas de camadas mescladas. A captura mantém o efeito procedural e os controles de combinação. A textura é específica da geometria e do UV de render ativos.
- Versão 0.28.4. [Uso e limites](../docs/EFFECT_MASKS.md). [Validação focada](TEST_LOG.md).

## 2026-12-12 — Etapa 14 · Pasta de saída no Bake PBR

O serviço de Bake PBR exige a pasta antes de acessar a cena. A prévia de Base Color mantém o fluxo com imagem empacotada.

## 2026-12-12 · Extensão da etapa 07 · Borracha em máscaras

A execução antecipada foi autorizada com «aprovo e faça oque precisa ser feito», em resposta ao pedido de extensão da etapa 07. O botão **Enable Eraser** usa os controles compartilhados do Workspace e da barra N. A imagem editável pertence ao slot, é empacotada e não substitui a fonte. A cobertura do slot passa pelo recorte antes da combinação A/B. Duplicação e aplicação da máscara preservam uma cópia própria da imagem de recorte.

Alterações em `masks.py`, `layers.py`, `operators.py`, `painting.py`, `bucket_tool.py` e `ui.py`. A versão 0.28.6 foi construída com `scripts/build.py`. Ver os [resultados](TEST_LOG.md).

## 2026-12-12 · Extensão da etapa 02 · Estilização dos painéis

Experimento na branch `codex/test-panel-styling`, autorizado com «faca a estilizacao do meu texture studio». Os ícones locais têm contraste e silhuetas distintas. Os cabeçalhos compartilhados ficaram em `ui.py`, com registro e liberação das prévias em `__init__.py`. Os controles de Workspace clássico e Lab receberam o ícone cinza-azulado. As caixas de Library e o espaçamento de Bake usam o tema nativo. Nenhum arquivo de layout do Blender foi editado.

O teste de ciclo de vida passou a conferir a coleção de ícones. [Resultados](TEST_LOG.md).

## 2026-12-12 · Revisão da etapa 02 · Organização de Layers

O pedido autorizou agrupar os controles de Layers seguindo a aparência de Library. A rotina compartilhada de `ui.py` divide o painel em pilha, ações e opacidade da camada ativa, e criação de camadas. Máscaras, canais e material base continuam nos painéis existentes. Os atalhos e operadores continuam compartilhados entre o inspetor, a barra N e o menu do Lab. O cabeçalho do Lab usa o ícone fornecido pelo próprio painel popover.

Entrega de teste na branch `codex/test-panel-styling`. [Resultados](TEST_LOG.md).

## 2026-12-12 · Extensão da etapa 02 · Maggioni Texture Studio

O nome oficial da versão 0.29.0 foi aplicado ao manifesto, à interface, aos modelos dos Workspaces e aos 13 presets de fábrica. A biblioteca com o nome padrão antigo é renomeada ao ser aberta, usando a mesma pasta e sem duplicar a entrada. Workspaces antigos com nomes padrão migram em memória, sem recriar seus editores.

Os manuais em português e em inglês foram reemitidos com novas capturas do cubo e as referências históricas identificadas. A alteração fica na branch `codex/maggioni-texture-studio`. [Decisão de identidade](DECISIONS.md).

## 2026-12-12 · Etapa 02 · ID da extensão

- O manifesto usa `maggioni_texture_studio`. O build nomeia o ZIP a partir do manifesto e o teste de instalação resolve o módulo a partir do manifesto do ZIP. O README orienta a desativar a instalação anterior antes de ativar a nova. A versão permanece 0.29.0 para atualizar o release solicitado.

## 2026-12-12 · 0.29.1 · Botão único do Workspace

- A branch já continha o ajuste de interface de `7e916cb`. O manifesto, o README e a visão foram sincronizados em 0.29.1. O build manteve o ID `maggioni_texture_studio` para atualização da instalação.

## 2026-12-12 · Etapa 10 · Mover texto na Viewport 3D

- `operators.py` reutiliza o raio do posicionamento de decalques para atualizar a projeção da Text Layer durante o movimento do cursor. O cancelamento restaura posição e rotação. `ui.py` expõe Move Text nos controles compartilhados do inspetor e da barra N.
- `verify_text.py` cobre prévia, confirmação, cancelamento, desfazer/refazer e reabertura. O manifesto e a documentação foram atualizados para 0.30.0.

## 2026-12-12 · Etapa 10 · Atalhos para Text Layer

- `__init__.py` registra G e R na configuração de teclas da extensão em Object Mode. `operators.py` exige uma Text Layer ativa e o cursor na região de trabalho da Viewport 3D. G reutiliza o movimento de superfície. R usa o deslocamento horizontal do mouse para girar o texto no plano da projeção, em torno do próprio centro.
- Atualizados o teste gráfico `verify_text.py`, o manifesto 0.31.0 e as instruções de uso.

## 2026-12-12 · Etapas 09 e 10 · Transformação de texto e decal

- `operators.py` compartilha o modo interativo entre textos e decals e adiciona a escala uniforme ao socket de tamanho. `__init__.py` registra G, S e R em Object Mode. `ui.py` apresenta a dica em inglês no lugar dos botões. Os campos numéricos continuam acessíveis para ajustes precisos.
- Atualizados o manifesto para 0.32.0 e os testes gráficos de texto e decal.

## 2026-12-12 · Etapas 09 e 10 · Painel Transform recolhido

- `ui.py` reúne os controles numéricos de projeção no painel Transform, recolhido por padrão na interface compartilhada. Manifesto, README e visão sincronizados na versão 0.32.1.

## 2026-12-13 · Extensão da etapa 06 · Leather e Skin

- Adicionados dois padrões ao registro compartilhado de Procedural. Leather usa a distância até as bordas do Voronoi com detalhe em duas escalas. Skin usa a distância ao ponto mais próximo para produzir poros menores. A cor e o relevo usam o fluxo existente da Fill Layer. A conversão triplanar já preserva os parâmetros do nó Voronoi.
- Alterações em `procedural.py`, no manifesto e em `tests/integration/verify_procedurals.py`. Build e validação do ZIP com `scripts/build.py`, usando Blender 5.3.0 no Windows.

## 2026-12-13 · Revisão da extensão da etapa 06 · Skin

- Rejeição parcial da 0.33.0. O usuário considerou Leather bom e enviou três referências para revisar a aparência de Skin.
- Skin usa um grupo nativo com coordenadas alongadas e deformadas, perfil suave dos sulcos e ruído fino. Os controles ficam no mesmo painel Procedural. A projeção triplanar copia os parâmetros e a duplicação da Fill Layer mantém uma cópia independente do grupo.
- Skin da 0.33.0 mantém o aspecto salvo até que o artista escolha Skin novamente. A ação reutiliza a cor e o relevo da pilha e inicia o novo padrão com seus valores padrão.
- Build e validação do ZIP 0.33.1 com `scripts/build.py` no Blender 5.3.0.

## 2026-12-13 · Extensão da etapa 14 · Pilha de máscaras

- A camada recebe outra máscara ou Paint Mask após Apply Mask. A nova máscara usa a cobertura anterior como entrada multiplicativa. Os modos A/B continuam disponíveis na máscara ativa. Uma aplicação armazena a versão editável e a camada identifica o início da pilha por seu UUID.
- Restaurar abre a aplicação mais recente. Remover a máscara ativa volta à cobertura anterior. Duplicação, exportação, biblioteca e mesclagem passam a processar a pilha. Máscaras aplicadas em versões anteriores são aceitas como a primeira cobertura.
- Mudanças em `masks.py`, nos operadores e no painel compartilhado, e na integração com Layers, Library e Merge. Build, instalação e testes no Blender 5.3.0.

## 2026-12-13 · Extensão da etapa 09 · Path

- Adicionados o grupo nativo de projeção `paths.py`, o operador modal `path_tool.py`, Add Path e os controles compartilhados de camadas. O traçado usa amostras da malha avaliada e mantém os pontos no grupo do material.
- A coordenada longitudinal segue o comprimento acumulado do traçado. A coordenada transversal usa a largura da camada. A camada combina a cobertura e o alfa da imagem com a opacidade e os canais PBR do misturador da pilha.
- O editor suporta até 48 pontos por traçado. O material segue as transformações do objeto. Após mudanças na geometria, Edit Path seguido de Enter reprojeta o traçado na malha atual.
- O roteiro `verify_paths.py` foi integrado ao runner para testes de render, bake, reabertura e viewport. A validação de snapshots da camada também passou a aceitar os links internos das máscaras empilhadas, para copiar ou mesclar um Path mascarado.

## 2026-12-13 · Revisão da extensão da etapa 09 · Path sólido

- Add Path cria uma camada sólida em cor ajustável e abre o editor, sem seletor de arquivos. Add Textured Path mantém a criação de traçados com imagem.
- Arrastar um ponto conserva o deslocamento inicial do cursor. Alt + arraste reprojeta todos os pontos juntos. A área de seleção e os marcadores dos pontos foram ampliados.
- A prévia de largura e cor usa triângulos desenhados na viewport, sem reconstruir os nós do material a cada evento. Enter atualiza o grupo nativo e Esc descarta o rascunho.

## 2026-12-13 · Extensão da etapa 09 · Formas prontas no Path (0.36.0)

- A autorização para adicionar formas prontas mantendo o desenho livre foi registrada em CURRENT_STATE antes da alteração.
- `path_tool.py` usa o arraste na viewport para projetar os pontos das formas sobre a malha. Enter aplica o contorno à camada ativa e Esc descarta a edição. `ui.py` compartilha o menu Edit Path entre Lab e barra N. `paths.py` reúne subdivisões contíguas, colineares e coplanares na projeção nativa para reduzir a compilação desnecessária em superfícies planas.
- ZIP validado pelo Blender em `dist/maggioni_texture_studio-0.36.0.zip`. SHA-256 `367BB28A220A04BF2D015789ED69421F0D81DE10BE3801EE0B9E8E2E119CDE44`. Entrega aguardando aprovação.

## 2026-12-13 · Revisão da extensão da etapa 09 · Transformação e histórico do Path (0.36.1)

- Em `path_tool.py`, G traduz e S redimensiona os pontos pela viewport. Cada transformação confirmada, arraste ou edição pontual é um passo no histórico modal. Esc pode cancelar uma transformação sem sair do modo de edição.
- A prévia continua separada da atualização do grupo de nós. O grupo e os pontos locais são gravados ao aplicar a sessão.
- O Blender validou `dist/maggioni_texture_studio-0.36.1.zip`, SHA-256 `3A6AFD65C17966B78BD1CCFED11DF43934835ED5B32EA0B9DE29214C4E4C5611`. Entrega aguardando aprovação.

## 2026-12-13 · Revisão da extensão da etapa 09 · Criação e edição do Path (0.36.2)

- `path_tool.py` conserva a seleção para inserir a partir do ponto ativo. Na primeira ponta de um traçado aberto, os novos pontos entram pelo início. Shift + clique mantém a seleção de segmento mais próximo para subdivisão. A criação encaminha a forma diretamente ao editor modal.
- O problema de navegação ocorria porque cliques do gizmo eram consumidos pelo editor modal. O clique agora é encaminhado ao Blender na área dos controles de navegação, considerando a sobreposição do cabeçalho e da barra N. [Implementação do gizmo no Blender](https://github.com/blender/blender/blob/main/source/blender/editors/space_view3d/view3d_gizmo_navigate.cc).
- O painel compartilhado em `ui.py` oferece o seletor em Add Path e mostra os atalhos ao selecionar a camada. A versão foi empacotada em `dist/maggioni_texture_studio-0.36.2.zip`. SHA-256 `9EEC91D60F32756AB92679048DA8FCD687517E455825C971ACC712AD9DB4A4D6`.

## 2026-12-13 · Revisão da extensão da etapa 09 · Extrude no Path (0.37.0)

- A aprovação da 0.36.2 foi registrada em APPROVALS antes da revisão. A instrução da 0.37.0 autorizou iniciar ramos por um ponto selecionado.
- `path_tool.py` oferece E, posicionamento na malha e edição do ramo na sessão existente. O histórico preserva os pontos e a topologia. `paths.py` persiste a junção e converte trechos separados em um único material nativo. A parametrização UV do traçado original continua independente da extensão do ramo.
- O Blender validou `dist/maggioni_texture_studio-0.37.0.zip`, SHA-256 `1C6A8B857C8C50E4D6F23959A8B68E4B24377EA01179EBCC6A95FAEFDF041631`. Entrega aguardando aprovação.

## 2026-12-13 · Revisão de desempenho da etapa 09 · 0.37.1

- Simplificada a cobertura dos Paths sólidos em paths.py. Os traçados texturizados mantêm a seleção da UV pelo segmento mais próximo.
- O operador Optimize Preview foi conectado à atualização de Paths sólidos salvos via layers.py. A atualização lê a geometria dos segmentos existentes e preserva conexões e configurações da camada. Confirmar uma edição de um Path sólido também adota o grupo novo.

## 2026-12-13 · Revisão de cache da etapa 09 · 0.38.0

- Na branch codex/path-image-cache, path_cache.py rasteriza as coordenadas do traçado e a cobertura calculada por segmento. O shader usa uma amostragem da imagem Non-Color empacotada, com filtragem Closest para evitar misturar coordenadas de ramos adjacentes.
- Cache Paths está disponível em Layers ao selecionar um Path. A operação compartilha a rasterização das UVs entre as camadas cacheadas do material. Use Live Path remove o cache da camada selecionada. Path e largura podem ser editados, com atualização ao aplicar.
- Malhas com modificadores, shape keys, materiais compartilhados, UV ausente ou inválida ficam com a projeção ao vivo. Uma assinatura da superfície invalida caches quando a geometria ou UV muda com a extensão ativa. Cópia de camada para outro material usa a projeção ao vivo.

## 2026-12-13 · Revisão de cache automático de Paths da etapa 09 · 0.38.1

- path_tool.py gera o cache no Enter da edição de Paths válidos. Use Live Path persiste na camada ao salvar, reabrir ou duplicar. Cache Paths retoma o cache da camada solicitada e respeita a escolha das demais.
- path_cache.py distingue o Smooth by Angle por operações de nós permitidas. Outros grupos e modificadores geométricos mantêm a projeção ao vivo.
- O cache das camadas abaixo da ativa permanece pendente para a revisão vinculada ao prompt 14. A análise identificou que o bake atual produz material/arquivos completos e precisa de uma origem nova que capture as entradas Under da camada ativa por canal, preserve a composição de normal e altura e invalide somente a faixa afetada.

## 2026-12-13 · Revisão do cache da pilha inferior da etapa 14 · 0.39.0

- stack_cache.py integra o cache no Material Preview com base na camada ativa no nível raiz. stack_cache_bake.py gera mapas PBR de 512 × 512 num processo Blender descartável, enquanto o material permanece ao vivo.
- A faixa inferior continua na pilha original, com ligações substituídas somente na prévia. A assinatura cobre as dependências avaliadas e permite reutilização ao editar a camada ativa ou de cima. A troca de seleção libera o trecho necessário para editar.
- Use Live Below e Cache Below controlam a preferência por material. Grupos podem contribuir como unidades do trecho inferior. Selecionar uma camada interna do grupo, animar a cena, usar geometria ou UV incompatível ou um shader dependente da vista mantém o modo ao vivo.

## 2026-12-13 · Correção de seleção e cache da etapa 14 · 0.39.1

- O índice da camada recém-adicionada podia mudar quando a troca de seleção removia o nó de cache que estava antes dela. stack_cache.py preserva o nó selecionado e repõe seu índice depois da remoção.
- Na Suzanne da sessão do usuário, os quatro Paths estavam cacheados. O cache inferior rejeitava uma imagem gerada de Paint Layer com edições pendentes. O preparo do bake duplica e empacota o buffer atual de imagens estáticas modificadas para o processo isolado, sem salvar a imagem original.

## 2026-12-13 · Segunda correção de seleção da etapa 14 · 0.39.2

- A cena aberta confirmou a versão 0.39.1, o uso do Lab e o cache inferior ativo. O usuário relatou que precisava clicar na camada nova para ver os controles.
- layers.py guarda o identificador persistente da camada ativa. O índice exibido passa a ser calculado da coleção atual, e Blender lê o índice original ao abrir arquivos sem o identificador. A lista destaca a camada ativa sem modificar a seleção de mesclagem.
- stack_cache.py usa a seleção estável durante a retirada do nó temporário. Uma disputa de arquivo temporário do worker no Windows, observada ao testar cliques sucessivos, passou a ser tratada sem encerrar o timer.

## 2026-12-13 · Largura padrão de Path da etapa 09 · 0.39.3

- paths.py define 0,02 na interface de Width. Os operadores de Paths sólidos e texturizados usam esse padrão, sem sobrescrever a largura conforme o tamanho do objeto. Nenhuma migração de camadas existentes.

## 2026-12-13 · Integração e publicação da versão 0.39.3

- Integração de codex/path-image-cache na main pelo merge commit 4ae5a07. O histórico publicado já estava contido na branch aprovada. A main foi publicada no GitHub, mantendo a branch padrão existente.
- O release mais recente foi atualizado para v0.39.3 e recebeu maggioni_texture_studio-0.39.3.zip. A tag v0.39.3 aponta para 4ae5a07. Os ZIPs anteriores permaneceram no release.
- O SHA-256 do arquivo publicado corresponde ao pacote aprovado: 01aed682a4968c2b8ff33be83826f137d95b6264fd0e755f9e2c98f53aec9c71. Não foram executados novos testes, conforme solicitado.
