# Validação

As capturas históricas em `logs/screenshots/` são locais e não acompanham novos clones. Para novas execuções, use `--gpu-backend opengl --screenshots dist/artifacts/<funcionalidade>`. Os links históricos são mantidos como referência.

## Etapa 05B de mesclagem, normal e bump

1. [Instale ou atualize para a 0.6.2](INSTALLATION.md). Sobre uma base metálica, crie uma camada de ferrugem com Base Color e Roughness ativos. Adicione máscara.
2. Em **Blend Modes**, alterne **Base Color** entre **Normal**, **Multiply** e **Overlay**. Em **Roughness**, teste **Add**. Reduza a opacidade da camada e confira que as áreas escuras da máscara continuam protegidas.
3. Ative **Normal** e escolha um RGB tangente não neutro. Compare os modos **Normal** e **Detail (RNM)** sobre uma base inclinada. Ative **Height** com valor positivo e use uma máscara com variação espacial. Espere mudanças no relevo em Material Preview.
4. Duplique a camada e altere um modo na cópia. Confira a independência da original. Salve e reabra para verificar os valores, modos e máscara.
5. Em um material criado antes da 0.6.2, abra **Layers > Optimize Preview**. Confira a aparência, a ordem e os canais. Em **Material Preview**, crie uma Fill Layer com cor distinta, adicione uma máscara Noise a ela e alterne a fonte entre **Off** e **Noise**. Anote quanto demora para o objeto mostrar a mudança de cor ou da cobertura.

## Etapa 05A de máscaras

1. [Instale ou atualize para 0.5.0](INSTALLATION.md). Crie um material metálico em uma malha com UVs e uma Fill Layer acima, com cor de ferrugem e Roughness mais alta.
2. Em **Masks > Add Mask**, ajuste a escala do ruído em **A**. Espere ver áreas de metal e ferrugem. Use **Load Image** em **B** para testar uma imagem com áreas pretas e brancas e compare **Multiply** e **Add**.
3. Clique em **Preview Mask**, inverta uma fonte e confira a troca entre áreas claras e escuras. Volte com **Return to Material** e ajuste **Opacity**. O metal de base deve permanecer nas áreas escuras.
4. Salve e reabra o `.blend`. Confirme que o ruído, a imagem empacotada e o resultado da máscara persistem.

## Etapa 04B de grupos e cópia

1. [Instale ou atualize para a versão 0.4.0](INSTALLATION.md). Crie materiais gerenciados em um cubo e uma esfera.
2. Na esfera, crie um grupo e adicione duas Fill Layers dentro dele. Ajuste cores distintas, opacidade e visibilidade do grupo. Espere uma transição entre o resultado do grupo e o material abaixo dele.
3. Mova uma camada para **Top Level** e de volta. Duplique e remova o grupo duplicado. Espere encontrar as camadas duplicadas no nível principal, na ordem anterior.
4. Selecione o grupo original e use **Copy to Material** para copiá-lo para o cubo. Edite a cor de um membro no cubo, salve e reabra. Espere a hierarquia preservada e a cor da esfera independente da cópia.

## Etapa 04A de Fill Layers

1. [Instale o ZIP 0.3.0](INSTALLATION.md), crie um material em um cubo ou esfera e use **Material Preview**.
2. Em **Layers**, crie **Azul** com Base Color, **Fosco** com apenas Roughness e **Laranja** com Base Color e opacidade parcial. Espere cor misturada com o acabamento fosco.
3. Mova Azul acima de Laranja. Espere azul pleno sem alterar Roughness. Oculte Azul, duplique Laranja e desfaça a duplicação. Confira a cor e a contagem de linhas em cada passo.
4. Renomeie uma camada, salve, feche e reabra o `.blend`. Espere os mesmos nomes, ordem e parâmetros. A geometria e o material de origem devem continuar disponíveis.

## Etapa 03 de materiais PBR

1. [Instale ou atualize para o ZIP 0.2.0](INSTALLATION.md) e abra uma cena de teste com um cubo que já tenha material e uma esfera com UVs. Ative **Material Preview**.
2. Em cada objeto, use **N > Maggioni Texture Studio > Layers > Create PBR Material**. Espere ver os controles PBR e **Restore Previous Material**. Atribua cores diferentes e varie Roughness, Metallic, AO, Emission e Alpha para observar reflexo, escurecimento, emissão e transparência.
3. Salve a cena e reabra o `.blend`. Espere as mesmas atribuições e valores. Para inspecionar o resultado, o Shader Editor mostra um grupo Maggioni Texture Studio conectado a **Material Output**. Dentro do grupo estão o Principled, o Normal Map e o Bump.
4. No cubo, use **Restore Previous Material**. Espere recuperar o material que estava no slot ativo. Repita em duas peças com a mesma malha e confirme a independência da atribuição.

