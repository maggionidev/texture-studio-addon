# Política de contexto — V5

Aplicação obrigatória ao executar trabalho no repositório. Ler esta política na preparação e na primeira execução de uma sessão, ou quando alterada; reutilizar conteúdo já disponível. Ela complementa AGENTS.md, não autoriza ações nem substitui suas regras.

## Recuperação progressiva

1. Identificar o pedido e seu escopo. Para perguntas simples, consultar apenas a fonte pertinente; não iniciar fluxo de implementação.
2. No início de cada sessão de trabalho no projeto, ler integralmente AGENTS.md, PROJECT_VISION.md e CURRENT_STATE.md (reutilizar conteúdo válido já carregado na sessão). Para implementação ou retomada, verificar `git status --short`, branch, HEAD e histórico recente (por exemplo `git log -5 --oneline`). Se Git não existir, registrar isso e seguir regras de inicialização.
3. Listar nomes dos prompts numerados (ignorar ETAPA-TEMPLATE.txt e a etapa 00 inaplicável); localizar etapa e dependências no roadmap por ID. Ler o prompt autorizado integralmente, consultar registros relevantes em APPROVALS.md e confirmar autorização explícita. Não ler prompts futuros completos salvo necessidade de dependência. Planejamento geral exige visão completa do roadmap.
4. Consultar índice/trechos de arquitetura, requisitos, tecnologias e decisões pertinentes. Expandir a leitura quando houver dependências cruzadas ou incerteza. Na preparação, inspecionar todos os modelos pertinentes.
5. Pesquisar antes de abrir arquivos grandes: nomes, símbolos, chamadas, IDs, caminhos e testes. Usar busca textual (rg ou equivalente), ler intervalos com contexto suficiente; ler arquivos completos se necessário para compreensão ou edição segura. Antes de editar, verificar conteúdo atual e diff relevante; revisar todas as alterações próprias antes do commit.
6. Logs históricos, changelog e README sob demanda; localizar por ID da etapa, módulo, bug, decisão ou commit. Não carregar históricos completos por padrão. Se busca seletiva falhar, ampliar até obter evidência suficiente.

## Visão estratégica

PROJECT_VISION.md deve ter até 800 palavras como alvo. A visão existente foi consolidada na migração V5. Marcar lacunas como a definir e confirmar mudanças estratégicas com o usuário. Usar como referência para avaliar novas funcionalidades e decisões; sinalizar conflitos antes de implementar. Mudanças de objetivos, ambições, princípios ou escopo exigem aprovação explícita e registro em DECISIONS.md. A visão não concede autorização. Verificar a versão na fonte oficial e atualizar quando mudar; não confundir a versão do produto com a do template. Evitar duplicar requisitos, arquitetura, roadmap e estado operacional; usar referências aos documentos correspondentes.

## Orçamento de contexto e ferramentas

- Evitar releituras de conteúdo ainda disponível e não alterado; reler fontes modificadas ou após perda/compactação de contexto quando necessário.
- Usar `git diff --stat` e `git diff --name-only` para triagem, depois diffs relevantes completos (inclusive staged). Não limitar a revisão de segurança a amostras.
- Preferir saída resumida de testes e terminal, com código de saída e falhas relevantes; guardar saída detalhada quando necessária em local apropriado, sem segredos. Não ocultar erros nem substituir execução real por resumo.
- Evitar dumps de árvores, cenas MCP, objetos, materiais, imagens e dependências inteiras. Consultar elementos e propriedades afetados, limitar capturas repetidas e usar resolução suficiente para validação visual. Expandir quando a evidência for insuficiente.
- Evitar repetir documentação em respostas e logs; apontar para IDs e caminhos. Entregas permanecem completas conforme AGENTS.md.
- Limites são orientativos: não interromper leitura de requisitos, testes ou análise de risco para economizar tokens. Não alegar consumo exato sem medição disponível.

## Estado e checkpoints

CURRENT_STATE.md: alvo de até 500 palavras, sem histórico cumulativo. Registrar etapa, estado, autorização e evidência de origem, último commit/entrega, aprovação, pendências, bloqueios, próxima ação permitida, arquivos/módulos relevantes e referência aos registros. Atualizar em entrega, aprovação, rejeição, bloqueio e antes de troca de sessão planejada ou pausa longa. Em tarefa interrompida, registrar progresso parcial, testes pendentes e mudanças não commitadas; não marcar como concluída. Após compactação ou retomada, recuperar a visão se necessário e reconciliar o resumo com Git, prompts e aprovações. Se autorização não for verificável, parar e perguntar. Não armazenar hash do próprio commit; registrar hash já existente ou em commit posterior.

Registrar autorização antes da primeira alteração de implementação: etapa, caminho do prompt, data real, trecho literal da instrução humana, referência à mensagem/sessão se disponível e estado. Se não houver identificador acessível, declarar isso; não inventar. Na retomada, conferir a evidência disponível e solicitar confirmação se insuficiente. Uma entrega encerra a execução autorizada; aprovação não autoriza a próxima etapa.

## Mapa de documentos e registros

| Arquivo | Conteúdo / atualização |
|---|---|
| README.md | Apresentação, instalação e uso; atualizar quando afetado |
| agent/context/PROJECT_VISION.md | Identidade, versão, propósito, objetivos, ambições, limites e critérios de sucesso; revisão estratégica autorizada |
| agent/context/CURRENT_STATE.md | Estado operacional; obrigatório nas transições |
| agent/context/ROADMAP.md | Etapas, dependências e estados |
| agent/context/REQUIREMENTS.md | Requisitos funcionais/não funcionais confirmados e critérios |
| agent/context/ARCHITECTURE.md | Objetivo, arquitetura, módulos e relações |
| agent/context/USED-TECHS.md | Tecnologias, versões e dependências |
| agent/context/CHANGELOG.md | Alterações por versão |
| agent/context/APPROVALS.md | Etapa, versão, commit, data, manifestação explícita e estado |
| logs/DEVELOPMENT_LOG.md | Data, etapa, objetivo, arquivos, implementações, comandos, decisões, próximos passos |
| logs/TEST_LOG.md | Data, etapa, teste, ambiente, comando, resultado, evidência, falhas e testes omitidos com motivo |
| logs/DECISIONS.md | Contexto, problema, alternativas, decisão, justificativa e consequências |
| logs/BUG_LOG.md | ID, descrição, gravidade, reprodução, causa, correção e estado |

Atualizar roadmap, changelog, logs e demais documentos afetados em cada entrega. Preservar histórico cronológico; corrigir erros por registro rastreável. Não duplicar fatos em múltiplos lugares além dos resumos necessários. Correções triviais podem usar registros concisos de desenvolvimento e testes; atualizar bugs, decisões, arquitetura, requisitos e changelog somente quando afetados. Preservar registros obrigatórios de estado, roadmap nas transições e aprovações.

## Modularização quando crescer

Manter ARCHITECTURE.md como índice conciso de módulos, responsabilidades, interfaces, dependências e links. Criar `agent/context/modules/<modulo>.md` somente quando a complexidade justificar; mover detalhes preservando conteúdo e referências. Consultar apenas módulos afetados e suas dependências. Roadmap: identificar etapas de forma estável; se ficar extenso, indexar etapas concluídas em arquivo histórico versionado, preservando todos os estados e referências. Logs extensos podem ser particionados por período ou etapa, com índice no caminho original; não apagar registros nem criar arquivos vazios preventivamente. Não introduzir novos documentos fora do escopo sem autorização quando isso alterar a estrutura do projeto.
