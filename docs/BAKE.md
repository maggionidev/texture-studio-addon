# Bake PBR

1. Em Object Mode, selecione a malha e o slot do material Maggioni Texture Studio. Use um mapa UV marcado para renderização com as ilhas dentro do espaço 0–1. O bake usa as faces do slot ativo.
2. No Workspace Maggioni Texture Studio ou em **N > Maggioni Texture Studio > Bake**, clique em **Bake PBR Maps**. Selecione **Composed Stack** para a composição ou **Selected Layer** para os valores e a cobertura da camada ativa.
3. Escolha os mapas, a resolução (512–8192 px), a margem em pixels, os samples e o formato. PNG oferece 8 e 16 bits. Use OpenEXR em meia ou plena precisão para valores lineares fora de 0–1, como emissão HDR.
4. Escolha o prefixo e uma pasta de saída existente para gravar os mapas no disco. Se um nome já existir na pasta escolhida, use outro prefixo.
5. Após o bake, o painel mostra o material gerado. Selecione esse material pelo seletor de materiais para aplicá-lo a uma cópia da malha com as mesmas UVs e comparar com o original. Salve o .blend para manter o resultado empacotado.

Base Color é extraído sem iluminação. AO é a saída de oclusão do material e continua como mapa independente. Height guarda os valores escalares. Em **Composed Stack**, o arquivo `*_normal_with_height` captura a normal tangente OpenGL com o relevo final do Bump. O material gerado usa o Normal para o relevo. Ao reimportar o par `*_normal_with_height` e `*_height`, mantenha os nomes com o mesmo prefixo. A importação conserva as duas imagens e inicia **Height Strength** em zero para evitar a aplicação dupla. Se quiser trabalhar só com o Height, zere **Normal Strength** antes de aumentar **Height Strength**. Em **Selected Layer**, Normal guarda o canal tangente da camada e Height permanece independente. Emission inclui a intensidade. Em **Selected Layer**, Alpha registra a cobertura incluindo visibilidade, opacidade, máscara e a contribuição da imagem de pintura ou decalque, quando aplicável.

Grupos de camada, filtros e camadas mescladas utilizam **Composed Stack**, pois dependem de outras camadas. Use ilhas sem sobreposição para obter um resultado sem disputa entre faces. O bake é síncrono em Cycles CPU e pode demorar nas resoluções maiores.

[Documentação do bake no Blender 5.3](https://docs.blender.org/manual/en/5.3/render/cycles/baking.html).
