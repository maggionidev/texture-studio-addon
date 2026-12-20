# Guia do usuário

Após [instalar a extensão](INSTALLATION.md), selecione uma malha no **Object Mode**. Pressione **N** na Viewport 3D e abra **Maggioni Texture Studio > Layers**. Se a malha tiver vários slots, selecione o slot desejado em **Material Properties**. Use **Create PBR Material** para criar o material Maggioni Texture Studio no slot ativo.

| Canal | Controle |
| --- | --- |
| Base Color | Cor da superfície. Use Material Preview ou Rendered para ver o resultado. |
| Roughness | Controla a nitidez do reflexo. |
| Metallic | Controla a contribuição metálica. |
| Normal | Normal codificada em RGB no espaço tangente. Os componentes lineares R, G e B do valor neutro são 0,5, 0,5 e 1, respectivamente. Use uma malha com UVs para a orientação tangente. |
| Height | Entrada auxiliar de bump. Relevo exige variação espacial, como uma textura de altura. |
| AO | Multiplicador auxiliar de Base Color. 1 preserva a cor. |
| Emission | Cor emitida, com ajuste separado de intensidade. |
| Alpha | Opacidade. 1 é opaco e 0 é transparente. |

Use **Restore Previous Material** para recuperar a atribuição anterior ou **Ctrl+Z** para desfazer a criação ou restauração. As alterações nos canais são salvas no `.blend`. Os painéis **Procedural**, **Library** e **Bake** já oferecem texturas procedurais, [biblioteca local de presets](LIBRARY.md), [importação PBR](PBR_IMPORT.md) e [bake PBR](BAKE.md). No bake, escolha uma pasta de saída existente antes de iniciar. O Workspace e a barra N compartilham os dados e operadores.

## Fill Layers

1. No material gerenciado, escolha **Add Fill Layer**. Use **Base Material** para acessar os valores abaixo da pilha.
2. Edite o nome na lista. Selecione a camada e ajuste **Opacity**, marque os canais que ela deve afetar e preencha seus valores. Uma camada nova afeta Base Color por padrão.
3. Use o ícone de olho para mudar a visibilidade, as setas para reordenar e os ícones ao lado da lista para duplicar ou remover. As linhas superiores são compostas depois das inferiores e têm precedência a 100% de opacidade.

Uma camada de cor pode ficar acima de uma camada de rugosidade sem afetar o acabamento. As operações estruturais entram no Undo. Tanto a pilha quanto seus valores são salvos no `.blend`.

## Grupos e cópia entre materiais

Use **Add Group**, identificado pelo ícone de pasta com mais, para criar um grupo no nível principal. Selecione o grupo e adicione uma Fill Layer dentro dele. Para mover uma camada existente, selecione-a e abra o ícone de pasta ao lado de **Copy to Material**. Escolha outro grupo ou **Top Level**.

O olho controla a visibilidade do grupo inteiro e **Opacity** controla a contribuição do conjunto. As setas movem o grupo como um bloco ou movem uma camada entre as outras do mesmo nível. Duplicar um grupo inclui seus membros. Remover um grupo mantém seus membros no nível principal, na mesma ordem.

Para transferir, prepare um segundo material com **Create PBR Material**. No material de origem, selecione uma camada ou um grupo, clique em **Copy to Material** e escolha o segundo material. A cópia entra no topo da pilha de destino e pode ser editada de forma independente. A base e as camadas existentes permanecem no destino.

## Máscaras de camada e grupo

Selecione uma Fill Layer ou um grupo e abra **Masks > Add Mask**. A fonte **A** começa em **Noise**. Ajuste **Scale** para mudar o tamanho das manchas. Para usar um arquivo, clique em **Load Image** na fonte desejada. A imagem usa as UVs da malha, é lida em luminosidade como Non-Color e vai empacotada no `.blend`.

