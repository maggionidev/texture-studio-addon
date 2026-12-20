# Changelog

> **Repositório novo:** em 2026-12-20 o projeto recomeçou com um único commit, sem o histórico anterior. Os códigos de commit, branches, tags e releases citados até essa data pertencem ao repositório antigo. Os manuais em PDF da 0.29.0 também ficaram nele.

## 2026-12-20 · Manutenção do repositório · versão 0.39.3 mantida

- Capturas e `output/` ficam locais, com backup externo; imagem do README selecionada em `docs/images/`. Histórico textual e PDFs preservados.
- Guias e identidade da extensão atualizados; crédito a Gabriel Maggioni no manifesto e aviso de copyright; cabeçalhos SPDX adicionados a scripts/testes.
- Estado operacional resumido, com histórico integral separado. A correção na preparação do teste de bake não altera o produto.

## 2026-12-13 · 0.39.3 · Largura inicial do Path

- Novos Paths sólidos e texturizados começam com Width de 0,02 em coordenadas locais. Paths existentes conservam seu valor.

## 2026-12-13 · 0.39.2 · Seleção estável de camadas

- A camada ativa usa seu identificador persistente. Remover nós temporários ou auxiliares preserva a seleção e os controles exibidos.
- A lista mostra explicitamente a camada ativa e mantém a leitura da seleção de arquivos antigos.

## 2026-12-13 · 0.39.1 · Seleção de camadas e cache de pintura

- A camada recém-criada permanece selecionada ao trocar o cache da pilha inferior.
- O cache automático aceita pinturas estáticas ainda não empacotadas. A geração usa uma cópia temporária do buffer de pixels, sem salvar a pintura original.

## 2026-12-13 · 0.39.0 · Cache da pilha inferior

- O Material Preview pode reutilizar imagens PBR da composição abaixo da camada ativa. O addon atualiza o cache automaticamente quando muda uma camada da faixa inferior.
- **Use Live Below** volta à avaliação ao vivo do material; **Cache Below** reativa o cache.
- A pilha nativa é restaurada ao salvar, renderizar ou executar bake.

## 2026-12-13 · 0.38.1 · Cache automático ao confirmar um Path

- Confirmar um Path gera sua imagem de cache quando a malha é compatível.
- **Use Live Path** mantém a projeção ao vivo para a camada até reativar o cache com **Cache Paths**.
- Smooth by Angle pode permanecer ativo. Modificadores que alteram a malha e shape keys continuam usando projeção ao vivo.

## 2026-12-13 · 0.38.0 · Cache de projeção dos Paths

- **Cache Paths** guarda a projeção dos Paths sólidos e texturizados do material em imagens de dados empacotadas.
- O editor preserva os pontos e as ramificações e refaz o cache ao aplicar uma edição do traçado ou da largura.
- **Use Live Path** recupera a projeção analítica. Malhas incompatíveis conservam essa projeção.

## 2026-12-13 · 0.37.1 · Desempenho de Paths sólidos

- Paths sólidos usam um shader nativo menor para calcular a cobertura.
- **Optimize Preview** atualiza os Paths sólidos salvos no material selecionado, preservando segmentos, ramificações e parâmetros.

## 2026-12-13 · 0.37.0 · Ramificações no Path

- **E** extruda do ponto selecionado um ramo editável que compartilha a junção com o traçado original.
- O histórico modal inclui as ramificações, e o material usa a projeção nativa para todos os trechos.

## 2026-12-13 · 0.36.2 · Criação e edição do Path

- **Add Path** abre a escolha entre desenho livre e formas prontas.
- O desenho continua a partir do ponto selecionado. **Shift + clique** continua subdividindo segmentos.
- O gizmo de navegação funciona durante a edição, e o painel mostra os atalhos do Path.

## 2026-12-13 · 0.36.1 · Transformação e histórico do Path

- **G** move o traçado e **S** altera a escala na Viewport 3D.
- **Ctrl+Z** e **Ctrl+Shift+Z** percorrem o histórico da sessão de edição do Path.

## 2026-12-13 · 0.36.0 · Formas prontas no Path

