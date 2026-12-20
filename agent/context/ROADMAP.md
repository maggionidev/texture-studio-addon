# Roadmap

> **Repositório novo:** em 2026-12-20 o projeto recomeçou com um único commit, sem o histórico anterior. Os códigos de commit, branches, tags e releases citados até essa data pertencem ao repositório antigo. Os manuais em PDF da 0.29.0 também ficaram nele.

Manutenção extraordinária de 2026-12-20: organização do repositório **Aprovada** (`0667068`), autorizada pelos itens 1–15 da mensagem do usuário nesta sessão. Versão 0.39.3 mantida; não avança etapas nem altera suas aprovações. [Estado](CURRENT_STATE.md).

A migração documental V5 (commit `80108fa`, produto 0.22.4) foi aprovada em 2026-12-12. A manifestação consta em [aprovações](APPROVALS.md).

| Etapa | Objetivo | Prompt | Dependências | Critérios | Estado |
|---|---|---|---|---|---|
| 00 | Preparação do modelo V5 | [Registro](../prompts/00-ETAPA.txt) | — | Preparação real concluída na 01 | Inaplicável |
| 01 | Preparação do projeto | [Especificação](../prompts/01-ETAPA.txt) | — | Ver especificação | Aprovada em 2026-12-09 |
| 02 | Fundação e interface | [Especificação](../prompts/02-ETAPA.txt) | 01 | Ver especificação | Aprovada em 2026-12-09 (0.1.0) |
| 02 · Ajuste do ID | ID `maggioni_texture_studio` no ZIP 0.29.0 | [Especificação-base](../prompts/02-ETAPA.txt) | 02 | Instalar o ZIP e reabrir material criado com a versão anterior | Aprovada em 2026-12-12 (0.29.0, `ff03072`) |
| 03 | Materiais PBR | [Especificação](../prompts/03-ETAPA.txt) | 02 | Ver especificação | Aprovada em 2026-12-09 (0.2.0) |
| 04 | Sistema de camadas | [Especificação](../prompts/04-ETAPA.txt) | 03 | Ver especificação | Aprovada em 2026-12-09 (0.4.0) |
| 05 | Máscaras e mesclagem | [Especificação](../prompts/05-ETAPA.txt) | 04 | Ver especificação | Aprovada em 2026-12-10 (0.6.2) |
| 06 | Texturas procedurais | [Especificação](../prompts/06-ETAPA.txt) | 05 | Ver especificação | Aprovada em 2026-12-10 (0.7.4) |
| 07 | Pintura e borracha na viewport e nas ferramentas do Workspace | [Especificação](../prompts/07-ETAPA.txt) | 06 | Ver especificação | Aprovada em 2026-12-10 (0.10.0) |
| 08 | Balde seletivo | [Especificação](../prompts/08-ETAPA.txt) | 07 | Ver especificação | Aprovada em 2026-12-11 (0.12.0) |
| 09 | Decalques | [Especificação](../prompts/09-ETAPA.txt) | 08 | Ver especificação | Aprovada em 2026-12-11 (0.14.0) |
| 10 | Textos personalizados | [Especificação](../prompts/10-ETAPA.txt) | 09 | Ver especificação | Aprovada em 2026-12-11 (0.15.0) |
| 10 · Mover texto na viewport | Prévia do texto sob o cursor na superfície da malha | [Especificação-base](../prompts/10-ETAPA.txt) | 10 | Confirmar, cancelar, desfazer, refazer e reabrir o material | Aprovada em 2026-12-12 (0.30.0, `4ad1fa2`) |
| 10 · Atalhos para Text Layer | G move o texto sobre a malha e R gira no plano da projeção | [Especificação-base](../prompts/10-ETAPA.txt) | 10 | Acionar as duas teclas na Viewport 3D com uma Text Layer ativa | Aprovada em 2026-12-12 (0.31.0, `35fc1d7`) |
| 09 e 10 · Atalhos de transformação | G, S e R para texto e decal | [Decalques](../prompts/09-ETAPA.txt) e [Texto](../prompts/10-ETAPA.txt) | 09 e 10 | Mover, escalonar e girar ambas as camadas na Viewport 3D | Aprovada em 2026-12-12 (0.32.0, `9dca2d9`) |
| 09 e 10 · Painel Transform recolhido | Posição, inclinação, tamanho e profundidade em seção recolhida por padrão | [Decalques](../prompts/09-ETAPA.txt) e [Texto](../prompts/10-ETAPA.txt) | 09 e 10 | Verificar Transform fechado para texto e decal | Aprovada em 2026-12-12 (0.32.1, `71af8d7`) |
| 11 | Filtros e efeitos | [Especificação](../prompts/11-ETAPA.txt) | 10 | Ver especificação | Aprovada em 2026-12-11 (0.17.0) |
| 12 | Biblioteca e presets integrados à área inferior do Workspace | [Especificação](../prompts/12-ETAPA.txt) | 11 | Ver especificação | Aprovada. Consulte 12A–12D abaixo |
| 13 | Importação PBR de pasta ou ZIP para material, Fill Layer ou máscara, com detecção de canais e revisão | [Especificação](../prompts/13-ETAPA.txt) | 12 | Ver especificação | Aprovada em 2026-12-12 (0.25.2 · `d7e7e33`). Nova importação automática preserva a pilha ativa. Escala, projeção e forças dos mapas disponíveis no painel. Pasta inteira pelo seletor. |
| 14 | Bake PBR de camada isolada ou pilha composta, mesclagem de camadas consecutivas em uma Fill Layer e aplicação de máscara à camada ativa, com controles no Workspace e na barra N | [Especificação](../prompts/14-ETAPA.txt) | 13 | Ver especificação | Aprovada em 2026-12-12 (0.26.0 · `2a288c9`). Bake PBR unificado com Apply Mask e Mesclar camadas aprovados anteriormente. Correção de Height/Normal antecipada com autorização explícita de 2026-12-12. Revisão 0.28.1 aprovada em 2026-12-12 (`331a407`), com a manifestação «aprovei» nesta conversa. Prova visual de Edge Wear multivista aprovada em 2026-12-12 (7aebc38). Fixação UV manual de Edge Wear e Cavities aprovada em 2026-12-12 (0.28.4 · `612b4dc`). Correção da pasta obrigatória no Bake PBR aguardando aprovação (0.28.5). |
| 14A | Exportar a máscara combinada da camada ativa em PNG | [Especificação](../prompts/14A-ETAPA.txt) | 14 | Dimensões, profundidade e conteúdo do PNG, Paint Mask e preservação da pilha | Aprovada em 2026-12-12 (0.27.0 · `2624f17`) |
| 14B | Importar imagem na Fill Layer e copiar máscara para uma Fill Layer no topo | [Especificação](../prompts/14B-ETAPA.txt) | 14A | Preservação da camada e da máscara, Blend Modes editáveis e persistência | Aprovada em 2026-12-12 na 0.28.0 (`0ed97fe`) |
| 14C | Bucket Fill persistente nos métodos por clique | [Especificação](../prompts/14C-ETAPA.txt) | 14B | Cliques sucessivos, desativação explícita e desfazer por clique | Aprovada em 2026-12-12 na 0.28.2 (`274c2f4`) |
| 14D | Ajuda contextual e Blend Modes no menu da camada | [Especificação](../prompts/14D-ETAPA.txt) | 14C | Descrições em inglês e alteração da camada clicada nos dois painéis | Aprovada em 2026-12-12 na 0.28.3 (`2717eb4`) |
| 15 | Consolidação e atlas | [Especificação](../prompts/15-ETAPA.txt) | 14 | Ver especificação | Planejada |
| 16 | Exportação de camada isolada ou pilha composta em ZIP PBR reimportável e perfis para outros destinos | [Especificação](../prompts/16-ETAPA.txt) | 15 | Ver especificação | Planejada |
| 17 | Otimização e estabilidade | [Especificação](../prompts/17-ETAPA.txt) | 16 | Ver especificação | Antecipada por solicitação do usuário. Otimizações 17A rejeitadas, remoção aprovada |
| 18 | Empacotamento final | [Especificação](../prompts/18-ETAPA.txt) | 17 | Ver especificação | Planejada |
| 19 | Expansão incremental da biblioteca de presets após a distribuição | [Especificação](../prompts/19-ETAPA.txt) | 18 e referência à 12 | Ver especificação | Planejada |

