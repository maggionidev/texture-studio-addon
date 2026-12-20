# Registro de testes

> **Repositório novo:** em 2026-12-20 o projeto recomeçou com um único commit, sem o histórico anterior. Os códigos de commit, branches, tags e releases citados até essa data pertencem ao repositório antigo. Os manuais em PDF da 0.29.0 também ficaram nele.

> **Capturas locais:** desde 2026-12-20, `logs/screenshots/` fica fora do Git. Os links históricos para capturas foram preservados e funcionam apenas onde a cópia local existe. Imagens selecionadas para o README ficam em `docs/images/`. O arquivo de `output/` também é local; backups externos foram conferidos antes da retirada do índice.

## 2026-12-09 · Etapa 01

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Conexão MCP | `get_addon_status` e `get_scene_info` | Blender 5.3.0, cena vazia em modo Object. Protocolo 17, servidor espera 19 | Passou com limitação |
| Python e API | `execute_blender_code` consultou `bpy.app`, motores registrados e RNA do operador de instalação | Python 3.13.13, build `02f0899d78e3`, Cycles incluído; Eevee, Workbench e Cycles registrados; `EXTENSIONS_OT_package_install_files` disponível | Passou |
| Captura de viewport | `look(mode="viewport", shading="solid", max_size=768)`; inspeção visual e verificação do PNG | Grade e cursor 3D, sem objetos visíveis. PNG de 768 × 429 em [viewport-mcp.png](screenshots/01_preparacao/viewport-mcp.png) | Passou com efeito na sessão |
| Preservação da sessão | Comparação de motor, quantidade de objetos, seleção e estado de salvamento antes e depois | Eevee, zero objetos e zero selecionados, sem `.blend` salvo. O indicador `bpy.data.is_dirty` passou de `False` para `True` | Limitação registrada em [BUG_LOG.md](BUG_LOG.md) |
| Render em instância separada | Blender 5.3.0 com `--background --factory-startup --python-exit-code 1 --python-expr`; cena de fábrica renderizada uma vez por motor | `RENDER_OK BLENDER_EEVEE` e `RENDER_OK CYCLES`, saída 0. Cada PNG tinha 32 × 32 e variação no canal vermelho acima de 0,05. Cycles em CPU, uma amostra, e Eevee com uma amostra. Saídas temporárias removidas | Passou |
| Estrutura e Git | Validar arquivos esperados, links locais, estados no roadmap, `git check-ignore`, `git diff --cached --check`, `git rev-parse HEAD` e `git status --short --branch` | Estrutura, links e cinco padrões de exclusão conferidos. A revisão detectou e corrigiu uma linha vazia final em `.gitignore`. Commit inicial `e285aa3` verificado em `main` limpa | Passou |
| Unitários, integração e regressão do addon | Aplicáveis a partir da implementação | A etapa 01 valida o ambiente e a estrutura. Os testes de funções, operadores, persistência e interface dependem do addon | Aguardando etapa correspondente |
| Interação e distribuição | Clique por coordenadas, aparência de materiais, instalação do ZIP e Cycles em GPU | Clique e aparência reservados a uma cena de teste dedicada, instalação depende do pacote e render Cycles desta etapa usou CPU | Não executado |

## 2026-12-09 · Etapa 02 · Blender 5.3.0 no Windows

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Manifesto e empacotamento | `scripts/build.py` com o Blender local | Manifesto e ZIP aceitos pelo validador do Blender. Pacote 0.1.0 tem manifesto, código e licença, sem cache Python | Passou |
| Registro e recarga | `scripts/test.py` em segundo plano, `tests/unit/test_lifecycle.py` | Três testes passaram: ciclos repetidos, reversão após falha simulada e recarga preservando o estado de ativação | Passou |
| Instalação e regressão | ZIP instalado com `bpy.ops.extensions.package_install_files` em repositório local descartável com modo offline | Instalação e ativação confirmadas. Desativação, reativação e recarga preservaram objetos, seleção, motor, UVs, vínculos de materiais e nós da cena de teste com cubo, esfera, plano e cilindro | Passou |
| Vista gráfica | `scripts/test.py --screenshots logs/screenshots/02_fundacao`; atalho N simulado, aba selecionada pela API | Barra lateral abriu. Aba Texture Studio exibiu Layers, Procedural, Library e Bake, com textos legíveis e sem sobreposição. [Antes](screenshots/02_fundacao/01-before-install.png) e [depois da reativação](screenshots/02_fundacao/02-after-reactivation.png) | Passou |
| Sessão ativa via MCP | Inspeção sem instalar a extensão nessa sessão. Verificação de cabeçalhos dos PNGs nas evidências do projeto | Sessão ativa observada sem Texture Studio, com cena vazia, Eevee e o mesmo estado pendente já registrado na etapa 01 | Passou |
| Validação manual complementar | Fluxo por cliques de Preferências, recolher e expandir por clique, atualização pela interface | A instalação e o ciclo de ativação foram exercitados pela API. A versão 0.1.0 é o primeiro ZIP | Não executado |

## 2026-12-09 · Etapa 03 · Blender 5.3.0 no Windows

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Build e instalação | `scripts/build.py`; instalar ZIP em perfil descartável e executar os três testes unitários da fundação | Fonte e ZIP aceitos. Registro, desregistro, recarga e recuperação de registro parcial passaram | Passou |
| Atualização | Instalar 0.1.0 e reinstalar com o ZIP 0.2.0 pelo operador nativo com substituição habilitada | Classes antigas removidas, classes novas registradas e criação de material disponível. `PBR_UPGRADE_0_1_TO_0_2_OK` | Passou |
| Atribuições e conflitos | Cubo, esfera, plano, cilindro e cópias com malha compartilhada; nós e slots de origem, saída Surface desconectada e parâmetros alterados pelo grupo | Material externo, outro slot, índices de face, malhas compartilhadas e nó externo preservados. A saída desconectada impediu acesso aos controles do grupo | Passou |
| Persistência e restauração | Salvar e reabrir em perfil separado com material e grupo renomeados; comparar valores e ligações; restaurar atribuições DATA, OBJECT e originalmente vazia | IDs e valores persistiram. Três restaurações corretas, incluindo recuperação de um material vinculado só ao objeto. `PBR_PERSISTENCE_AND_RESTORE_OK` | Passou |
| Render | Renderizar o plano com a extensão desativada e comparar o pixel central para emissão azul e Alpha 1/0 | Eevee e Cycles em CPU produziram cor e opacidade esperadas. `PBR_RENDER_OK` nos dois motores | Passou |
| Interface e aparência | Atalho N simulado; criação e ajuste por operadores e sockets; inspeção visual no Material Preview | Botão e rótulos legíveis. Cubo azul e esfera laranja visíveis. [Antes da criação](screenshots/03_materiais_pbr/02-after-reactivation.png) e [depois](screenshots/03_materiais_pbr/03-managed-materials.png) | Passou |
| Sessão ativa | Consultar pelo MCP sem instalar a extensão na sessão | Cena vazia com Eevee e mesmo estado pendente registrado na etapa 01. PNGs das evidências validados pelo cabeçalho | Passou |
| Testes complementares | Cliques dos controles e Undo/Redo interativo, mapas externos de normal e altura e render Cycles em GPU | Valores e ligações de Normal e Height foram verificados nos testes de grafo e de persistência. O teste gráfico usou os operadores por API | Não executado |

## 2026-12-09 · Etapa 04A · Blender 5.3.0 no Windows

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Build e regressão | `scripts/build.py` e `scripts/test.py` em perfis descartáveis | Manifesto e ZIP validados, três testes unitários e integrações da fundação e PBR passaram | Passou |
| Atualização | Instalação da 0.2.0, criação de material e atualização para 0.3.0 antes da primeira camada | Cor e roughness do PBR anterior preservados nas entradas da pilha | Passou |
| Composição por canal | Três camadas com emissão vermelha, rugosidade e emissão verde parcial. Comparar pixels centrais após reordenar e ocultar | Eevee mostrou verde, vermelho e verde, respectivamente. Ajuste de opacidade conservou as referências de todas as ligações existentes | Passou |
| Edição e persistência | Renomear, duplicar, remover, alterar ordem e visibilidade, salvar e reabrir | IDs, ordem, nomes e visibilidade persistiram. Duplicata recebeu ID próprio. Ao remover a última camada, a base continuou ligada. Cycles CPU renderizou o resultado persistido com a extensão desativada | Passou |
| Preservação de ligações | Ligar um nó externo ao PBR antes da pilha e depois alterar uma ligação no interior da pilha | Operações que modificariam as ligações foram canceladas. Nós e conexões externas permaneceram | Passou |
| Undo/Redo e interface | Cena de teste na interface, atalho N simulado, duplicação por operador e chamada do Undo/Redo nativo | Undo removeu a duplicata e Redo a recuperou. Três camadas e efeito de cor visíveis em Material Preview. [Antes](screenshots/04a_fill_layers/03-managed-materials.png) e [depois](screenshots/04a_fill_layers/04-fill-layers.png) | Passou |
| Sessão ativa via MCP | Inspeção somente leitura da cena e das evidências | Um cubo em Eevee, sem interferência da instalação de teste. PNGs antes e depois reconhecidos pelo cabeçalho | Passou |
| Testes complementares | Cliques individuais no painel e nos seletores de cor; render em Cycles GPU | A verificação gráfica usou operações por API. Grupos e cópia entre materiais são escopo da 04B | Não executado |

## 2026-12-09 · Etapa 04B · Blender 5.3.0 no Windows

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Build e regressões | Validar o ZIP e rodar `scripts/test.py` em perfis temporários | Manifesto e ZIP aceitos. Três testes unitários e integrações da fundação, do PBR e da pilha plana passaram | Passou |
| Atualização | Salvar camada no ZIP 0.3.0, atualizar para 0.4.0, reabrir e mover para um grupo | Hierarquia plana, UUID, nome e opacidade preservados até o agrupamento. `LAYER_GROUP_UPGRADE_0_3_TO_0_4_OK` | Passou |
| Grupo e composição | Comparar pixel em Eevee com grupo a 50% e oculto. Mover para dentro e para fora, duplicar, reordenar e dissolver | O grupo visível misturou verde e azul sem contribuição relevante do vermelho sobreposto. Ocultar revelou o azul da base. Operações preservaram a ordem e os membros esperados | Passou |
| Cópia e proteção | Copiar grupo com dois membros e uma camada avulsa. Tentar copiar um ramo com entrada ligada | Novos IDs, ajustes independentes e pilha e base de destino preservadas. A entrada ligada bloqueou a cópia antes de modificar o destino | Passou |
| Persistência e render nativo | Salvar e reabrir as duas pilhas, comparar IDs e pais, renderizar em Cycles CPU com a extensão desativada | Hierarquias e resultado visual preservados. `LAYER_GROUP_COMPOSITION_AND_COPY_OK` | Passou |
| Interface e viewport | Inspecionar a lista, grupo selecionado, diálogo de cópia e materiais antes e depois | [Pilha plana](screenshots/04b_layer_groups/04-fill-layers.png), [grupo na esfera](screenshots/04b_layer_groups/05-grouped-layers.png), [diálogo](screenshots/04b_layer_groups/05-target-dialog.png) e [grupo copiado no cubo](screenshots/04b_layer_groups/06-copied-group.png) | Passou |
| Sessão ativa por MCP | Consulta somente de leitura da cena ativa e dos cabeçalhos PNG | Cena com um cubo em Eevee. Instalação e operações de teste ocorreram em instância separada | Passou |
| Testes complementares | Seleção do destino por clique na lista do diálogo e render em Cycles GPU | A operação de cópia foi exercitada com destino informado via API | Não executado |

## 2026-12-09 · Etapa 05A · Blender 5.3.0 no Windows

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Build e regressões | `scripts/build.py` e `scripts/test.py` em perfis separados | Manifesto e ZIP válidos, testes unitários e integração de fundação, materiais, camadas e grupos passaram | Passou |
| Atualização | Criar grupo com camada em 0.4.0, salvar, instalar 0.5.0 e reabrir | Camada, UUID, pai e opacidade preservados. Adição de máscara e retorno do preview disponíveis. `MASK_UPGRADE_0_4_TO_0_5_OK` | Passou |
| Imagem, ruído e máscara combinada | Render em Eevee com máscara UV bipartida, cinza uniforme e ruído. Medir cores e cinza com inversão e cada combinação | Áreas preservadas e cobertas, inversão, variação do ruído e Multiply, Add, Subtract e Maximum conferidos por amostras | Passou |
| Cópia, remoção e persistência | Copiar camada mascarada, editar e remover a cópia. Salvar, remover as imagens externas de teste e reabrir. Renderizar em Cycles CPU com a extensão desativada | Grupos de máscara independentes, opacidade recuperada, imagem empacotada e resultado nativo preservados. Um datablock de imagem preexistente conservou sua configuração de cor | Passou |
| Interface e aparência | Ver metal e ferrugem com máscara de ruído e alternar Preview Mask / Return to Material em cena isolada | [Ferrugem sem máscara](screenshots/05a_masks/07-unmasked-rust.png), [material mascarado](screenshots/05a_masks/08-masked-rust.png) e [máscara isolada](screenshots/05a_masks/09-isolated-mask.png) | Passou |
| Sessão ativa e evidências | Consulta somente de leitura por MCP | Blender 5.3.0, cena em Eevee, evidências em PNG verificadas pelo cabeçalho | Passou |
| Testes complementares | Interação de clique no seletor nativo de arquivos, outros formatos além de PNG e render em Cycles GPU | Testes usaram a ação de carregamento via API e imagens PNG temporárias | Não executado |

## 2026-12-09 · Etapa 05B · Blender 5.3.0 no Windows

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Build e regressão | Validação nativa do ZIP e execução de `scripts/test.py` | Três testes unitários e integrações de fundação, PBR, camadas, grupos e máscaras passaram | Passou |
| Atualização | Salvar uma camada mascarada em 0.5.0, atualizar para 0.6.0, reabrir e escolher Multiply | A máscara, UUID e ligações persistiram. A camada inferior conservou sua árvore original. `BLEND_UPGRADE_0_5_TO_0_6_OK` | Passou |
| Cor e roughness | Medir amostras EXR lineares em Eevee nos lados preto e branco de máscara UV e opacidade 0,5 | Seis modos de cor e quatro escalares conferidos. As regiões pretas conservaram a base. Roughness recusou Screen | Passou |
| Normal e bump | Comparar Normal e RNM com vetores calculados, comparar Height Add e resposta do Bump com ruído e duas distâncias | Normal unitária preservada fora da máscara, com direção esperada dentro. Altura aditiva conferida. O Bump recebeu Normal Map e Height e respondeu à variação de distância | Passou |
| Cópia, persistência e barreira de dependência | Editar modo da cópia, salvar, reabrir e amostrar a normal em Cycles CPU com a extensão desativada | Modos independentes e persistentes. A máscara e a normal reorientada permaneceram renderizáveis. `COLOR_SCALAR_RNM_BUMP_MASK_COPY_REOPEN_OK` | Passou |
| Interface e viewport | Metal e ferrugem mascarados, Base Color Multiply, Roughness Add, Normal Detail e Height Add | [Antes](screenshots/05b_blends/08-masked-rust.png), [modos aplicados](screenshots/05b_blends/10-channel-blends.png) e [diálogo de normal](screenshots/05b_blends/11-normal-mode-dialog.png) | Passou |
| Sessão ativa | MCP em leitura e conferência dos arquivos de evidência | A validação não instalou nem alterou a extensão na sessão ativa | Passou |
| Testes complementares | Escolha do novo modo por clique no diálogo, normal maps externos e Cycles GPU | Modos selecionados via operador, normais tangentes testadas com vetores de referência e Cycles executado em CPU | Não executado |

## 2026-12-09 · Correção de desempenho 0.6.1

| Teste | Procedimento | Resultado observado | Estado |
| --- | --- | --- | --- |
| Regressão completa | `scripts/build.py` e `scripts/test.py` em perfis Blender descartáveis | Três unitários, PBR, camadas, grupos, máscaras, mesclagem, RNM, bump e persistência passaram | Passou |
| Estabilidade da topologia | Alternar fonte Off e Noise e entrar, sair e retornar à prévia. Comparar referências nativas de nós e ligações e amostras do render | Ocultar e reativar fonte mantiveram as referências. Sair e retornar à prévia após a configuração mantiveram as ligações e o resultado esperado. Add Fill Layer preservou ligações alheias | Passou |
| Comparação local em Eevee | `verify_preview_performance.py --benchmark`, quatro camadas, 32 × 32, uma amostra, versões em sequência. Inclui edição, render e leitura dos pixels | 0.6.0 → 0.6.1 em segundos: ocultar fonte 4,4435 → 1,8590; adicionar camada 5,0832 → 2,3279; adicionar máscara 6,5514 → 2,7921. Medição diagnóstica com possível efeito de cache e sem duração direta do quadro branco | Passou |
| Migração do cubo | Cópia temporária da cena de teste via MCP. Aplicar Optimize Preview em perfil isolado, comparar UUIDs, modos e cinco pixels em Eevee | Quatro definições de camada e quatro máscaras atualizadas. Diferença máxima das amostras igual a zero. A sessão ativa continuou sem salvar | Passou |
| Verificação gráfica | Anexar a cópia do cubo a uma instância separada, usar Optimize Preview, alternar a fonte B quatro vezes, entrar e sair da prévia | Material preservado. As ligações permaneceram entre alternâncias. [Antes](screenshots/05b_preview_performance/01-before-optimization.png), [cubo otimizado](screenshots/05b_preview_performance/02-optimized-cube.png) e [máscara](screenshots/05b_preview_performance/03-mask-preview.png) | Passou |
| Testes complementares | Temporização da tela durante a compilação em Material Preview e comparação em outros drivers | O teste de tempo mede Eevee em segundo plano. A cena ativa permaneceu fora das operações de teste | Não executado |