- O menu **Edit Path** oferece retângulo, triângulo, estrela, círculo e edição livre por pontos.
- As formas fechadas são posicionadas por arraste na viewport e usam os controles existentes da camada Path.

## 2026-12-13 · 0.35.1 · Path sólido e edição na viewport

- Add Path abre o editor para desenhar uma linha sólida com cor e largura ajustáveis. O Path texturizado fica disponível pelo botão de imagem.
- O botão esquerdo arrasta pontos e Alt + arraste desloca o traçado inteiro sobre a malha. O desenho aparece como prévia gráfica durante a edição, e Enter aplica a nova projeção ao shader.

## 2026-12-13 · 0.35.0 · Path

- Nova camada Path, com edição direta na viewport, segmentos retos ou curvos, projeção de uma imagem ao longo do traçado e canais PBR. Os pontos continuam editáveis depois de salvar o arquivo.

## 2026-12-13 · 0.34.0 · Pilha de máscaras na mesma camada

- Depois de Apply Mask, a camada oferece Add Mask e Add Paint Mask. A cobertura das máscaras aplicadas é multiplicada pela máscara editável e o ciclo pode ser repetido na mesma camada.
- Restore Mask reabre a aplicação mais recente. Remover a máscara editável recupera a cobertura anterior.

## 2026-12-13 · 0.33.1 · Revisão do Skin procedural

- Skin passa a gerar sulcos entrecruzados e grão fino, com controles de largura dos sulcos e microtextura. Selecionar Skin novamente atualiza o padrão em uma Fill Layer que usa o Skin da 0.33.0.

## 2026-12-13 · 0.33.0 · Couro e pele procedurais

- As Fill Layers oferecem os padrões Leather e Skin no painel Procedural. Leather cria grão celular com vincos, e Skin cria poros finos. Ambos reutilizam a rampa de cor, o relevo opcional e a projeção do painel.

## 2026-12-12 · 0.32.1 · Controles de transformação recolhidos

- Text Layer e Decal Layer agrupam posição, inclinação, tamanho e profundidade na seção Transform, fechada por padrão.

## 2026-12-12 · 0.32.0 · Transformação de texto e decal

- G, S e R movem, escalonam e giram Text Layers e Decal Layers na Viewport 3D. O painel Layers mostra a dica de teclado no lugar dos botões de transformação.

## 2026-12-12 · 0.31.0 · Atalhos para Text Layer

- G move o texto sobre a malha e R gira o texto no plano da projeção quando a Text Layer está ativa na Viewport 3D.

## 2026-12-12 · 0.30.0 · Mover texto na Viewport 3D

- O botão Move Text move a Text Layer sobre a malha com prévia em tempo real, confirmação por clique e cancelamento por Esc.

## 2026-12-12 · 0.29.1 · Botão único do Workspace

- O ZIP inclui o ajuste aprovado que exibe somente Open Workspace em Layers e abre o Maggioni Texture Studio Lab.

## 2026-12-12 · Migração documental V5

Política de contexto e especificações consolidadas em `agent/`, com histórico preservado. A versão do produto permanece 0.22.4.

## Planejado

- Integrar cada novo fluxo de interface ao Workspace e validar a sincronização com a barra N na mesma entrega.
- Importar materiais PBR de pasta ou ZIP para criar materiais, Fill Layers ou máscaras. Exportar os mapas de uma camada ou da pilha composta em ZIP PBR reimportável. [Roadmap](ROADMAP.md)

- Após a etapa 18, ampliar a biblioteca em três entregas com variações de concreto, ferrugem e madeira, efeitos de desgaste e padrões repetíveis. [Etapa 19](../prompts/19-ETAPA.txt)

## 0.29.0 · Maggioni Texture Studio · 2026-12-12

- O pacote passa a usar o ID `maggioni_texture_studio`. O Blender o instala separadamente do pacote com o ID anterior.

- Adota Maggioni Texture Studio como nome oficial da extensão, dos Workspaces e da biblioteca de presets. Atualiza a documentação e os manuais ilustrados.
- Preserva a identidade técnica da extensão, os dados gravados e os presets existentes. Os nomes padrão de Workspaces antigos marcados pela extensão são atualizados ao abrir o arquivo.

