# Organização do repositório — 2026-12-20

> **Repositório novo:** em 2026-12-20 o projeto recomeçou com um único commit, sem o histórico anterior. Os códigos de commit, branches, tags e releases citados até essa data pertencem ao repositório antigo. Os manuais em PDF da 0.29.0 também ficaram nele.

> As capturas e os logs brutos de execução mencionados neste relatório são locais, em `dist/artifacts/repo-cleanup/`. Capturas históricas em `logs/screenshots/` e `output/` também ficam fora do Git. Os registros textuais permanecem versionados.

Manutenção extraordinária autorizada pela mensagem do usuário com os itens 1–15 e requisitos complementares. Produto **Maggioni Texture Studio 0.39.3**, Blender **5.3.0**, Windows, Python integrado **3.13.13**. Não é execução da etapa 15 nem aprovação das entregas históricas. Estado: **Aprovada em 2026-12-20**, com integração na main e push autorizados por «Merge e push».

## Escopo confirmado e itens 1–15

| Item | Resultado |
| --- | --- |
| 1 | `.git` restaurado por cópia do clone temporário, sem sobrescrever arquivos. Todos os 512 arquivos locais comparados byte a byte com os blobs de `35b542c5db214b05b70000c4a859a77177946c8c`, sem divergências. Cache do índice reconciliado; status limpo antes da implementação. Branch `chore/repo-cleanup`. |
| 2 | 363 PNGs retirados apenas do índice, cópias locais preservadas. A imagem real `workspace-lab/05-walnut-preview.png` foi copiada sem alteração para `docs/images/05-walnut-preview.png`. README usa essa cópia; nenhuma captura vedada foi incluída. Avisos no início dos logs e regras de capturas ajustadas em AGENTS e guias. |
| 3 | `output/pdf/cubo-atlas-07.blend` retirado apenas do índice; `output/` ignorado e cópia local preservada. |
| 4 | Gabriel Maggioni creditado no README, em `COPYRIGHT` e nos campos `maintainer`/`copyright` aceitos pelo validador do Blender 5.3. GPL preservada, sem inclusão de Gmail. |
| 5 | Cabeçalho `SPDX-License-Identifier: GPL-3.0-or-later` adicionado exatamente aos 33 Python sem cabeçalho: 4 em scripts e 29 em tests. |
| 6 | README e instalação atualizados para 0.39.3 e ID `maggioni_texture_studio`; lista de instalação corrigida; primeiro uso preservado. Procedural, Library e Bake descritos como disponíveis. Exportação futura separada do bake já implementado. |
| 7 | `EXEMPLOS.txt` e `INSTRUCOES.txt` movidos para `agent/`. Referência entre eles atualizada e caminhos explicitados como relativos à raiz. |
| 8 | Conteúdo anterior de CURRENT_STATE preservado integralmente em `agent/context/CURRENT_STATE_HISTORY.md`, com igualdade de bytes confirmada contra a base. Mesmo diretório mantém os links relativos. Estado operacional reduzido para menos de 500 palavras. |
| 9 | `.gitignore` inclui output, capturas, arquivos de sistema/editor. `.gitattributes` estabelece LF para texto e binary para PNG, BLEND, PDF e ZIP. Configuração global de autocrlf preservada. |
| 10 | Âncora do log corrigida para `../docs/TESTING.md#workspace-maggioni-texture-studio`, existente no guia. |
| 11 | PDFs mantidos byte a byte; README informa que documentam 0.29.0. Não foram regenerados. |
| 12 | `agent/` e logs textuais permanecem versionados. Preferência futura de privacidade deve ser confirmada pelo proprietário. |
| 13 | `git rev-list --left-right --count main...origin/codex/maggioni-texture-studio` retornou `21 0`. Comando de exclusão apenas preparado no roteiro, não executado. |
| 14 | [Roteiro de manutenção](../docs/REPOSITORY_MAINTENANCE.md) explica backup, separação ou remoção dos ZIPs antigos. Nenhuma release ou tag alterada. A presença dos assets antigos é informação da auditoria fornecida pelo usuário, não uma nova inspeção remota nesta sessão. |
| 15 | `tests/scenes/.gitkeep` permanece versionado; pasta preservada. |

## Cópias locais e backup externo

Backup preservado, não apagado:

`%TEMP%\maggioni-repo-cleanup-a6fb7ccc45634cb092501c7188818477\backup`

| Conjunto | Arquivos | Bytes |
| --- | ---: | ---: |
| logs/screenshots | 363 | 285313511 |
| output | 1 | 2337276 |

O `manifest.csv` nessa pasta contém caminho, tamanho e SHA-256 de cada arquivo. Hash do manifesto: `dbf66d72a788c4fa4c51989c3b3bb2a1799a919f872739045521b67c4ada8581`. Todos os hashes do backup e das cópias no projeto foram comparados antes da retirada do índice e reconferidos durante a manutenção. Só houve a criação/troca inicial para a branch de limpeza. Uma troca futura para a main antiga pode afetar os arquivos ignorados; conferir e restaurar do backup após **cada** troca, sem apagar o backup.