## 2026-12-09 · Comparação gráfica da 05B no Blender 5.3.0

Radeon RX 6600, driver AMD 26.11.2, Windows. Cubo arredondado com seis camadas, quatro máscaras e Height ativo. `verify_viewport_latency.py` cronometrou a partir do operador e aceitou o primeiro quadro amostrado com mudança de cor. A aquisição iniciou em intervalos de cerca de 200 ms. Os números são de uma comparação local em sequência, sujeita ao cache do driver.

| Backend e versão | Criar camada | Criar máscara | Ocultar fonte existente |
| --- | ---: | ---: | ---: |
| Vulkan · 0.6.1 | 6,92 s | 7,52 s | 6,69 s |
| Vulkan · 0.6.2 | 6,70 s | 7,49 s | 6,71 s |
| OpenGL · 0.6.1 | 0,20 s | 0,20 s | 0,20 s |
| OpenGL · 0.6.2 | 0,20 s | 0,20 s | 0,20 s |

O valor de 0,20 s indica que a mudança estava visível no primeiro quadro amostrado. As rodadas preliminares registraram cerca de 15–17 s em Vulkan e 3,7–4,2 s em OpenGL. Nos quatro testes finais, o Python dos operadores de criação e alternância levou de 1 a 5 ms. A alteração direta da cor apareceu na primeira amostra nos dois backends.

| Verificação adicional | Resultado |
| --- | --- |
| Build e regressão | ZIP aceito pelo validador do Blender. Três unitários, integração de materiais em Eevee e Cycles CPU, camadas, grupos, cópia, máscaras, mesclagem, relevo e persistência passaram. O fluxo gráfico da suíte em OpenGL também passou. |
| Migração e topologia | Canais desativados deixam de encadear a camada. Alternar a mesma fonte mantém os links da máscara. A amostragem de render antes e após migrar as rotas da pilha e os controles antigos de máscara coincidiu no reteste do ZIP final. |
| Evidência gráfica | [0.6.1 compilando em Vulkan](screenshots/05b_viewport_optimization/01-baseline-vulkan-compiling.png), [0.6.2 compilando em Vulkan](screenshots/05b_viewport_optimization/02-vulkan-compiling.png), [Vulkan após a atualização](screenshots/05b_viewport_optimization/03-vulkan-mask-ready.png), [OpenGL após a atualização](screenshots/05b_viewport_optimization/04-opengl-mask-ready.png) e [interface com caixas de canais e mesclagem](screenshots/05b_viewport_optimization/ui/10-channel-blends.png). |
| Instalação na sessão ativa | O MCP consultou o Roundcube sem arquivo salvo. A instalação e a edição no arquivo do usuário ficaram para a validação manual. |

## 2026-12-10 · Etapa 06A · Blender 5.3.0 no Windows

| Verificação | Procedimento e resultado |
| --- | --- |
| Build e regressão | `scripts/build.py --blender <executável>` aceitou o manifesto e o ZIP 0.7.0. `scripts/test.py --blender <executável> --gpu-backend opengl --screenshots <diretório>` executou os três unitários, as integrações em segundo plano e as verificações gráficas em perfis descartáveis. |
| Atualização 0.6.2 → 0.7.0 | Salvar uma camada da 0.6.2, instalar a 0.7.0 e reabrir. O ID, a opacidade e o acesso à nova ferramenta foram confirmados. |
| Padrões e cor | Emissão diagnóstica da saída Base Color no Eevee. Noise, Voronoi, Wave, Brick, Gradient, White Noise, Checker e Magic produziram variação mensurável. A Color Ramp distinguiu os extremos vermelho e azul no gradiente. |
| Coordenadas e atualização incremental | Comparar amostras em Generated, UV e Object. Escala, rotação, offset, contraste e intensidade alteraram o resultado e preservaram as referências das ligações do grupo procedural e da pilha. |
| Altura, cópia e persistência | Amostrar o canal Height, ativar e desligar o relevo e conferir cópias independentes com máscara. Salvar, reabrir e comparar a amostra no Cycles CPU com a extensão desativada. |
| Malhas e proteção | Plano e cubo foram usados na composição e na cópia entre materiais. Esfera e cilindro compartilharam um material. UV foi recusado no cilindro após remover seu mapa. Base Color e Height manuais foram preservados, assim como um nó adicionado dentro do grupo gerenciado. |
| Interface | Material Preview em OpenGL, instância separada. A inspeção mostrou o preenchimento azul antes da edição e as faixas do Wave depois. Layers, Relief, Mapping e Color Ramp foram acionados por cliques simulados. As mudanças de tipo e de valores no roteiro usaram a API. [Antes](screenshots/06a_procedurais/01-before-pattern.png) · [Wave](screenshots/06a_procedurais/02-wave-and-relief.png) · [Mapping e Color Ramp](screenshots/06a_procedurais/03-mapping-and-ramp.png) |
| Sessão ativa via MCP | Blender 5.3.0 com Cycles disponível. A cena ativa estava vazia, sem arquivo salvo, e usava Eevee. As três capturas de 1574 × 888 tiveram seus cabeçalhos verificados. |
| Fora da execução | Arrastar todos os controles e testar todos os padrões individualmente por clique, Cycles GPU, Vulkan nesta entrega, combinação no mesmo grupo, triplanar e bake de prova. A instalação teve como destino os perfis de teste. |

## 2026-12-10 · Workspace Texture Studio · Blender 5.3.0 no Windows

| Teste | Evidência e resultado |
| --- | --- |
| Build e regressão | `scripts/build.py --blender <executável>` validou o manifesto e o ZIP 0.7.1. `scripts/test.py --blender <executável> --gpu-backend opengl --screenshots <pasta>` passou nos três testes unitários, nas integrações em Eevee e Cycles CPU e nas verificações gráficas em OpenGL. |
| Layout e template | Instalar em perfil descartável, abrir por clique em **Open Workspace** e conferir o conteúdo do template. Viewport, inspetor em Active Tool e Asset Browser em Current File exibidos. O arquivo importado não lista cenas, objetos nem materiais. [Layout antes](screenshots/workspace_texture_studio/01-sidebar-before-workspace.png) · [Workspace](screenshots/workspace_texture_studio/02-workspace.png) |
| Compatibilidade 0.7.0 | Criar camada com máscara Noise e padrão Wave na 0.7.0, salvar o `.blend`, instalar a 0.7.1 e reabrir. O UUID, a seleção, a máscara e o padrão foram preservados. |
| Sincronização | Acionar a fonte da máscara no contexto do inspetor e trocar Wave por Checker no contexto da barra N. Clicar nas listas dos dois painéis e arrastar Opacity na barra N. O teste observou o redesenho dos painéis sem troca de aba e com o botão do mouse ainda pressionado durante a mudança de opacidade. [Captura dos dois painéis](screenshots/workspace_texture_studio/03-live-sync.png) |
| Troca e reabertura | Voltar para Layout, confirmar a barra N e reabrir pelo botão. A mesma aba foi reutilizada e o filtro do Asset Browser continuou durante a troca. Salvar e reabrir com Load UI preservou o Workspace, o layout, a seleção e os valores esperados. |
| Sessão do usuário | Consulta somente em leitura via Blender MCP. Blender 5.3.0, Eevee e Cycles disponível. A sessão ativa estava em Layout, com um objeto e sem arquivo salvo. Instalações e interações ocorreram em instâncias separadas. |
| Fora da execução | Vulkan, Cycles GPU, outras plataformas e exibição simultânea em duas janelas. Pintura, presets e miniaturas próprias de máscaras seguem o roadmap. |

## 2026-12-10 · Etapa 06B1 · Blender 5.3.0 no Windows

| Teste | Procedimento e resultado |
| --- | --- |
| Build e regressão | `scripts/build.py` validou fonte e ZIP. `scripts/test.py --gpu-backend opengl --screenshots <pasta>` passou nos três testes unitários, nas integrações e nos fluxos gráficos. |
| Operações | Amostras de cor linear em Eevee validaram Mix, Multiply, Add, Subtract e Maximum. Amount 0 recuperou o primeiro padrão e Mix com Amount 1 mostrou o segundo. Alterar Amount conservou as referências das ligações. |
| Compatibilidade e persistência | A integração dos procedurais anteriores passou. A troca independente dos dois tipos, a remoção do segundo padrão, a cópia e a reabertura em Cycles CPU preservaram o comportamento esperado. White Noise manteve a densidade do segundo padrão. O teste confirmou que a composição também muda Height. |
| Sincronização | O roteiro gráfico incluiu a adição do segundo padrão no inspetor, a troca da operação pela barra N e a observação do redesenho dos dois painéis. A diferença das amostras da viewport confirmou a atualização do material. [Padrão inicial](screenshots/06b1_pattern_combination/03-live-sync.png) · [Combinação](screenshots/06b1_pattern_combination/04-pattern-combination.png) |
| Sessão ativa | O MCP consultou em leitura o Blender 5.3.0, Eevee e a cena ativa sem arquivo salvo. A instalação gráfica foi feita em perfil descartável. |
| Fora da execução | Vulkan, Cycles em GPU e aplicação do controle por clique para todos os tipos. Triplanar e bake de prova ficam para a 06B2. |

## 2026-12-10 · Etapa 06B2 · Blender 5.3.0 no Windows

| Teste | Procedimento e resultado |
| --- | --- |
| Build e regressão | `scripts/build.py` validou fonte e ZIP. `scripts/test.py --gpu-backend opengl --screenshots <pasta>` passou nos três testes unitários, nas integrações e nos fluxos gráficos. O código Python empacotado coincide com os arquivos revisados. |
| Triplanar | Abrir um arquivo salvo na 0.7.2 e comparar as faces X, Y e Z de um cubo em Eevee. O padrão projetado apareceu nas três direções. Os tipos nativos passaram pela troca de padrão. A edição de escala preservou as ligações, a cópia foi independente e um nó externo na amostragem bloqueou a alteração. |
| Bake e preservação | O Cycles CPU gerou Base Color em 128 px. Em uma malha de prova, a cor amostrada da imagem, lida pelo shader, ficou a menos de 0,04 da composição original em espaço linear. O mapa empacotado permaneceu na reabertura. A cena, a seleção e as ligações originais foram preservadas. Sem UV, o bake foi recusado e o resultado anterior foi mantido. |
| Interface | Workspace e barra N redesenharam o Procedural nas trocas de projeção nos dois sentidos. O bake foi executado no contexto do inspetor e a imagem reaberta no Image Editor de teste. [Projeção](screenshots/06b2_triplanar_bake/05-triplanar.png) · [Bake](screenshots/06b2_triplanar_bake/06-bake-proof.png) |
| Sessão ativa e limitações | O Blender MCP confirmou Eevee e a disponibilidade de Cycles na sessão ativa. A execução ocorreu em perfis descartáveis. Vulkan, Cycles GPU e o diálogo de bake por clique ficaram fora do ensaio. |

## 2026-12-10 · Revisão de fidelidade da 06B2 · Blender 5.3.0 no Windows

| Teste | Evidência e resultado |
| --- | --- |
| Build e regressão | `scripts/build.py` validou a extensão 0.7.4. A execução de `scripts/test.py --gpu-backend opengl --screenshots <pasta>` passou nos três unitários, integrações Eevee e Cycles CPU e ensaios gráficos. |
| Reprodução | Consultar em leitura o Brick triplanar na sessão ativa. Scale 5, cubo de lado 2, cada face ocupando 25% por lado na UV e bake de 256 px. O material do usuário ficou fora dos ensaios. |
| Cor reaplicada | Usar na mesma geometria o procedural, o bake de 256 e o de 2048. Manter câmera, luz, UVs e shader. O erro absoluto médio RGB linear no centro da face foi de 0,11096 em 256 e de 0,01026 em 2048, redução de aproximadamente 91%. [Procedural](screenshots/06b2_bake_fidelity/01-procedural.png) · [Bake 256](screenshots/06b2_bake_fidelity/02-bake-256.png) · [Bake 2048](screenshots/06b2_bake_fidelity/03-bake-2048.png) |
| Interface e persistência | Executar o bake padrão no Workspace. O inspetor e a barra N exibiram 2048 × 2048 px após a mesma operação. O arquivo reabriu com a imagem empacotada. [Dois painéis](screenshots/06b2_bake_fidelity/04-bake-sync.png) |
| Fora da execução | Vulkan e Cycles GPU. A comparação manteve os demais canais do material e usou a mesma iluminação para isolar a fidelidade de Base Color. |

## 2026-12-10 · Etapa 07A · Blender 5.3.0 no Windows

| Teste | Evidência e resultado |
| --- | --- |
| Build e regressão | `scripts/build.py` validou a origem e o ZIP 0.8.0. `scripts/test.py --gpu-backend opengl --screenshots dist/regression-07-final` passou nos três testes unitários, nas integrações em Eevee e Cycles CPU e nos roteiros gráficos, incluindo migração e reabertura do Workspace. |
| Pincel e borracha | Eventos de mouse no Texture Paint alteraram a cobertura alfa da imagem de 256 px. No mesmo traçado, a borracha reduziu a cobertura em mais de 20% e revelou o azul da Fill Layer. [Antes](screenshots/07a_paint_layers/01-before-stroke.png) · [Pintado](screenshots/07a_paint_layers/02-painted.png) · [Apagado](screenshots/07a_paint_layers/03-erased.png) |
| Alvo e 2D | Duas Paint Layers de 256 e 512 px receberam traços separados. O teste comparou os alvos desenhados no inspetor e na barra N, verificou o slot ativo depois do redesenho e pintou também no Editor de Imagens. [Pintura 2D](screenshots/07a_paint_layers/04-paint-2d.png) |
| Persistência | Alternar para Layout e voltar ao Texture Studio. O arquivo reaberto preservou o layout, o alvo e as duas imagens empacotadas, com a cobertura alfa medida antes do salvamento. Duplicar a camada criou uma imagem independente com a mesma cobertura. A criação sem UV foi recusada. |
| Malhas e UVs | Sonda em instância separada com esfera, plano e cilindro confirmou imagens e materiais independentes e seleção do segundo UV. Malha com faces em dois slots recusou Paint in 3D e permitiu criar a camada para edição 2D. |
| Fora da execução | Mesa digitalizadora, Vulkan, Cycles GPU e pincelada gráfica em esfera e cilindro. O MCP confirmou versão e motor da sessão existente em leitura. As pinceladas e capturas foram executadas em perfis descartáveis do Blender. |

## 2026-12-10 · Etapa 07A · Confirmações da v0.8.1

- O build validou o ZIP no Blender 5.3.0. A regressão unitária, de integração e gráfica executou via `scripts/test.py --gpu-backend opengl --screenshots dist/regression-07a-feedback`.
- O ensaio gráfico clicou nos três botões pela barra N e mostrou cada confirmação com o nome da camada. A mensagem de empacotamento pediu para salvar o `.blend`. [Pack Image](screenshots/07a_paint_feedback/05-pack-confirmation.png) · [Paint in 3D](screenshots/07a_paint_feedback/06-paint-3d-confirmation.png) · [Paint in 2D](screenshots/07a_paint_feedback/07-paint-2d-confirmation.png)
- As pinceladas, a borracha, a seleção compartilhada e a reabertura continuaram no roteiro de regressão. Os cliques ocorreram em uma instância de teste. Vulkan, outros sistemas e a sessão ativa ficaram fora deste teste.

## 2026-12-10 · Etapa 07B · Máscaras pintáveis

| Teste | Evidência e resultado |
| --- | --- |
| Build e regressão | O Blender 5.3.0 validou fonte e ZIP 0.9.0. `scripts/test.py --gpu-backend opengl --screenshots dist/regression-07b-final` passou em testes unitários, integrações em Eevee e Cycles CPU e regressão gráfica. |
| Branco, preto e borracha | O roteiro gráfico aplicou pinceladas nativas em uma camada vermelha sobre uma azul. Comparou pixels da viewport antes e depois e mediu a queda de cobertura com preto e com a borracha. [Máscara inicial](screenshots/07b_paint_masks/01-black-mask.png) · [Branco](screenshots/07b_paint_masks/02-white-reveals.png) · [Preto](screenshots/07b_paint_masks/03-black-hides.png) |
| 2D, alvos e persistência | Pintou no Editor de Imagens, comparou o alvo na viewport, no editor e nos painéis, alternou para Layout e reabriu o `.blend`. Conferiu cobertura, imagem empacotada, duplicação independente e alternância entre imagem de Base Color e máscara. [Pintura 2D](screenshots/07b_paint_masks/04-paint-mask-2d.png) |
| Compatibilidade e combinação | O roteiro manteve Noise no slot B de uma máscara pintada no A e verificou a prévia e a reativação da pintura. Uma sonda separada reabriu uma Paint Layer gravada na 0.8.1, selecionou um alvo de grupo para pintura no slot B e confirmou que a fonte de imagem importada continuou recuperável. |
| Fora da execução | Vulkan, Cycles GPU e mesa digitalizadora. O MCP confirmou a versão da sessão ativa e as capacidades de Python e captura. Pinceladas e capturas foram feitas em perfis descartáveis do Blender. |

## 2026-12-10 · Etapa 07C · Pintura nos canais PBR