## 0.28.8 · Organização de Layers · 2026-12-12

- Agrupa a pilha e seus botões, os ajustes da camada ativa e a criação de novas camadas em caixas nativas. Masks, Channels e Base Material continuam recolhíveis.
- Exibe um único ícone de Layers no cabeçalho do Lab.

## 0.28.7 · Estilização dos painéis · 2026-12-12

- Identifica Layers, Procedural, Bake e Library com ícones coloridos no Workspace e na barra N. Os atalhos de Workspace também ganham um ícone próprio.
- Agrupa importação, aplicação de presets e gerenciamento em Library. Em Bake, separa o bake PBR da prévia de Base Color.

## 0.28.6 · Borracha em máscaras · 2026-12-12

- Adiciona **Enable Eraser** às máscaras de imagem, ruído e efeitos. Pinceladas de **Eraser** e **Restore** alteram a cobertura do slot selecionado em 3D ou 2D.

## 0.28.5 · Ajuda contextual da captura UV · 2026-12-12

A dica de Fix Effect in UV explica a captura multivista, o uso da mesma máscara na viewport e no bake, a estimativa de áreas ocultas e o retorno ao efeito ao vivo.

## 0.28.4 · Fixação UV de máscaras de oclusão · 2026-12-12

Edge Wear e Cavities podem ser fixados como máscaras UV empacotadas, compartilhadas pela viewport e pelo bake. **Use Live Effect** restaura o efeito procedural.

## 0.28.3 · Ajuda contextual e Blend Modes · 2026-12-12

- Descrições em inglês para ações, menus, opções de diálogo e controles do Texture Studio.
- O menu de contexto da pilha abre os Blend Modes da camada clicada. Os modos continuam disponíveis nos controles de canal e a seleção atual pode ser mantida.

## 0.28.2 · Bucket Fill persistente · 2026-12-12

- Os métodos de preenchimento por clique permanecem ativos na viewport e no Editor de Imagem. Clique novamente em Bucket Fill ou pressione Esc para sair. Cada preenchimento com alteração de pixels tem seu próprio passo de desfazer.

## 0.28.1 · Relevo no bake PBR · 2026-12-12

- No bake da pilha composta, o Normal tangente grava o relevo final, incluindo o Bump de Height.
- Height continua disponível como mapa escalar. O material gerado e a reimportação do par de arquivos evitam somar o relevo duas vezes.

## 0.28.0 · Imagens e máscaras em Fill Layers · 2026-12-12

- **Import Image** carrega uma imagem no Base Color da Fill Layer selecionada e mantém editáveis os Blend Modes.
- **Mask to Fill Layer** cria uma nova Fill Layer no topo com uma cópia editável da máscara, incluindo a imagem de Paint Mask.

## 0.27.0 · Exportação de máscara PNG · 2026-12-12

- **Export Mask as PNG** exporta a máscara combinada da camada ativa nas UVs, incluindo Paint Mask, Edge Wear, inversões e combinações. O seletor oferece resolução e profundidade de 8 ou 16 bits.

## 0.26.1 · Texture Studio Lab · 2026-12-12

- Integra o Workspace opcional Texture Studio Lab, a pintura no Editor de Imagem dedicado e a prévia UV da cor composta. O layout clássico permanece disponível.

## 0.26.1-alpha.2 · Prévia de material no Lab · 2026-12-12

- Exibe a cor base composta do material ativo nas UVs pelo botão **Base Color Preview** no Editor de Imagem. A atualização é sob demanda e usa Cycles. Os padrões do novo layout reduzem a grade, os eixos e os detalhes de objetos auxiliares na Viewport 3D.

## 0.26.1-alpha.1 · Workspace experimental · 2026-12-12

- Oferece o Workspace opcional Texture Studio Lab com área 3D, Editor de Imagem dedicado, inspetor e Asset Browser. Adiciona atalhos de camada, pintura e bake ao cabeçalho 3D.

