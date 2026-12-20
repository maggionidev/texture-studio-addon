# Limitações conhecidas

## Versão 0.22.2

- No NEXO 07 com 39 camadas, criar uma Fill Layer em Material Preview pode exibir o shader provisório do Eevee enquanto o material é compilado. O ensaio de cliques e as condições dos perfis estão no [registro de testes](../logs/TEST_LOG.md). A correção de latência segue pendente na etapa 17A.

## Versão 0.12.0

- O Balde Seletivo atua sobre imagens de pintura em Object Mode. Os modos geométricos exigem UVs no intervalo 0–1 e detectam sobreposição na resolução da imagem.
- Objetos que compartilham o mesmo material também compartilham a imagem. A proteção contra sobreposições considera as faces do material ativo na malha selecionada. Os modos por clique exigem uma face original identificável no raycast.
- O Flood Fill atua na imagem, com conexão pelas quatro direções. Em layouts convencionais, abra um Editor de Imagens com o alvo ou deixe um editor vazio para a operação.

## Versão 0.10.0

- Cada Paint Layer edita um canal e usa o mapa UV associado na criação. Em **Normal**, preserve esse mapa como UV de renderização em todas as malhas que usam o material, pois ele define a base tangente.
- Use **Paint in 2D** em malhas com faces atribuídas a vários slots de material. O Texture Paint 3D nativo pode atingir vários slots com uma só pincelada.
- As máscaras pintáveis usam o UV ativo na criação. Use **Exit Texture Paint** para trocar as fontes A/B ou a operação de combinação.

### Limitações das entregas anteriores

- A fidelidade do bake depende da área ocupada pelas ilhas UV e da densidade do padrão. Para Brick triplanar denso, use 2048 px para preservar melhor as juntas. Bases com ilhas pequenas ou frequências mais altas ainda podem perder detalhe.
- O bake de prova exporta Base Color em Cycles CPU. A aparência iluminada da viewport também depende de luzes e dos demais canais. O bake PBR multicanal segue para sua etapa.

## Versão 0.7.3

- O bake de prova produz um único mapa Base Color em baixa resolução, usando Cycles em CPU. Exige um mapa UV ativo para render e que todas as faces usem o material ativo. Para resultados previsíveis, prepare UVs sem sobreposição.
- A projeção triplanar pondera as três direções pela normal geométrica local. Em curvas com malha pouco subdividida, a transição acompanha as faces.

## Versão 0.7.2

- A combinação aceita dois padrões com coordenadas compartilhadas. O resultado alimenta cor e relevo. A projeção triplanar e o bake de prova ficam para a 06B2.

## Versão 0.7.1

- O Asset Browser usa a coleção do arquivo atual ou uma biblioteca Blender local configurada pelo usuário. As coleções de presets do Maggioni Texture Studio e miniaturas próprias de máscaras seguem as etapas do roadmap.
- A organização do Workspace é salva por arquivo. Ao abrir com **Load UI** desabilitado, o Blender usa o layout atual.
- Em janelas baixas, recolha **Masks** e **Channels** ou role o inspetor. As alterações estruturais ainda podem exigir compilação no Material Preview.

## Versão 0.7.0

- Cada Fill Layer recebe uma fonte procedural. Combinação de padrões no mesmo grupo, projeção triplanar e bake de prova estão planejados para a 06B.
- UV usa o mapa ativo para renderização. A disponibilidade e a distribuição variam conforme as UVs de cada malha que usa o material.

## Versão 0.6.2

- O Eevee ainda pode exibir o material claro enquanto compila a primeira prévia de um grafo ou após adicionar uma camada ou máscara. O tempo depende dos canais ativos, da complexidade da pilha, da GPU e do cache de shaders.
- No Windows de referência com Radeon RX 6600, a compilação no Material Preview demorou mais com Vulkan do que com OpenGL. Para experimentar OpenGL, salve o arquivo, selecione o backend em **Edit > Preferences > System > Display Graphics** e reinicie o Blender. [Preferências do sistema no Blender](https://docs.blender.org/manual/en/5.1/editors/preferences/system.html#display-graphics)
- A migração é aplicada ao material selecionado. Em grafos de máscara com conexões externas na saída, a rota original é preservada.

## Versão 0.6.0

- Os modos de cor, escalares e de normal tangente aparecem conforme o canal da Fill Layer. A opacidade de grupo continua controlando a contribuição do grupo composto.
- Camadas de versões anteriores conservam seu shader até uma alteração de modo. Quando há fiação interna personalizada nos canais originais, a atualização pode ser recusada para preservar a edição.

## Versão 0.5.0

- Uma máscara aceita até duas fontes por camada ou grupo. Imagens usam UV e luminosidade RGB.
- **Preview Mask** afeta a saída do material e pode persistir se o arquivo for salvo nesse modo. Use **Return to Material** para renderizar o material composto.
- Cópias entre materiais compartilham o arquivo de imagem empacotado. Ajustes dos nós de máscara e a troca de imagem são independentes por cópia.

## Versão 0.4.0

- Grupos ficam no nível principal. Cada Fill Layer pode pertencer a um grupo.
- A cópia entre materiais exige sockets de ajuste sem ligações de entrada externas no ramo escolhido. Uma ligação manual é preservada na origem e a operação é cancelada antes de alterar o destino.
- Uma ligação externa numa entrada PBR ou uma edição das ligações da pilha pode impedir alterações estruturais pela aba Layers. A mensagem do painel indica o conflito.
- Quando uma cópia nativa de Material compartilha o mesmo datablock da pilha, a edição da pilha pela interface fica indisponível até que a pilha tenha usuário único. Vários objetos que usam o mesmo Material compartilham intencionalmente suas camadas.

## Versão 0.2.0

- A interface edita valores uniformes por material. Height precisa de uma fonte espacial para produzir relevo visível. Importação de mapas, procedurais, camadas e bake pertencem às etapas correspondentes.
- A primeira atribuição a uma malha sem slots e compartilhada cria uma cópia local para evitar alterações em outros objetos. Restaurar a atribuição preserva essa cópia e as edições de malha que ela possa conter.
- A restauração requer o mesmo material no slot original. Se os slots forem reordenados manualmente, a atribuição anterior continua no registro do objeto e o material de origem pode ser reassociado em Material Properties.

## Validação do ambiente

- O complemento MCP conectado anuncia protocolo 17 e o servidor espera 19. Inspeção de cena, Python e captura sólida de viewport responderam. Operadores de interface, seleção por coordenadas e captura com materiais ainda dependem de validação dedicada.
- Na sessão ativa, após a sonda e a captura da viewport, o Blender passou a sinalizar alterações pendentes. A cena observada continuou vazia, sem seleção e com Eevee, e nenhum `.blend` foi salvo. Use uma instância de teste para futuras capturas da interface.
- O alcance da validação de motores foi a cena de fábrica do Blender 5.3.0 no Windows, renderizada com Eevee e com Cycles configurado para CPU. Cycles em GPU e outras versões e plataformas permanecem fora da matriz verificada.