| Teste | Evidência e resultado |
| --- | --- |
| Build e regressão | O Blender 5.3.0 validou fonte e ZIP 0.10.0. `scripts/test.py --gpu-backend opengl --screenshots dist/regression-07c` passou nos unitários, nas integrações Eevee e Cycles CPU e nos roteiros gráficos das camadas, máscaras e Workspace. |
| Valores PBR | Amostras de render linear validaram os oito canais novos, a recuperação de valores sob alfa zero e a independência de Base Color. Também conferiram escala de Emission Strength, modos escalares em Roughness, normal tangente e Detail (RNM). A prova de Alpha em Eevee mediu opacidade média de 1,000 fora da pintura e 0,284 para alvo de 0,25. |
| Pintura nativa | O roteiro pintou AO em 3D e o apagou, verificou RGB neutro de Normal, pintou a normal também em 2D e conferiu o alvo ao alternar entre inspetor, barra N e Layout. [Antes](screenshots/07c_paint_channels/01-before-channel.png) · [AO pintado](screenshots/07c_paint_channels/02-ao-painted.png) · [Borracha](screenshots/07c_paint_channels/03-ao-erased.png) · [Normal 2D](screenshots/07c_paint_channels/05-normal-2d.png) |
| Persistência e compatibilidade | A reabertura preservou as imagens empacotadas e o canal. A duplicação produziu imagem independente. A sonda da 0.9.0 conservou Base Color e Paint Mask e confirmou a seleção das duas imagens. |
| Geometria e UVs | A integração usou plano de medição e material em cubo. Criou alvos adicionais em esfera e cilindro e verificou UV ativo alternativo e UV de renderização para Normal. |
| Fora da execução | Vulkan, Cycles GPU, mesa digitalizadora e pinceladas gráficas em todos os canais. O MCP confirmou Blender 5.3.0 e capacidades de Python e captura, e a validação gráfica usou uma instância descartável. |

## 2026-12-10 · Etapa 08A · Balde Seletivo

| Teste | Evidência e resultado |
| --- | --- |
| Build e regressão | O Blender 5.3.0 validou fonte e ZIP 0.11.0. `scripts/test.py --gpu-backend opengl --screenshots dist/regression-08a` passou nos testes unitários, de integração e gráficos. |
| Geometria, UV e materiais | Triângulo, quads e n-gon em múltiplos componentes. Confirmados os pixels esperados nos cinco modos e o isolamento do slot de material ativo. A margem cresceu em texels livres. UV fora de 0–1 foi recusada. A sonda adicional confirmou preenchimento em cubo de 2048 px, esfera, plano e cilindro. O plano ocupa o UV inteiro, comportamento confirmado após corrigir a expectativa do ensaio. |
| Sobreposição e persistência | A sobreposição parcial protegeu 410 pixels compartilhados. A total cancelou o preenchimento da face. Confirmados cor sRGB, valor Non-Color de máscara, remoção localizada, empacotamento e reabertura. |
| Interface e desfazer | Abriu o diálogo no inspetor do Workspace, simulou o clique na viewport, confirmou os pixels preenchidos e usou desfazer e refazer nativos. Alternou para Layout e executou a remoção pelo contexto da barra N. [Diálogo](screenshots/08a_bucket/02-bucket-settings.png) · [Preenchimento](screenshots/08a_bucket/03-polygon-filled.png) · [Desfazer](screenshots/08a_bucket/04-undo.png) |
| Fora da execução | Vulkan e mesa digitalizadora. O MCP confirmou a versão, Python e captura. O teste gráfico ocorreu em perfil descartável. Flood Fill 2D fica na 08B. |

## 2026-12-10 · Etapa 08B · Flood Fill 2D

| Teste | Evidência e resultado |
| --- | --- |
| Build e regressão | O Blender 5.3.0 validou fonte e ZIP 0.12.0. `scripts/test.py --gpu-backend opengl --screenshots dist/regression-08b-complete` passou nas suítes unitária, de integração e gráfica. |
| Algoritmo | Confirmados 0%, 10% e 100%, regiões isoladas, bloqueio na diagonal, comparação com o pixel inicial, transparência e imagem de 2048 × 2048. |
| Imagem e máscara | O teste numérico preencheu 14.336 pixels com 0% e 28.160 com 10%. Conferiu remoção, clique fora da imagem, valor escalar na Paint Mask, independência de UV e persistência após reabrir. |
| Interface e histórico | O teste gráfico confirmou o diálogo, o clique no Editor de Imagens e a pintura atualizada na viewport. Desfazer e refazer preservaram a imagem no editor. A barra N foi usada no Workspace e em Layout. [Configuração](screenshots/08b_flood/01-flood-settings.png) · [Antes](screenshots/08b_flood/02-before-flood.png) · [Depois](screenshots/08b_flood/03-after-flood.png) · [Apagado](screenshots/08b_flood/04-flood-removed.png) |
| Fora da execução | Vulkan e mesa digitalizadora. O MCP confirmou Blender 5.3.0 e as capacidades de Python e captura. Os testes de interface ocorreram em perfil descartável. A primeira regressão guiada abriu a janela de pintura pequena demais para o clique em Pack Image. O roteiro recolhe a prateleira de pincéis antes de verificar os botões. O reteste confirmou o clique em janela de 1360 × 697 px. A suíte gráfica abre o Blender maximizado para manter visíveis os controles usados pelos roteiros. |

## 2026-12-11 · Etapa 09A · Decalques de Base Color

| Teste | Evidência e resultado |
| --- | --- |
| Build | Blender 5.3.0 validou o manifesto e o ZIP 0.13.0 com scripts/build.py. |
| Projeção e persistência | verify_decals.py mediu a frente e o lado oposto de cubo e cilindro em Cycles, cobertura do alfa, opacidade a 50%, mudança de tamanho, corte por profundidade, reposicionamento e rotação. Confirmou duplicação dos parâmetros e render após reabrir com o PNG original já removido. |
| Bake de prova | O teste complementar com o mesmo ZIP empacotou o decalque de cubo e cilindro em 128 px e confirmou pixels vermelhos e a mesma lista de objetos após a operação. |
| Interface | Em instância descartável, o operador de importação foi executado no contexto do inspetor. Os dois painéis abertos redesenharam o valor de Size após edições em ambos os contextos. O roteiro mudou para Layout e reabriu o arquivo com os parâmetros e a imagem empacotada. [Antes](screenshots/09a_decals/01-before.png) · [Frente](screenshots/09a_decals/02-front.png) · [Lado oposto](screenshots/09a_decals/03-back.png) · [Barra N](screenshots/09a_decals/04-layout.png) |
| Fora da execução | O ensaio de decalques chamou o operador com o caminho do PNG. A navegação pelo seletor de arquivos fica no roteiro manual. Outros formatos de imagem e Vulkan não foram ensaiados. O MCP confirmou Python e captura e identificou o socket usado na correção. O render e as capturas foram feitos em perfis descartáveis. |
| Regressão completa | scripts/test.py --gpu-backend opengl --screenshots dist/regression-09a-final concluiu com código 0 no Blender 5.3.0, incluindo os testes unitários, de integração, Workspace e pintura. O teste complementar de bake rodou depois com o mesmo ZIP. |

## 2026-12-11 · Revisão 09A · Posicionamento e giro

| Teste | Evidência e resultado |
| --- | --- |
| Render | verify_decals.py confirmou que um giro de 180° inverte o lado opaco da imagem no cubo e no cilindro. O giro inverso restaurou as amostras originais e o lado oposto permaneceu sem decalque. |
| Interface | Em instância descartável, o clique simulado na viewport reposicionou o decalque no quadrante do cilindro e alinhou o eixo com a superfície. O giro de 90° deslocou o motivo para cima no mesmo plano. [Antes](screenshots/09a_decal_fix/05-cylinder-before.png) · [Reposicionado](screenshots/09a_decal_fix/06-cylinder-placed.png) · [Girado](screenshots/09a_decal_fix/07-cylinder-spun.png) |
| Atualização | Um arquivo criado com o ZIP 0.13.0 foi aberto na 0.13.1 em perfil descartável. A camada preservou o ID e a imagem empacotada. O teste mediu o giro de 90° mantendo o mesmo eixo de projeção. |
| Fora da execução | Vulkan e a digitação no diálogo do giro não foram ensaiados. O teste chamou Spin Decal com o ângulo e usou o evento nativo de clique para Place on Surface. O MCP leu a captura final sem trocar a cena ativa. |
| Regressão | scripts/test.py --gpu-backend opengl --screenshots dist/regression-09a-fix concluiu com código 0 no Blender 5.3.0, com testes unitários, integração, Workspace e pintura. O ZIP 0.13.1 passou na validação de scripts/build.py. |

## 2026-12-11 · Revisão 09A · Vazamento entre faces

| Teste | Evidência e resultado |
| --- | --- |
| Render | Em Cycles, a regra anterior deixou pixels vermelhos na lateral do cubo inclinado em 28,1°. Após Fix Projection, as amostras laterais voltaram à cor de base e o topo manteve a projeção. O ensaio confirmou também o bake e o giro em cubo e cilindro. |
| Interface | O teste gráfico executou o operador na barra N. As capturas em Material Preview mostram a lateral antes e depois no mesmo ângulo. [Antes](screenshots/09a_face_bleed/08-adjacent-face-before.png) · [Depois](screenshots/09a_face_bleed/09-adjacent-face-after.png) |
| Atualização | Um .blend criado na 0.13.1 foi reaberto com a 0.13.2. Em um par de camadas com o mesmo grupo, o comando corrigiu apenas a selecionada, preservando o ID anterior, a imagem empacotada e o roteamento da pilha. |
| Fora da execução | O MCP respondeu em uma sessão sem a cena das capturas do usuário. A reprodução usou PNG transparente em cena de teste separada. O WebP do relato e Vulkan ficaram fora do ensaio. |
| Regressão | scripts/test.py --gpu-backend opengl --screenshots dist/regression-09a-face passou no Blender 5.3.0, incluindo unidade, integração e interface. scripts/build.py validou o ZIP 0.13.2. |

## 2026-12-11 · Diagnóstico do recorte no topo

- O MCP leu posição, inclinação, profundidade, tamanho e proporção do WebP. A camada já usava o limite de 45°.
- O teste isolado no Blender 5.3 repetiu o cubo com imagem sintética de 86 × 72, Size 1,5 e Depth 1,1. A contagem em render de 128 × 128 foi de 1.840 pixels cobertos a 44,4°, 4.320 a 11,9° e 5.280 com o centro na face superior e projeção alinhada.
- A revisão automática bloqueou a exportação da imagem empacotada da cena do usuário. A reprodução usou apenas a imagem sintética e a cena original não foi alterada.

## 2026-12-11 · Etapa 09B · 0.14.0

| Verificação | Resultado e evidência |
| --- | --- |
| Build | scripts/build.py --blender com o Blender 5.3.0 validou o manifesto e o ZIP 0.14.0. |
| Integração | Renders em Cycles aferiram os oito canais adicionais em cubo e cilindro, preservando metade transparente e o lado oposto. Height foi medido também em modo Add. Bake de Base Color e imagem empacotada conferidos. |
| Relevo | Renders amostraram a normal do Bump nativo com Height ligado e desligado, usando uma imagem gradiente. O primeiro ensaio com cor constante não amostrava variação no interior. O reteste com gradiente passou. |
| Atualização | Um .blend criado com o ZIP 0.13.2 foi reaberto com o ZIP 0.14.0. Roughness pôde ser ativado, com posição, imagem empacotada e quantidade de nodes preservadas. O primeiro ensaio acessou a coordenada pelo atributo x de um bpy_prop_array. O reteste por índice passou. |
| Interface | Clique nativo simulado abriu Channels nos dois pontos de acesso, ativou Metallic no Workspace e Height na barra N. A regressão conferiu sincronização nos dois sentidos com ambos os painéis desenhando, troca para Layout e reabertura do .blend. Capturas em screenshots/09b_decals. |
| Fora da execução | MCP identificou Blender 5.3.0 e sessão ativa não salva. Os ensaios e a inspeção visual usaram instâncias de teste isoladas em vez de recarregar a extensão naquela sessão. Vulkan, seletor nativo de arquivo e formatos além de PNG ficaram fora da 09B. |
| Regressão completa | scripts/test.py --blender <Blender 5.3> --gpu-backend opengl --screenshots dist/regression-09b-final terminou com código 0. Abrange unidade, integração, interface OpenGL, persistência do Workspace e regressões de pintura. |

## 2026-12-11 · Etapa 10 · 0.15.0

| Verificação | Resultado e evidência |
| --- | --- |
| Build | scripts/build.py --blender com o Blender 5.3.0 validou o manifesto e o ZIP. |
| Imagem e edição | verify_text.py verificou alfa, antialias, deslocamento de glifos pelo alinhamento, espaçamento, proporção e isolamento ao editar uma duplicata. |
| Material e bake | Cycles mediu cor, roughness, metallic, emissão, opacidade e height. A cor de base foi preservada atrás da projeção. O número apareceu na imagem empacotada do Bake Base Color Proof e os objetos da cena permaneceram os mesmos. |
| Fontes | Teste com TTF Arial e reteste com OTF Miriam Libre em perfis descartáveis. Em ambos, a cópia temporária da fonte foi excluída e o texto continuou editável após reabrir o .blend. |
| Interface | Clique simulado em Add Text abriu o diálogo. Enter confirmou o texto, com contraste no material padrão. Edições a partir dos dois painéis atualizaram ambos, e o teste trocou para Layout, salvou e reabriu o arquivo. Capturas em screenshots/10_text. |
| Histórico | O primeiro ensaio disparou as edições via Python no timer e Ctrl+Z voltou à criação da camada. O reteste adicionou os pontos de histórico das chamadas do ensaio e verificou Ctrl+Z e Ctrl+Shift+Z entre SN-204 e SN-205. |
| Fora da execução | MCP informou Blender 5.3.0 e uma cena ativa não salva. A instalação e todos os testes gráficos ocorreram em perfis separados. Vulkan e a escolha de fonte pelo diálogo de arquivos ficaram fora dos ensaios. O operador de importação foi exercitado com caminhos locais. |
| Projeção no cilindro | Clique nativo no cilindro pela ferramenta Place on Surface posicionou o projetor em Y local de aproximadamente -0,998. Reduzi Size a 0,9 e apliquei Spin Decal de 18°. A captura 06-cylinder.png mostra o texto na superfície. |
| Regressão completa | scripts/test.py --blender <Blender 5.3> --gpu-backend opengl --screenshots dist/regression-10 terminou com código 0. Inclui unidade, integração, interface OpenGL, Workspace, materiais, camadas, bake e ferramentas de pintura. |

## 2026-12-11 · Etapa 11A · 0.16.0

| Verificação | Resultado e evidência |
| --- | --- |
| Build | scripts/build.py com Blender 5.3.0 validou o manifesto e o ZIP. |
| Integração | verify_filters.py mediu brilho, contraste, saturação HSV, inversão, reordenação, visibilidade, opacidade, remapeamento RGB, Color Ramp independente na duplicação e limiar rígido e suave. O ensaio adicional mediu o filtro limitado por máscara Noise. |
| Eevee e Cycles | Amostras EXR da Color Ramp e do limiar em Roughness concordaram nos dois motores dentro da tolerância de 0,025 em RGB linear. |
| Bake | A prova Cycles da rampa reproduziu a cor composta. No ensaio gráfico, as provas do metal pintado antes e depois da dessaturação tiveram diferença mensurável. O bake após reabertura passou com a janela e a área de teste atualizadas. |
| Interface | Clique simulado abriu Add Filter. Com os dois painéis abertos, o valor de Saturation acompanhou edições nos dois sentidos. Troca para Layout e reabertura preservaram o valor e o material. A rampa foi inspecionada na barra N. Capturas em screenshots/11a_filters. |
| Fora da execução | MCP confirmou Blender 5.3.0 e sessão ativa não salva. As alterações e capturas foram feitas em instâncias isoladas do Blender. Vulkan ficou fora do ensaio. |
| Regressão completa | scripts/test.py --blender <Blender 5.3> --gpu-backend opengl --screenshots dist/regression-11a terminou com código 0. Inclui unidade, integração, interface, reabertura, Workspace e ferramentas de pintura. |

## 2026-12-11 · 11B · Máscaras de efeitos

| Verificação | Resultado |
| --- | --- |
| Build | scripts/build.py validou o manifesto e o ZIP 0.17.0 no Blender 5.3.0. O ensaio de integração foi repetido com o ZIP final. |
| Render | As sete fontes foram renderizadas em Cycles e Eevee. A prova de altura selecionou a região superior nos dois motores. Poeira, sujeira, ferrugem e arranhões produziram variação mensurável em ambos. Em Cycles, o desgaste diferenciou a aresta da face e cavidades responderam ao contato. Os efeitos de oclusão foram mais discretos no Eevee da cena de referência. |
| Integração | Mediu a inversão de uma máscara, diferenças entre Multiply e Maximum, um filtro Invert limitado por Height, e verificou independência da duplicata e persistência das fontes e controles após reabertura. |
| Bake | Bake Proof em Cycles produziu uma imagem empacotada com amostras da tinta azul e do metal exposto no cubo com UV. |
| Interface | Clique simulado abriu o menu do slot A e escolheu Edge Wear na barra N. O inspetor acompanhou a seleção. Dirt aplicado pelo inspetor apareceu também na barra N. A troca para Layout e a reabertura preservaram material e fonte ativa. Capturas em screenshots/11b_effect_masks. |
| Fora da execução | O MCP não se conectou a localhost:9876 e reportou versão de protocolo incompatível. Os ensaios e as capturas usaram instalações de teste isoladas do Blender. Vulkan e a sessão ativa do usuário ficaram fora da validação. |
| Regressão completa | scripts/test.py --blender <Blender 5.3> --gpu-backend opengl --screenshots dist/regression-11b-final terminou com código 0. Incluiu unidade, integração, reabertura, Workspace, máscaras de pintura e demais ferramentas de pintura. |

## 2026-12-11 · 12A · Preset local de material

| Verificação | Resultado |
| --- | --- |
| Build | scripts/build.py validou o manifesto e o ZIP da extensão 0.18.0 no Blender 5.3.0. |
| Integração | Salvou o preset com cor, metallic e máscara Height. Aplicou em outro arquivo sobre camada laranja, alterou uma cópia, reaplicou e verificou conteúdo original intacto, independência dos controles e persistência após reabertura. |
| Interface | Abriu Save Material Preset por clique, confirmou o diálogo e inspecionou a prévia na biblioteca inferior. Aplicou pelo inspetor e confirmou o seletor pesquisável na barra N em Layout. Conferiu visualmente a área mascarada sobre a camada anterior e verificou os pixels da imagem de prévia armazenada no .blend. |
| Sessão | MCP confirmou Blender 5.3.0, Cycles disponível e uma cena ativa não salva em Eevee. Build, instalação, capturas e interações usaram instâncias com perfil temporário para preservar a sessão ativa. Vulkan ficou fora da validação. |
| Regressão completa | scripts/test.py --blender <Blender 5.3> --gpu-backend opengl --screenshots dist/regression-12a encerrou com código 0. Inclui integração, testes de interface e preservação de layout ao atualizar e reabrir. O diagnóstico de memória do seletor nativo está em LIBRARY-03. |