## 0.26.0 · Bake PBR unificado · 2026-12-12

- Adiciona bake da pilha composta e de uma camada selecionada com Cycles no Workspace e na barra N. Gera mapas PNG ou OpenEXR e monta um material separado com imagens empacotadas. [Guia de bake](../../docs/BAKE.md)

## 0.25.2 · Preservação da pilha em novas importações · 2026-12-12

- Com um material Texture Studio ativo, outra importação PBR automática acrescenta uma Fill Layer no topo da pilha. **New Material** continua disponível na revisão para uma troca explícita.

## 0.25.1 · Controles dos mapas importados · 2026-12-12

- Adiciona escala, projeção e força dos canais importados ao painel **Procedural** no Workspace e na barra N.
- Adiciona **Enable Map Controls** para atualizar uma camada criada na 0.25.0 com ajustes inicialmente neutros. Os valores acompanham duplicatas, cópias e presets.

## 0.25.0 · Importação PBR de pasta e ZIP · 2026-12-12

- Detecta os canais PBR pelos nomes e subpastas, dá preferência a Normal OpenGL e a mapas separados e lê os componentes ARM/ORM para preencher canais ausentes.
- Importa como material, Fill Layer ou máscara. A revisão permite selecionar manualmente as imagens, os espaços de cor e as conversões. O importador empacota as imagens antes de alterar a pilha.

## 0.24.0 · Coleção inicial de presets procedurais · 2026-12-12

- Inclui dez materiais procedurais e três máscaras de efeito com miniaturas nativas. Os materiais podem ser arrastados para a viewport e as máscaras podem ser aplicadas pelo painel **Library**.
- Disponibiliza a coleção offline no Asset Browser e junto dos presets pessoais nos seletores. Use **Duplicate Preset** para gerenciar uma cópia pessoal de um asset incluso.

## 0.23.0 · Presets de camada e máscara · 2026-12-12

- Salva camadas, coleções e máscaras como presets editáveis e mantém os presets de material existentes.
- Adiciona categorias pesquisáveis, duplicação, exclusão, importação e exportação ao painel **Library** no Workspace e na barra N.

## 0.22.4 · Acesso e exclusão de presets · 2026-12-12

- Abre a biblioteca local no Asset Browser do Workspace quando ele ainda mostra os assets do arquivo atual na inicialização.
- Adiciona **Delete Preset** ao menu de contexto da miniatura e ao painel **Library** no Workspace e na barra N.

## 0.22.2 · Remoção das otimizações da 17A · 2026-12-12

- Remove **Pause Material Preview** do Workspace e da barra N.
- Restaura a lógica de validação da pilha da 0.21.2. Mantém a correção de seleção durante a inicialização do Blender.

## 0.22.1 · Edição de camadas em lote · 2026-12-11 · Rejeitada

- Adiciona pausa da prévia no painel Layers. A viewport do Workspace corrente fica em Solid durante os ajustes e volta ao modo de sombreamento original ao retomar ou salvar.

## 0.22.0 · Desempenho e estabilidade · 2026-12-11 · Otimização retirada

- Reutiliza o mapa de conexões e a hierarquia da pilha durante a validação e consulta os estados de roteamento sem repetir leituras dos mesmos metadados para cada canal.
- Aceita mudanças programáticas de seleção durante a inicialização do Blender, quando o contexto ainda está sem objeto.

## 0.21.2 · Aplicar e excluir mesclagem · 2026-12-11

- **Apply Merge** mantém uma Fill Layer e retira da pilha as originais do intervalo.
- O botão **−** exclui uma mesclagem pendente e reativa as originais. Depois de aplicar, o botão exclui a Fill Layer resultante.

## 0.21.1 · Seleção de camadas e presets mesclados · 2026-12-11

- Seleciona um intervalo na lista com **Shift+clique** e oferece **Merge Layers** pelo botão direito, no Workspace e na barra N.
- Salva a **Merged Fill Layer** como preset com suas camadas originais restauráveis. Reaplicar o preset mantém a pilha do material de destino.

## 0.21.0 · Mesclar camadas · 2026-12-11