## Subetapas e marcos registrados

Cada etapa após a primeira exige aprovação explícita da anterior e nova instrução do usuário. As antecipações abaixo foram autorizadas separadamente.

A revisão de identidade da etapa 02 adota Maggioni Texture Studio na 0.29.0 e foi aprovada em 2026-12-12 na branch `codex/maggioni-texture-studio`.

O ajuste da etapa 02 para o botão único Open Workspace, que abre o Maggioni Texture Studio Lab, foi aprovado em 2026-12-12 na versão 0.29.0, commit 7e916cb.

A distribuição desse ajuste no ZIP 0.29.1 foi testada no Blender 5.3.0 e aprovada em 2026-12-12 (commit `b57e315`).

A extensão da etapa 02 para estilização dos painéis aguarda aprovação da revisão 0.28.8 na branch de teste `codex/test-panel-styling`. A revisão agrupa a pilha, ajustes da camada e criação em Layers.

O Workspace Texture Studio acompanha todas as etapas seguintes. Novos fluxos de interface entram na mesma entrega no Workspace e mantêm um ponto de acesso pela barra N. A validação confere a sincronização em tempo real dos controles compartilhados, a troca de Workspace e a persistência do material no `.blend`.

### 04 · Camadas

  - [x] 04A — Fill Layers e composição por canal — aprovada em 2026-12-09 (0.3.0)
  - [x] 04B — Grupos e cópia entre materiais — aprovada em 2026-12-09 (0.4.0)