## 2026-12-11 · 12A · Correção da atualização após segundo preset

| Verificação | Resultado |
| --- | --- |
| Reprodução | Instalou 0.18.0 em perfil isolado, gravou Blue enamel e Green enamel no mesmo Workspace. O segundo salvamento terminou com sucesso e só Blue enamel foi enumerado na área inferior. Repetir a atualização imediata com a região WINDOW não corrigiu a falha. |
| Sessão ativa | MCP encontrou cinco arquivos .blend no diretório de presets. A atualização do Asset Browser exibiu cinco miniaturas, incluindo a verde. Nenhuma gravação de cena foi feita. |
| Reteste 0.18.1 | O teste gráfico salvou Blue enamel e Green enamel em sequência. A área inferior enumerou ambos sem atualização manual. Inspecionada a captura em screenshots/12a_library/06-second-preset.png. |
| Regressão completa | scripts/test.py --blender <Blender 5.3> --gpu-backend opengl --screenshots dist/regression-12a-refresh encerrou com código 0. Vulkan ficou fora do ensaio. |

## 2026-12-11 · 12B · Preset por arraste

| Verificação | Resultado |
| --- | --- |
| Build | Blender 5.3.0 validou o manifesto e o ZIP 0.19.0. |
| Arraste | O ensaio gráfico reabriu o arquivo de destino, arrastou a miniatura sobre uma esfera não selecionada, comprovou a mesma atribuição de material e a camada anterior, e mediu os valores de cor da camada adicionada. A seleção do cubo foi preservada. |
| Cancelamento e histórico | Esc e soltar fora da malha conservaram a quantidade de camadas. Undo e Redo removeram e recuperaram o resultado. O arquivo do preset permaneceu idêntico após editar e reaplicar. |
| Barra N e persistência | A barra N reaplicou o mesmo preset. Após reabertura, as três camadas da esfera e os valores distintos nas duas cópias foram verificados. Capturas em screenshots/12b_preset_drag. |
| Sessão | MCP identificou Blender 5.3.0, Cycles disponível e cena ativa não salva. Os gestos, as capturas e a instalação foram executados em perfis isolados. Vulkan ficou fora da validação. |
| Regressão completa | scripts/test.py --blender <Blender 5.3> --gpu-backend opengl --screenshots dist/regression-12b encerrou com código 0. Incluiu unidade, integração, interface do Workspace e regressões das ferramentas de pintura. |

- 2026-12-11 · Reteste 12B. Com Blender 5.3.0 e OpenGL em perfil isolado, verify_preset_drag.py passou com o ZIP 0.19.0. Verificou camada editável, material e seleção preservados, cancelamento, soltar fora, Undo/Redo, aplicação pela barra N e reabertura. Capturas em dist/recheck-0190-preset-drag. A suíte completa não foi repetida neste diagnóstico.

- 2026-12-11 · 12B, correção 0.19.1. Build e ZIP validados. Ensaio gráfico verify_preset_drag.py em perfil isolado passou no Blender 5.3.0/OpenGL. Confirmou gesto direto, mesma atribuição de material, pilha anterior, recuperação do slot com preset vinculado, cancelamento, soltar fora, Undo/Redo, aplicação pela barra N e persistência. Capturas em screenshots/12b_preset_drag_0191. Uma tentativa exploratória de arrastar imediatamente após a sequência simulada de cancelamento e alvo vazio entregou apenas CLICK_DRAG ao listener, sem o PRESS esperado. A sequência exata da sessão ativa não foi repetida com mouse físico. O MCP confirmou Eevee, Cycles e cena ativa não salva, preservada.
- 2026-12-11 · Regressão final 0.19.1. scripts/test.py --blender <Blender 5.3> --screenshots dist/regression-12b-0191-final --gpu-backend opengl encerrou com código 0. Incluiu unidade, integração, Workspace e barra N sincronizados nos dois sentidos, troca de layout, reabertura e ferramentas de pintura. Reinstalação 0.19.0 → 0.19.1 em perfil isolado passou e conservou os arquivos da pasta local de presets. Vulkan não foi executado.

- 2026-12-11 · Apply Mask 0.20.0. Blender 5.3.0 validou manifesto e ZIP. verify_masks.py confirmou igualdade das amostras antes, após aplicar, após restaurar e ao reabrir, cópia para outro material, máscara pintada independente e controles bloqueados até restauração. O ensaio gráfico OpenGL clicou Apply Mask no inspetor, confirmou o mesmo estado desenhado nos dois painéis, desfez, refez e clicou Restore Mask na barra N. Capturas em screenshots/14_apply_mask. O MCP confirmou a sessão Eevee com cena não salva, que foi preservada. A execução da nova versão usou perfis separados.
- 2026-12-11 · scripts/test.py --blender <Blender 5.3> --screenshots dist/regression-0200 --gpu-backend opengl concluiu com código 0. Incluiu integração, sincronização gráfica, transição para Layout, reabertura, arraste de presets e pintura. A verificação numérica adicional de pintura em verify_masks.py passou em execução independente. Vulkan e a cena ativa do usuário ficaram fora dos testes de operação.

- 2026-12-11 · Mesclar camadas 0.21.0. Manifesto e ZIP validados. verify_layer_merge.py confirmou igualdade das amostras renderizadas nos nove canais PBR entre estado original, resultado e reabertura. Cobriu máscaras aplicadas, padrões, opacidade, Normal Detail, blends dependentes da base e intervalo de três camadas. A edição da original só reapareceu ao restaurar. verify_workspace.py confirmou clique no Workspace, escolha pelo diálogo, exibição da mesma pilha na barra N, Undo, Redo e restauração por clique na barra N. Capturas em screenshots/14_merge_layers. O MCP identificou uma cena Eevee não salva, que permaneceu preservada. Os testes da nova versão rodaram em perfis isolados.
- 2026-12-11 · scripts/test.py --blender <Blender 5.3> --screenshots dist/regression-0210 --gpu-backend opengl concluiu com código 0. A rodada gráfica usou o ZIP com o rótulo corrigido. A comparação ampliada dos nove canais foi repetida em execução independente no ZIP final. Vulkan e operação na cena aberta do usuário ficaram fora da validação.

- 2026-12-11 · Mesclar camadas 0.21.1. Blender 5.3.0 validou o manifesto e o ZIP. verify_workspace.py simulou a tecla Shift, o clique na outra extremidade, o botão direito e o clique no menu Merge Layers. A captura mostra o intervalo nos dois painéis. verify_library.py confirmou gravação, reaplicação, novos IDs, restauração das originais, miniatura em esfera e atualização da biblioteca. Foi necessário simular a tecla Shift fisicamente na fila de eventos e tolerar seleção vazia enquanto o Asset Browser atualiza. Capturas em screenshots/14_merge_layers_0211. A verificação da sessão ativa via MCP registrou alterações sem salvar. Os testes usaram perfis separados.
- 2026-12-11 · scripts/test.py --blender <Blender 5.3> --screenshots dist/regression-0211 --gpu-backend opengl concluiu com código 0. A miniatura do preset mesclado também foi confirmada em execução gráfica independente. Vulkan e operação na cena ativa do usuário ficaram fora da validação.

- 2026-12-11 · 0.21.2. Build e ZIP validados no Blender 5.3.0. Verificações direcionadas em perfis isolados confirmaram a igualdade das amostras dos canais, remoção apenas do intervalo, exclusão antes e depois de aplicar, proteção de saída externa, preset e reabertura. Ensaio gráfico OpenGL clicou Apply Merge, confirmou, desfez, refez e removeu pelo botão de menos. Capturas em screenshots/14_apply_merge_0212. O build final também encurtou um rótulo auxiliar da barra N. A suíte de regressão foi dispensada pelo usuário. Vulkan e a cena aberta ficaram fora da validação.

- 2026-12-11 · 17A. Blender MCP confirmou Blender 5.3.0, Eevee, Cycles habilitado, execução Python e captura. NEXO 07 foi salvo como cópia em dist/stage17/nexo07.blend. O arquivo ativo continuou sem caminho e as alterações de teste ocorreram em instâncias isoladas.
- O ensaio dist/stage17/probe.py abriu a mesma cena e comparou a média de 250 chamadas de layers.inspect por pilha. Em milissegundos por chamada, 5 camadas 0,305 → 0,252, 10 camadas 0,542 → 0,432, 20 camadas 1,001 → 0,790, 50 camadas 2,416 → 1,958. No NEXO 07, com 38 camadas e 388 conexões, 2,034 → 1,600.
- O ensaio dist/stage17/viewport.py registrou 45 passos de órbita, camada base oculta, Roughness em 0,95 e restauração em Material Preview e OpenGL. Sem o painel Layers ativo, a mediana do intervalo entre quadros foi de 14,57 → 14,65 ms. Com Layers aberto, o par medido foi de 17,61 → 21,90 ms, com outros testes em execução. Os resultados não sustentam ganho na órbita. A pausa de estabilização de quatro segundos antes de cada captura não mede a latência das mudanças.
- A comparação do recorte de 619 × 834 px foi exata em quatro estados. Ao ajustar Roughness, um pixel variou até 3/255 por componente. As comparações estão em screenshots/17_nexo_07. A captura da camada oculta foi inspecionada via Blender MCP.
- O ensaio dist/stage17/memory.py mediu uma imagem RGBA por vez. O aumento no conjunto residente foi de 68,2 MiB em 4K e 256,1 MiB em 8K. O uso voltou ao patamar anterior após remover a imagem 8K. O teste mediu RAM do processo, sem medir VRAM ou uma pilha simultânea de imagens 8K.
- O Blender recebeu cliques no olho da camada base para ocultá-la e reexibi-la e eventos de arraste sobre Roughness para levá-lo de 0,41 a 1,00 pela barra N. O script verificou os valores após os eventos. A primeira tentativa de arraste com um único movimento não alterou o valor. A repetição com movimentos sucessivos passou. Capturas em screenshots/17_nexo_07/interface.
- verify_layers.py passou com o ZIP final e a nova verificação de um controle de canal cujo valor local está desligado e que recebe uma conexão externa. O roteamento incluiu o canal enquanto conectado, voltou ao valor de base ao desconectar e sinalizou as duas alterações antes da sincronização.
- scripts/build.py validou a extensão e o ZIP final. scripts/test.py --blender <Blender 5.3> --screenshots dist/stage17/regression-final --gpu-backend opengl passou com código 0. A suíte exercitou registro e recarga, composição, edição incremental, sincronização entre Workspace e barra N, troca de Workspace, undo/redo, persistência, pintura e preenchimento. Log integral em dist/stage17/regression-final.log. Vulkan e VRAM não foram medidos neste perfil OpenGL. A cena ativa continuou sob controle do usuário.

- 2026-12-11 · 17A, latência de cliques no NEXO 07, versão 0.22.0. Blender 5.3.0, Radeon RX 6600, Eevee em Material Preview. O Blender MCP salvou a cena corrente como cópia isolada em dist/stage17/nexo07-latency-copy.blend e confirmou que caminho e estado de alterações pendentes da sessão ativa permaneceram iguais.
- Em processos separados, eventos de mouse clicaram no olho da Fill Layer selecionada e no botão + da lista no Workspace. O ensaio capturou a viewport em intervalos e confirmou as transições de 39 camadas com a camada visível para 39 com ela oculta, depois para 40. A estimativa usa o instante em que a primeira captura compatível com a imagem final começa. Comparei uma grade sobre a carcaça com a captura final, com erro médio inferior a 2,5 níveis por componente RGB e exclusão visual dos quadros provisórios.
- Em OpenGL com quatro subprocessos, perfil da sessão ativa, ocultar foi observado em 328 e 338 ms, e criar em 568 e 536 ms. Os quadros anteriores foram capturados a 232/235 ms e a 456/435 ms, respectivamente. São estimativas de duas rodadas, sujeitas à cadência das capturas e ao estado do cache do driver. O teste preservou cabeçalho, relevo e detalhes da carcaça.
- Em OpenGL com Thread, o quadro convergido apareceu em 805 ms ao ocultar. Na criação, a amostra de 222 ms ainda mostra “Compiling shaders (1 remaining)” e o próximo quadro amostrado com o material correto foi capturado em 84,6 s. O intervalo entre essas amostras impede determinar a duração exata da compilação. Em Vulkan, o shader inicial ainda compilava no início do ensaio e uma captura 9,9 s após ocultar também mostra compilação. O ensaio Vulkan não fornece uma comparação válida por clique com OpenGL.
- A tentativa inicial com leitura direta do framebuffer não detectou mudanças visíveis nas capturas. Os tempos do ensaio final usam screenshots da área. As evidências selecionadas estão em logs/screenshots/17a_latency. Nenhuma versão modificada do addon foi validada nesta rodada.

- 2026-12-11 · 17A, protótipos de correção na cópia do NEXO 07. Mesmo percurso gráfico, Blender 5.3.0, OpenGL com quatro subprocessos. A poda experimental de links Under cujas saídas não tinham consumidores manteve as diferenças de cor entre os estados esperados, mas o quadro compatível apareceu em 551 ms ao ocultar e 913 ms ao criar. Referência da 0.22.0 de 328–338 ms e 536–568 ms. O protótipo não foi incorporado.
- O teste de isolamento do Bump desviou apenas esse nó na cópia descartável. O quadro compatível com o estado final dessa variante apareceu em 254 ms ao ocultar. Na criação houve um quadro com compilação e uma lacuna de amostragem de 161 ms a 9,9 s, quando a viewport voltou com o material. A alteração remove relevo visível da carcaça e não foi incorporada. Sem alterações entregues no addon, os testes de regressão da extensão e o empacotamento não foram executados nesta rodada.

- 2026-12-11 · 17A · 0.22.1 urgente. Na cópia do NEXO 07, Blender 5.3.0, Eevee, OpenGL com quatro subprocessos, cliques reais simulados no inspetor ativaram a pausa, ocultaram uma Fill Layer, criaram outra e retomaram a prévia. Nas duas rodadas após corrigir o handler, as mudanças de estado apareceram em 5,4–6,3 ms (ocultar) e 31,7–32,7 ms (criar) com a viewport em Solid. A primeira captura próxima da imagem final de referência da 0.22.0 começou entre 516 e 552 ms após clicar em Resume Preview. Os tempos com prévia pausada medem o estado da pilha e os tempos de retomada medem o quadro da viewport.
- Verificação em processo separado abriu dist/stage17/nexo07-batch-test.blend e comparou IDs com a cópia original. O arquivo salvo durante a pausa reabriu em Material Preview com 40 camadas, mantendo a camada anterior oculta e os demais IDs. NEXO_BATCH_REOPEN_OK. Capturas em logs/screenshots/17a_batch_preview. A cena original não foi usada para editar camadas ou instalar a extensão.

- O Blender 5.3.0 validou o manifesto e o ZIP 0.22.1. A rodada scripts/test.py --screenshots dist/stage17/regression-0221 --gpu-backend opengl concluiu com código 0. A verificação gráfica confirmou PREVIEW_PAUSE_WORKSPACE_SIDEBAR_OK, WORKSPACE_BIDIRECTIONAL_LIVE_DRAW_OK e WORKSPACE_LAYOUT_REUSE_AND_REOPEN_OK. O MCP confirmou que a sessão original continua no NEXO 07 em Material Preview, com alterações pendentes. Vulkan não foi executado para a versão 0.22.1.

- Confirmação do pacote de entrega 0.22.1. A repetição scripts/test.py --screenshots dist/stage17/regression-0221-release --gpu-backend opengl encerrou com código 0. A suíte confirmou as operações de pintura, a retomada pelo painel compartilhado e a reabertura. A comparação dos arquivos Python por AST e do manifesto TOML verificou a equivalência entre o código do ZIP e a revisão local.

- 2026-12-12 · 0.22.2. Blender 5.3.0 validou o manifesto e o ZIP. A atualização isolada da 0.22.1 para a 0.22.2 no NEXO 07, com a pausa ativa, restaurou Material Preview, retirou o operador e os handlers e preservou os 39 IDs de camadas, a visibilidade, as ligações e a disposição dos editores ao reabrir. Marcador NEXO_0221_UPGRADE_ROLLBACK_SHADING_NODES_LAYOUT_REOPEN_OK em dist/stage17/upgrade-0222.log. Capturas dos dois painéis antes e depois em logs/screenshots/17a_rollback.
- O ZIP 0.22.2 corresponde às fontes e não contém o módulo de pausa. O diff em layers.py, operators.py e ui.py contra a versão aprovada 0.21.2 é vazio. O Blender MCP confirmou que a sessão do usuário segue no NEXO 07 em Material Preview com alterações pendentes. A instalação de teste ocorreu em perfil isolado.

- A regressão completa scripts/test.py --screenshots dist/stage17/regression-0222 --gpu-backend opengl terminou com código 0. Confirmou registro, camadas, materiais, pintura, sincronização gráfica nos dois sentidos, troca para Layout e preservação na reabertura. Vulkan ficou fora desta rodada.