- **Merge Layers** captura a composição de um intervalo consecutivo de camadas do mesmo nível em uma **Merged Fill Layer** com visibilidade e opacidade próprias.
- Mantém as originais editáveis e excluídas da composição enquanto o resultado está ativo. **Restore Original Layers** reaplica as originais e suas edições.

## 0.20.0 · Apply Mask · 2026-12-11

- Aplica a máscara combinada da camada ou grupo ativo à cobertura, preservando a aparência e o controle de opacidade.
- Mantém a máscara original disponível por **Restore Mask**, no Workspace e na barra N.

## 0.19.1 · Correção da 12B · 2026-12-11

- Captura o arraste da miniatura antes da atribuição nativa de material e aplica o preset pelo mesmo fluxo de **Apply Preset as Fill Layer**.
- Recupera pelo próprio arraste a pilha de um slot afetado anteriormente quando há um único material original registrado e editável.

## 0.19.0 · Etapa 12B · 2026-12-11

- Arrasta um preset da biblioteca Texture Studio Presets para adicionar uma Fill Layer ao material ativo do objeto sob o cursor.
- Preserva a atribuição do material, a seleção e as camadas anteriores. O mesmo fluxo de aplicação continua disponível pela barra N.

## 0.18.1 · Correção da 12A · 2026-12-11

- Atualiza a área inferior do Workspace após salvar presets em sequência. Os presets gravados nas versões anteriores continuam disponíveis na mesma biblioteca local.

## 0.18.0 · Etapa 12A · 2026-12-11

- Salva uma Fill Layer como preset local de material com miniatura em esfera no Asset Browser.
- Aplica o preset como uma camada editável acima da pilha existente, pelo Workspace ou pela barra N.

## 0.17.0 · Etapa 11B · 2026-12-11

- Adiciona máscaras de desgaste em arestas, cavidades, altura, poeira, sujeira, ferrugem e arranhões nos slots A e B.
- Reutiliza prévia em cinza, inversão, combinação e os controles compartilhados entre o Workspace e a barra N.

## 0.16.0 · Etapa 11A · 2026-12-11

- Adiciona camadas de filtro por canal, com brilho e contraste, saturação, inversão, rampa de cor, remapeamento e limiar com transição suave.
- Reutiliza a ordem, a visibilidade, as máscaras e a opacidade da pilha de camadas no Workspace e na barra N.

## 0.15.0 · Etapa 10 · 2026-12-11

- Adiciona **Add Text**, **Edit Text** e **Load Font** em Layers, no Workspace e na barra N.
- Permite editar conteúdo, fonte TTF ou OTF, alinhamento e espaçamento. Os textos usam a projeção de decalque com cor, opacidade, canais PBR e relevo.
- Empacota a imagem do texto e incorpora a fonte local para edição após reabertura.

## 0.14.0 · Etapa 09B · 2026-12-11

- Adiciona **Channels** às camadas de decalque no Workspace e na barra N, com controles PBR e modos de mesclagem por canal.
- Usa a luminância da imagem das novas camadas para **Height** e o Bump nativo do material.

## 0.13.2 · Revisão da etapa 09A · 2026-12-11

- Restringe novas projeções a faces com normais a menos de 45° do eixo do decalque, evitando vazamentos entre faces perpendiculares.
- Oferece **Fix Projection** para aplicar o ajuste a decalques existentes.

## 0.13.1 · Revisão da etapa 09A · 2026-12-11

- Adiciona **Place on Surface** para alinhar a projeção à superfície clicada durante o reposicionamento.
- Adiciona **Spin Decal** para girar a imagem no plano da projeção e identifica a rotação por eixo como **Projection Tilt**.
- Os dois comandos operam também nas camadas de decalque criadas na 0.13.0.

## 0.13.0 · Etapa 09A · 2026-12-11

- Adiciona Decal Layers de Base Color com imagem empacotada e proporção preservada.
- Aplica a imagem numa projeção planar localizada que considera a orientação da superfície e a profundidade.
- Oferece a importação e os controles no Workspace e na barra N.

## 0.12.0 · Etapa 08B · 2026-12-10

