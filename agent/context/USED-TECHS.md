# Tecnologias utilizadas

| Tecnologia | Versão verificada | Finalidade e fonte |
|---|---|---|
| Blender para Windows | 5.3.0, build `02f0899d78e3` no ambiente de referência | Extensão e ferramentas nativas. Versão mínima no [manifesto](../../addon/texture_studio/blender_manifest.toml) |
| Python integrado e bpy | Python 3.13.13 no ambiente de referência | API de dados, operadores, interface e ciclo de vida |
| Python dos scripts | 3.11 ou superior conforme o guia | Build, integração e regressão. [Comandos](../../docs/DEVELOPMENT.md) |
| NumPy do Blender | Versão exata pendente de registro | Rasterização de texto. [Arquitetura](ARCHITECTURE.md#camadas-de-texto-projetado) |
| Eevee, Cycles e Workbench | Motores registrados no Blender de referência | Eevee e Cycles verificados em render na etapa 01. Cycles usado para bake de prova |
| Git | Versão exata pendente de registro | Histórico e commits locais |

## Ambiente e ferramentas MCP

A etapa 01 verificou inspeção, execução Python e captura da viewport. Na verificação inicial, o protocolo anunciado era 17 e o servidor esperava 19. A validação recente da 0.22.4 usou MCP para inspeção e instância isolada em OpenGL para interações gráficas. Vulkan e instalação no perfil ativo ficaram fora daquela rodada. Reconfirmar capacidades na sessão de trabalho. [Evidências](../../logs/TEST_LOG.md).
