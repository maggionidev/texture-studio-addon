# Máscaras de efeitos na etapa 11B

No Workspace **Maggioni Texture Studio** ou na barra N de **Layout**, selecione uma camada, abra **Masks** e clique em **Add Mask**. Use o menu de fonte do slot A ou B. Os efeitos escrevem cobertura em escala de cinza. A cor, a aspereza e os demais canais vêm da camada à qual a máscara está aplicada.

| Fonte | Distribuição |
| --- | --- |
| Edge Wear | Oclusão ambiente invertida e calculada para dentro da malha. Procura arestas convexas. Em geral, funciona melhor com malha fechada e chanfros. |
| Cavities | Oclusão ambiente que revela contatos e reentrâncias. A geometria vizinha também pode contribuir. |
| Height | Altura Z local normalizada pelo volume delimitador do objeto. |
| Dust | Ruído fino modulado pela orientação da superfície em relação ao eixo Z local. |
| Dirt | Manchas de ruído com mais cobertura nas regiões baixas do objeto. |
| Rust | Manchas procedurais de ruído fractal. |
| Scratches | Marcas finas geradas por ruído alongado no eixo X local. |

**Coverage** desloca o limiar de seleção. **Distance** controla o alcance da oclusão ambiente. **Scale** controla o tamanho do padrão nos efeitos com ruído. **Invert**, **Combine** e **Preview Mask** funcionam como nas demais fontes. Ao voltar a uma fonte de efeito já usada no mesmo slot, seus parâmetros anteriores reaparecem.

## Cycles e Eevee

O Cycles consulta a geometria da cena para a oclusão. O Eevee usa informações do espaço de tela. Desgaste e cavidades podem mudar com o enquadramento ou perder regiões ocultas no Eevee. Compare o resultado final no Cycles antes de avaliar a prova de bake. Os cinco efeitos restantes usam posição e normal ou textura procedural. As distribuições de sujeira, poeira, ferrugem e riscos são aproximações visuais. [Manual do Blender 5.3 sobre o nó Ambient Occlusion](https://docs.blender.org/manual/en/5.3/render/shader_nodes/input/ao.html)

## Fixar em UV

Em Object Mode, selecione uma camada com **Edge Wear** ou **Cavities** e clique em **Fix Effect in UV** no slot da máscara. Em uma camada mesclada, o controle aparece na lista da pilha junto ao nome do efeito. Use um material exclusivo do objeto e UVs de renderização sem sobreposição no tile 0–1.

O Maggioni Texture Studio combina até 27 vistas do Eevee em uma imagem de 1024 × 1024 empacotada no arquivo. A viewport e o bake PBR usam essa imagem. Inversão, combinação entre slots e opacidade continuam ajustáveis. **Use Live Effect** volta para o efeito com seus parâmetros anteriores.

O mapa aproxima o efeito das várias vistas. Áreas ocultas são preenchidas a partir de amostras vizinhas. Cavities considera as malhas visíveis próximas como geometria de contato. Após mover a geometria ou mudar o UV, volte ao efeito ao vivo e capture de novo. A captura pode levar alguns segundos ou minutos, conforme o hardware e a geometria.

## Teste manual

1. Em um cubo chanfrado com UV, crie um material Maggioni Texture Studio. Use metal cinza na base e uma Fill Layer azul menos metálica por cima.
2. Na camada azul, selecione **Edge Wear** no slot A e ligue **Invert**. O metal deve aparecer nas arestas. Compare **Preview Mask** em Material Preview e em Cycles. Em uma peça com sulco ou objetos em contato, compare com **Cavities**.
3. Adicione uma camada marrom e use **Dirt**. Confirme manchas com concentração na parte inferior. Compare com **Rust**, **Dust**, **Height** e **Scratches** em **Preview Mask**, ajustando **Coverage** e **Scale** quando disponível. Use **Return to Material**.
4. Selecione uma fonte no slot B e alterne **Combine** entre **Multiply** e **Maximum**. As duas fontes devem influenciar a cobertura. Reabra **Masks** na barra N, altere um parâmetro e confira o valor no Workspace.
5. Salve e reabra o arquivo em **Layout**. Confirme as duas fontes e seus valores. Rode **Bake Proof** em um objeto com UV e compare o Base Color de prova com a cor composta do material.