- Adiciona Flood Fill 2D com tolerância de 0% a 100% em Paint Layers e Paint Masks.
- Preenche ou apaga pixels conectados ao ponto clicado, com comparação de cor e transparência.
- Preserva o alvo do Editor de Imagens ao desfazer e refazer e empacota o resultado no arquivo.

## 0.11.0 · Etapa 08A · 2026-12-10

- Adiciona o Balde Seletivo para preencher ou apagar faces, peças conectadas, ilhas UV, faces selecionadas ou a imagem inteira.
- Aceita Paint Layers e Paint Masks no Workspace e na barra N, com margem em pixels e proteção para UVs compartilhadas com faces fora da seleção.
- Integra desfazer e refazer do Object Mode e preserva o preenchimento no `.blend`.

## 0.10.0 · Etapa 07C · 2026-12-10

- Adiciona Paint Layers de Roughness, Metallic, Normal, Height, AO, Emission, Emission Strength e Alpha.
- Permite escolher o canal e a resolução na criação. Cada camada guarda uma imagem própria e usa o alfa pintado para controlar sua contribuição.
- Adiciona **Flat Normal**, controle **White Strength** e os modos de mesclagem do canal pintado.

## 0.9.0 · Etapa 07B · 2026-12-10

- Adiciona máscaras pintáveis de 256 a 2048 px às camadas e aos grupos, com pintura 3D e 2D.
- Oferece controles de preto e branco e borracha. As máscaras pintadas usam a opacidade e a combinação A/B existentes.
- Sincroniza o alvo de pintura do material e do Editor de Imagens. Salvar o `.blend` empacota as máscaras, e duplicar uma camada cria uma imagem de máscara independente.

## 0.8.1 · Etapa 07A · 2026-12-10

- Mostra uma confirmação ao empacotar a imagem e ao preparar a pintura 3D ou 2D.

## 0.8.0 · Etapa 07A · 2026-12-10

- Adiciona Paint Layers de Base Color com imagem transparente de 256 a 2048 px no UV ativo.
- Integra o alvo de pintura às duas interfaces do Texture Studio e às ferramentas nativas de Texture Paint 3D e 2D.
- Usa borracha de alfa para revelar as camadas inferiores e empacota as imagens ao salvar o `.blend`.

## 0.7.4 · Fidelidade do bake da 06B2 · 2026-12-10

- Oferece bake de prova de Base Color em até 2048 px. A resolução padrão passa a ser 2048 px.
- Mostra as dimensões da última imagem no painel Bake, no Workspace e na barra N.
- Valida a textura de 2048 px reaplicada a um Brick triplanar denso, comparando com o procedural sob a mesma iluminação.

## 0.7.3 · Etapa 06B2 · 2026-12-10

- Oferece projeção triplanar em coordenadas locais para os dois padrões da Fill Layer, preservando seus parâmetros ao trocar o mapeamento.
- Adiciona bake de prova de Base Color em Cycles CPU, com imagem empacotada no `.blend`.
- Expõe projeção e bake no Workspace e na barra N.

## 0.7.2 · Etapa 06B1 · 2026-12-10

- Adiciona um segundo padrão opcional à Fill Layer com Mix, Multiply, Add, Subtract e Maximum, com controle de Amount.
- A combinação alimenta Color Ramp e Relief e pode ser editada no Workspace ou na barra N.

## 0.7.1 · Workspace Texture Studio · 2026-12-10

- Adiciona uma aba de Workspace com Viewport 3D, barra de ferramentas nativa, inspetor e Asset Browser local.
- Reutiliza os operadores e propriedades dos painéis Layers e Procedural da barra N.
- Abre o layout sob demanda e reutiliza o Workspace já existente no arquivo.

## 0.7.0 · Etapa 06A · 2026-12-10

- Adiciona Noise, Voronoi, Wave, Brick, Gradient, White Noise, Checker e Magic às Fill Layers.
- Edita parâmetros nativos, contraste, intensidade, Color Ramp e relevo pela barra N.
- Oferece coordenadas Generated, UV e Object, com escala, rotação e deslocamento.
- Conserva o padrão no `.blend` e cria cópias independentes ao duplicar ou transferir uma camada.