### 05 · Máscaras

  - [x] 05A — Máscaras de imagem e ruído — aprovada em 2026-12-09 (0.5.0)
  - [x] 05B — Modos de mesclagem, normal e bump — aprovada em 2026-12-10 (0.6.2)

### 06 · Procedurais

  - [x] 06A — Padrões individuais, controles e coordenadas UV, Object e Generated — aprovada em 2026-12-10 (0.7.0)
  - [x] 06B — Combinação de padrões e projeção triplanar no Procedural, com bake de prova — aprovada em 2026-12-10 (0.7.4)
    - [x] 06B1 — Combinação de padrões na mesma Fill Layer — aprovada em 2026-12-10 (0.7.2)
    - [x] 06B2 — Projeção triplanar e bake de prova — revisão de fidelidade aprovada em 2026-12-10 (0.7.4)
  - [ ] Extensão da etapa 06 — padrões Leather e Skin para Fill Layers. O usuário considerou Leather bom e solicitou a revisão de Skin na 0.33.0.
  - [ ] Revisão da extensão da etapa 06 — Skin com sulcos e microtextura — aguardando aprovação da entrega (0.33.1).

- [x] Workspace Texture Studio — layout dedicado para as funcionalidades da 0.7.0, aprovado em 2026-12-10 (0.7.1). Entrega autorizada à parte.
- [x] Texture Studio Lab aprovado em 2026-12-12 para a `main` na versão 0.26.1, a partir da revisão testada `98b6419`. Workspace opcional com Editor de Imagem, prévia de Base Color e atalhos na Viewport 3D.

### 07 · Pintura

- Extensão da etapa 07 para borracha em máscaras de imagem e procedurais. Execução antecipada autorizada em 2026-12-12. Aprovada em 2026-12-12 na 0.28.6 (`7d38576`), com a manifestação «aprovei».

  - [x] 07A — Paint Layers de Base Color, pincel e borracha em 3D e 2D — aprovada em 2026-12-10 (0.8.1)
  - [x] 07B — Paint Masks e controles preto/branco — aprovada em 2026-12-10 (0.9.0)
  - [x] 07C — Pintura nos demais canais PBR — aprovada em 2026-12-10 (0.10.0)

### 08 · Balde

  - [x] 08A — Preenchimentos por geometria e seleção — aprovada em 2026-12-10 (0.11.0)
  - [x] 08B — Flood Fill 2D por tolerância — aprovada em 2026-12-11 (0.12.0)