- 2026-12-12 · 12C · 0.22.4. O MCP mostrou a sessão original com o Workspace Texture Studio e a biblioteca inferior. A validação de exclusão usou apenas um preset descartável em perfil isolado, com Blender 5.3.0 em OpenGL. O ensaio verify_library.py confirmou a leitura do preset antes da criação de material, abriu o menu com clique direito e confirmou a exclusão, o desaparecimento da entrada e a preservação do slot vazio. A primeira execução encontrou coordenadas antigas para o botão de salvar. O ensaio passou após abrir o diálogo de salvamento no contexto do inspetor e manter a confirmação por evento de teclado. Capturas em logs/screenshots/library-12c.
- A suíte scripts/test.py --screenshots com OpenGL passou pelos testes de unidade e integração e chegou ao ensaio de Workspace, que ainda esperava Current File ao entrar. Atualizada a expectativa, o teste identificou que undo/redo podia reinicializar o Asset Browser. Separado o reset do arraste do reset da biblioteca. Com o ZIP final, a retomada dos ensaios de Workspace, biblioteca, arraste, pintura, máscaras, canais, balde e flood fill terminou com código 0. Confirmados WORKSPACE_BIDIRECTIONAL_LIVE_DRAW_OK, WORKSPACE_LAYOUT_REUSE_AND_REOPEN_OK e PRESETS_BEFORE_MATERIAL_AND_DELETE_REFRESH_OK. Vulkan e instalação no perfil em uso ficaram fora da rodada.

- 2026-12-12 · Migração documental V5. Conferidos destinos dos links locais dos documentos de gestão e produto, escopo e roteiros de teste das 19 etapas, conteúdo histórico das aprovações e da arquitetura, e ausência de diferenças em addon, testes e scripts contra `f1e25e1`. Simulada a retomada seletiva a partir de AGENTS.md, política, visão e estado, com busca por 12C no roadmap e na aprovação da 0.22.4. A leitura identificou a entrega, as pendências e a ausência de autorização de implementação. Estado com 226 palavras. Blender, suíte do addon e build do ZIP não executados, pois a entrega é exclusivamente documental.

- 2026-12-12 · 12C · 0.23.0. Blender 5.3.0 no Windows, em perfis e cenas isolados. O manifesto e o ZIP foram validados pela CLI do Blender. As 22 entradas comparadas no pacote, entre módulos Python e manifesto, corresponderam às fontes. Em background, verify_library.py confirmou presets existentes, camadas e coleções editáveis, máscara independente com imagem pintada empacotada, categorização, duplicação, exportação e reimportação, exclusão, preservação da pilha ao reabrir e rejeição de arquivo comum, destino com máscara e sobrescrita de exportação.
- Com o ZIP entregue, o teste de atualização instalou 0.22.4 e 0.23.0 no mesmo perfil descartável e reaplicou o preset anterior. Em OpenGL, verify_library.py confirmou miniaturas, categoria e acesso pelos dois painéis. verify_preset_drag.py confirmou destino sob o cursor, recuperação, cancelamento, undo/redo e reabertura. A inspeção visual de ambos os painéis e o teste por clique confirmaram salvar no Workspace, aplicar e salvar pela barra N e encontrar os dois presets ao voltar. Capturas em logs/screenshots/library-12c/before e after. O MCP confirmou Python e disponibilidade das APIs de captura e simulação na sessão aberta, que foi consultada apenas para leitura. As capturas e interações foram executadas em processos isolados. Vulkan, macOS e Linux ficaram fora da rodada.
- A suíte completa scripts/test.py --screenshots em Blender 5.3.0/OpenGL terminou com código 0 nas duas rodadas da 0.23.0. A segunda incluiu as verificações novas de imagem embutida, miniatura da máscara, reabertura e compatibilidade em Eevee e Cycles. Depois dessa compilação foram ajustados os textos de aplicação e arraste. No ZIP de entrega, os ensaios diretamente afetados de biblioteca, atualização, interação nos painéis e arraste passaram de novo. Logs integrais locais em dist/artifacts/verify-0230.log, dist/artifacts/12c-final/suite.log e dist/artifacts/12c-delivery/verify-delivery.log.

- 2026-12-12 · 12D · 0.24.0. Validação restrita aos assets em Blender 5.3.0 no Windows, com OpenGL e prévia Eevee. A CLI validou o manifesto e o ZIP. As 35 entradas conferidas, incluindo os 13 arquivos Blender, corresponderam às fontes. Em background, verify_factory_presets.py confirmou miniaturas distintas, aplicação e edição independentes, restauração na reabertura, proteção dos originais e duplicação. A atualização 0.23.0 → 0.24.0 no mesmo perfil isolado adicionou a coleção e reaplicou um preset pessoal existente.
- Na interface, verify_factory_presets.py confirmou as 13 miniaturas antes da criação do material, a pesquisa Starter Collection, a aplicação de Walnut por arraste e a aplicação de Dust pela barra N. A inspeção visual conferiu a biblioteca e a aparência da madeira e da máscara. Capturas em logs/screenshots/library-12d. verify_library.py e verify_preset_drag.py confirmaram a coexistência com presets pessoais. Os ensaios foram executados via run_blender de scripts/test.py, com perfil separado. A regressão completa foi dispensada pelo usuário. Cycles, Vulkan, Linux e macOS ficaram fora dessa rodada. O MCP foi usado em leitura para conferir a versão e as capacidades de captura e simulação na sessão aberta.

- 2026-12-12 · 13 · 0.25.0. Com Blender 5.3.0 no Windows, os dois ZIPs fornecidos foram importados automaticamente, sem abrir o diálogo de revisão. Concrete049 carregou cinco canais e selecionou NormalGL em vez de NormalDX. white_stucco_02 encontrou as imagens na subpasta textures, carregou seis canais e usou o azul do ARM para Metallic. Oclusão e rugosidade vieram dos mapas separados. As imagens 2048 × 2048 ficaram empacotadas. A CLI do Blender validou o ZIP de instalação. O conteúdo conferido, com 38 entradas de código, manifesto e assets da extensão, correspondeu às fontes. Os ZIPs do usuário foram usados apenas como entradas de teste.
- verify_pbr_import.py confirmou equivalência entre pasta e ZIP, inversão de glossiness, inversão do verde DirectX, máscaras escalares com prévia, preservação da pilha, cópia do preset, restauração da atribuição e reabertura sem os arquivos de origem. Uma imagem corrompida, um caminho inseguro em ZIP e um conjunto inconclusivo sem revisão foram recusados antes de alterar a pilha. Na interface em OpenGL foram conferidos o manipulador de soltar, a aparência dos dois materiais, o seletor da barra N e o diálogo de mapeamento. A seleção de image_A.png para Base Color e a confirmação do material foram verificadas na janela de teste. Capturas em logs/screenshots/pbr-import. A atualização da 0.24.0 confirmou que a coleção e um preset pessoal permaneceram disponíveis e o material anterior pôde ser restaurado. O MCP foi consultado para confirmar versão e capacidades, com as interações em perfis isolados.
- A suíte scripts/test.py em segundo plano passou no ZIP final, com renderizações de regressão em Eevee e Cycles. Vulkan, macOS e Linux ficaram fora da rodada. A integração de arraste de pasta inteira fica limitada pela seleção de extensões do FileHandler do Blender. O seletor de pasta e o arraste do ZIP ou de uma imagem do conjunto são os pontos de entrada disponíveis.
- A rodada completa com scripts/test.py --screenshots terminou com código 0 em OpenGL na compilação anterior aos ajustes finais do FileHandler e dos rótulos da interface. A compilação exata de entrega passou novamente nos testes gráficos afetados com os ZIPs reais. O mapa AO de white_stucco_02 foi aplicado também como máscara e conferido em escala de cinza. Saídas integrais locais em dist/artifacts/verify-0250.log, dist/artifacts/0250-final/background-suite.log e dist/artifacts/0250-final/real-zips.log.

- 2026-12-12 · Revisão da 13 · 0.25.1. Em Blender 5.3.0 para Windows com OpenGL, verify_pbr_controls.py confirmou a ativação dos controles numa camada da 0.25.0, os valores neutros, os três modos de projeção, Normal em UV, recusa de alteração sobre ligações manuais, independência de duplicatas, presets e reabertura com imagens empacotadas. A interface foi conferida nos dois painéis, com cliques em Enable Map Controls e ajuste do campo Scale. A comparação do Concrete049 na viewport deu erro absoluto médio de 1,25/255 após habilitar os controles neutros e de 21,53/255 após alterar a projeção, a escala e as forças. Evidências em logs/screenshots/pbr-controls.
- Em um shader de medição, a força 0,5 reduziu Roughness de 0,58 para 0,29 e Metallic de 0,76 para 0,38, além de aproximar o componente tangente de Normal do centro neutro. As medidas em Eevee e Cycles concordaram. verify_pbr_import.py confirmou os dois ZIPs originais na compilação final. A sessão do usuário foi consultada pelo MCP apenas para confirmar versão, motor e disponibilidade das APIs de captura e simulação. Vulkan, Linux e macOS ficaram fora da rodada.
- scripts/test.py --screenshots com OpenGL concluiu com código 0 no ZIP final da 0.25.1. A primeira compilação não tinha a validação adicional das ligações de projeção e foi substituída após o ensaio detectar a diferença. A verificação gráfica suplementar confirmou a atualização em ambos os sentidos com o inspetor do Workspace e a barra N abertos simultaneamente. Logs em dist/artifacts/0251-final/suite.log, controls.log e real-zips.log.

- 2026-12-12 · Correção da 13 · 0.25.2. Em Blender 5.3.0 no Windows, a reprodução em perfil isolado da 0.25.1 confirmou que Concrete049 com Fill Layer e máscara cedia o slot a white_stucco_02. Restore Previous Material recuperou a pilha original com os mesmos IDs.
- Na 0.25.2, verify_pbr_import.py confirmou pasta e ZIP, a segunda importação automática como Fill Layer, a escolha explícita New Material e o retorno ao material anterior. Com os dois ZIPs reais, o material ativo, as três camadas, os IDs e a máscara com opacidade 0,565 persistiram após reabrir o arquivo. Um teste local de atualização reabriu um .blend salvo na 0.25.1 e confirmou os mesmos IDs, a máscara e a escala 2,75 da camada original após importar white_stucco_02. Os dois arrastes foram exercitados pelo manipulador do Workspace em OpenGL. Capturas em logs/screenshots/pbr-repeat-import. O MCP foi usado somente para inspecionar o estado da sessão aberta. Vulkan, Linux e macOS ficam fora do ambiente de teste desta entrega.
- A regressão completa scripts/test.py --screenshots com OpenGL terminou com código 0 no ZIP final da 0.25.2. A rodada incluiu verificação de render em Eevee e Cycles, além de importação, controles dos mapas, presets, Workspace e ferramentas de pintura. Saídas integrais locais em dist/artifacts/0252-regression/suite.log e real-zips.log.

- 2026-12-12 · 14 · 0.26.0. A CLI do Blender 5.3.0 validou a pasta da extensão e o ZIP. verify_pbr_bake.py em perfil isolado no Windows confirmou os oito mapas a 512 px, PNG 16 bits e OpenEXR 32 bits, espaços de cor, duas peças com slots distintos, reabertura com mapas empacotados e rejeição de UV fora do espaço 0–1. Na camada azul isolada, a máscara com opacidade 0,5 produziu coberturas 0, 0,25 e 0,5. Com a pilha, os mesmos pontos misturaram vermelho e azul nas proporções esperadas. Uma falha induzida após gravar o primeiro mapa removeu os arquivos e dados temporários e preservou o material ativo e o último resultado válido. Os pixels medidos do material original e do reconstruído foram iguais em Eevee e Cycles. A atualização da 0.25.2 manteve o identificador da camada e permitiu o bake após reabrir o arquivo.
- O teste gráfico OpenGL do ZIP final percorreu o diálogo, seu cancelamento antes de confirmar, a pilha no inspetor do Workspace, o bake isolado na barra N sobre o cubo procedural triplanar, a atualização nos dois painéis, a troca para Workspace convencional e a reabertura do .blend. O teste também verificou Apply Mask, Mesclar camadas e undo/redo. Capturas em logs/screenshots/pbr-bake. Como referência anterior ao novo bake, ver logs/screenshots/06b2_triplanar_bake/06-bake-proof.png. O MCP confirmou Blender 5.3.0, Eevee ativo, Cycles disponível, execução Python e APIs de captura e simulação. A cena aberta foi apenas inspecionada. A execução gráfica ocorreu em processos isolados.
- Limitações de validação. Os oito mapas foram medidos a 512 px e Roughness foi confirmado em PNG 8 bits a 8192 px. Emission preservou valores HDR em OpenEXR de meia precisão. Vulkan, Linux e macOS ficaram fora do ambiente desta rodada. O diálogo pode ser cancelado antes da confirmação. A execução é síncrona durante o cálculo em Cycles CPU. Logs locais em dist/artifacts/stage14-render-final.log, stage14-workspace-delivery.log e stage14-upgrade.log.

- scripts/test.py --screenshots em OpenGL concluiu com código 0 na compilação anterior à revisão do seletor de mapas e à correção de RGB em imagens semitransparentes. A validação direcionada do ZIP de entrega confirmou o diálogo final, a pintura verde semitransparente, a normal tangente, o decalque PNG e a cobertura sem alterar as imagens de origem. Logs em dist/artifacts/stage14-final-test.log, stage14-render-final.log, stage14-8k.log e stage14-decal.log.

- 2026-12-12 · Revisão experimental do Workspace · 0.26.1-alpha.1. Validado em Blender 5.3.0 no Windows/OpenGL, em perfis descartáveis. `verify_workspace_lab.py` confirmou abertura do clássico e do experimental, quatro editores nativos, pintura 3D e abertura da textura na área 2D, Asset Browser preservado, desenho do popover na Viewport, a mesma camada no Workspace convencional, reaproveitamento da disposição personalizada e reabertura com imagem empacotada. A CLI validou o pacote e foram conferidas as 42 entradas. Capturas antes e depois em `logs/screenshots/workspace-lab`. Teste direcionado em `dist/artifacts/workspace-lab-delivery-screens.log`. Vulkan, Linux e macOS fora do ambiente da interface nesta rodada.

- A execução de `scripts/test.py --screenshots` no pacote inicial chegou aos testes gráficos e expôs o deslocamento dos cliques das máscaras. O botão do Lab passou a aparecer apenas nos Workspaces convencionais. No ZIP corrigido, as verificações independentes do Workspace clássico, dos efeitos de máscara e do Lab terminaram com código 0. A rodada completa de screenshots ficou na compilação inicial. O MCP confirmou Blender 5.3.0, Eevee, disponibilidade de Cycles, execução Python, captura e simulação. A cena aberta ficou reservada ao usuário.

- 2026-12-12 · Revisão experimental do Lab · 0.26.1-alpha.2. `verify_workspace_lab.py` em Blender 5.3.0 no Windows/OpenGL confirmou o Walnut procedural no Editor de Imagem, amostrou a variação da cor dentro das ilhas UV e confirmou a atualização ao mudar a opacidade. A pilha e o material ativo foram preservados. O cenário também voltou à pintura 2D e reabriu o `.blend`. Captura em `logs/screenshots/workspace-lab/05-walnut-preview.png`. O MCP confirmou Eevee, disponibilidade de Cycles, captura e interação, com a cena do usuário apenas inspecionada. Vulkan, Linux e macOS ficaram fora da rodada.

- `scripts/test.py --screenshots` com OpenGL terminou com código 0 no ZIP final da alpha.2. A suíte incluiu os renders de bake PBR em Eevee e Cycles, os Workspaces clássico e experimental, máscaras, pintura, instalação e reabertura. Log completo em `dist/artifacts/workspace-alpha2-suite.log`.

- 2026-12-12 · Texture Studio Lab · 0.26.1. O Blender 5.3.0 validou o ZIP estável. Comparadas as 42 entradas com o ZIP alpha.2 que passou na suíte completa. A única diferença no pacote é a versão do manifesto. `verify_workspace_lab.py` voltou a passar em perfil isolado Windows/OpenGL com o ZIP 0.26.1, cobrindo Walnut, prévia 2D, retorno à pintura, troca de layout e reabertura do `.blend`.


## 2026-12-12 · Etapa 14A · Exportação de máscara PNG

- **Ambiente.** Blender 5.3.0 no Windows, OpenGL na interface e Cycles CPU para a exportação. Instalações em perfis isolados. A cena aberta do usuário foi preservada.
- **Integração.** Máscara combinada exportada como PNG cinza de 512 × 512 e 16 bits. Os valores de preto e 64/255 foram conferidos diretamente nos pixels. O arquivo foi reimportado em uma entrada de máscara. Edge Wear preservou variação de cinza. Paint Mask exportou um PNG de 512 × 512 e 8 bits. Uma prova em memória preservou 0,125 e 0,875 com o arredondamento do formato de 8 bits.
- **Interface.** Verificados o botão abaixo de Apply Mask no inspetor e na barra N, a abertura do seletor por clique e a gravação pelo seletor. Evidências em [antes](screenshots/export-mask/01-before.png), [depois](screenshots/export-mask/02-after.png) e [seletor](screenshots/export-mask/03-file-selector.png).
- **Regressão.** `scripts/test.py --screenshots logs/screenshots/export-mask --gpu-backend opengl` terminou com código 0. Após o ajuste visual dos rótulos do seletor, a validação do ZIP final repetiu a exportação pelo seletor, os testes de máscaras, Paint Mask e bake PBR em perfis novos.
- **Limites da validação.** O fluxo foi verificado em 512 e 1024 pixels. Resoluções maiores e outros sistemas operacionais não foram testados nesta entrega. A exportação usa as UVs de renderização dentro do tile 0–1 e avalia a malha isolada.

## 2026-12-12 · Etapa 14B · Imagens e máscaras em Fill Layers

