# Desenvolvimento

## Regenerar o template do Workspace

No Python 3.11 ou superior, execute da raiz do projeto. O script usa o layout de fábrica do Blender, grava apenas o Workspace e a tela associada e encerra a instância de teste.

```python
from pathlib import Path
from scripts.test import run_blender

root = Path.cwd()
script = root / "scripts/create_workspace_template.py"
output = root / "addon/texture_studio/assets/workspace.blend"
blender = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
run_blender(blender, script, [str(output)], root / "dist" / "artifacts",
            background=False, gpu_backend="opengl")
```

Na etapa 01, a referência é Blender 5.3.0 para Windows, build `02f0899d78e3`, com Python 3.13.13 integrado. As APIs devem ser validadas nessa instalação. Qualquer ampliação da matriz exige teste na versão e na plataforma de destino.

O código está em `addon/texture_studio/`, com scripts de build e testes em `scripts/`. O build usa as ferramentas do Blender para validar o manifesto e o ZIP antes de publicar em `dist/`. [Comandos de extensões do Blender 5.3](https://docs.blender.org/manual/en/5.3/advanced/command_line/extension_arguments.html).

A raiz de `dist/` é reservada aos instaladores. Salve perfis de teste, saídas de diagnóstico, ZIPs de depuração e arquivos temporários em `dist/artifacts/`. Os caminhos antigos citados nos logs podem apontar para artefatos que agora estão nessa subpasta.

Na raiz, rode com Python 3.11 ou superior. O executável pode ser o Python incluído com o Blender.

```powershell
python scripts/build.py --blender 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
python scripts/test.py --blender 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
```

Acrescente `--gpu-backend opengl --screenshots dist/artifacts/05b_blends` ao teste para abrir uma instância gráfica isolada e capturar a Viewport 3D. Para recarregar a interface durante desenvolvimento, importe o módulo instalado e chame `reload_ui()` antes de repetir a interação.

## Fluxo de trabalho

1. Siga a [política de contexto](../agent/CONTEXT_POLICY.md) para retomar a etapa autorizada.
2. Valide lógica isolada em `tests/unit/` e API do Blender em `tests/integration/`. Execute a integração com `blender --background --factory-startup --python-exit-code 1 --python <script>`.
3. Use o MCP para inspeção da interface e operadores em uma cena de teste separada. Confirme antes se a sessão conectada contém trabalho do usuário. Guarde capturas apenas localmente em `logs/screenshots/<funcionalidade>/` ou `dist/artifacts/<funcionalidade>/`, fora do Git. Somente imagens selecionadas para documentação ficam versionadas em `docs/images/`.
4. Atualize a documentação e os logs, revise o diff e faça commit local em inglês. Registre a aprovação humana antes de iniciar outra etapa e aguarde a nova instrução.

Na sessão de referência, o MCP anunciou inspeção de cenas e objetos, execução Python, captura de viewport, consulta da API e seleção por coordenadas. Foram exercitadas inspeção, execução Python e captura da viewport. A seleção por coordenadas e a interação pela interface ficam para validação em cena dedicada.