O histórico continua com **280,11 MiB em pack**, medidos por `git count-objects -vH`. Este commit alivia os arquivos atuais, mas não reduz o clone completo nem remove e-mails/caminhos do passado. Reescrita exige outra aprovação explícita e não foi realizada. A contagem de e-mails/tags e de arquivos com caminhos pessoais permanece a da auditoria informada, sem nova varredura nesta sessão.

## Pacote

Arquivo: `dist/maggioni_texture_studio-0.39.3.zip`.

SHA-256: `fb167c7ecd13471688312e6497c5d417c312d1f08940d563734edbdd1961301b`.

Base gerada antes das mudanças: `dist/artifacts/repo-cleanup/before/maggioni_texture_studio-0.39.3.zip`, SHA-256 `f7205f8bc72f041da313c7ffd04698cc3e185a58d085f21e7deb9f481e589844`.

Os dois ZIPs têm **53 arquivos**. A comparação por entrada encontrou diferença **somente em `blender_manifest.toml`**, exclusivamente nos campos `maintainer` e `copyright`. `LICENSE` está incluída e idêntica. Não houve mudança de código, assets ou comportamento da extensão. A comparação é com o ZIP gerado da main local restaurada, não um novo download da release.

Instalação: Blender 5.3.0 no Windows, **Edit > Preferences > Get Extensions > Install from Disk**. Instalar o ZIP acima; desativar a extensão antiga de ID `texture_studio` antes de ativar `maggioni_texture_studio`. Fazer backup dos `.blend` e da biblioteca antes de substituir uma instalação; veja [instalação](../docs/INSTALLATION.md).

## MCP e alcance da validação

O MCP conectado respondeu às leituras iniciais: Blender 5.3.0, Workspace Layout, zero objetos, arquivo não salvo, sem alterações pendentes, motor Eevee. A sessão original não foi alterada nem salva. A ferramenta MCP para processo CLI separado falhou com `Blender executable not found at 'blender'` / `BLENDER_PATH` ausente. Não foi alterada configuração global ou a conexão do usuário para contornar isso.

A validação funcional/gráfica usa `run_blender` de `scripts/test.py`, executável explícito, `--offline-mode`, perfis temporários e instâncias separadas. Isso não equivale a declarar que os cliques foram feitos pelo MCP. A inspeção visual considera as capturas reais da suíte; as limitações e falhas constam na seção de resultados.

## Resultados finais

Build e ZIP validados pelo Blender 5.3.0. Os 24 scripts de integração em segundo plano e os testes unitários passaram em perfis isolados, com o ajuste descrito abaixo. O ZIP reconstruído tem o mesmo SHA-256.

`verify_pbr_bake.py` falhava porque chamava o bake sem pasta de saída, falha preexistente que interrompia `scripts/test.py`. O commit `0667068` informa uma pasta temporária, e o teste passa. A extensão não mudou.

Os testes gráficos não foram executados depois das mudanças. O código da extensão não mudou, e o manifesto recebeu apenas crédito e copyright. A atualização a partir das versões 0.6.2, 0.7.0 e 0.7.2 não foi exercitada nesta rodada, pois esses ZIPs não estão em `dist/`.

As 363 capturas e o `.blend` locais foram comparados com os blobs de `35b542c`, sem diferenças.

## Roteiro manual para aprovação

Use uma cena descartável com cubo, esfera, plano e cilindro com UVs; inclua duas peças e mais de um material. Preserve sua cena de trabalho.

| Cenário | Resultado esperado |
| --- | --- |
| Instalar e ativar o ZIP, desativar e reativar | Aba N Maggioni Texture Studio e painéis Layers, Procedural, Library e Bake presentes, sem duplicatas |
| Layers > Open Workspace; criar PBR e Fill Layer | Lab abre; material e seleção da camada aparecem nos dois painéis |
| Ajustar cor/opacidade no inspetor e depois na barra N | Controles e aparência sincronizados; ao voltar para Layout o material permanece |
| Criar Paint Layer, pintar em 3D/2D e adicionar Paint Mask | Pixels e cobertura mudam nos alvos corretos; salvar/empacotar as imagens editáveis |
| Aplicar preset Walnut e editar uma camada | Pilha continua editável e a aparência responde aos controles |
| Add Path, criar e editar pontos, confirmar | Traçado visível, editável, com largura inicial 0,02 |
| Bake PBR com pasta existente, camada e pilha | Mapas salvos, material original preservado; sem pasta o bake deve ser recusado |
| Salvar/reabrir `.blend`, inclusive layout personalizado | Materiais, imagens, camadas e disposição dos editores preservados |

## Decisões pendentes do proprietário

- Manter `agent/` e logs textuais públicos e versionados, ou planejar uma organização privada futura? Nenhuma privatização foi presumida.
- Confirmar autoria, fonte e licença dos ícones de seção, NEXO 07, agent-project-v5, Concrete049, white_stucco_02 e permissão de incorporação/redistribuição de Segoe UI e Georgia nos PDFs. [Registro de procedência](../docs/ASSET_PROVENANCE.md); licenças desconhecidas não foram presumidas.
- Revisar os resultados finais antes de aprovar. [Comandos de revisão, merge e push e passos de release](../docs/REPOSITORY_MAINTENANCE.md) estão preparados, sem execução remota.