- **Ambiente.** Blender 5.3.0 no Windows, com OpenGL na interface e perfis de teste isolados. A sessão aberta do usuário foi preservada.
- **Interface.** Clique em **Mask to Fill Layer** criou a camada acima da pilha. O menu de contexto abriu **Import Image** e o seletor carregou o PNG na camada indicada. O Base Color com Multiply, a imagem empacotada e a máscara Edge Wear foram recuperados ao reabrir o .blend após apagar o PNG de origem.
- **Integração.** A troca de imagem preservou intensidade, Blend Mode e máscara. Uma Fill Layer dentro de grupo recebeu Base Color mantendo Roughness, projeção Box e escala. A cópia de uma máscara de camada dentro de grupo entrou no topo global. A Paint Mask duplicada manteve os pixels em uma imagem própria, e o Height da nova camada aceitou Subtract.
- **Evidências.** [Antes](screenshots/fill-image-mask/01-before.png), [menu e botão](screenshots/fill-image-mask/02-context-menu.png) e [imagem com Multiply](screenshots/fill-image-mask/03-imported-image.png).
- **Regressão.** `scripts/test.py --screenshots logs/screenshots/fill-image-mask --gpu-backend opengl` terminou com código 0. O teste gráfico complementar também verificou Undo e Redo após Import Image.
- **Limites.** Teste visual concentrado em PNG, cubo e Windows. Sem validação de outros sistemas ou de todos os formatos aceitos pelo seletor.

## 2026-12-12 · Correção da etapa 14 · Relevo no bake PBR

- **Ambiente.** Blender 5.3.0 no Windows, extensão instalada pelo ZIP em perfis isolados. Cycles CPU no bake e Eevee e Cycles no render. Inspeção inicial somente leitura via MCP na cena do usuário.
- **Integração.** `verify_pbr_bake.py` terminou com `PBR_BAKE_OK`. Bake em PNG de 16 bits a 512 px de um Height ondulado em plano com UV. Os valores amostrados de Height coincidiram com a fonte dentro da tolerância de 0,015. O vermelho do Normal variou mais de 0,1. A importação pelo operador PBR preservou os pixels e deixou Height Strength em zero. Como Fill Layer, a importação preservou a camada original e manteve o Height empacotado e a força em zero ao reabrir o .blend. Os casos existentes de camada isolada, cobertura, EXR, malha com dois slots, restauração após falha e reabertura do .blend passaram.
- **Render.** Imagens de 32 × 32 da mesma cena antes e após reimportar. A diferença do canal vermelho foi zero no Cycles e de até 1/255 no Eevee. [Original no Cycles](screenshots/bake-relief/render-relief/CYCLES-original.png) · [Reimportado no Cycles](screenshots/bake-relief/render-relief/CYCLES-reimportado.png) · [Original no Eevee](screenshots/bake-relief/render-relief/BLENDER_EEVEE-original.png) · [Reimportado no Eevee](screenshots/bake-relief/render-relief/BLENDER_EEVEE-reimportado.png).
- **Interface.** O teste gráfico confirmou os controles PBR no Workspace e na barra N do Layout, ajustes nos dois sentidos e persistência após reabrir. O bake PBR em cubo exibiu o material gerado nos dois painéis, e o material empacotado persistiu após reabrir no Layout. [Workspace](screenshots/bake-relief/pbr-controls/04-workspace-mapping-strength.png) · [Barra N](screenshots/bake-relief/pbr-controls/05-sidebar-mapping-strength.png) · [Diálogo de bake](screenshots/bake-relief/workspace/08-pbr-bake-dialog.png) · [Bake nos dois painéis](screenshots/bake-relief/workspace/09-pbr-bake-sync.png).
- **Regressão.** `scripts/test.py --zip dist/texture_studio-0.28.1.zip --screenshots logs/screenshots/bake-relief --gpu-backend opengl` terminou com código 0. A integração final também passou com a reimportação como Fill Layer e a verificação das três imagens empacotadas após reabrir.
- **Limites.** Prova de fidelidade do relevo em cena separada. O material específico do usuário e a matriz de resoluções maiores e de outros sistemas operacionais ficaram fora da prova.


## 2026-12-12 · Etapa 14C · Bucket Fill persistente

- Blender 5.3.0, Windows, OpenGL. Perfis temporários, sem editar a cena aberta do usuário.
- `scripts/build.py` validou o manifesto e o ZIP da versão 0.28.2. Os testes instalaram o ZIP em perfis limpos.
- `verify_bucket.py` confirmou dois cliques Polygon com uma seleção, desativação pelo mesmo operador, cliques posteriores sem pintura, desfazer por clique, refazer e acesso pela barra N no Layout. [Antes](screenshots/bucket-persistent/bucket/01-before-fill.png) · [Dois preenchimentos e botão ativo](screenshots/bucket-persistent/bucket/03-polygon-filled.png).
- `verify_flood_fill.py` confirmou dois cliques no Editor de Imagem, atualização da imagem exibida, desativação por Esc, desfazer por clique, refazer, persistência ao reabrir e acesso no Layout. [Antes](screenshots/bucket-persistent/flood_fill/02-before-flood.png) · [Depois](screenshots/bucket-persistent/flood_fill/03-after-flood.png).
- A inspeção das capturas confirmou o alinhamento dos botões nos dois painéis e a indicação sincronizada de ferramenta ativa. Os cliques nas regiões foram simulados pela API do Blender. O diálogo e o botão foram acionados pelo operador nos contextos dos painéis.
- A atualização isolada da extensão de 0.28.1 para 0.28.2 preservou a imagem pintada ao reabrir o arquivo e permitiu novo preenchimento.
- Limite da validação desta etapa: execução gráfica no Windows com OpenGL. Vulkan e outras plataformas ficaram fora desta rodada.
- A suíte `scripts/test.py --gpu-backend opengl --screenshots logs/screenshots/bucket-persistent` terminou com código 0, incluindo regressões de instalação, renderização Eevee/Cycles e interface.


## 2026-12-12 · Etapa 14D · Ajuda contextual e Blend Modes

- Blender 5.3.0, Windows, OpenGL, perfis temporários. `scripts/build.py` validou o manifesto e o ZIP.
- `verify_layer_context.py` acionou o clique direito na barra N, abriu Blend Modes e aplicou Multiply à camada de baixo enquanto a camada de cima permanecia selecionada. Conferiu o modo no menu do inspetor e abriu o menu de contexto no Workspace Layout. [Submenu](screenshots/layer-context/04-blend-submenu.png) · [Inspetor após a alteração](screenshots/layer-context/07-inspector-context.png).
- A inspeção visual confirmou dicas em inglês na [linha de camada](screenshots/layer-context/02-layer-tooltip.png) e no [controle de opacidade](screenshots/layer-context/09-opacity-tooltip.png). O mesmo teste verificou as descrições dinâmicas de máscara, empacotamento de imagem e Wave.
- Passaram as verificações focadas de mesclagem, procedurais, filtros e decalques. A atualização isolada de 0.28.2 para 0.28.3 reabriu o material com a seleção preservada e alterou o modo da camada inativa pelo identificador.
- Suíte completa omitida conforme instrução do usuário nesta sessão. A auditoria gráfica foi por amostragem no Windows.

## 2026-12-12 · Etapa 14 · Diagnóstico de Base Color no Eevee

