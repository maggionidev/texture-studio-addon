# Maggioni Texture Studio

Extensão offline para criar e editar materiais PBR por camadas no Blender. Ajuste a composição na Viewport 3D, pinte texturas e máscaras e gere mapas PBR quando o material estiver pronto. A pilha é editável e usa Principled BSDF e grupos de nós nativos do Blender.

**Versão 0.39.3 · Blender 5.3.0 · ambiente de referência no Windows**

![Prévia UV de Base Color no Editor de Imagem ao lado da Viewport 3D e do painel de camadas](docs/images/05-walnut-preview.png)

*Captura real histórica do Workspace Lab com a prévia UV da cor composta; os nomes na captura antecedem a renomeação para Maggioni Texture Studio.*

## Instalação e primeiro material

1. Baixe `maggioni_texture_studio-0.39.3.zip` na página de [Releases](../../releases). Com esse ZIP em mãos, abra **Edit → Preferences → Get Extensions** e escolha **Install from Disk** no menu do canto superior direito. Selecione o ZIP e ative **Maggioni Texture Studio**.

   Se a versão com ID `texture_studio` estiver instalada, desative-a antes de ativar o pacote com ID `maggioni_texture_studio`. O Blender lista os dois IDs como instalações distintas.
2. Na Viewport 3D, pressione **N** e abra a aba **Maggioni Texture Studio**. Em **Layers**, clique em **Open Workspace** para abrir o **Maggioni Texture Studio Lab**. Os painéis **Layers**, **Procedural**, **Library** e **Bake** também ficam disponíveis pela barra N nos workspaces convencionais.

3. Selecione uma malha em **Object Mode**. Em **Layers**, clique em **Create PBR Material** para preparar o slot ativo. Adicione uma **Fill Layer** e selecione os canais que ela deve afetar.
4. Para pintar ou fazer bake, use uma malha com UVs. No Lab, o atalho **2D** abre a imagem editável da camada selecionada. **Base Color Preview**, no cabeçalho do Editor de Imagem, gera uma prévia UV da cor composta do material.

**Transformar texto e decal.** Selecione uma Text Layer ou Decal Layer. Com o cursor sobre a Viewport 3D em Object Mode, pressione **G** para mover a camada sobre a malha, **S** para ajustar a escala uniforme ou **R** para girá-la no plano da projeção. Em S e R, mova o mouse na horizontal. Clique para confirmar ou pressione **Esc** para cancelar.

Para gerar o ZIP a partir deste repositório no Windows, execute na raiz do projeto. O pacote é gerado em `dist/`.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe' scripts/build.py --blender 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
```

[Guia de instalação e atualização](docs/INSTALLATION.md) · [Guia do usuário](docs/USER_GUIDE.md)

## Traçado sobre a malha

Em **Layers**, clique em **Add Path** para desenhar uma linha sólida na Viewport 3D. Ajuste **Color** e **Width** na camada. Para editar um traçado existente, clique em **Edit Path**. Arraste um ponto com o botão esquerdo ou use **Alt + arraste** para mover o traçado inteiro pela superfície. **Shift + clique** insere um ponto, **C** alterna o segmento entre reto e curvo, e **Delete** remove o ponto. **Enter** aplica o traçado ao material, e **Esc** descarta a edição.

O botão com ícone de imagem ao lado de **Add Path** cria um **Textured Path** com controles de escala, repetição e ângulo da textura. A seção **Channels** oferece os canais PBR. Após mudanças na geometria da malha, abra **Edit Path** e confirme para reprojetar os pontos na superfície atual.

## Recursos

| Recurso | O que você pode fazer |
| --- | --- |
| Camadas e grupos | Organizar a pilha, reordenar camadas e ajustar opacidade, canais e modos de mesclagem. |
| Pintura e máscaras | Pintar em 3D ou 2D, combinar máscaras de imagem, pintura e procedurais, e exportar a máscara combinada da camada ativa em PNG de 8 ou 16 bits. |
| Biblioteca offline | Aplicar e organizar presets de materiais e máscaras, importar conjuntos de mapas PBR de ZIPs ou pastas e ajustar projeção, escala e força por canal. |
| Bake PBR | Consolidar a pilha ou a camada selecionada em mapas PBR com Cycles. Escolha a pasta de saída antes de iniciar. |

[Máscaras de efeito](docs/EFFECT_MASKS.md) · [Biblioteca](docs/LIBRARY.md) · [Importação PBR](docs/PBR_IMPORT.md) · [Bake PBR](docs/BAKE.md)

## Desenvolvimento

O código da extensão está em `addon/texture_studio/` e os testes em `tests/`.

## Autoria e licença

Desenvolvido por **Gabriel Maggioni**. Copyright © 2026 Gabriel Maggioni. O código é distribuído sob [GPL-3.0-or-later](LICENSE); consulte o [aviso de copyright](COPYRIGHT) e o [registro de procedência dos recursos](docs/ASSET_PROVENANCE.md).

[Ambiente de desenvolvimento](docs/DEVELOPMENT.md) · [Arquitetura](agent/context/ARCHITECTURE.md) · [Roadmap](agent/context/ROADMAP.md) · [Limitações conhecidas](docs/KNOWN_ISSUES.md)