Branco deixa a camada visível, preto revela as camadas inferiores e cinza reduz a contribuição. **Invert** inverte a fonte correspondente. Com **A** e **B** ligadas, **Combine** permite usar Multiply, Add, Subtract (A menos B) ou Maximum. A opacidade da camada ainda controla a intensidade do efeito.

Clique em **Preview Mask** para conferir a área de influência em cinza. Use **Return to Material** para retomar o material composto antes de renderizar ou entregar o arquivo. **Remove Mask** recupera o controle original de opacidade da camada.

## Modos de mesclagem por canal

Selecione uma **Fill Layer**, marque os canais que deseja usar e abra **Blend Modes**. Cada botão mostra o canal e seu modo atual. Selecione o modo e confirme no diálogo.

| Canal | Modos disponíveis |
| --- | --- |
| Base Color e Emission | Normal, Multiply, Add, Subtract, Screen e Overlay |
| Roughness, Metallic, Height, AO, Strength e Alpha | Normal, Multiply, Add e Subtract |
| Normal Map | Normal para transição direcional, Detail (RNM) para reorientar o detalhe sobre a normal inferior |

**Normal** usa o valor da camada superior sob a cobertura da máscara e da opacidade. Os outros modos calculam um resultado com o canal inferior e então aplicam essa cobertura. Por exemplo, use **Multiply** em Base Color da ferrugem e **Add** em Roughness. Onde a máscara é preta, o metal preserva a cor e o acabamento anteriores.

Normais usam RGB codificado em espaço tangente OpenGL. Height é um valor escalar de relevo, e uma máscara com variação espacial fornece diferenças de altura ao Bump nativo. Ao editar o primeiro modo de uma camada antiga, a extensão atualiza o grupo dessa camada e preserva seus valores, ligações e máscara.

### Atualizar a prévia de um material existente