## Etapa 02 de fundação

1. [Instale a versão 0.1.0](INSTALLATION.md) e abra uma cena descartável. Espere ver **Maggioni Texture Studio** ativado na lista de complementos.
2. Na Viewport 3D, pressione **N** e selecione **Maggioni Texture Studio**. Espere quatro painéis nesta ordem, **Layers**, **Procedural**, **Library** e **Bake**. Expanda e recolha cada cabeçalho para conferir os estados informativos.
3. Em **Preferences > Add-ons**, desative o complemento. Espere a aba desaparecer. Reative-o e espere a aba reaparecer com as mesmas seções.
4. Repita em uma cena com malhas e materiais, ou use a cena criada pelos [scripts de teste](DEVELOPMENT.md). Espere que a ativação e a recarga preservem objetos, vínculos de materiais e UVs.

## Etapa 01 de preparação

### Revisão manual

1. Na raiz, confira `addon/texture_studio/`, `scripts/`, `tests/unit/`, `tests/integration/`, `tests/scenes/`, `dist/`, `docs/` e `logs/`. Espere encontrar a estrutura e os documentos da preparação. A instalação faz parte de uma entrega posterior.
2. Rode `git status --short --branch` e `git log --oneline -3`. Espere encontrar a branch `main` limpa e o commit local da preparação identificado na entrega. Se o Git pedir a confirmação de propriedade, use `git -c safe.directory=C:/dev/blender-texture-studio <comando>` para este checkout.
3. Confira [o log de testes](../logs/TEST_LOG.md) e [a captura da viewport](../logs/screenshots/01_preparacao/viewport-mcp.png). Espere encontrar Blender 5.3.0, Python 3.13.13, Eevee, Cycles e uma cena vazia na imagem de referência. A captura registra o ambiente inicial.
4. Verifique [o roadmap](../agent/context/ROADMAP.md) e [o log de aprovações](../agent/context/APPROVALS.md). Essa era a expectativa na entrega original. As etapas 01 e 02 foram posteriormente aprovadas.

### Matriz para as próximas entregas

| Ambiente | Cenários planejados | O que conferir |
| --- | --- | --- |
| Teste unitário | Ordenação e IDs de camadas, pesos, valores limite, migrações | Resultado numérico e identidade depois de editar e reordenar |
| Blender em segundo plano | Cubo, esfera, plano, cilindro, múltiplas peças; malhas com UVs distintas, ausentes ou sobrepostas; materiais únicos e compartilhados | Vínculo de materiais, topologia dos grupos, valores por canal e persistência ao reabrir |
| Blender interativo em cena de teste | Ativação e recarga, painel N, undo/redo, visualização Eevee e Cycles | Estado da interface, resultado visível e preservação de nós e dados externos |
| Distribuição | Instalação, atualização e desativação do ZIP. Exportação quando a etapa correspondente chegar | Extensão detectada, dados persistentes e mapas coerentes com o material de origem |

## Reproduzir a medição do Material Preview

O roteiro abre o Blender com um perfil descartável, monta seis camadas com cor e Height mascarado em um cubo arredondado e mede até a viewport mostrar o primeiro quadro com a mudança. A compilação intermediária pode aparecer em uma captura com sufixo `-pending`. Use o mesmo backend e o mesmo quadro de teste para comparar versões. O cache do driver pode persistir entre execuções.

No Python distribuído com o Blender, execute na raiz do projeto e ajuste o caminho do executável conforme a instalação.

```python
from pathlib import Path
from scripts.test import run_blender

root = Path.cwd()
dist = root / "dist"
blender = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
script = root / "tests/integration/verify_viewport_latency.py"
for backend in ("vulkan", "opengl"):
    for version in ("0.6.1", "0.6.2"):
        package = dist / f"texture_studio-{version}.zip"
        evidence = dist / "viewport-compare" / f"{version}-{backend}"
        run_blender(blender, script, [str(package), str(evidence)], dist,
                    background=False, gpu_backend=backend)
```

## Etapa 06A — Texturas procedurais

