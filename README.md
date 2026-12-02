# n8n Homelab Automation

O tracer monitora energia e mineração e envia eventos ao n8n por webhook. Os servidores MCP do tracer e do Fedora disponibilizam ferramentas de consulta ao homelab.

| Diretório | Conteúdo |
|---|---|
| `tracer/mcp/` | Servidor MCP do Raspberry Pi, integração Deco e consultas ao minerador |
| `tracer/scripts/` | Monitores de energia e Bitcoin |
| `fedora/mcp/` | Servidor MCP e telemetria do laboratório Fedora |
| `tracer/systemd/` e `fedora/systemd/` | Serviços de cada host e timer do monitor Bitcoin |

## Configuração por host

Cada servidor MCP tem seu próprio `requirements.txt`. Os modelos de serviço esperam o código em `~/projects/tracer-mcp` ou `~/projects/fedora-mcp`, com um ambiente Python `.venv` no diretório correspondente.

Para usar um arquivo `.service.example`, faça uma cópia com a extensão `.service`. Substitua `__HOMELAB_USER__` pelo usuário Linux do serviço e `__HOMELAB_HOME__` pelo caminho absoluto de sua pasta pessoal. Confira os caminhos em `ExecStart` antes de instalar a unit.

No tracer, cada arquivo abaixo contém uma linha no formato `NOME=valor`. Mantenha os valores reais no servidor e restrinja o acesso aos arquivos.

| Arquivo | Nome | Valor esperado |
|---|---|---|
| `/etc/homelab/bitcoin-monitor.env` | `BITCOIN_MONITOR_WEBHOOK_URL` | URL completa do webhook de Bitcoin |
| `/etc/homelab/tracer-power-monitor.env` | `TRACER_POWER_MONITOR_WEBHOOK_URL` | URL completa do webhook de energia |
| `/etc/homelab/tracer-mcp.env` | `DECO_HOST` | Endereço do Deco |

O cliente Deco lê a senha de `~/.config/deco-lab/password` do usuário do serviço. O serviço de mineração lê sua configuração de `~/.cgminer/cgminer.conf` no diretório pessoal indicado no modelo.

## Workflows do n8n

Importe os arquivos de [workflows](workflows/) pelo editor do n8n. O monitor de serviço verifica a resposta HTTP do n8n no Fedora. Os monitores de energia e Bitcoin recebem eventos por webhook. Os três enviam alertas por e-mail. As [capturas do editor](screenshots/) mostram os fluxos.

Antes de ativar os workflows, configure a credencial SMTP, o remetente e o destinatário de cada alerta. Nos dois webhooks, associe a credencial de autenticação por cabeçalho usada pelos scripts do tracer e configure as respectivas URLs de produção. Confira o endereço de saúde e a configuração TLS no nó HTTP do monitor de serviço.

A configuração de implantação do n8n no Fedora segue pendente.
