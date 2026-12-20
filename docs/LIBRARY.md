# Biblioteca local de presets

A biblioteca guarda presets locais de material, camada e máscara. Cada preset fica em um arquivo do Blender no diretório de dados do usuário da extensão, fora da pasta substituída em atualizações. O Asset Browser mostra miniaturas e pesquisa por nome ou categoria. [Manual do Asset Browser para Blender 5.3](https://docs.blender.org/manual/en/5.3/editors/asset_browser.html)

## Coleção inicial

A versão 0.24.0 inclui **dez materiais procedurais**. São eles **Walnut** (madeira), **Cast Concrete**, **Molded Plastic**, **Textured Rubber**, **Brushed Metal**, **Painted Metal**, **Polished Metal**, **Rust**, **Granite** e **Woven Fabric**. As **três máscaras de efeito** são **Dust**, **Dirt** e **Scratches**. Os assets usam nós nativos do Blender e funcionam offline.

1. Abra o Workspace **Maggioni Texture Studio** e pesquise `Starter Collection` no Asset Browser. As miniaturas devem aparecer antes de criar um material. A pesquisa também aceita nomes como `Walnut` ou categorias como `Mineral`.
2. Em uma malha com material Maggioni Texture Studio, arraste **Walnut** para o modelo ou use **Apply** na linha de material em **Library**. Confira uma nova Fill Layer editável na pilha e ajuste a escala no painel **Procedural**.
3. Selecione uma camada sem máscara e use **Apply** na linha de máscara para escolher **Dust**, **Dirt** ou **Scratches**. Confira o efeito em **Layers > Masks** e ajuste a cobertura.
4. Use **Duplicate Preset** para criar uma cópia pessoal quando quiser trocar sua categoria ou removê-la da biblioteca. Os originais inclusos ficam protegidos.

## Presets de camada e máscara

1. Na pilha, selecione a camada, a coleção ou a camada com a máscara desejada. Abra **Library** no Workspace Maggioni Texture Studio ou em **N > Maggioni Texture Studio**.
2. Use **Save Layer Preset** para guardar a camada ou coleção inteira, incluindo sua máscara e seus canais. Use **Save Mask Preset** para guardar somente a máscara da camada ativa. Informe um nome e, se quiser, uma categoria como `Desgaste`.
3. Em outro material, clique em **Apply** na linha do tipo correspondente. A camada ou coleção é adicionada ao topo da pilha. A máscara é colocada na camada selecionada, que precisa estar sem máscara e com o controle de opacidade livre.
4. Altere a nova camada ou máscara e aplique o preset de novo em outro destino para conferir que ele manteve os valores salvos. Para pintura e imagens que usam UV, use uma malha com os mapas UV correspondentes.

O arraste na viewport fica disponível para presets de material. Aplique presets de camada e máscara pelo painel **Library**.

## Categorias e transferência

- Preencha **Category** ao salvar ou use **Set Preset Category** para alterar um preset existente. Deixe o campo vazio para limpar a categoria. No Asset Browser, digite o nome da categoria na busca para ver os itens associados. A categoria é armazenada como tag do preset.
- Use **Duplicate Preset** para criar uma cópia com outro nome na mesma categoria. A cópia pode ser categorizada ou excluída pelo painel e pelo menu de contexto da miniatura.
- Use **Export** para gravar o preset em um arquivo `.blend` fora da pasta da biblioteca. Escolha um nome livre no destino. Com **Import**, selecione esse arquivo para adicionar uma entrada independente à biblioteca local. O preset transporta as imagens empacotadas e conserva seu tipo e sua categoria.

## Mostrar e excluir presets

1. Abra o Workspace **Maggioni Texture Studio** em um arquivo novo com uma biblioteca que já contenha presets. As miniaturas aparecem no Asset Browser inferior antes de criar um material no cubo.
2. Clique com o botão direito sobre um preset de teste, escolha **Delete Preset** e confirme. A miniatura deve desaparecer da biblioteca. A exclusão remove o arquivo do preset permanentemente.
3. Os painéis **Library** no Workspace e em **N > Maggioni Texture Studio** também oferecem **Delete Preset** com um seletor pelo nome.

Se o arquivo aberto ainda usa o preset como material vinculado, a exclusão é bloqueada. Camadas e máscaras aplicadas como cópias continuam disponíveis na pilha.

## Salvar e aplicar

1. Em **Object Mode**, selecione um objeto com material Maggioni Texture Studio e uma **Fill Layer**. Ajuste, por exemplo, **Base Color** e **Metallic**.
2. No inspetor do Workspace ou em **N > Maggioni Texture Studio > Library**, clique em **Save Material Preset** e informe um nome. Aguarde a prévia aparecer no Asset Browser inferior. Salve um segundo preset para conferir que as duas miniaturas aparecem sem atualizar manualmente. Para abrir a biblioteca de novo no Workspace, clique em **Show Local Presets**.
3. Abra outro arquivo. Selecione uma malha com material Maggioni Texture Studio e uma camada de cor diferente. Em **Library**, clique em **Apply Preset as Fill Layer**, pesquise o nome e confirme.
4. Confira a nova camada acima da pilha. Se o preset tiver máscara, a camada anterior deve continuar visível fora da cobertura. Altere a cor ou a máscara da nova camada e reaplique o preset. A segunda cópia deve recuperar os valores salvos.
5. Alterne entre **Layout** e o Workspace. Salve e reabra o arquivo para conferir a pilha e os valores.

O valor e a aparência finais dependem do material de destino quando a Fill Layer usa transparência, mistura ou máscara. A miniatura usa os valores base do material de origem abaixo da camada, sem compor o restante da pilha.

Uma **Merged Fill Layer** também pode ser salva com **Save Material Preset**. A aplicação coloca a mesclagem no material de destino, acompanhada de cópias das originais. Selecione a camada mesclada e use **Restore Original Layers** para reativar essas cópias. A miniatura mostra a composição sobre os valores base salvos no preset. Depois de **Apply Merge**, o preset contém apenas a Fill Layer finalizada.

## Aplicar por arraste no Workspace

1. Em outro arquivo, use duas malhas em Object Mode e prepare uma camada de cor diferente no material Maggioni Texture Studio da malha de destino. Deixe a outra malha selecionada.
2. Abra **Library > Show Local Presets** no Workspace. Arraste a miniatura do preset da biblioteca **Maggioni Texture Studio Presets** e solte sobre a malha de destino, diretamente na Viewport 3D. A camada deve aparecer no topo da pilha do material ativo da malha sob o cursor. A outra malha deve continuar selecionada.
3. Selecione a malha de destino e abra Layers. Edite a camada recém-criada. Use **Ctrl+Z** e **Ctrl+Shift+Z** para verificar o histórico. Arraste novamente e pressione **Esc** antes de soltar. A quantidade de camadas deve permanecer igual.
4. Em **Layout**, use **N > Maggioni Texture Studio > Library > Apply Preset as Fill Layer** para reaplicar o mesmo preset. A cópia nova conserva os valores gravados. Salve e reabra o arquivo para conferir a pilha.

O arraste da extensão atua na biblioteca **Maggioni Texture Studio Presets** do Workspace e requer uma malha local com material Maggioni Texture Studio editável no slot ativo. Em malhas com vários slots, escolha o slot de destino antes do arraste. Materiais compartilhados seguem o comportamento do Blender, com a mesma pilha em cada objeto que usa o material.

Se um arraste anterior deixou um preset vinculado no slot com o aviso **Managed shader changed or unavailable**, arraste o preset de novo com a 0.19.1 ou use **Apply Preset as Fill Layer**. A extensão recupera a pilha e adiciona a camada editável quando o slot aponta para um preset da biblioteca local e há um único material Maggioni Texture Studio original registrado para aquele slot. Quando o registro está ausente ou é ambíguo, a operação é cancelada e o material permanece como estava.