1. Instale a versão 0.7.0. Em um cubo ou plano com UVs, crie um material Maggioni Texture Studio e uma Fill Layer. Ative **Material Preview**.
2. Abra **Procedural > Add Pattern**, escolha **Wave** e altere **Scale** e **Distortion**. As faixas devem mudar de tamanho e de forma na viewport.
3. Abra **Color Ramp** e troque as cores das paradas. Em **Mapping**, alterne entre **Generated**, **UV** e **Object** e ajuste escala, rotação e deslocamento. A distribuição do padrão deve acompanhar a projeção.
4. Ligue **Relief**, ajuste **Strength** e gire a vista para observar o relevo sob iluminação lateral. Desligue para recuperar o valor de altura anterior.
5. Duplique a camada e edite o padrão da cópia. Confira se os valores da original foram preservados. Desfaça a duplicação, salve e reabra o `.blend` e confira se o padrão original continua visível.
6. Remova o padrão com **X** e confirme que a cor de preenchimento volta.

`scripts/test.py` chama `verify_procedurals.py` para comparar amostras, ligações, cópias e persistência.

## Workspace Maggioni Texture Studio

1. Em `Layout`, abra **N > Maggioni Texture Studio > Layers > Open Workspace**. A nova aba deve mostrar a Viewport 3D, a barra de ferramentas, o inspetor e o Asset Browser. A cena selecionada deve continuar a mesma.
2. Selecione uma Fill Layer com máscara e um padrão. Abra também **N > Maggioni Texture Studio** na viewport do Workspace.
3. Selecione outra camada no inspetor. A lista da barra N deve destacar a mesma camada. Repita na barra N e confira o inspetor.
4. Arraste **Opacity** com as duas interfaces abertas. Os dois valores devem acompanhar a alteração. Alterne uma fonte de máscara no inspetor e troque o padrão pela barra N. Os dois painéis devem mostrar a alteração quando a seção correspondente estiver aberta.
5. Volte a **Layout**, confira a camada e seus valores e use **Open Workspace** de novo. O Blender deve reutilizar a aba e conservar o layout. Salve o `.blend` e reabra com **Load UI**. Confira a seleção, os valores e a disposição dos editores.

Execute `scripts/test.py --blender <executável> --gpu-backend opengl --screenshots <pasta>` para reproduzir a bateria gráfica, incluindo a sincronização. O teste observa o redesenho dos painéis nos dois contextos, além dos dados gravados.

## Etapa 06B1 — Combinação de padrões

1. No Workspace, selecione uma Fill Layer com **Brick** e ative **Relief**. Em **Second Pattern**, adicione **Noise** e escolha **Multiply**.
2. Altere **Amount** de 0 para 1. Em zero, confira os tijolos originais. Ao aumentar o valor, observe o ruído variando a cor e o relevo.
3. Abra a barra N. Alterne o segundo padrão ou o modo em um painel e confira o mesmo resultado no outro. Duplique a camada e altere **Amount** na cópia para confirmar que a original conserva o valor.
4. Remova o segundo padrão com o **X** da seção e confira a aparência da fonte original. Desfaça, salve e reabra para confirmar a persistência da composição.

## Etapa 06B2 — Projeção triplanar e bake de prova

1. Em um cubo, aplique **Brick** a uma Fill Layer. Abra **Mapping > Triplanar** e gire a vista. O padrão deve variar também nas faces laterais. Volte a **Object** e selecione **Triplanar** de novo para conferir que os ajustes de escala e cores foram preservados.
2. Abra a barra N junto do inspetor. Troque a projeção nos dois sentidos e confira se o menu e a viewport acompanham a seleção.
3. Em uma malha com um material e UVs sem sobreposição, execute **Bake > Bake Base Color Proof** em 128 px. Abra a imagem no Image Editor e compare com o padrão composto. Salve e reabra o `.blend` para verificar a imagem empacotada.

`verify_triplanar.py` amostra as faces nos três eixos, verifica a edição e cópia de padrões e compara a cor renderizada com a textura gerada pelo bake.

### Fidelidade com Brick denso

Em um cubo com UVs sem sobreposição, mantenha **Triplanar** e **Scale = 5** no Brick. Compare o resultado reaplicado em **256 px** e **2048 px**, usando o mesmo material, câmera e luzes. A resolução maior deve conservar melhor as juntas. Confira as dimensões da imagem também no painel Bake nos dois pontos de acesso. A regressão compara os valores RGB lineares na face do cubo.

## Etapa 07A · Pintura e borracha de Base Color

