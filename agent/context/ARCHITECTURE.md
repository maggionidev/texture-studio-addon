# Arquitetura proposta

## Mapa do código

O [propósito](PROJECT_VISION.md) orienta as interfaces e a composição nativa. A implementação fica em `addon/texture_studio/`. Os módulos atuais são arquivos Python nesse diretório. O quadro histórico “Divisão de responsabilidades” descreve a separação conceitual prevista.

| Fluxo | Módulos e dependências |
|---|---|
| Registro e interface | `__init__.py`, `ui.py`, `operators.py`, `workspace.py` e `assets/workspace.blend` |
| Material e composição | `materials.py`, `layers.py`, `blends.py`, `masks.py` e `merge.py` |
| Fontes e efeitos | `procedural.py`, `triplanar.py`, `decals.py`, `text.py`, `filters.py`, `effect_masks.py` |
| Pintura e preenchimento | `painting.py`, `bucket.py`, `bucket_tool.py` |
| Importação PBR | `pbr_files.py` faz inventário e detecção local. `pbr_import.py` controla seleção, empacotamento e destino. `pbr_maps.py` liga as imagens aos canais com nós nativos. [Guia](../../docs/PBR_IMPORT.md) |
| Biblioteca e bake de prova | `library.py`, `preset_drag.py`, `bake_proof.py`. [Fluxo de biblioteca](../../docs/LIBRARY.md) |

A pilha é persistida por material. Os operadores da interface editam os mesmos datablocks. Consulte [decisões](../../logs/DECISIONS.md) e [testes](../../logs/TEST_LOG.md) por etapa ou módulo.

O destino automático da importação PBR acrescenta uma Fill Layer ao material Maggioni Texture Studio ativo. A criação de outro material nesse slot exige o destino explícito **New Material**. O grupo de mapas importados usa entradas por instância para escala e força. A projeção alterna as coordenadas internas e a projeção das imagens. O mapa normal tangente mantém UV. A atualização explícita de uma camada anterior insere os controles neutros em uma cópia do grupo e preserva as imagens empacotadas, a camada e suas ligações.

## Fundação implementada

O manifesto em `addon/texture_studio/blender_manifest.toml` identifica a extensão. `__init__.py` controla o ciclo de registro e `ui.py` define os quatro painéis nativos em `VIEW_3D/UI`. As classes são removidas em ordem inversa. A recarga de desenvolvimento substitui as classes da interface e mantém o estado de ativação.

Os cabeçalhos do inspetor e da barra N usam a mesma coleção de ícones empacotados em `assets/section_icons/`. O ciclo de ativação libera as prévias na desativação, na recarga da interface e em caso de erro no registro inicial.

## Materiais da versão 0.2.0

`materials.py` cria um material e um grupo nativos por atribuição, com UUIDs persistentes e versão de esquema no material. `operators.py` integra criação e restauração ao Undo do Blender. A interface edita os valores dos sockets do grupo diretamente. O grupo alimenta a saída de material com um Principled BSDF, com Base Color multiplicado por AO e um nó Bump que combina Height com o Normal Map em espaço tangente.

A atribuição usa `MaterialSlot.link = 'OBJECT'` para preservar a referência na malha e o material de outras instâncias. O objeto guarda a atribuição anterior e uma referência ao material gerenciado, de modo que restaurar exige correspondência entre o material e o slot. Caso uma malha compartilhada esteja sem slots, o addon cria uma cópia local antes de adicionar o primeiro slot. A restauração mantém essa cópia para preservar edições posteriores na geometria.

Entradas ligadas externamente são sinalizadas na UI. Se a saída Surface for substituída ou deixar de usar o grupo identificado, os controles ficam indisponíveis e os nós existentes são preservados. As conexões são nativas e continuam renderizando com a extensão desativada.