- Comparação visual na Suzanne aberta via MCP no Blender 5.3.0. Substituindo somente o Base Color pelo mapa de 4096 px existente ou pelo novo de 1024 px, o material escureceu em Material Preview. EXR também reproduziu o desvio. Com a camada mascarada por Edge Wear temporariamente desativada, original e bake ficaram visualmente próximos. Restituídos os links do shader e a visibilidade original.
- Bake Cycles de 1024 px, 16 samples, PNG de 16 bits. Comparação de emissão em câmera fixa, EXR de 256 px e RGB linear nos pixels opacos. Cycles com média original 0,117986, média do bake 0,118128 e erro absoluto médio 0,006339. Eevee com média original 0,332827, média do bake 0,117718 e erro absoluto médio 0,215799.
- Edge Wear usa Ambient Occlusion com Inside. O Eevee avalia o nó com a profundidade da tela. O bake UV avalia a geometria com Cycles. [Manual do Blender 5.3](https://docs.blender.org/manual/en/5.3/render/shader_nodes/input/ao.html).
- Validação focada na cena aberta. Suíte completa omitida por solicitação.

## 2026-12-12 · Etapa 14 · Prova de Edge Wear multivista

- Blender 5.3.0, cena aberta via MCP, Texture Studio 0.28.3. Prova na Suzanne sem mudanças no código do addon. Máscara Edge Wear de 1024 px com 27 capturas ortográficas no Eevee, incluindo a direção da vista do artista. Projeção com teste de visibilidade por profundidade e maior peso para superfícies de frente para a câmera. Das 722.575 amostras sob as ilhas UV, 662.019 tiveram observação direta (91,6%). O restante foi preenchido por vizinhança na superfície, com peso de orientação. Nenhum texel interno ficou vazio.
- Base Color gerado pelo bake PBR existente em Cycles, PNG de 16 bits, 2048 px, quatro samples. Para a comparação na viewport, somente o Base Color da terceira Suzanne usa esse mapa. A primeira tem o material original e a segunda usa Edge Wear fixo. Inspeção feita pela frente, traseira e em três quartos.
- Comparação de emissão em Eevee em seis vistas de 384 px, RGB linear nos pixels opacos. Erro absoluto médio entre a versão de máscara fixa e a versão com Base Color baked de 0,00025 a 0,00042. Entre o Edge Wear ao vivo e o fixo, de 0,03276 a 0,06642.
- Cópia separada suzanne-edge-wear-uv.blend gravada com as imagens empacotadas. Conferidos os nomes dos três objetos e das duas imagens no arquivo pelo leitor de bibliotecas do Blender. Suíte completa omitida por solicitação.

## 2026-12-12 · Etapa 14 · Comparação dos sete efeitos no Base Color

- Blender 5.3.0 na instância aberta via MCP. Cópia temporária da Suzanne com a mesma pilha, trocando apenas a fonte da máscara da camada preta. Edge Wear e Cavities com Coverage 0,9 e Distance 0,5. Demais efeitos com Coverage 0,35 e escala padrão.
- Cada efeito passou pelo bake PBR de Base Color em Cycles, 2048 px, oito samples, PNG de 16 bits. Original e mapa renderizados como emissão no Eevee, comparação RGB linear em pixels opacos de 384 px, frente e traseira em diagonal. Erro absoluto médio em cada vista:

| Efeito | Frente | Traseira diagonal |
| --- | ---: | ---: |
| Edge Wear | 0,18913 | 0,19016 |
| Cavities | 0,15052 | 0,08820 |
| Height | 0,00048 | 0,00019 |
| Dust | 0,00057 | 0,00050 |
| Dirt | 0,00193 | 0,00130 |
| Rust | 0,00276 | 0,00263 |
| Scratches | 0,00189 | 0,00169 |

- Edge Wear e Cavities escureceram nas duas vistas. Ambos usam Ambient Occlusion. Os cinco efeitos restantes tiveram erro médio abaixo de 0,003 nas duas vistas. Comparação focada na Suzanne isolada, sem teste de contatos entre objetos ou suíte completa. Materiais e cenas temporários removidos ao fim.

## 2026-12-12 · Etapa 14 · Fixação UV de Edge Wear e Cavities

- Blender 5.3.0 com a Suzanne aberta via MCP. Testado o operador em máscara de camada mesclada e em slot B de uma camada comum. Máscaras capturadas empacotadas e lidas novamente de um .blend temporário. Confirmados o espaço Non-Color, a retenção do Coverage e o comando Use Live Effect.
- Cavities foi capturado isoladamente e junto a um bloco em contato. O mapa mudou entre os casos (diferença absoluta média de 0,01363), preservou variação de cobertura e alimentou um bake PBR de Base Color de 1024 px empacotado. O teste usou cópias na instância aberta e preservou a malha e o material da Suzanne original.
- Conferida a presença e disposição dos controles na barra N do Layout e no inspetor do Texture Studio Lab. [Layout](screenshots/effect-uv-capture/01-layout.png) e [Workspace](screenshots/effect-uv-capture/02-workspace.png). Operação exercitada por bpy.ops em vez de clique. A suíte completa e a suíte gráfica de retorno foram omitidas por solicitação.
- Pacote 0.28.4 construído e validado pelo CLI de extensões do Blender 5.3.0. A execução dos operadores usou o código da branch carregado no Blender aberto. A instalação por interface do ZIP sobre a instalação do usuário não foi executada.

## 2026-12-12 · Etapa 14D · Dica de Fix Effect in UV

A função de descrição do operador registrado no Blender 5.3 retornou a nova ajuda em inglês para Fix Effect in UV, compartilhada pelos dois painéis. A ação Use Live Effect manteve sua descrição. A conferência foi pela API do Blender, sem captura de hover ou suíte completa. ZIP 0.28.5 construído e validado pelo CLI de extensões do Blender.

## 2026-12-12 — Etapa 14 · Pasta de saída no Bake PBR

Blender 5.3.0 em instância separada (--background --factory-startup --python-exit-code 1 --python-expr). O método do operador retornou CANCELLED com o aviso esperado ao receber a pasta vazia ou apenas espaços. Código de saída 0. Regressão dispensada pelo usuário. Interface e renderização fora da checagem pontual.

## 2026-12-12 — Etapa 14 · Verificação do pacote da correção de Bake

O Blender aberto carregava a cópia instalada sem a validação do commit 6c24239, e o último caminho do operador era vazio. A cena tinha alterações não salvas. O ZIP texture_studio-0.28.5-bake-fix.zip foi construído e validado pelo CLI do Blender. Em outra instância do Blender 5.3.0, o operador registrado a partir do ZIP rejeitou a propriedade omitida e a pasta com espaços em um cubo com material gerenciado. Código de saída 0. Regressão e teste visual não executados. SHA-256 1A11C1BF6D5050868FD4B11CF528007220C6876BEFEFC9B50A526898A4F1AE33.

## 2026-12-12 · Extensão da etapa 07 · Borracha em máscaras · 0.28.6

- Blender 5.3.0 Windows, build `02f0899d78e3`. `scripts/build.py --blender <Blender>` validou o manifesto e o ZIP. O pacote foi instalado em perfis temporários. O MCP confirmou execução Python e capacidade de captura, com cena ativa não salva. As pinceladas e capturas foram executadas por eventos simulados em instâncias separadas OpenGL.
- `verify_masks.py` passou com o ZIP final. Validou a imagem fonte e o recorte em A após inversão, o efeito Cavities como alvo em B, o recorte renderizado dos dois slots, a combinação, a duplicação, a aplicação, a reabertura e o render final com a extensão desativada (Cycles).
- `verify_paint_masks.py` passou com o ZIP final. Confirmou Paint Mask convencional, pinceladas sobre Noise em 3D e 2D, redução visível da cobertura na prévia, restauração parcial, troca de Workspace e preservação da imagem empacotada ao reabrir. [Antes](screenshots/mask-eraser/paint-masks/06-noise-before-eraser.png) · [Apagamento](screenshots/mask-eraser/paint-masks/07-noise-erased.png) · [Restauração 2D](screenshots/mask-eraser/paint-masks/08-noise-eraser-2d.png).
- `scripts/test.py --screenshots logs/screenshots/mask-eraser` passou pelos testes iniciais e parou em `verify_pbr_bake.py`, que chama o Bake PBR sem pasta de saída. A mesma falha ocorre no ZIP anterior `0.28.5-bake-fix`. O teste isolado `verify_workspace.py` passou pela atualização do Workspace, aplicação e restauração de máscara, undo/redo e sincronização entre inspetor e barra N. Também parou ao chamar o Bake PBR sem pasta de saída. As verificações posteriores desses fluxos não foram executadas. As pinceladas foram avaliadas em Noise. A validação do recorte por imagem e do alvo de efeito foi feita por integração.
- SHA-256 do ZIP final `F18C9CD0FF83688393CED5F6A92F5EE9456AD4A5556F005BB7D00E99D3947930`.

## 2026-12-12 · Extensão da etapa 02 · Estilização dos painéis · 0.28.7

- Blender 5.3.0 no Windows, OpenGL, perfil temporário. O MCP confirmou a versão, execução Python e captura disponível no Lab aberto. A cena do usuário tinha alterações não salvas. As interações e capturas usaram instâncias separadas.
- `scripts/build.py` validou fonte e ZIP. Os três testes de `test_lifecycle.py` passaram com as verificações de registro repetido, liberação da coleção, rollback e recarga.
- Comparação gráfica entre os ZIPs 0.28.6 e 0.28.7. Confirmados cinco ícones carregados, atalho de abertura clicado na barra N, inspetor, painéis abertos, retorno ao Layout e reabertura do material procedural. Inspeção das capturas confirmou alinhamento e legibilidade. [Barra N antes](screenshots/panel-styling/before-sidebar.png) · [Barra N depois](screenshots/panel-styling/after-sidebar.png) · [Inspetor antes](screenshots/panel-styling/before-sections.png) · [Inspetor depois](screenshots/panel-styling/after-sections.png).
- `scripts/test.py --screenshots logs/screenshots/panel-styling/suite` passou pelos testes iniciais e parou em `verify_pbr_bake.py`, que chama o Bake PBR sem pasta de saída. A falha já foi reproduzida com o ZIP 0.28.5 na entrega anterior. Os testes posteriores desse comando não foram executados.
- `verify_workspace_lab.py` passou em teste isolado no ZIP 0.28.7. Verificou cabeçalho, troca de Workspace, pintura 3D/2D, prévia e reabertura do Lab.
- SHA-256 do ZIP `C10FC5D1FF3AA5726A3BBF8B581D2F2E3DAC309265BB184D9ECEC6893ABE051B`.

## 2026-12-12 · Revisão da etapa 02 · Organização de Layers · 0.28.8

- Blender 5.3.0 no Windows, OpenGL. MCP confirmou Python, captura disponível e alterações não salvas na cena aberta. As comparações e interações foram feitas em instâncias com perfis temporários.
- Os ZIPs 0.28.7 e 0.28.8 foram instalados e comparados. O teste gráfico abriu o Lab pela barra N, adicionou camada no inspetor, removeu pela barra N e confirmou a máscara e a fonte procedural após retornar ao Layout e reabrir o arquivo. Conferidos o alinhamento da pilha, da opacidade e dos botões nos blocos. [Antes no Lab](screenshots/layers-layout/before-workspace.png) · [Depois no Lab](screenshots/layers-layout/after-workspace.png) · [Antes na barra N](screenshots/layers-layout/before-sidebar.png) · [Depois na barra N](screenshots/layers-layout/after-sidebar.png).
- `verify_workspace_lab.py` passou. `verify_paint_masks.py` passou após atualizar as coordenadas dos botões Black e White. Cobriu pinceladas 3D e 2D, restauração, troca de Workspace e reabertura.
- `scripts/test.py --screenshots logs/screenshots/layers-layout/suite` interrompeu em `verify_pbr_bake.py` ao receber uma chamada sem diretório de saída. `verify_workspace.py`, executado isoladamente, passou pelos cliques de Apply Mask, undo/redo, atualização entre inspetor e barra N, procedural e prévia. O roteiro isolado de Workspace foi concluído em uma cópia do teste com pasta temporária e prefixos distintos para os bakes de pilha e camada. Verificou também reabertura, Merge Layers, undo/redo e menu de contexto. Os mesmos ajustes de diretório, prefixo e coordenadas foram incorporados ao teste de Workspace.
- SHA-256 do ZIP `5B3F06C03B02F1D7FA9CAB733F3FBEC449A9670A5CDE08554B1AFD5C94AB5A34`.

## 2026-12-12 · Manual ilustrado do Texture Studio 0.28.8

O exercício Atlas 07 foi executado no Blender 5.3.0 Windows, OpenGL, com o ZIP 0.28.8 instalado em perfil temporário. A cena de teste gerou e reimportou Base Color, Roughness, Metallic e Normal. O .blend foi reaberto e a imagem de Base Color exportada foi conferida empacotada no Editor de Imagens. As capturas do exercício e as referências do repositório são identificadas no manual.

O PDF em português brasileiro tem 26 páginas A4 e 23 capítulos ilustrados. As páginas foram rasterizadas para revisão visual e os 25 destinos internos de navegação foram conferidos. PDF em português · PDF em inglês · [Cubo de exemplo](../output/pdf/cubo-atlas-07.blend).

## 2026-12-12 · Extensão da etapa 02 · Maggioni Texture Studio 0.29.0

- Blender 5.3.0 no Windows, OpenGL em perfis temporários. O ZIP passou na validação do manifesto e do pacote, no ciclo de vida de ativação e nos renders iniciais Eevee/Cycles.
- Atualização gráfica do cubo 0.28.8 para 0.29.0 confirmou migração do nome padrão do Lab, abertura do Workspace clássico, barra N, reaproveitamento de biblioteca com nome anterior, pintura e recorte empacotados. Um Workspace com nome personalizado foi salvo e reaberto com o mesmo nome. [Antes](screenshots/layers-layout/after-workspace.png) · [Lab atualizado](screenshots/maggioni-brand/01-lab-upgrade.png) · [Workspace e barra N](screenshots/maggioni-brand/02-workspace-sidebar.png).
- Os testes gráficos isolados de Lab e da coleção inicial passaram. Os dois nomes antigos dos Workspaces foram exercitados na reabertura. Os 13 presets de fábrica foram regravados com a identidade nova, e as miniaturas, filtro, arraste e aplicação pela barra N foram verificados. A suíte de máscaras passou em segundo plano.
- Recapturado o exercício Atlas 07 com o pacote 0.29.0. O cubo foi salvo e reaberto, e exportação e reimportação de Base Color, Roughness, Metallic e Normal foram exercitadas. Os dois PDFs de 26 páginas foram rasterizados e revisados, com 25 destinos internos cada. Capturas de referência históricas mantêm a interface da versão registrada.
- `scripts/test.py --screenshots logs/screenshots/maggioni-brand/suite` parou no teste preexistente `verify_pbr_bake.py` que invoca o Bake PBR sem pasta de saída. Os testes posteriores da suíte não foram executados nessa chamada. As instalações e gravações não usaram o perfil aberto do usuário.
- SHA-256 do ZIP `35FDA8F3522264A868BBE38D492D2A6C684E01F354B18737F4FD0F3C1555795C`.

## 2026-12-12 · Etapa 02 · ID da extensão

- Blender 5.3.0 no Windows. `scripts/build.py` validou o manifesto e o ZIP. `scripts/test.py` instalou o novo ID, verificou desativação, reativação e registro dos painéis e passou pelos testes de materiais em Eevee e Cycles. A suíte parou na falha preexistente de pasta de saída obrigatória em `verify_pbr_bake.py`. As verificações posteriores e a inspeção gráfica não foram executadas. Saída local em `dist/artifacts/maggioni-extension-id-tests.log`.
- Em dois perfis temporários, foi salvo um material gerenciado criado pelo ZIP com ID `texture_studio` e reaberto com o ZIP `maggioni_texture_studio`. O nome do material, as ligações e a disponibilidade do operador de restauração foram confirmados (`LEGACY_ID_BLEND_REOPEN_OK`).

## 2026-12-12 · 0.29.1 · Botão único do Workspace

- Blender 5.3.0 no Windows. `scripts/build.py` validou o manifesto e o ZIP. SHA-256: `6447CD2609843A9141533D2ECA1D64A20AEE5481DD5F4F91D3700CA6D44BDCC5`.
- Em perfil temporário, o Blender instalou e ativou o ZIP. A chamada ao desenho de Layers com UILayout simulado confirmou uma única chamada de operador com o rótulo Open Workspace e `experimental=True` (`SINGLE_LAB_LAUNCHER_OK`).
- `verify_workspace_lab.py`, executado via `run_blender` em OpenGL, confirmou a abertura do Lab, troca e reutilização de Workspace e reabertura do material e da imagem empacotada (`WORKSPACE_LAB_LAYOUT_PAINT_REUSE_REOPEN_OK`). [Capturas](screenshots/open-workspace-0.29.1/).
- O botão foi verificado pelo desenho do painel e o Lab foi aberto pelo operador no teste gráfico. O clique direto fica para a validação manual. A suíte completa, incluindo `scripts/test.py --screenshots`, ficou fora do escopo de testes breves solicitado.

## 2026-12-12 · Etapa 10 · Mover texto na Viewport 3D

- `scripts/build.py` validou e gerou o ZIP 0.30.0. SHA-256 `8B276574022AEDAE6871E6BDE92865B8700040CE64121F7A53493979885D84A6`.
- `verify_text.py` via `run_blender` instalou o ZIP final em perfil isolado no Windows com Blender 5.3.0 e OpenGL. Confirmou movimento em prévia sobre o cubo, posição sincronizada nos dois painéis, restauração da transformação por Esc, clique de confirmação, desfazer/refazer, troca para Layout e reabertura do material (`TEXT_MOVE_PREVIEW_CANCEL_CONFIRM_REOPEN_OK`). O operador foi iniciado com o contexto do inspetor e da barra N, e a viewport recebeu eventos de mouse e teclado simulados. [Capturas](screenshots/move-text/).
- `scripts/test.py --screenshots logs/screenshots/move-text-suite --gpu-backend opengl` passou pelo ciclo de instalação, PBR em EEVEE/Cycles, texto com fonte empacotada e bake de prova, e decalques sobre cubo e cilindro. Interrompido pela falha preexistente em `verify_pbr_bake.py:83` (pasta de saída ausente). Os cenários posteriores ficaram pendentes. Essa execução começou antes do ajuste do ícone, que foi verificado no ZIP final pelo teste gráfico de texto.
- O MCP confirmou Blender 5.3.0 na instância do usuário. A validação, a execução Python e as capturas foram feitas em instâncias de teste separadas, sem intervenção na cena aberta. O clique no próprio botão e o movimento de texto em outras geometrias ficam para o teste manual.

## 2026-12-12 · Etapa 10 · Atalhos para Text Layer

- `scripts/build.py` validou fonte e ZIP 0.31.0. SHA-256 `BE2C63F18E893A66E6AA03A1CC2606BE96955BF48FC20350C4154C4AFBAD9A79`.
- `verify_text.py` em Blender 5.3.0/OpenGL e perfil separado instalou o ZIP final e enviou G e R como eventos de teclado no Lab. Verificou movimento, giro no plano sem mudar o eixo normal ou transformar o objeto e confirmação por clique (`TEXT_VIEWPORT_G_AND_R_OK)). Passaram também a movimentação pelo inspetor, o cancelamento, desfazer/refazer do movimento, troca para Layout e a reabertura da posição. [Capturas](screenshots/text-shortcuts/).
- A suíte completa ficou fora do escopo por pedido do usuário. A verificação foi feita em uma cena de cubo com os atalhos padrão da instância de teste.

## 2026-12-12 · Etapas 09 e 10 · Transformação de texto e decal

- `scripts/build.py` validou e gerou o ZIP 0.32.0. SHA-256 `485D5F6DC82373933723FE9A3DB7B1CD2282A0547492CF6C13FD87F6F140B1E4`.
- `verify_text.py` e `verify_decals.py` passaram via `run_blender` em duas instâncias de teste com Blender 5.3.0, Windows e OpenGL. Foram simulados G, S e R em texto sobre um cubo e decal sobre um cilindro. Confirmados o tamanho do texto ao reabrir e a restauração da escala inicial do decal por Esc. A dica em inglês foi inspecionada no Lab e na barra N. [Capturas](screenshots/projection-shortcuts/).
- A suíte completa ficou fora do escopo conforme pedido.

## 2026-12-12 · Etapas 09 e 10 · Painel Transform recolhido

- `scripts/build.py` validou o ZIP 0.32.1. SHA-256 `90483FE0056E31E36A75852D1EB555252AFEAA3035B2F08E0367A3E77D9ABE4E`.
- `verify_text.py` e `verify_decals.py` passaram em perfis isolados no Blender 5.3.0 com OpenGL. As capturas mostram Transform fechado e a dica G/S/R visível em [texto no Lab](screenshots/collapsed-transform/text/03-workspace.png) e [decal na barra N](screenshots/collapsed-transform/decals/04-layout.png). Os três atalhos passaram em ambas as camadas.
- A suíte completa e o clique de expansão ficaram fora da validação breve.

## 2026-12-13 · Extensão da etapa 06 · Leather e Skin (0.33.0)

- Blender 5.3.0 no Windows, com perfis e cenas de teste separados. `scripts/build.py` validou o manifesto e o ZIP. `verify_procedurals.py` passou em background e em OpenGL. A integração confirmou saídas renderizadas distintas para Leather e Skin, combinação dos dois como padrões primário e secundário e preservação da escala e do tipo de Voronoi na projeção triplanar. O roteiro existente também cobriu relevo, cópia, reabertura e renderização da pilha com a extensão desativada.
- A execução gráfica da integração confirmou o clique em Relief e mostrou Leather e Skin na barra N com os controles esperados. As capturas em `logs/screenshots/leather-skin/procedural/` usam a mesma rampa de teste para comparar o grão e os poros.
- `scripts/test.py --screenshots logs/screenshots/leather-skin` passou pelos testes iniciais e parou na falha já registrada de `verify_pbr_bake.py`, que chama Bake PBR sem pasta de saída. As etapas seguintes desse comando, incluindo o teste de sincronização gráfica do Workspace, ficaram pendentes. O bake específico de couro e pele também ficou sem validação.
- O MCP confirmou Blender 5.3.0, Eevee na sessão aberta e execução Python. A API de captura existe nessa sessão e a simulação de eventos foi executada no Blender de teste iniciado com `--enable-event-simulate`.

## 2026-12-13 · Revisão da extensão da etapa 06 · Skin (0.33.1)

- Build e instalação do ZIP validados no Blender 5.3.0 no Windows. `verify_procedurals.py` passou em background e em OpenGL, com comparação renderizada dos padrões, combinação e projeção triplanar. A [captura revisada](screenshots/skin-revision/skin-relief.png) mostra o relevo com uma rampa de teste em tons próximos. A [captura de 0.33.0](screenshots/leather-skin/procedural/skin-relief.png) usa a rampa azul e laranja da rodada anterior.
- Teste isolado abriu um .blend salvo no Skin triplanar da 0.33.0, preservou o padrão e a escala antigos, aplicou o novo Skin por seleção explícita e verificou relevo, combinação, duplicação independente, reabertura e remoção do grupo sem órfãos.
- `verify_workspace.py` confirmou atualização de Skin do inspetor para a barra N e a troca de volta na direção inversa. O roteiro avançou pela troca para o Workspace convencional e parou na verificação da reativação do Workspace dedicado. A checagem de persistência do layout após essa etapa ficou pendente.
- `scripts/test.py --screenshots logs/screenshots/skin-revision/suite` parou na falha conhecida de `verify_pbr_bake.py`, que chama Bake PBR sem pasta de saída. As verificações posteriores da suíte e o bake específico do novo Skin ficaram pendentes.

## 2026-12-13 · Extensão da etapa 14 · Pilha de máscaras (0.34.0)

- Manifesto, build e instalação do ZIP validados no Blender 5.3.0 no Windows em perfis de teste. `verify_masks.py` confirmou três aplicações na mesma camada, preservação da opacidade, multiplicação no PNG exportado, duplicação independente, restauração, remoção e persistência no .blend.
- Também passaram as integrações focadas de mesclagem, biblioteca e importação PBR. Em provas isoladas, uma máscara aplicada na 0.33.1 aceitou uma Paint Mask na 0.34.0 e a máscara antiga pôde ser restaurada. Uma pilha de três máscaras também passou por preset e por Mask to Fill Layer.
- `verify_workspace.py` confirmou a sincronização do contador e a edição nos dois sentidos, incluindo Apply Mask, undo e redo. [Antes](screenshots/mask-stack/apply-mask-01-editable.png) e [três máscaras aplicadas](screenshots/mask-stack/mask-stack-three-applied.png). O teste avançou pela troca para o Workspace convencional e parou na checagem de reativação do Workspace dedicado, falha observada também na 0.33.1. As verificações posteriores desse roteiro ficaram pendentes.
- A suíte `scripts/test.py --screenshots logs/screenshots/mask-stack` passou pelas regressões de máscara e parou na falha conhecida de `verify_pbr_bake.py`, que chama Bake PBR sem pasta de saída. As etapas gráficas posteriores desse comando e o bake PBR dedicado de uma pilha de três máscaras ficaram pendentes. A exportação isolada da cobertura em PNG passou.

## 2026-12-13 · Extensão da etapa 09 · Path (0.35.0)

- `scripts/build.py` validou o ZIP e a instalação foi testada no Blender 5.3.0 no Windows, em perfis e cenas separados. `verify_paths.py` confirmou recorte e cor do traçado, contribuição de Roughness, escala, repetição, orientação, duplicação, bake de prova de Base Color, persistência dos pontos e imagem, e renderização no Cycles com a extensão desativada.
- No OpenGL, o teste gráfico clicou, arrastou, inseriu e removeu pontos, alternou reta/curva e cancelou uma edição. Editou pelo inspetor do Workspace e voltou ao Workspace convencional. A prova na esfera verificou o traçado repetido sobre a geometria curva. [Antes](screenshots/path/01-empty-path.png), [edição](screenshots/path/02-editing-path.png), [Workspace](screenshots/path/04-workspace-path.png) e [esfera](screenshots/path/05-path-on-sphere.png).
- A regressão isolada de Decal Layers passou. `scripts/test.py --screenshots logs/screenshots/path/suite` executou o teste de Path em background e parou na falha conhecida de `verify_pbr_bake.py`, que chama Bake PBR sem pasta de saída. O roteiro gráfico de Path foi rodado separadamente. O bake PBR de todos os canais de Path e a validação em outras plataformas não foram executados.

## 2026-12-13 · Revisão da extensão da etapa 09 · Path sólido (0.35.1)

- `scripts/build.py` validou o ZIP instalável. `verify_paths.py` testou em Blender 5.3.0 no Windows o preenchimento em cor sólida sem imagem, a projeção texturizada, Roughness, o bake de prova de Base Color e a persistência dos pontos.
- Na execução OpenGL, o roteiro validou o arraste de um ponto e Alt + arraste do traçado inteiro. Os pontos foram conferidos após Enter. A identidade e os dados do grupo original foram conferidos durante os cliques e arrastes. Esc descartou alterações sem tocar no traçado persistido. O inspetor do Workspace e a barra N foram exercitados. [Prévia](screenshots/path-solid/02-editing-path.png) e [traçado aplicado](screenshots/path-solid/03-confirmed-path.png).
- O teste de atualização abriu material com Path texturizado da 0.35.0 na 0.35.1 e confirmou imagem, repetição, pontos e chamada do operador anterior com caminho explícito. A prévia gráfica mostra o rascunho enquanto o material anterior permanece aplicado até Enter.
- A suíte com `scripts/test.py --screenshots logs/screenshots/path-solid/suite` passou pelo Path em background e parou na falha conhecida de Bake PBR sem pasta de saída. As etapas posteriores da suíte e o bake PBR de todos os canais do Path ficaram pendentes. Os testes gráficos de Path passaram separadamente com o ZIP final.

## 2026-12-13 · Extensão da etapa 09 · Formas prontas no Path (0.36.0)

- Blender 5.3.0 no Windows. `scripts/build.py` validou a pasta da extensão e o ZIP. `verify_paths.py` instalou o pacote em perfis temporários. Em background verificou projeção nativa, canais PBR, Path texturizado, bake e reabertura de um .blend.
- A execução gráfica isolada de `verify_paths.py` simulou cliques e arrastes. Passaram os quatro presets, fechamento e ajuste do vértice da emenda, preservação de espessura, cancelamento sem troca do shader e edição livre pela viewport e pelo Lab com retorno ao Workspace convencional. Em plano, a quantidade de segmentos do shader correspondeu ao número de arestas de cada preset. O teste gráfico também capturou um traçado livre sobre esfera. [Capturas](screenshots/path-presets-0.36.0/path).
- Inspeção visual da prévia e do material final na estrela. O menu Edit Path apareceu alinhado com os controles do Path na barra N. A seleção dos presets foi acionada pelo operador modal no teste, com entradas de mouse e teclado pela viewport.
- `scripts/test.py --screenshots` foi executado. A suíte geral interrompeu em `verify_pbr_bake.py` após o operador rejeitar um bake sem pasta de saída válida. A falha também ocorreu com o ZIP 0.35.1 em perfil novo, e os testes posteriores do orquestrador dependem de resolver essa falha. A regressão gráfica do Path foi executada separadamente.
- MCP confirmou Blender 5.3.0 e sessão ativa com alterações não salvas. A validação gráfica usou outra instância. Compatibilidade fora do Windows e atualização da instalação ativa não foram verificadas.

## 2026-12-13 · Revisão da extensão da etapa 09 · Transformação e histórico do Path (0.36.1)

- Blender 5.3.0 no Windows. `scripts/build.py` validou fonte e ZIP. A regressão focada em background verificou projeção, aparência PBR, imagem empacotada e persistência.
- A regressão gráfica em perfil isolado simulou G, S, cliques, Enter, Esc, Ctrl+Z e Ctrl+Shift+Z; comparou a posição dos pontos antes e depois de mover, desfazer escala, cancelar movimento e refazer. Validou a emenda fechada e preservação do material até aplicar, além da edição livre, presets, Lab e retorno ao Workspace convencional. Capturas [antes](screenshots/path-transform-0.36.1/07-star-confirmed.png) e [depois](screenshots/path-transform-0.36.1/08-star-scaled-with-s.png).
- Atualização em perfil isolado: instalou 0.36.0, salvou uma camada Path, reinstalou com o ZIP 0.36.1 e reabriu o .blend. A nova versão reconheceu o traçado, os pontos originais e o grupo nativo.
- `scripts/test.py --screenshots` passou pela regressão de Path em background e parou em `verify_pbr_bake.py` com «Choose an existing output folder». Trata-se da falha reproduzida anteriormente na 0.35.1. As verificações seguintes do orquestrador ficaram pendentes; o teste gráfico de Path foi executado diretamente. Outros sistemas operacionais e a instalação ativa do usuário ficaram fora da validação.

## 2026-12-13 · Revisão da extensão da etapa 09 · Criação e edição do Path (0.36.2)

- Blender 5.3.0 no Windows. `scripts/build.py` validou o ZIP; `verify_paths.py` instalou o pacote em perfil isolado e passou nos testes em background e na viewport.
- O teste gráfico clicou no ícone nativo e verificou a mudança de ortográfica para perspectiva com o editor modal ativo. Criou retângulo diretamente e verificou o contorno fechado. Conferiu as coordenadas e a ordem do traçado ao continuar por um ponto interno e pela primeira ponta. Shift + clique, atalhos G e S, histórico, Lab e retorno ao Workspace convencional passaram na regressão. O teste acionou as opções de Add Path pela API do operador. A inspeção das capturas conferiu o texto e o alinhamento das dicas na barra N. [Capturas](screenshots/path-create-0.36.2).
- `scripts/test.py --screenshots` voltou a parar em `verify_pbr_bake.py` com «Choose an existing output folder». Os testes gráficos do Path foram executados diretamente. A atualização da instalação ativa e outros sistemas operacionais não foram testados.

## 2026-12-13 · Revisão da extensão da etapa 09 · Extrude no Path (0.37.0)

- Windows e Blender 5.3.0. `scripts/build.py` validou e empacotou a extensão. `verify_paths.py` verificou em background a quantidade de segmentos, coordenadas UV independentes, persistência e duplicação de uma camada ramificada, além dos testes existentes de Path texturizado, Eevee, Cycles e material com a extensão desativada.
- Na instância gráfica isolada, o teste selecionou um ponto interno, cancelou uma extrusão com Esc, criou um ramo com E, prolongou o ramo por clique e desfez e refez as duas edições. Confirmou as coordenadas do traçado original e os índices compartilhados antes e depois de aplicar. Também rodou a regressão de desenho livre, formas, G, S, gizmo e troca de Workspace. Capturas [antes](screenshots/path-extrude-0.37.0/10-extrude-before.png), [prévia](screenshots/path-extrude-0.37.0/11-extrude-preview.png) e [aplicado](screenshots/path-extrude-0.37.0/12-extrude-confirmed.png).
- Atualização em perfil isolado da 0.36.2 para a 0.37.0: reabriu o .blend criado com a versão anterior e verificou pontos, leitura da topologia legada e integridade do grupo nativo. A instalação ativa do usuário e outros sistemas operacionais ficaram fora dessa validação.
- `scripts/test.py --screenshots` passou pelos testes de Path em background e voltou a parar em `verify_pbr_bake.py` com «Choose an existing output folder». A regressão gráfica do Path foi executada diretamente.

## 2026-12-13 · Revisão de desempenho da etapa 09 · 0.37.1

- Blender 5.3.0 no Windows. scripts/build.py validou fonte e ZIP. SHA-256 do ZIP final: 9FD6D2B5478D4D123059A9BE8D1AE608B34E74194800393FD916EC0DEAC8887F.
- Medição em Eevee, em background, no mesmo plano com dois Paths sólidos de 24 segmentos, exportando a comparação de imagem em EXR. Optimize Preview reduziu cada grupo principal da fita de 104 para 54 nós. Primeira renderização após adicionar Fill Layer: 2,595 s no grafo legado e 1,268 s no otimizado. Renderização após ajustar opacidade: 0,187 s e 0,094 s, respectivamente. A operação de adição levou 0,002 s nos dois casos. Diferença máxima dos canais do EXR: 0. A medição inclui o custo de renderização e não mede FPS da viewport.
- verify_paths.py passou em perfil isolado com o ZIP final. Cobriu projeção PBR texturizada, atualização de Path sólido legado pelo operador, igualdade da imagem, bake, duplicação, UV de ramificações, persistência e renderização com a extensão desativada. Um segundo teste instalou os ZIPs 0.37.0 e 0.37.1 em perfis separados, criou um .blend ramificado na 0.37.0, aplicou Optimize Preview na 0.37.1 e conferiu pontos, índices dos ramos, largura e integridade após salvar e reabrir.
- Regressão gráfica de verify_paths.py em perfil separado passou com prévia na esfera, edição em dois Workspaces, presets, histórico e extrusão. [Capturas da viewport e do Workspace](screenshots/path-performance-0.37.1/path). A conexão MCP confirmou Blender 5.3.0 e capacidades de execução e captura. Validação e capturas feitas em instância isolada, sem intervenção na sessão ativa.
- scripts/test.py --screenshots logs/screenshots/path-performance-0.37.1 passou pelo teste de Path em background e parou em verify_pbr_bake.py com «Choose an existing output folder», falha já registrada na 0.37.0. Os testes posteriores do orquestrador ficaram pendentes. A instalação ativa e outros sistemas operacionais ficaram fora da validação.

## 2026-12-13 · Revisão de cache da etapa 09 · 0.38.0

- Windows, Blender 5.3.0. scripts/build.py validou a fonte e o ZIP final. SHA-256: 7FB5E7BA35E3C7FC197A34E7A2755F07F715365644DC213FE4459E77DF207EB0.
- Comparação na mesma instância gráfica em Material Preview, com quatro Paths sólidos e quatro texturizados de 46 segmentos cada. Cada amostra mede três chamadas de redesenho e troca de buffer (wm.redraw_timer, DRAW_WIN_SWAP). Após adicionar Fill Layer, 492 ms ao vivo e 36 ms com cache. Após ajustar opacidade, 376 ms e 26 ms. Após remover Fill Layer, 498 ms e 25 ms. A criação inicial dos oito caches levou 4,496 s. A operação adicionando a camada levou 7 ms ao vivo e 4 ms no grupo cacheado, medida independentemente do redesenho.
- verify_paths.py passou em background com o ZIP final instalado. Verificou render em Eevee, largura reeditável, ramificação e imagem empacotada após reabrir, duplicação, e aparência em Cycles com a extensão desligada. A comparação complementar em sete posições de uma faixa de pixels do Path curvo texturizado em Eevee mostrou diferença máxima de 0,00171 por canal de cor em escala linear. É uma comparação amostral, com possíveis diferenças nas bordas em zoom alto. No teste de persistência do cache, as mesmas amostras foram iguais após reabrir.
- Em uma cena isolada complementar, atribuir o mesmo material a outro objeto ou remover o mapa UV fez a validação restaurar a projeção original e preservar os pontos.
- Regressão gráfica com o ZIP final em perfil isolado passou. Exercitou cache ativo na barra N e no Workspace, cancelamento sem substituir o cache, edição confirmada com reconstrução e preservação dos quatro pontos após invalidar a malha. Também verificou presets, controles modais e prévia na esfera. [Barra N](screenshots/path-cache-0.38.0/path/03-confirmed-path.png) e [Workspace](screenshots/path-cache-0.38.0/path/04-workspace-path.png).
- scripts/test.py --screenshots logs/screenshots/path-cache-0.38.0/suite executou as regressões de Path em background e parou em verify_pbr_bake.py com «Choose an existing output folder», falha preexistente. Os testes posteriores do orquestrador ficaram pendentes. A validação não usou a instalação ativa do usuário e não cobriu outros sistemas operacionais.

## 2026-12-13 · Revisão de cache automático de Paths da etapa 09 · 0.38.1

- Windows, Blender 5.3.0. scripts/build.py validou fonte e ZIP final. SHA-256: 98656C2C6762F83F83532DD8A4CB7763D176E4C55E2ED2B48F3A4005F548D835.
- verify_paths.py passou em background com o ZIP instalado. Confirmou o grafo oficial Smooth by Angle dos assets do Blender, igualdade da projeção de referência dentro da tolerância e reaproveitamento da mesma imagem ao alternar a visibilidade do modificador. Confirmou recusa com Subdivision Surface sem perder a preferência da camada. Use Live Path sobreviveu à duplicação e à reabertura do arquivo.
- verify_paths.py passou na instância gráfica isolada. Confirmou cache ao pressionar Enter, preservação da imagem ao cancelar, reconstrução ao editar no Workspace e projeção ao vivo após desativar e editar de novo. [Barra N](screenshots/path-cache-0.38.1/path/03-confirmed-path.png) e [Workspace](screenshots/path-cache-0.38.1/path/04-workspace-path.png). A sessão ativa do usuário e outros sistemas operacionais não foram usados.
- scripts/test.py --screenshots logs/screenshots/path-cache-0.38.1/suite passou pelas regressões de Path e parou em verify_pbr_bake.py com «Choose an existing output folder», falha preexistente. Os testes posteriores do orquestrador ficaram pendentes. A regressão gráfica do Path foi executada em separado.

## 2026-12-13 · Revisão do cache da pilha inferior da etapa 14 · 0.39.0

- Blender 5.3.0 no Windows. scripts/build.py validou a fonte e o ZIP final. SHA-256: 6CFFC2664FFF7C21E4A770E64F72AA1B2B0A8DB9EA72F3BB04C4042DC089DC3A.
- verify_stack_cache.py em background instalou o ZIP em perfil isolado e comparou amostras internas de Base Color, Roughness e Normal em Eevee, com tolerância de 0,025 por canal. Alterar a opacidade da camada ativa preservou a chave. Alterar Roughness abaixo da ativa invalidou a chave. Selecionar uma camada abaixo removeu a cobertura do cache para edição.
- O teste alterou a rugosidade inferior após criar o cache e confirmou que o render final leu o novo valor pelo grafo ao vivo. Também conferiu o retorno aos nós nativos ao salvar e reabrir, com todas as camadas originais preservadas. O worker usa Cycles para gravar as entradas PBR por emissão. O cache da pilha é exclusivo da prévia e dura a sessão.
- Regressão gráfica com o ZIP final em perfil isolado e malha visível em Material Preview. Comparação de três redesenhos após ajuste de opacidade da camada ativa, com quatro Paths e uma Fill Layer abaixo: 93,3 ms no modo ao vivo e 22,5 ms com cache. O teste confirmou a regeneração automática após editar a camada inferior e a reutilização ao voltar de Use Live Below. [Ao vivo](screenshots/stack-cache-0.39.0/stack/01-stack-live.png) e [Com cache](screenshots/stack-cache-0.39.0/stack/02-stack-cached.png).
- scripts/test.py --screenshots logs/screenshots/stack-cache-0.39.0/suite executou as regressões de Path e cache inferior em background. Parou em verify_pbr_bake.py com «Choose an existing output folder», falha preexistente, e deixou as verificações seguintes pendentes. A regressão gráfica de cache foi executada separadamente. A instalação ativa do usuário e outros sistemas operacionais ficaram fora da validação.

## 2026-12-13 · Correção de seleção e cache da etapa 14 · 0.39.1

- Blender 5.3.0 no Windows. scripts/build.py validou a fonte e o ZIP. SHA-256: 0BB84AFAE49A07D6A25E32AEEF402EFB8E319241240379B20EC58168D87D6024.
- A sessão ativa foi inspecionada em leitura. A Suzanne tinha Smooth by Angle, quatro Paths com cache e uma imagem gerada de Paint Layer com pixels editados ainda não empacotados. A versão 0.39.0 estava em Material Preview, com o cache inferior automático habilitado e bloqueado por esse buffer.
- Em cópia isolada dessa cena, com os pixels de pintura da sessão, a 0.39.1 ativou o cache inferior automaticamente para oito camadas e cinco canais dinâmicos. Ao adicionar uma Fill Layer pelo operador, ela ficou selecionada antes e depois de o cache reconstruir. O buffer original da cópia permaneceu editado e os quatro Paths continuaram cacheados. A cena ativa não foi alterada. A cópia descartável foi removida após o teste.
- verify_stack_cache.py passou em background comparando Base Color, Roughness e Normal com pintura não empacotada, preservando os pixels e o estado da imagem de origem. A regressão gráfica confirmou que adicionar Fill Layer com cache já ativo seleciona a camada criada. [Captura da prévia](screenshots/stack-cache-0.39.1/stack/02-stack-cached.png).
- verify_paths.py passou na instância gráfica isolada, com geração automática ao confirmar o Path, reconstrução ao editar no Workspace e respeito à opção Use Live Path. [Path cacheado no Workspace](screenshots/stack-cache-0.39.1/path/04-workspace-path.png).
- scripts/test.py --screenshots logs/screenshots/stack-cache-0.39.1/suite passou pelas regressões de Path e cache de pilha em background. A suíte parou em verify_pbr_bake.py com «Choose an existing output folder», falha preexistente. Os testes posteriores do orquestrador ficaram pendentes, e os testes gráficos focados foram concluídos separadamente.

## 2026-12-13 · Segunda correção de seleção da etapa 14 · 0.39.2

- Blender 5.3.0 no Windows. scripts/build.py validou fonte e ZIP final. SHA-256: AFFB361CD87C061E35FB1E104FE903ED8DA0224147C1A0657E41CA1964ED71A1.
- Em instância isolada, cliques reais no + do painel Layers e no botão Fill do cabeçalho do Lab criaram e selecionaram as Fill Layers imediatamente, com opções visíveis e linha destacada. A seleção permaneceu após reconstruir o cache inferior. [Antes](screenshots/layer-selection-0.39.2/lab/lab-before.png), [após usar + e reconstruir o cache](screenshots/layer-selection-0.39.2/lab/lab-after.png) e [após usar Fill](screenshots/layer-selection-0.39.2/lab/lab-header.png). A sessão ativa do usuário foi inspecionada e preservada.
- verify_stack_cache.py passou em background. A regressão remove um nó anterior à nova camada, confirma o deslocamento do índice e verifica que a mesma camada continua ativa. Verificou também seleção legada e troca para outra camada. verify_procedurals.py passou com atualização de arquivo criado pelo ZIP 0.6.2.
- A regressão gráfica da barra N confirmou seleção imediata ao adicionar Fill Layer com cache inferior ativo. Os testes dirigidos de cache permaneceram válidos. [Captura na barra N](screenshots/layer-selection-0.39.2/sidebar/02-stack-cached.png).
- scripts/test.py --screenshots logs/screenshots/layer-selection-0.39.2/suite passou por seleção, cache de pilha, Paths e atualização legada. Parou no verify_pbr_bake.py com «Choose an existing output folder», falha preexistente. As verificações posteriores do orquestrador ficaram pendentes. A validação cobriu Blender 5.3.0 no Windows e usou perfis separados da instalação ativa.
- verify_paths.py passou na instância gráfica isolada com o ZIP final, incluindo geração automática de cache, confirmação e cancelamento no editor, alternância de Workspace, presets, extrusão e prévia em malha curva.

## 2026-12-13 · Largura padrão de Path da etapa 09 · 0.39.3

- Blender 5.3.0 no Windows, ZIP instalado em perfil isolado. Os operadores Add Path e Add Textured Path criaram camadas com Width 0,02, e um valor existente de 0,1639 foi preservado. O cenário texturizado usou um objeto com escala diferente da inicial.
- scripts/build.py validou fonte e ZIP. SHA-256: 01AED682A4968C2B8FF33BE83826F137D95B6264FD0E755F9E2C98F53AEC9C71.
- A suíte completa e as capturas gráficas foram omitidas conforme o pedido de teste reduzido para a mudança de valor padrão.

## 2026-12-20 · Organização do repositório · 0.39.3 mantida

- Blender 5.3.0 no Windows, perfis isolados. `scripts/build.py` validou fonte e ZIP, SHA-256 `fb167c7ecd13471688312e6497c5d417c312d1f08940d563734edbdd1961301b`.
- Testes unitários e 24 scripts de integração em segundo plano passaram, executados individualmente. `verify_pbr_bake.py` passou com a pasta de saída informada no commit `0667068`. A versão anterior do teste falhava sem essa pasta.
- Testes gráficos omitidos: controles e código da extensão não mudaram. Detalhes em [organização do repositório](REPOSITORY_CLEANUP.md).