**Optimize Preview** aparece em **Layers** quando o material ainda usa o roteamento de uma versão anterior. Clique uma vez por material. As caixas de seleção dos canais determinam quais camadas participam do cálculo de cada canal. A primeira visualização e a adição de camadas, máscaras ou tipos diferentes de fonte ainda podem levar o Eevee a compilar o shader. [Material Preview no Blender](https://docs.blender.org/manual/en/5.2/editors/3dview/display/shading.html#material-preview)

## Texturas procedurais

Selecione uma Fill Layer em **Layers** e abra **Procedural > Add Pattern**. A fonte alimenta **Base Color** e acompanha a opacidade, as máscaras e o modo de mesclagem da camada. Mantenha **Base Color** marcado para ver o padrão. Os controles de cada tipo retornam aos valores padrão na troca. O mapeamento e a rampa são preservados.

- **Contrast** ajusta a diferença em torno do meio-tom. **Intensity** escala o sinal que chega à rampa. Em **Color Ramp**, clique nas cores e ajuste a posição das paradas.
- Em **Mapping**, **Generated** usa a caixa do objeto, **UV** usa o mapa marcado como ativo para renderização e **Object** usa as coordenadas locais. Ajuste **Scale**, **Rotation** e **Offset** no mesmo painel. [Coordenadas de textura no Blender](https://docs.blender.org/manual/en/5.3/render/shader_nodes/input/texture_coordinate.html)
- **Relief** envia a intensidade do padrão ao canal **Height** em valores escalares. **Strength** controla a contribuição ao Bump. A cor da rampa pode mudar sem alterar o relevo.
- **White Noise** distribui valores aleatórios por célula. Use **Cells** para controlar a densidade. Em **Brick**, a argamassa recebe o extremo escuro da rampa e os tijolos variam ao longo dela.

O **X** ao lado do padrão principal recupera os valores de preenchimento anteriores. [Nós de textura do Blender](https://docs.blender.org/manual/en/5.3/render/shader_nodes/textures/index.html)

### Combinar dois padrões

Em **Procedural**, abra **Second Pattern > Add Second Pattern** e escolha um segundo tipo. Os dois padrões compartilham as coordenadas de **Mapping** e têm seus próprios parâmetros. A combinação passa pelos controles comuns de contraste e intensidade e, depois, alimenta a rampa de cores e o relevo.

**Amount** interpola o resultado do modo escolhido com o primeiro padrão. Em zero aparece o primeiro padrão. Em um aparece o resultado integral de **Mix**, **Multiply**, **Add**, **Subtract** ou **Maximum**. Por exemplo, escolha **Brick** como primeiro padrão e **Noise** como segundo, aplique **Multiply** e reduza **Amount** para variar suavemente os tijolos. O **X** em **Second Pattern** recupera a fonte única e preserva os ajustes do primeiro padrão.

### Projeção triplanar

Em **Procedural > Mapping**, escolha **Triplanar**. Os padrões são amostrados nos três planos locais do objeto e combinados conforme a orientação de cada face. Use **Scale**, **Rotation** e **Offset** para ajustar o mapeamento, e gire a viewport para conferir as laterais. A projeção triplanar funciona sem UVs na viewport. [Transformação vetorial no Blender](https://docs.blender.org/manual/en/5.3/render/shader_nodes/utilities/vector/transform.html)

### Bake de prova

Selecione uma malha cujas faces usem o material ativo e cujo mapa UV de render tenha ilhas separadas. Abra **Bake > Bake Base Color Proof** e confirme. A resolução padrão de **2048 px** ajuda a conservar juntas finas e outros detalhes em ilhas UV pequenas. Use os tamanhos menores para provas rápidas. O painel mostra as dimensões da imagem mais recente.

A imagem empacotada contém a cor composta sem iluminação. No **Image Editor**, selecione a imagem **Base Color Proof** e confira o detalhe. Para comparar a aparência no objeto, use a imagem com as mesmas UVs e mantenha a iluminação e os demais canais do material. Salve o `.blend` para conservar a imagem. [Bake no Cycles](https://docs.blender.org/manual/en/5.3/render/cycles/baking.html)

## Workspace Maggioni Texture Studio

Em **Layout**, pressione **N** e abra **Maggioni Texture Studio > Layers > Open Workspace**. O Blender adiciona a aba **Maggioni Texture Studio** ao arquivo e ativa o layout. Nos próximos acessos, selecione a aba no topo ou use **Open Workspace** novamente.

- Edite camadas, canais, máscaras e procedurais no inspetor à direita. Use **Base Material** para os valores de fundo e **Channels** para os canais e modos de mesclagem da camada selecionada. Na seleção de materiais com mais de um slot, a lista do inspetor alterna o slot ativo.
- Use os controles nativos da viewport no topo e à esquerda. Pressione **Numpad .** para enquadrar o objeto selecionado, se necessário.
- O **Asset Browser** inferior abre a biblioteca **Maggioni Texture Studio Presets** quando está configurado para **Current File** na inicialização do Workspace. Use o seletor para navegar por outras bibliotecas locais. [Guia da biblioteca](LIBRARY.md)
- Para liberar espaço, arraste as divisões entre os editores ou recolha as seções do inspetor. A barra **N** também pode ser aberta dentro do Workspace.

O inspetor e a barra N refletem a mesma camada, máscara e material ativos quando mostram o mesmo objeto. Alterne para **Layout** a qualquer momento para continuar o trabalho. Salve o `.blend` para manter a organização dos editores e deixe **Load UI** habilitado ao reabrir. [Workspaces do Blender](https://docs.blender.org/manual/en/5.3/interface/window_system/workspaces.html)

## Paint Layers

Em **Layers**, selecione um material gerenciado numa malha com UV. Clique em **Add Paint Layer**, escolha a resolução e confirme. O Maggioni Texture Studio cria uma imagem transparente e seleciona o alvo. A viewport e a barra de ferramentas usam o modo **Texture Paint** do Blender. No inspetor do Workspace, a seção **Layers** aparece abaixo das opções nativas de pincel. A barra N oferece os mesmos controles.

Use **Brush** ou **Eraser** e ajuste cor, tamanho, força e falloff. A borracha reduz o alfa da imagem e revela a pilha abaixo. Para pintar no Editor de Imagens, clique em **Paint in 2D**. Se o Workspace estiver usando o Asset Browser inferior e ainda não houver um Editor de Imagens, esse botão usa a área inferior. Para retornar ao Asset Browser, escolha-o no seletor de tipo de editor.

**Pack Image** empacota a imagem selecionada e mostra uma confirmação temporária no Blender. **Paint in 3D** e **Paint in 2D** também confirmam qual camada está pronta para pintar. Ao salvar o `.blend`, o Maggioni Texture Studio empacota as imagens de pintura. Use **Exit Texture Paint** para voltar às operações de organização das camadas.

## Máscaras pintáveis

1. Em **Object Mode**, abra **Layers** e selecione uma camada ou grupo numa malha com UVs. Abra **Masks** e clique em **Add Paint Mask**. Se já houver uma máscara, use o ícone de pincel da fonte A ou B. Escolha uma resolução de 256 a 2048 px. A imagem começa preta, e o Blender entra em Texture Paint se todas as faces usarem o slot de material ativo.
2. Use **White · Reveal** para revelar a camada. Use **Black · Hide** ou **Eraser** para ocultar trechos. O efeito acompanha a pilha de materiais. **Paint in 2D** abre a mesma imagem no Editor de Imagens.
3. Use **Preview Mask** para ver a cobertura em tons de cinza e **Return to Material** para voltar ao material composto. Os controles de inversão e combinação A/B continuam disponíveis. Use **Exit Texture Paint** para trocar o tipo de fonte ou a combinação.
4. Salve o `.blend` para empacotar a imagem pintada. Para preservar uma pintura ao experimentar Noise ou Image no mesmo slot, volte à opção **Paint** quando quiser restaurá-la.

O inspetor do Workspace e a barra N oferecem os mesmos controles. Em uma malha com faces distribuídas em vários slots de material, use **Paint in 2D**.

## Pintura nos canais PBR

Ao criar uma **Paint Layer**, escolha **Channel** e **Resolution**. A camada afeta somente o canal escolhido. Use **Brush** para pintar e **Eraser** para recuperar o valor das camadas de baixo. **Paint in 3D**, **Paint in 2D** e **Pack Image** funcionam com a imagem do canal selecionado.

- **Base Color** e **Emission** usam cor. Para enxergar Emission, deixe a intensidade de emissão acima de zero.
- **Roughness**, **Metallic**, **Height**, **AO** e **Alpha** usam a luminosidade da pincelada como valor. Preto vale 0 e branco vale 1. **Height** altera o relevo aparente via Bump, e **Alpha** controla a opacidade do material.
- **Emission Strength** usa o mesmo princípio. **White Strength** define a intensidade representada por branco, de 0 a 100.
- **Normal** usa vetores tangentes codificados em RGB no padrão OpenGL. **Flat Normal** seleciona o azul neutro (0,5, 0,5, 1). A camada usa o UV de renderização. Preserve esse UV como ativo para render ao editar ou reutilizar o material.

Use **Exit Texture Paint** para alterar o modo de mesclagem da camada. O Workspace e a barra N mostram o canal da imagem e oferecem os mesmos controles.

## Balde Seletivo na viewport

Em **Object Mode**, selecione uma Paint Layer ou abra a fonte pintável de uma máscara em **Layers**. Clique em **Bucket Fill** no Workspace ou na barra N. Escolha **Add** e a cor ou o valor da máscara. Use **Remove** para limpar a contribuição da região.

| Região | Como usar |
| --- | --- |
| **Polygon** | Confirme e clique numa face na viewport. |
| **Connected Mesh** | Clique numa peça para alcançar as faces conectadas do material ativo. |
| **UV Island** | Clique numa face para alcançar a ilha que contém suas UVs. |
| **Selected Faces** | Selecione as faces em Edit Mode, volte a Object Mode e confirme. |
| **Full Image** | Confirme para preencher também os pixels fora das ilhas. |

A margem estende o preenchimento em texels livres. Quando a ferramenta encontra UVs compartilhadas com faces fora do alvo, preserva os pixels comuns e mostra um aviso. Use **Ctrl+Z** para desfazer ou **Ctrl+Shift+Z** para refazer. O preenchimento fica na imagem empacotada ao salvar o `.blend`.

## Flood Fill 2D por tolerância

Em **Object Mode**, selecione uma Paint Layer ou uma Paint Mask e abra **Bucket Fill → Flood Fill 2D** no Workspace ou na barra N. Escolha **Add** ou **Remove**, ajuste **Tolerance (%)**, confirme e clique no Editor de Imagens. No Workspace, a ferramenta pode abrir a imagem na área inferior. Em um layout convencional, abra um Editor de Imagens vazio ou com o alvo.

A ferramenta compara cada pixel à cor e à transparência do ponto clicado. Com 0%, a região exige igualdade. Aumente a tolerância para incluir pixels próximos ao tom inicial. A seleção segue pelos lados dos pixels. Regiões separadas por uma barreira fora da tolerância permanecem intactas. Use **Ctrl+Z** e **Ctrl+Shift+Z** para desfazer e refazer. O preenchimento acompanha a imagem empacotada quando você salva.

## Traçados na superfície

Em **Layers**, abra **Add Path** no Lab ou na barra N e escolha **Free Draw / Edit Points**, **Rectangle**, **Triangle**, **Star** ou **Circle**. Use **Edit Path** para voltar a editar uma camada Path existente. As dicas de atalhos aparecem abaixo de **Edit Path**.

Para continuar um traçado, selecione um ponto e clique na malha para adicionar o próximo. Em um ponto interno, o novo ponto entra logo depois do selecionado. Ao selecionar a primeira ponta de um traçado aberto, a extensão acontece por essa ponta. Use **Shift + clique** para subdividir o segmento mais próximo. O gizmo de navegação da viewport continua disponível durante a edição.

Para ramificar, selecione um ponto, pressione **E** e clique na malha para posicionar a ponta do novo ramo. Continue clicando para prolongar o ramo. Para extrudar a partir de um segmento, crie primeiro um ponto com **Shift + clique**. Mover o ponto de junção move a origem dos ramos conectados. **Esc** cancela uma extrusão que ainda aguarda clique. **Ctrl+Z** e **Ctrl+Shift+Z** desfazem e refazem a criação do ramo dentro da sessão.

Para usar uma forma pronta, clique e arraste sobre a malha para definir seu tamanho. Solte para editar a forma como um traçado comum. Arraste um ponto para ajustá-lo ou use **Alt + arrastar** para mover o traçado. Mantenha o contorno sobre a superfície visível do objeto. **Enter** aplica o novo traçado à camada e **Esc** preserva o anterior. A forma usa a cor, a espessura, a textura e os canais da camada ativa.

Durante a edição, pressione **G** para mover o traçado inteiro ou **S** para redimensioná-lo a partir do centro. Mova o mouse e clique ou pressione **Enter** para confirmar a transformação. **Esc** durante a transformação devolve o traçado à posição e ao tamanho anteriores. Use **Ctrl+Z** para desfazer e **Ctrl+Shift+Z** para refazer edições nesta sessão. Pressione **Enter** no modo de edição para aplicar ao material.

## Decalques

1. Em **Object Mode**, selecione a malha e use **Create PBR Material** se ela ainda não tiver um material do Maggioni Texture Studio.
2. Abra **Layers** no Workspace Maggioni Texture Studio ou na barra N e use **Add Decal**. Escolha um PNG transparente e ligue **Material Preview**. A projeção inicial aponta para a frente local do objeto (−Y), com tamanho para as primitivas padrão.
3. Use **Place on Surface** e clique na malha para reposicionar o decalque e alinhar a projeção à face clicada. Em objetos curvos, repita o clique ao mover a imagem para outro ponto. Use **Spin Decal** com um ângulo em graus para girar a imagem sobre a superfície. **Position** e **Projection Tilt** permitem ajustar a posição e a inclinação manualmente no espaço local. **Size** define a dimensão do lado mais longo da imagem. **Depth** limita a distância da superfície em relação ao plano da projeção, para os dois lados. A superfície também precisa estar voltada para a projeção. Em geometrias dobradas ou com várias peças no mesmo material, reduza **Depth** para isolar a região.
4. Ajuste **Opacity** para misturar com as camadas inferiores. O alfa do PNG preserva o material nas áreas transparentes. Salve e reabra o .blend para testar a imagem empacotada.

Em decalques criados até a 0.13.1, use **Fix Projection** para aplicar o corte angular à camada selecionada. As novas camadas já limitam a cobertura a superfícies com a normal a menos de 45° do eixo de projeção. Se o decalque cortar numa aresta ou sumir com uma inclinação próxima de 45°, use **Place on Surface** para alinhar o eixo à face desejada.

A projeção é planar e pode apresentar compressão quando a imagem ocupa uma área de curvatura acentuada. Reduza **Size** para limitar a projeção à região próxima ao ponto clicado.

Em um cubo e um cilindro padrão, o logotipo deve aparecer pela frente e o material de base deve permanecer visível no lado oposto. Teste as mesmas alterações no inspetor do Workspace e em **Layout > barra N > Maggioni Texture Studio > Layers**.

Expanda **Layers > Channels** na camada de decalque. Cada caixa ativa o canal correspondente dentro da região projetada, respeitando a opacidade, o alfa da imagem e as máscaras. **Base Color** usa a imagem importada. **Roughness**, **Metallic**, **AO**, **Emission**, **Strength** e **Alpha** usam valores uniformes escolhidos por camada. **Normal** aceita uma cor que codifica uma normal tangente OpenGL e segue a UV ativa de renderização da malha. Para iluminar somente o decalque, ative **Emission** e escolha uma cor. Ative **Strength** para sobrescrever também a intensidade.

Em um decalque novo, ative **Height** e ajuste **Amount**. A luminância da imagem é multiplicada por esse valor para alimentar o Bump do material. Teste com uma imagem que combine áreas claras e escuras e observe a iluminação em **Material Preview**. Arquivos com decalques antigos preservam seus nodes e oferecem altura uniforme. A importação de imagens separadas por canal fica fora da 09B.

## Textos personalizados

1. Em **Layers**, no Workspace Maggioni Texture Studio ou na barra N, clique em **Add Text**. Informe um número de série, como SN-204. Para inserir outra linha, digite **\n**. **Alignment** alinha as linhas entre si. **Character Spacing** e **Line Spacing** ajustam a distância entre caracteres e linhas.
2. Use **Load Font** para aplicar um arquivo TTF ou OTF de até 16 MiB. A fonte é incorporada ao .blend. **Edit Text** reabre o conteúdo e oferece **Use Blender Font** para voltar à fonte padrão.
3. Use **Place on Surface**, **Position** e **Spin Decal** para posicionar e girar o texto. **Size** define o comprimento do lado maior da projeção. **Opacity** mistura o texto com as camadas inferiores.
4. Abra **Channels**. Ajuste **Base Color** para mudar a cor e ative **Roughness**, **Metallic** ou **Emission** conforme o acabamento desejado. Para relevo, ative **Height** e aumente **Amount**. Os canais atuam sobre os glifos.
5. Salve e reabra o .blend para conferir a aparência e a edição do texto e da fonte. Em uma malha com UV de renderização, execute **Bake → Bake Base Color Proof** e confira o número de série na imagem de prova.

Cada camada aceita até 256 caracteres. A imagem tem até 1024 pixels no lado maior. Textos extensos ou projetados sobre curvas acentuadas podem perder nitidez. Para peças curvas, use **Place on Surface** e ajuste **Size**.

## Filtros por camada

1. No Workspace Maggioni Texture Studio ou na barra N, selecione a camada acima da qual deseja inserir o filtro. Clique em **Layers → Add Filter** e escolha o tipo e o canal. A camada processa o valor composto imediatamente abaixo dela.
2. Use **Brightness / Contrast** para clarear ou alterar o contraste, **Saturation** para ajustar a saturação HSV e **Invert** para inverter o canal. **Color Ramp** usa a luminância como posição da rampa; ajuste as cores e os pontos diretamente em Layers.
3. **Remap** converte o intervalo **From Min/Max** no intervalo **To Min/Max** e limita o resultado aos extremos de saída. Em canais de cor, faz o cálculo em cada componente RGB. **Threshold** compara o valor escalar ou a luminância com o limiar. Aumente **Softness** para obter uma transição suave.
4. Combine os filtros em camadas separadas. Use a ordem, o olho, **Opacity** e as máscaras de Layers para controlar a contribuição de cada filtro. Saturação e rampa estão disponíveis em **Base Color** e **Emission**. Os demais filtros também aceitam **Roughness**, **Metallic**, **Height**, **AO** e **Alpha**.

Eevee e Cycles usam os mesmos nós de filtro. A aparência final também depende da iluminação e da renderização do material. **Bake → Bake Base Color Proof** usa Cycles para verificar a cor composta em UV. A suavização desta entrega atua no intervalo de valores do limiar. O filtro não desfoca a textura.

## Aplicar a máscara à camada

1. Em **Object Mode**, selecione uma camada ou grupo com máscara e abra **Layers > Masks** no Workspace Maggioni Texture Studio ou na barra N.
2. Clique em **Apply Mask**. A cobertura combinada de A e B continua a produzir a mesma aparência, incluindo áreas parciais. A opacidade da camada continua editável.
3. Use **Preview Mask** para conferir a cobertura em cinza e **Restore Mask** para voltar a editar os slots originais. Se você ajustou a opacidade após aplicar, esse valor é mantido ao restaurar.

A cobertura aplicada usa o grafo nativo de máscara. Máscaras procedurais continuam sendo avaliadas sobre a malha. Máscaras pintadas usam uma cópia independente da imagem. Esse fluxo mantém o material funcional ao reabrir o arquivo e pode ser desfeito pelo histórico do Blender.

## Mesclar camadas consecutivas

1. No **Workspace Maggioni Texture Studio** ou em **N → Maggioni Texture Studio → Layers**, clique no nome de uma das extremidades. Segure **Shift** e clique no nome da outra extremidade. A lista destaca o intervalo inteiro.
2. Clique com o botão direito sobre uma camada selecionada e escolha **Merge Layers**. O botão **Merge Layers** também oferece o seletor **Through** para escolher a outra extremidade.
3. Confira a **Merged Fill Layer**. A aparência deve permanecer igual com opacidade 1. A camada resultante tem controles próprios de visibilidade e opacidade, e seus canais continuam interagindo com as camadas abaixo.
4. Selecione uma original indentada para editar seus parâmetros. Com a mesclagem ativa, ela fica fora da composição e suas edições ficam guardadas.
5. Use **Apply Merge** para manter a aparência em uma única **Fill Layer** e remover da pilha as originais daquele intervalo. A camada mantém a composição em nodes, com visibilidade e opacidade editáveis. Confirme o diálogo para aplicar.
6. Use **Restore Original Layers** ou **−** enquanto a mesclagem está pendente para descartar o resultado e reativar as originais com seus ajustes atuais. Após aplicar, **−** exclui a Fill Layer resultante. O histórico do Blender permite desfazer ambas as operações.

As extremidades precisam estar no mesmo nível da pilha ou dentro do mesmo grupo. Grupos inteiros, outras mesclagens, intervalos entre grupos e camadas com controles externos incompatíveis ficam fora das opções válidas. A composição usa nodes nativos e mantém a dependência dos canais em relação às camadas inferiores.