Base Color e Emission usam valores de cor no espaço linear da cena. Normal é RGB codificado em espaço tangente OpenGL, enquanto Roughness, Metallic, Height, AO e Alpha usam valores escalares. Ao ligar imagens externas ao grupo, interprete mapas de dados como Non-Color e imagens de cor conforme seu perfil. [Normal Map no Blender 5.3](https://docs.blender.org/manual/en/latest/render/shader_nodes/displacement/normal_map.html) · [Materiais Eevee](https://docs.blender.org/manual/en/5.3/render/eevee/material_settings.html).

## Fill Layers da versão 0.3.0

`layers.py` insere a pilha entre os valores originais do material e as entradas do grupo PBR. Cada Fill Layer é uma instância de um grupo nativo com UUID persistente, ordem, nome e sockets para os valores. Cada canal recebe uma mistura linear cujo peso combina opacidade, visibilidade e seleção do canal. A cadeia avalia de baixo para cima na lista, usando cores lineares, escalares e normais ainda em RGB codificado, antes do Normal Map e do Bump.

Ajustes editam os sockets diretamente. Operações estruturais mantêm os nós de camadas existentes e alteram as ligações que precisam mudar. Ligações externas nos canais originais impedem inserir a pilha, e a extensão verifica as ligações gerenciadas antes de alterar a estrutura. Persistência e renderização usam os próprios datablocks do Blender. [UIList no Blender 5.3](https://docs.blender.org/api/5.3/bpy.types.UIList.html)

## Grupos e cópia da versão 0.4.0

Os nós Fill registram o UUID do grupo pai quando agrupados. Camadas com dados da 0.3.0 entram no nível principal. A mesma pilha nativa guarda a hierarquia em ordem de composição. Os membros são compostos sobre a entrada do grupo, e o nó do grupo mistura esse resultado com a entrada original uma vez por canal, conforme seu olho e sua opacidade.

A cópia usa novas instâncias de nós com UUIDs próprios e recria os vínculos de hierarquia. As instâncias reutilizam a definição nativa do grupo Fill e guardam seus valores nos respectivos sockets. A cópia acrescenta as instâncias ao topo e preserva os nós existentes no destino. Configurações do ramo ligadas manualmente a outros nós requerem uma avaliação de dependências e são sinalizadas antes de alterar o destino.

## Máscaras da versão 0.5.0

`masks.py` insere um grupo auxiliar ligado à opacidade da camada. O nó refere-se ao UUID da camada e multiplica a opacidade pela máscara combinada. Com duas fontes, cada fonte passa pela própria inversão. A saída combinada permanece no intervalo de preto a branco. A máscara afeta a contribuição do conjunto de canais já escolhido pela camada, incluindo valores escalares como Roughness. Ao adicionar uma máscara após Apply Mask, o grupo editável multiplica sua cobertura pela saída Mask da aplicação anterior. A opacidade da camada entra uma vez no grupo ativo. A prévia e o PNG usam a cobertura acumulada, enquanto cada aplicação mantém sua cópia editável para restauração.

Os nós de imagem usam UV e arquivos empacotados como Non-Color. O ruído usa coordenadas Generated. Duplicação e cópia criam grupos de máscara independentes e reutilizam somente a referência ao arquivo de imagem empacotado. A visualização isolada insere uma rota nativa de emissão em cinza que **Return to Material** remove.

Referências [Noise Texture](https://docs.blender.org/manual/en/5.3/render/shader_nodes/textures/noise.html) e [Image Texture](https://docs.blender.org/manual/en/5.3/render/shader_nodes/textures/image.html).

## Mesclagem por canal da versão 0.6.0

`blends.py` usa Mix Color do Blender para Base Color e Emission e Math/Clamp seguido de interpolação float para os canais escalares. O peso continua vindo da máscara, da opacidade, da visibilidade e da seleção de canal. As operações de cor preservam valores de alta intensidade. Operações escalares limitam o resultado intermediário ao intervalo do canal antes da interpolação.

O fluxo de normal decodifica RGB em vetores tangentes unitários, aplica interpolação normalizada ou **Reoriented Normal Mapping** (RNM) e recodifica antes do Normal Map nativo. O Bump recebe essa normal e a altura escalar composta. Um grupo estrutural mistura seu resultado com a base uma vez, usando a interpolação apropriada de cada tipo de dado.

A definição Fill padrão é compartilhada. A primeira escolha de um modo específico cria uma variante local. As alterações seguintes atuam no nó daquele canal. A cópia compartilha a variante até uma das instâncias editar um modo. Árvores antigas continuam funcionais e são atualizadas em cópia quando um modo é editado, após verificar a fiação nativa e preservar as ligações externas.

Referências [Mix Node do Blender 5.3](https://docs.blender.org/manual/en/5.3/modeling/geometry_nodes/utilities/math/mix.html) e [Blending in Detail](https://blog.selfshadow.com/publications/blending-in-detail/).

## Desempenho da prévia

Cada canal segue a própria sequência de camadas. Quando o canal está desativado, a ligação segue do último valor aplicável para a próxima entrada. A primeira mesclagem moderna de Normal continua convertendo a normal de entrada para uma direção válida. Um controle de canal com entrada ligada mantém a camada no percurso. Os grupos compõem seus filhos sobre o valor de entrada e aplicam o resultado com a máscara e opacidade do grupo. A interface atualiza as ligações gerenciadas quando o usuário alterna a caixa do canal. Em pilhas anteriores à 0.6.2, **Optimize Preview** ativa o novo roteamento para o material selecionado.

Os controles **Off** das máscaras ficam nos sockets de cada instância. O tipo conectado vem da origem do sinal. A troca Off/On da mesma fonte altera o valor do socket sem editar a topologia interna da máscara.

Valores nativos de shader controlam a participação de cada fonte. Uma fonte desligada mantém a ligação anterior e pode ser reativada com a mesma topologia. A rota da máscara isolada permanece instalada após o primeiro uso, e um valor alterna a saída entre a prévia e o material composto. Trocar o tipo de fonte ou criar uma camada altera o grafo usado pelo Eevee.

Novas árvores montam o ramo RNM ao selecionar Detail. Em árvores da 0.6.0 com a fiação original, **Optimize Preview** liga diretamente o ramo apropriado da normal e estabiliza as rotas de máscara. Grupos usados por outros materiais recebem cópia quando o material selecionado muda de definição.

Referência [Shader Value no código do Blender](https://projects.blender.org/blender/blender/src/branch/main/source/blender/nodes/shader/nodes/node_shader_value.cc).

## Divisão de responsabilidades

| Caminho em `addon/texture_studio/` | Responsabilidade prevista |
| --- | --- |
| `core/`, `properties/`, `utils/` | Modelo de dados, ciclo de vida, versionamento e utilitários de bpy |
| `ui.py`, `operators.py` | Controles compartilhados entre Workspace e barra N. Operadores validam o contexto e delegam a edição |
| `workspace.py`, `assets/workspace.blend` | Abertura e reutilização do layout nativo do Maggioni Texture Studio |
| `materials/`, `layers/`, `masks/`, `procedural/` | Integração com material, composição de canais, máscaras e fontes procedurais |
| `painting/`, `tools/`, `decals/`, `text/` | Imagens editáveis, ferramentas de pintura e fontes projetadas |
| `library/`, `assets/`, `baking/` | Presets e recursos locais, consolidação e saída de mapas |

As etapas criam os módulos à medida que suas funcionalidades entram no escopo.

## Persistência e edição

- Persistir a pilha vinculada ao material no `.blend`, com versão de esquema e identificadores estáveis para camadas e grupos. Usar referências aos datablocks do Blender e definir migrações quando o esquema mudar.
- Registrar classes e propriedades de forma reversível, e conectar undo/redo às operações de edição compatíveis. Manter imagens pintadas salvas ou empacotadas com o projeto.
- Compor os canais com grupos de nós nativos e alimentar o Principled BSDF. Alterações de valores atualizam o grupo existente. Mudanças estruturais da pilha ficam restritas às conexões gerenciadas pelo Maggioni Texture Studio.
- Preservar nós, conexões externas e materiais existentes. Operações que encontrem conflito com edição manual devem informar o usuário antes de substituir conexões. O material deve continuar renderizável com o addon desativado sempre que os recursos nativos permitirem.

## Canais e saída

Compor cores no espaço de trabalho linear, interpretando imagens de cor conforme seu perfil. Tratar mapas escalares, normal e altura como dados. Converter normal por um nó Normal Map e altura por Bump ou deslocamento conforme o destino. Usar UVs para mapas de superfície e documentar limites de cada fonte projetada. Validar o resultado dos mapas consolidados contra a composição original.

Referências Blender: [Principled BSDF](https://docs.blender.org/manual/nb/latest/render/shader_nodes/shader/principled.html), [gerenciamento de cor](https://docs.blender.org/manual/en/4.5/render/color_management.html) e [nós suportados no Eevee](https://docs.blender.org/manual/en/5.3/render/eevee/limitations/nodes_support.html).

## Fontes procedurais da Fill Layer

`procedural.py` usa um grupo nativo por camada, identificado na pilha pelo UUID da Fill Layer. A fonte liga a saída da Color Ramp a Base Color e, quando habilitada, liga o sinal escalar a Height. Os valores ficam nos nós e persistem no `.blend`. Ajustar escala, rampa, intensidade ou relevo altera os sockets existentes. Trocar o padrão substitui apenas o nó do padrão, e trocar a projeção altera a entrada do Mapping. A duplicação da camada copia o grupo de forma independente. Skin encapsula os sulcos e a microtextura em um grupo nativo. O avaliador triplanar usa esse grupo como textura e a duplicação preserva a independência dos controles.

O segundo padrão opcional combina os fatores em um Mix escalar com um nó Math para as operações aritméticas. O resultado segue pela rota original de contraste e intensidade antes de se dividir entre Color Ramp e Height. Adicionar e remover o segundo padrão preserva as configurações e o identificador existentes. Ajustar Amount escreve no socket do Mix sem reconstruir a rede. [Mix escalar](https://docs.blender.org/manual/sr/5.3/render/shader_nodes/utilities/math/mix.html) · [Nó Math](https://docs.blender.org/manual/en/5.3/render/shader_nodes/utilities/math/math.html)

No modo triplanar, `triplanar.py` amostra cada padrão em três instâncias de um único grupo nativo. Os parâmetros do padrão são compartilhados pelos três eixos. A normal geométrica é convertida para o espaço do objeto e fornece os pesos normalizados. Trocar a projeção reaproveita os parâmetros e mantém a saída da Fill Layer e suas ligações na pilha. Duplicar a camada copia os grupos dos padrões.

**Import Image** reutiliza o grupo de mapas importados para alimentar somente Base Color na Fill Layer selecionada. A troca preserva os outros mapas, a projeção, a intensidade e os misturadores da camada. **Mask to Fill Layer** cria uma Fill Layer no topo e usa uma cópia editável do grupo de máscara como cobertura. As imagens de Paint Mask são duplicadas.

A exportação de máscara reutiliza a cena temporária do bake PBR. A cópia da pilha encaminha a saída **Mask** da camada ativa à emissão. O PNG em escala de cinza guarda a combinação e as inversões antes da opacidade da camada. Efeitos que dependem de contato com outros objetos são avaliados somente na malha isolada do bake.

`effect_capture.py` projeta o Edge Wear ou Cavities de vistas do Eevee para as UVs avaliadas da malha. A captura usa profundidade e normal para combinar as vistas, gera uma imagem Non-Color empacotada e descarta a cena temporária. `masks.py` conecta a imagem no lugar da saída do efeito em uma cópia do seu grupo e mantém a fonte original para restauração. A viewport e o bake PBR leem o mesmo grafo.

`bake_pbr.py` consolida os canais em Cycles numa cena temporária com a malha avaliada e uma cópia do material. Quando a origem é uma camada, cópias da pilha e do grupo da camada expõem os valores dos misturadores e a cobertura. O bake por emissão captura os canais sem iluminação e preserva a normal tangente codificada da camada isolada. Para o Normal da pilha composta, o passe tangente do Cycles inclui o Bump do material. O material independente usa imagens empacotadas e desativa o Bump quando o Normal já contém o relevo. A importação PBR identifica o par pelo prefixo e sufixos dos arquivos e inicializa a força do Height em zero, preservando a imagem e seu controle.

`bake_proof.py` extrai a entrada Base Color composta para uma saída temporária de emissão. O Cycles renderiza a imagem a partir de uma cópia avaliada da malha e de uma cópia do material em uma cena temporária. A imagem empacotada fica acessível pelo material original. A seleção, a cena e as ligações originais são preservadas.

## Workspace

A extensão oferece um segundo Workspace, **Maggioni Texture Studio Lab**, importado de `assets/workspace_lab.blend` e identificado por um marcador próprio. Ele usa a Viewport 3D, o Editor de Imagem, o Asset Browser e o mesmo inspetor, com comandos no cabeçalho 3D. O Workspace clássico continua usando o seu próprio arquivo e marcador. A troca de layout reutiliza a cena, o material, os operadores de pintura e a seleção de camada. A prévia de Base Color reutiliza o bake da pilha em 512 px, entrega somente a imagem empacotada ao Editor de Imagem e permite retornar à pintura com os operadores existentes.

`workspace.py` ativa um layout existente pelo marcador persistente ou importa `assets/workspace.blend` na primeira abertura. O arquivo de layout contém um Workspace e sua tela, sem objetos, cenas ou materiais. `ui.py` compartilha o código de Layers e Procedural entre a barra N e o inspetor. O inspetor usa o contexto **Active Tool** do editor Properties, que hospeda painéis nativos da região Tool da Viewport. Seleção de camada, controles e grafo continuam no material.

A biblioteca guarda cada preset como um asset em um arquivo Blender local. A coleção inicial fica em `addon/texture_studio/factory_presets/` e é sincronizada em uma subpasta própria da biblioteca para aparecer no mesmo Asset Browser. O script `scripts/build_factory_presets.py` gera os arquivos e miniaturas em um perfil gráfico isolado. Os presets de material mantêm a estrutura usada pelas versões anteriores. Camadas e máscaras usam subpastas por tipo. Categorias ficam nos metadados e nas tags de pesquisa. A aplicação copia as configurações para a pilha de destino e a importação valida o tipo e os recursos antes de gravar uma entrada local.

O Workspace evolui junto com o addon. O inspetor recebe os controles de material, camada e máscara. As ferramentas de pintura entram na viewport nativa e a biblioteca visual usa a área inferior. A barra N oferece os pontos de acesso correspondentes nos Workspaces convencionais.

Seleção, parâmetros e resultados ficam nos dados do material ou da cena, conforme o recurso. O layout do Workspace guarda somente a organização da interface. Atualizações disponibilizam os novos controles também nos Workspaces já salvos, preservando a disposição dos editores. Cada entrega com mudança de interface verifica os dois pontos de acesso usando o mesmo material, incluindo a atualização dos controles enquanto as duas interfaces estiverem abertas.

## Pintura de Base Color

`painting.py` cria uma variante do grupo de Fill Layer com uma imagem sRGB e UV explícito. O alfa da imagem multiplica o peso existente da composição de Base Color. Opacidade e máscaras existentes continuam no mesmo fluxo. A cópia da camada usa uma imagem própria.

A seleção compartilhada aponta o Texture Paint nativo para a imagem da camada. O alvo também é definido nos grupos de nós ativos para persistir depois de atualizações do material. O manipulador `save_pre` empacota as imagens da extensão ao salvar o `.blend`.

## Máscaras pintáveis

A borracha de máscaras de imagem e procedurais usa uma imagem UV empacotada por slot. O alfa multiplica a cobertura após a inversão e antes da combinação A/B. **Eraser** reduz o alfa e **Restore** o repõe. Cópias de máscara duplicam a imagem editável.

`masks.py` mantém uma imagem de pintura independente das fontes de ruído e de imagem importada em cada slot. A luminância da imagem **Non-Color** vezes seu alfa passa pela inversão, combinação A/B e opacidade existentes. `painting.py` usa os mesmos alvos nativos e o mesmo empacotamento das Paint Layers. O caminho de nós ativos aponta para a imagem do slot selecionado.

## Paint Layers por canal

A imagem da camada registra seu canal. Arquivos com Paint Layers de Base Color de versões anteriores usam Base Color como padrão. A composição reaproveita os misturadores de Fill Layer e multiplica o peso do canal pelo alfa da imagem. Cor e emissão usam sRGB. Canais escalares e Normal usam Non-Color. Os escalares usam luminância e a intensidade de emissão multiplica a luminância pelo valor de branco informado. As normais entram no decodificador tangente antes da mesclagem.

## Balde Seletivo na viewport

`bucket.py` percorre componentes da malha por vértices e ilhas por arestas com UVs coincidentes. O raster usa triângulos do Blender, amostragem no centro dos pixels e regra semiaberta nas arestas. A margem cresce apenas em texels desocupados. `bucket_tool.py` resolve o raio da viewport e chama a mesma operação do inspetor e da barra N. A edição troca o datablock empacotado da imagem para integrar o histórico nativo de Object Mode.

## Flood Fill 2D por tolerância

O balde converte a posição do cursor no Editor de Imagens para o texel da imagem. O Flood Fill visita sequências horizontais de pixels com quatro vizinhos e compara o alfa e os componentes RGB ponderados pelo alfa em relação ao ponto clicado. Essa ponderação evita barreiras de cor invisíveis em texels totalmente transparentes. O operador compartilha a escrita e o empacotamento dos modos geométricos. Os callbacks de desfazer e refazer reencontram o alvo apresentado no editor pelo material, camada e slot.
## Path Layers

`path_tool.py` usa o BVH da malha avaliada para receber os pontos e reprojetar as amostras na superfície. O operador modal edita pontos e desenha a largura do traçado com um lote GPU sobre a superfície. Ao confirmar, copia o grupo e atualiza a projeção nativa uma vez. Cancelar descarta os pontos e a prévia. `paths.py` guarda os pontos em coordenadas locais e gera um grupo de shader nativo. Os segmentos associam a coordenada da textura à distância acumulada e à posição lateral. A cobertura combina largura, proximidade e orientação da superfície, e alimenta os mesmos controles PBR e de máscara usados pelas outras camadas. A imagem fica empacotada no arquivo.

Os presets são contornos em coordenadas da viewport. O operador reprojeta seus pontos na malha e os edita durante a sessão modal. O formato de persistência continua sendo a sequência de pontos locais, com o primeiro ponto repetido no final para fechar a forma.

O modo de edição mantém um histórico de pontos em memória. Um arraste, uma colocação de forma ou uma transformação confirmada ocupa uma entrada. G e S reprojetam a posição dos pontos em relação à viewport; o material recebe a edição ao confirmar a sessão.

A criação oferece o mesmo seletor de formas da edição. A posição de inserção usa o índice selecionado e continua a primeira ponta de um traçado aberto pelo início. O modo modal encaminha os cliques do gizmo de navegação ao Blender.

As ramificações guardam listas ordenadas de índices em uma tabela de pontos da camada. Um índice compartilhado conecta os ramos à junção. Cada trecho é amostrado separadamente e tem distância UV própria. Camadas antigas sem topologia explícita são lidas como um traçado único.

Paths sólidos calculam a união da cobertura dos segmentos com uma árvore balanceada de máximos. Paths texturizados usam a distância para selecionar a UV do segmento. **Optimize Preview** pode reconstruir a cobertura de um Path sólido legado a partir dos segmentos existentes. A troca preserva as conexões e os parâmetros da instância da camada.

path_cache.py rasteriza a projeção no UV de renderização de uma malha estática com material exclusivo. A imagem float Non-Color guarda U e V nos canais vermelho e verde e a cobertura no azul. A textura artística, seus ajustes e os canais PBR continuam no grafo da camada. A projeção analítica fica guardada no grupo nativo para recuperar o material ao sair do cache ou quando mudarem a malha, as UVs ou o uso do material. O editor modal gera ou atualiza a projeção ao confirmar o traçado, salvo preferência persistente da camada pela projeção ao vivo. A largura de um Path cacheado recompõe sua imagem ao aplicar. São aceitos grupos de Geometry Nodes com operação de sombreamento e nós auxiliares permitidos, sem operações que modifiquem a superfície ou as UVs.

## Decal Layers

O grupo em decals.py adapta o misturador da Fill Layer. Em coordenadas locais da malha, desloca e gira a projeção antes de amostrar a imagem. O alfa multiplica a opacidade, a cobertura por profundidade e a orientação da normal geométrica. Os parâmetros vivem no nó de camada, portanto duplicatas podem compartilhar a imagem e ter transformações independentes. A imagem é empacotada ao importar. O material usa nós nativos e dispensa objetos de projeção.

## Camadas de texto projetado

`text.py` converte uma curva Text temporária em triângulos sem vinculá-la à cena. Rasteriza a cobertura com NumPy do Blender e empacota os pixels em uma imagem RGBA. Conteúdo, alinhamento e espaçamento acompanham a imagem. Uma fonte importada fica em um datablock Text interno referenciado pela imagem. A regeneração usa um arquivo temporário da fonte e remove os datablocks temporários da geometria.

A camada reutiliza a projeção de `decals.py`. O alfa dos glifos controla a mistura de canais, enquanto Base Color usa o valor da camada. Height usa a silhueta para alimentar o Bump do material. A edição troca a imagem e atualiza a proporção da projeção. Se o grupo é compartilhado, a edição cria uma cópia do grupo e conserva os sockets, canais, máscaras, posição e ID da camada original.

Text Layers e Decal Layers compartilham o operador modal de transformação em Object Mode. G usa o raio da viewport sobre a malha ativa, S ajusta o tamanho uniforme da projeção e R gira em torno do eixo Z local da projeção. As operações atualizam os sockets existentes da camada e o cancelamento restaura os valores iniciais.

## Cache da pilha inferior

stack_cache.py identifica a faixa abaixo da camada ativa na raiz da pilha e captura os sockets que entram nela. Um processo isolado do Blender usa Cycles e emissão para amostrar os valores PBR em imagens UV Non-Color. Altura e normal tangente são mantidas como canais separados. Os canais constantes mantêm seus valores sem uma textura. O cache troca apenas as conexões de prévia da faixa inferior durante o Material Preview e conserva as camadas originais. A chave inclui as entradas da faixa inferior, a geometria, o UV e as dependências das imagens. A edição de uma camada acima do ponto de corte não altera a chave. A sessão guarda até três resultados recentes em memória e restaura a pilha nativa ao salvar, renderizar, fazer bake, desfazer ou sair da prévia. A retirada do nó temporário mantém a camada selecionada pela referência do nó. Imagens estáticas editadas entram no bake por cópias empacotadas dos buffers atuais, sem alterações nos dados originais.

## Camadas de filtro

`filters.py` recebe o canal já composto pelo socket Under correspondente, passa-o pelos nós nativos do filtro e liga o resultado ao misturador da Fill Layer. Os demais canais seguem pelo roteamento já existente. O misturador usa os mesmos sinais de visibilidade, opacidade e máscara das demais camadas. Os parâmetros numéricos vivem nos sockets de cada instância. Na duplicação e na cópia entre materiais, a Color Ramp recebe um grupo próprio para que seus pontos possam ser editados independentemente.
