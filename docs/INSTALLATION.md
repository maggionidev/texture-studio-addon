# Instalação

## Instalar a versão 0.39.3

Use `dist/maggioni_texture_studio-0.39.3.zip` com Blender 5.3.0 no Windows, ou baixe o pacote correspondente na página de [Releases](../../../releases). Outras plataformas não foram validadas.

1. Abra **Edit > Preferences > Get Extensions**. No menu do canto superior direito, escolha **Install from Disk**.
2. Selecione o ZIP, confirme a instalação e mantenha a opção de ativação marcada. Se necessário, ative **Maggioni Texture Studio** em **Preferences > Add-ons**.
3. Na Viewport 3D, pressione **N** e selecione **Maggioni Texture Studio**. Use **Layers > Open Workspace** para abrir o layout dedicado.

## Desativar, reativar e atualizar

Em **Preferences > Add-ons**, localize **Maggioni Texture Studio** e use a caixa de seleção para desativar ou reativar. A aba deve desaparecer e reaparecer na Viewport 3D. Para remover, use o menu do item instalado, opção **Uninstall**. Para atualizar, instale o novo ZIP no mesmo repositório local e confirme a substituição quando o Blender solicitar. [Guia oficial de extensões](https://docs.blender.org/manual/en/5.0/advanced/extensions/getting_started.html).

O identificador atual é `maggioni_texture_studio`. Se uma instalação antiga com ID `texture_studio` existir, desative-a antes de ativar a atual: o Blender trata os IDs como extensões distintas. Faça backup dos arquivos `.blend` e da biblioteca antes de atualizar. Para versões já identificadas como `maggioni_texture_studio`, instale o ZIP no mesmo repositório de extensões. Ao abrir um arquivo existente, os nomes padrão dos Workspaces da extensão são atualizados. A biblioteca mantém a pasta e os presets anteriores.