1. Instale `dist/texture_studio-0.8.1.zip` e use um cubo com UV. Crie um material gerenciado e uma **Fill Layer** azul.
2. Em **Layers** no Workspace, clique em **Add Paint Layer** e escolha 256 px. A camada deve começar transparente, mantendo o azul visível. Confirme que a viewport entrou em **Texture Paint** e tem a barra de ferramentas de pintura.
3. Selecione **Brush**, ajuste cor, tamanho, força e **Falloff**, e pinte na viewport. Use **Eraser** sobre parte do traço. O azul deve reaparecer somente na região apagada.
4. Abra **Maggioni Texture Studio > Layers** na barra N. Crie outra Paint Layer e pinte com outra cor. Selecione as duas camadas alternadamente pelo inspetor e pela barra N. O alvo deve mudar nas duas interfaces, preservando os traços de cada imagem.
5. Clique em **Paint in 2D** e pinte no Editor de Imagens. O traço deve aparecer no material da viewport. Alterne para **Layout**, volte a **Maggioni Texture Studio**, salve o `.blend` e reabra. Confira se os traços, a seleção e o Editor de Imagens foram preservados.
6. Clique em **Pack Image**, **Paint in 3D** e **Paint in 2D**. Confira a mensagem de confirmação e o nome da camada em cada ação.
7. Em uma malha sem UV, a criação deve ser recusada. Em uma malha com faces em diferentes slots de material, use **Paint in 2D** para editar apenas a imagem escolhida.

## Etapa 07B · Máscaras pintáveis

1. Instale `dist/texture_studio-0.9.0.zip`. Em um cubo com UV, crie duas Fill Layers, azul embaixo e vermelha em cima. Selecione a vermelha e use **Masks > Add Paint Mask** na resolução de 256 px. O azul deve ficar visível.
2. Na viewport, use **White · Reveal** para revelar a camada vermelha. Passe **Black · Hide** ou **Eraser** em parte do traço. O azul deve reaparecer nessa região. Confira a máscara em tons de cinza com **Preview Mask** e volte com **Return to Material**.
3. Abra **Paint in 2D** pela barra N e pinte no Editor de Imagens. O alvo deve ser a imagem da máscara nas duas interfaces. Alterne entre **Layout** e o Workspace, salve e reabra. Confira a pintura, a seleção da camada e a imagem empacotada.
4. Volte a **Object Mode**, ative **Noise** no slot B e confirme a combinação A/B. Duplique a camada e altere a máscara da cópia. A máscara original deve ficar intacta.
5. Numa Paint Layer com Paint Mask, teste **Paint in 3D** no bloco da camada e **Paint in 2D** no bloco da máscara. O alvo deve mudar de Base Color para a máscara, sem editar a imagem de cor.

## Etapa 07C · Pintura nos canais PBR

1. Instale `dist/texture_studio-0.10.0.zip`. Em um cubo com UV e material Maggioni Texture Studio, use **Add Paint Layer** e escolha **AO**. Pinte de preto. A região deve escurecer, e a borracha deve recuperar a aparência anterior.
2. Adicione outra Paint Layer, agora em **Roughness**. Sob uma prévia com reflexos, pinte com preto e branco. A superfície deve ficar mais polida ou mais fosca conforme o valor pintado, preservando os traços da camada AO.
3. Crie uma Paint Layer de **Normal**. Teste **Flat Normal**, depois pinte outro valor RGB e observe a iluminação. O mapa associado deve continuar como UV de renderização.
4. Alterne o alvo entre o inspetor e a barra N e use **Paint in 2D**. Alterne para **Layout** e volte ao Workspace. Salve e reabra o `.blend` e confirme que cada imagem conserva seu canal e seus traços.

## Etapa 08A · Balde Seletivo na viewport

1. Instale `dist/texture_studio-0.11.0.zip`. Prepare uma malha com duas peças desconectadas, faces com UV em 0–1 e uma costura UV dentro de uma peça. Em uma Paint Layer, use **Exit Texture Paint** para voltar a Object Mode.
2. Abra **Bucket Fill** no Workspace, escolha **Polygon**, confirme e clique numa face. Só essa face deve receber a cor. Desfaça com **Ctrl+Z** e refaça com **Ctrl+Shift+Z**.
3. Compare **Connected Mesh** e **UV Island** pela barra N. O primeiro atravessa a costura da peça. O segundo para na borda da ilha. Selecione algumas faces em Edit Mode e volte a Object Mode para testar **Selected Faces**.
4. Sobreponha a UV de uma face fora da seleção à face do alvo. Confira o aviso e verifique se a área compartilhada ficou intacta. Teste a margem entre ilhas próximas.
5. Use **Bucket Fill** numa Paint Mask e escolha um valor de cinza. **Remove** deve limpar apenas a cobertura escolhida. Salve e reabra o `.blend` para verificar a persistência.

