# Visão do projeto (PROJECT_VISION)

## Identidade e propósito

Maggioni Texture Studio é uma extensão Blender para artistas que criam e editam materiais PBR e texturas por camadas. A versão atual é **0.39.3**, conforme o [manifesto](../../addon/texture_studio/blender_manifest.toml). O ambiente verificado é Blender 5.3.0 para Windows. A compatibilidade nas demais plataformas permanece pendente de validação.

O objetivo é permitir que o artista produza e revise materiais na Viewport 3D sem precisar abrir o Shader Editor. O Workspace Maggioni Texture Studio reúne a viewport, o inspetor e a biblioteca local. A barra N oferece acesso às mesmas operações nos Workspaces convencionais.

## Objetivos e diferenciais

- Organizar o trabalho com camadas editáveis, máscaras, procedurais, pintura, decalques, texto e filtros.
- Preservar o material e a pilha enquanto o artista ajusta a composição por canal. Usar Principled BSDF e grupos de nós nativos para que o material continue renderizável com a extensão desativada sempre que possível.
- Manter os recursos e presets locais, sem depender de serviços pagos. Priorizar simplicidade, estabilidade, fidelidade, manutenção e desempenho.

## Ambições e limites

O plano inclui concluir a biblioteca inicial, importar conjuntos PBR, consolidar e exportar mapas, acrescentar atlas e expandir as coleções após a distribuição. Perfis para Unity URP, Unreal e glTF/GLB permanecem destinos a avaliar. A extensão usa o motor e as ferramentas nativas do Blender. O [roadmap](ROADMAP.md) registra o progresso e as dependências. Cada entrega exige autorização e aprovação humanas.

## Critérios de sucesso

Editar pelo Workspace ou pela barra N com resultados sincronizados, reabrir o .blend com material e imagens preservados e reproduzir a aparência esperada nos motores e fluxos validados. Para consolidação e exportação, comparar os mapas com a composição de origem e verificar sua reimportação conforme a etapa.

## Controle de revisão

Consolidada em 2026-12-12 a partir das regras, documentação e entregas do projeto. A migração documental foi aprovada em 2026-12-12. Os [requisitos](REQUIREMENTS.md) e as [aprovações](APPROVALS.md) guardam o detalhamento e a evidência.
