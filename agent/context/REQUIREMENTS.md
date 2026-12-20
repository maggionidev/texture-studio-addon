# Requisitos

A [visão](PROJECT_VISION.md) descreve o público e os objetivos. Os prompts registram os critérios específicos e o [roadmap](ROADMAP.md) registra o estado de cada etapa.

## Requisitos funcionais

| ID | Descrição | Critério verificável | Referência |
|---|---|---|---|
| RF-01 | Material PBR nativo, camadas, grupos, máscaras e texturas procedurais | Editar os canais e a composição na viewport, validar aparência e reabrir o arquivo | Etapas 03–06 |
| RF-02 | Pintura, borracha, balde e Flood Fill | Alterar apenas o alvo selecionado e preservar a imagem ao reabrir. A borracha deve atuar também sobre máscaras de imagem e procedurais, com restauração por pincelada e fonte editável. Nos métodos por clique, manter o balde ativo até desmarcar ou perder o alvo e permitir desfazer cada preenchimento | Etapas 07–08 e 14C |
| RF-03 | Decalques, textos, filtros e máscaras de efeitos | Ajustar projeção, aparência e canais sem perder a pilha | Etapas 09–11 |
| RF-04 | Biblioteca local de presets editáveis | Salvar e aplicar presets de material, camada e máscara sem perder a pilha, organizar por categoria, duplicar, excluir e transferir entre bibliotecas | Etapas 12A–12D |
| RF-05 | Importação PBR, bake, atlas e exportação | Exercitar pasta e ZIP, editar escala, projeção e força dos mapas importados pelos painéis, validar fidelidade e reimportar a saída conforme a especificação. Importar uma imagem em uma Fill Layer e copiar a máscara para uma Fill Layer editável no topo | Etapas 13–16, com ferramentas 14A–14B antecipadas |
| RF-06 | Workspace e barra N | Usar os mesmos operadores e dados nos dois pontos. Verificar atualização recíproca, troca de Workspace e reabertura | Regra transversal |
| RF-07 | Ajuda contextual e menu de camadas | Descrever os controles do Maggioni Texture Studio em inglês e oferecer os Blend Modes da camada clicada no Workspace ou na barra N | Etapa 14D |

## Requisitos não funcionais

| ID | Descrição | Critério verificável |
|---|---|---|
| RNF-01 | Operação local e não destrutiva | Preservar materiais, nós, conexões externas e layout salvo. Sinalizar conflitos. Usar recursos locais com licença compatível |
| RNF-02 | Persistência e compatibilidade | IDs estáveis, imagens salvas ou empacotadas, registro seguro, Undo/Redo aplicável e render com extensão desativada quando possível |
| RNF-03 | Fidelidade PBR | Compor cores em espaço linear, tratar escalares como dados e validar Normal tangent OpenGL e Height no fluxo de destino |
| RNF-04 | Atualização incremental e desempenho | Manter parâmetros nos grupos existentes e reduzir reconstruções. Medições e regressões definidas na etapa 17 |
| RNF-05 | Validação reproduzível | Exercitar unidade, integração e regressão em cenas separadas e validar visualmente no Blender conforme AGENTS.md |

## Restrições e questões pendentes

A extensão usa bpy, Principled BSDF e Node Groups. Não depende de serviços pagos. A matriz de plataformas além do Windows e a investigação da latência no Eevee seguem pendentes. Consulte [limitações conhecidas](../../docs/KNOWN_ISSUES.md).