### 09 · Decalques

  - [ ] Extensão da etapa 09 — Path com edição de traçado na viewport, projeção de imagem e canais PBR. O usuário confirmou o funcionamento da 0.35.0 e solicitou ajustes no desenho e no arraste.
  - [x] Revisão da extensão da etapa 09 — Path sólido, arraste de pontos e do traçado, e prévia gráfica durante a edição — aprovada em 2026-12-13 (0.35.1 · `2f245c9`). A revisão posterior de bordas e curvas foi cancelada após a confirmação de que o traçado fica correto ao pressionar Enter.
  - [ ] Extensão da etapa 09 — Formas prontas no Path e edição livre no menu Edit Path. A entrega 0.36.0 foi reaberta a pedido do usuário.
    - [ ] Revisão 0.36.1 — Movimento com G, escala com S e histórico de edição do Path. Validada no Blender 5.3.0 e reaberta a pedido do usuário.
    - [x] Revisão 0.36.2 — Continuação pelo ponto selecionado, seletor na criação, dicas e gizmo de navegação. Aprovada em 2026-12-13 (`dc2d314`).
    - [x] Revisão 0.37.0 — Extrude a partir de um ponto do Path. Validada no Blender 5.3.0 e aprovada em 2026-12-13.
    - [ ] Revisão 0.37.1 — Desempenho de Paths sólidos e atualização de materiais existentes por Optimize Preview. Testada no Blender 5.3.0. A lentidão persistiu com pilhas maiores.
    - [x] Revisão 0.38.0 — Cache de projeção UV para Paths sólidos e texturizados, com edição preservada. Testada no Blender 5.3.0 e aprovada em 2026-12-13 (50dd92a) na branch codex/path-image-cache. Mesclagem pendente de confirmação explícita.
    - [x] Revisão 0.38.1 — Cache automático ao confirmar Paths, opção persistente de projeção ao vivo e compatibilidade com Smooth by Angle. Validada no Blender 5.3.0 e aprovada em 2026-12-13 (ad4a3fd).
    - [x] Revisão 0.39.3 — Largura inicial de 0,02 para novos Paths. Aprovada em 2026-12-13 (0a1eca3).

  - [x] 09A — Decal Layer de Base Color com projeção localizada — aprovada em 2026-12-11 (0.13.2), com revisão do recorte adiada
  - [x] 09B — Demais canais PBR, relevo e avaliação de gizmos — aprovada em 2026-12-11 (0.14.0)

### 11 · Filtros

  - [x] 11A — Filtros por camada e canal — aprovada em 2026-12-11 (0.16.0)
  - [x] 11B — Máscaras de desgaste, cavidades, altura, poeira, sujeira, ferrugem e arranhões — aprovada em 2026-12-11 (0.17.0)

### 12 · Biblioteca

  - [x] 12A — Preset local de material a partir de uma Fill Layer, prévia em esfera e aplicação pelos painéis — aprovada em 2026-12-11 (0.18.1).
  - [x] 12B — Aplicar o preset como Fill Layer por arraste sobre o objeto sob o cursor — correção v0.19.1 aprovada em 2026-12-11.
  - [x] 12C — Presets de camada e máscara, categorias, duplicação, exclusão e importação/exportação. Aprovada em 2026-12-12 (0.23.0 · `9b11975`).
    - [x] Abertura automática da biblioteca e exclusão de presets de material — v0.22.4, aprovada em 2026-12-12.
  - [x] 12D — Coleção inicial de dez materiais procedurais e três máscaras de efeito. Aprovada em 2026-12-12 (0.24.0 · `f0d856a`), com validação restrita aos assets.

- [x] Ferramentas antecipadas da etapa 14, aprovadas em 2026-12-11
  - [x] Apply Mask — aprovada em 2026-12-11 (0.20.0)
  - [ ] Extensão da etapa 14 — pilha de máscaras na mesma camada após Apply Mask — aguardando aprovação da entrega (0.34.0).
  - [x] Mesclar camadas consecutivas — aprovada em 2026-12-11 (0.21.2)
  - [ ] Revisão 0.39.0 — Cache automático de prévia para as camadas abaixo da ativa. Testada no Blender 5.3.0. Reaberta para corrigir seleção e cache da pintura.
  - [ ] Revisão 0.39.1 — Cache compatível com buffers de pintura editados. Seleção após adicionar camada reaberta por recorrência na sessão do usuário.
  - [x] Revisão 0.39.2 — Seleção por identificador estável, mantendo os caches automáticos. Aprovada em 2026-12-13 (84113ad) na branch codex/path-image-cache.

### 17 · Estabilidade

  - [ ] 17A — Otimizações rejeitadas. A 0.22.2 remove a pausa e restaura a validação anterior. Remoção aprovada em 2026-12-12 (0.22.2). A latência do Eevee segue pendente.

### 19 · Coleções

  - [ ] 19A — Materiais PBR, com variações de concreto, ferrugem e madeira
  - [ ] 19B — Acabamentos e máscaras, com desgaste em bordas, lascas, riscos e sujeira
  - [ ] 19C — Padrões repetíveis, com grades, grelhas, faixas e formas geométricas
