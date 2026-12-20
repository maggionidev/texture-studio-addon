# Revisão e publicação da organização do repositório

> **Repositório novo:** em 2026-12-20 o projeto recomeçou com um único commit, sem o histórico anterior. Os códigos de commit, branches, tags e releases citados até essa data pertencem ao repositório antigo. Os manuais em PDF da 0.29.0 também ficaram nele.

Estes comandos são um roteiro para o proprietário. Não foram executados nesta entrega: merge, push, exclusão de branch remota e alterações de release continuam pendentes de sua decisão. A versão da extensão permanece 0.39.3.

## Revisar localmente

Execute na raiz do projeto, em PowerShell:

```powershell
git status --short --branch
git log --oneline main..chore/repo-cleanup
git diff --stat main...chore/repo-cleanup
git diff main...chore/repo-cleanup -- addon/texture_studio
git diff main...chore/repo-cleanup -- scripts tests
git diff main...chore/repo-cleanup -- README.md docs agent AGENTS.md
```

Confira o relatório e a matriz antes/depois em `logs/REPOSITORY_CLEANUP.md`. As falhas preexistentes registradas não significam aprovação do produto ou desta manutenção.

## Proteger os arquivos locais e integrar

As capturas e `output/` estão ignorados apenas na branch de limpeza. Uma troca para a main antiga e depois de volta pode removê-los do diretório de trabalho. **Mantenha o backup externo e confira contagens e SHA-256 após cada troca.** O caminho do backup e seu manifesto estão no relatório. Não use `git clean` para estes arquivos.

Somente após revisar e aprovar, com árvore limpa:

```powershell
git switch main
# Confira as 363 capturas e output/pdf/cubo-atlas-07.blend; restaure do backup se necessário.
git merge --ff-only chore/repo-cleanup
# Confira novamente as cópias locais e restaure do backup, se necessário, antes de continuar.
git status --short --branch
git push origin main
```

Se o remoto avançou, pare e revise as divergências antes de integrar; não force o push. Para publicar primeiro a branch de revisão, sem integrar:

```powershell
git push -u origin chore/repo-cleanup
```

## Branch remota antiga

A comparação nesta manutenção confirmou `21 0` em `main...origin/codex/maggioni-texture-studio`: 21 commits atrás e nenhum exclusivo. Revalide isso antes da eventual exclusão. Comando preparado, **não executado**:

```powershell
git push origin --delete codex/maggioni-texture-studio
```

## Assets antigos da release v0.39.3

A presença dos ZIPs 0.29.0 e 0.32.1 nessa release foi informada pelo proprietário. Nenhuma release foi alterada. `gh` não está instalado; o procedimento abaixo usa a interface do GitHub.

1. Abra a [release v0.39.3](https://github.com/maggionidev/texture-studio-addon/releases/tag/v0.39.3) com sua conta e confira os nomes exatos dos arquivos em **Assets**.
2. Baixe cópias dos dois ZIPs antigos e calcule seus SHA-256 com `Get-FileHash -Algorithm SHA256 -LiteralPath '<arquivo>'`. Guarde os arquivos e hashes fora do projeto.
3. Para separá-los, abra as releases [v0.29.0](https://github.com/maggionidev/texture-studio-addon/releases/tag/v0.29.0) e [v0.32.1](https://github.com/maggionidev/texture-studio-addon/releases/tag/v0.32.1). Confira o conteúdo existente antes de anexar qualquer arquivo. A tag v0.29.0 tem histórico de pacote substituído: não suponha que todo ZIP com esse número seja o mesmo. Registre a revisão real e o hash nas notas, sem mover tags.
4. Nas releases correspondentes, anexe apenas os arquivos que deseja preservar, salve e confira por novo download que os hashes correspondem. Se preferir apenas removê-los da v0.39.3, mantenha o backup local do passo 2.
5. Edite a v0.39.3 e remova **somente** os dois assets antigos identificados. Preserve o ZIP 0.39.3, sua tag e os demais assets. Salve e confira a lista final. Não exclua a release inteira.

## Limite desta limpeza

O commit normal reduz os arquivos presentes no checkout atual. O clone completo continua com cerca de 280 MB de histórico, incluindo as imagens removidas, o e-mail em commits/tags e os caminhos pessoais antigos. Eliminar isso exige reescrever o histórico e coordenar clones, referências e releases, com outra aprovação explícita. Nenhuma reescrita foi feita.