## 0.6.2 · Roteamento dos canais da pilha · 2026-12-09

- Canais desativados em uma camada passam direto para a camada seguinte. A alteração reduz as dependências do shader ao editar a pilha.
- As caixas de seleção dos canais atualizam a fiação e funcionam com o histórico de desfazer do Blender.
- Ligar ou desligar uma fonte de máscara já conectada altera o controle da instância, mantendo as ligações e o último tipo de fonte.
- **Optimize Preview** aplica o roteamento a materiais existentes, preservando os valores, a ordem, as máscaras e os modos de mesclagem.

## 0.6.1 · Correção de desempenho da 05B · 2026-12-09

- Máscaras reutilizam ligações para ocultar e mostrar uma fonte já definida. A prévia da máscara também reutiliza sua rota após a primeira configuração.
- Novas camadas constroem a composição RNM somente quando **Detail (RNM)** é selecionado.
- **Optimize Preview** atualiza materiais da 0.6.0 preservando parâmetros, modos, IDs e aparência.

## 0.6.0 · Etapa 05B · 2026-12-09

- Modos Normal, Multiply, Add, Subtract, Screen e Overlay em Base Color e Emission.
- Mesclagem escalar para roughness, metallic, altura, AO, intensidade de emissão e alpha, com operações limitadas ao intervalo do canal.
- Normais tangentes interpoladas e normalizadas ou combinadas com Detail (RNM). A altura alimenta o Bump nativo junto da saída do Normal Map.
- Modos preservados em cópias, com edição independente e atualização sob demanda das camadas anteriores.

## 0.5.0 · Etapa 05A · 2026-12-09

- Até duas fontes por máscara, com entrada de imagem UV empacotada como Non-Color ou Noise Texture em coordenadas Generated.
- Inversão independente e combinação de máscaras por Multiply, Add, Subtract e Maximum.
- Visualização isolada da máscara e retorno ao material composto.
- Máscaras persistentes em Fill Layers e grupos, incluídas na duplicação e na transferência entre materiais.

## 0.4.0 · Etapa 04B · 2026-12-09

- Grupos de camadas com visibilidade, opacidade, reordenação, duplicação e dissolução.
- Movimentação de Fill Layers entre grupos e nível principal.
- Cópia de camada ou grupo entre materiais gerenciados com novos IDs e preservação da base e da pilha de destino.

## 0.3.0 · Etapa 04A · 2026-12-09

- Fill Layers com nomes editáveis, duplicação, remoção, reordenação, visibilidade, opacidade e seleção independente dos canais.
- Composição por canal em grupos de nós nativos. Os valores do material gerenciado anterior entram como base da pilha.
- Persistência da pilha no `.blend`, com identificadores persistentes e operações estruturais integradas ao Undo do Blender.

## 0.2.0 · Etapa 03 · 2026-12-09

- Criação de material com Principled BSDF encapsulado em grupo nativo e identificadores persistentes.
- Controles de Base Color, Roughness, Metallic, Normal, Height, AO, Emission, intensidade de emissão e Alpha na barra N.
- Atribuição local ao objeto, preservação de materiais anteriores e restauração no slot ativo.
- Testes de persistência `.blend`, de regressão de atribuições e de renderização nativa com o addon desativado.

## 0.1.0 · Etapa 02 · 2026-12-09

- Extensão instalável pelo Blender, com licença GPL-3.0-or-later e ambiente de referência Blender 5.3.0.
- Aba Texture Studio na barra N com quatro painéis nativos informativos.
- Registro e desregistro repetíveis, com reversão de registro parcial e recarga da interface para desenvolvimento.
- Scripts de build e testes com validação do ZIP e execução em perfis temporários do Blender.

## Em preparação · Etapa 01 · 2026-12-09

- Estrutura inicial, roteiro de validação e registros de desenvolvimento.
- Arquitetura e compatibilidade inicial definidas com base no Blender instalado e na documentação oficial.
- Verificação da sessão Blender via MCP, com captura da viewport.