## Etapa 08B · Flood Fill 2D por tolerância

1. Instale `dist/texture_studio-0.12.0.zip`. Prepare uma Paint Layer com duas faixas cinza parecidas lado a lado, uma barreira mais clara e outra faixa da mesma cor do outro lado.
2. Em Object Mode, clique em **Bucket Fill**, selecione **Flood Fill 2D** e escolha uma cor contrastante. Use tolerância 0% e clique na primeira faixa. Ela deve ser preenchida sozinha.
3. Desfaça e repita com 10% usando duas faixas cujos valores diferem em menos de 10%. As faixas vizinhas devem mudar, e a região isolada deve ficar intacta.
4. Use **Remove** pela barra N. Confira o quadriculado na região apagada, desfaça e refaça sobre o Editor de Imagens. O editor deve continuar na imagem da camada.
5. Repita com uma Paint Mask. Salve e reabra o `.blend` para conferir o resultado empacotado.

## Decalques de Base Color

A suíte inclui verify_decals.py. A prova em Cycles mede a frente, o lado oposto, os pixels transparentes, a opacidade e o efeito dos quatro controles de projeção em cubo e cilindro. A prova gráfica com --screenshots também verifica a atualização dos dois painéis, a troca para Layout e a reabertura.

## Etapa 10 · Textos personalizados

`verify_text.py` verifica a cobertura antialias, o alinhamento em duas linhas, a edição de uma duplicata, os canais PBR em render, a imagem do bake e a reabertura. Nas máquinas com uma fonte TTF de referência instalada, também verifica a edição depois de excluir a cópia temporária do arquivo da fonte. Com `--screenshots`, confirma o diálogo, as alterações a partir dos dois painéis, a troca para Layout e a reabertura.

## Etapa 11A · Filtros por camada

`verify_filters.py` mede brilho, contraste, ordem, opacidade, saturação, inversão, rampa, remapeamento e os limiares rígido e suave. Compara amostras de Eevee e Cycles para a rampa e o limiar; também verifica a cor do bake de prova. A parte gráfica compara um metal pintado com máscara Noise existente antes e depois do filtro, valida os dois painéis abertos e reabre o .blend em Layout.

## Etapa 11B · Máscaras de efeitos

O ensaio verify_effect_masks.py renderiza as sete fontes em Cycles e Eevee e verifica inversão, combinação, independência da duplicata, persistência e bake. Use o [roteiro manual](EFFECT_MASKS.md#teste-manual) para comparar o material na interface.

## Etapa 12A · Preset local de material

O ensaio verify_library.py salva uma Fill Layer, aplica duas cópias em outro arquivo, altera valores independentes e verifica a reabertura. O ensaio gráfico verifica o diálogo, as duas miniaturas após salvamentos consecutivos, a aplicação pelos dois painéis e a mudança para Layout. [Roteiro manual](LIBRARY.md#salvar-e-aplicar)

## Etapa 12B · Preset por arraste

O ensaio gráfico verify_preset_drag.py aciona o arraste na miniatura, verifica o objeto sob o cursor, o material original, a seleção, o cancelamento, a queda fora da malha, undo/redo, reaplicação pela barra N e reabertura. [Roteiro manual](LIBRARY.md#aplicar-por-arraste-no-workspace)

## Etapa 12C · Abertura e exclusão de presets

O ensaio gráfico verify_library.py abre o Workspace com um preset já salvo e sem material no cubo. Verifica o menu de contexto, a confirmação, a atualização da lista e a preservação do slot vazio. Em seguida, testa o salvamento e a aplicação pela barra N. [Roteiro manual](LIBRARY.md#mostrar-e-excluir-presets)

## Etapa 17 — Desempenho e estabilidade

A 0.22.2 remove as otimizações da 17A que o usuário rejeitou. As medições anteriores ficam no [registro de testes](../logs/TEST_LOG.md).

1. Em um perfil de teste, instale a 0.22.2 sobre a 0.22.1 e abra uma cópia do NEXO 07 em **Material Preview**.
2. Confira que **Layers** no Workspace Maggioni Texture Studio e na barra N oferece os controles de camada sem o ícone de pausa.
3. Oculte, reexiba e crie uma Fill Layer, alternando entre o inspetor e a barra N. A mesma pilha deve aparecer nos dois painéis.
4. Alterne para **Layout**, volte ao Workspace Maggioni Texture Studio e reabra a cópia salva. Confira a composição e a disposição dos editores.

O Eevee ainda pode compilar o shader quando o material é atualizado.
