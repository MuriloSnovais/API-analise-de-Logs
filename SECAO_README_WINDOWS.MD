## 🪟 Executando no Windows

A API, o Prometheus, o Grafana e três dos quatro alertas funcionam no Windows com **Docker Desktop (backend WSL2)**. O cAdvisor e o node-exporter dependem de um Linux de verdade e ficam desligados, então os painéis de CPU/memória por contêiner e o alerta `ContainerMemoryHigh` só funcionam no Linux.

| Recurso | Windows (Docker Desktop) | Linux |
|---|---|---|
| API, `/health`, `/metrics`, cenários de IPs | ✅ | ✅ |
| Prometheus, Grafana e dashboard (painéis de tráfego, erros, latência, anomalias) | ✅ | ✅ |
| Alertas `ApiDown`, `ApiHighErrorRate`, `ApiHighLatencyP95` | ✅ | ✅ |
| Painéis "CPU/Memória por contêiner" e alerta `ContainerMemoryHigh` | ❌ sem dados | ✅ |
| cAdvisor e node-exporter | ❌ desligados | ✅ |

**Requisitos:** Docker Desktop com o backend WSL2 ativo (e aberto), Git e Python 3.12.

**1. Prepare o ambiente (PowerShell):**

```powershell
Copy-Item .env.example .env
notepad .env
```

No `.env`, defina `GF_ADMIN_PASSWORD` e **descomente a linha `COMPOSE_FILE`**. Ela aplica o arquivo `docker-compose.windows.yml`, que remove o rótulo SELinux (`:z`) dos volumes, desliga o cAdvisor e o node-exporter e usa o `prometheus.windows.yml`. Se preferir não mexer no `.env`, passe os arquivos a cada comando:

```powershell
docker compose -f docker-compose.yml -f docker-compose.windows.yml up -d --build
```

**2. Suba e confira:**

```powershell
docker compose up -d --build
docker compose ps
```

Em `http://localhost:9090/targets` aparecem 2 alvos `UP` (`prometheus` e `api`).

**3. Cenários de IPs.** Use `127.0.0.1` em vez de `localhost` (o `send_logs.py` já faz isso por padrão):

```powershell
python scripts\send_logs.py mixed
python scripts\send_logs.py load --seconds 180 --rps 3

# curl no Windows PowerShell 5.1 é alias de outro comando: use curl.exe
curl.exe -s -X POST http://127.0.0.1:8000/analise -H "Content-Type: application/json" -d "@data/test_logs.json"
```

**4. Simulação de falhas.** No PowerShell, a variável precisa existir na sessão e ser removida depois (senão a falha continua ligada):

```powershell
# ApiDown
docker compose stop api
docker compose start api

# ApiHighErrorRate
$env:FAULT_ERROR_PERCENT = "100"
docker compose up -d api
python scripts\send_logs.py load --seconds 300 --rps 3
Remove-Item Env:FAULT_ERROR_PERCENT
docker compose up -d api

# ApiHighLatencyP95
$env:FAULT_LATENCY_MS = "1500"
docker compose up -d api
python scripts\send_logs.py load --seconds 300 --rps 3
Remove-Item Env:FAULT_LATENCY_MS
docker compose up -d api
```

**5. Rodando só com Python (sem Docker):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1      # se o PowerShell bloquear: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --port 8000 --reload
```

**Observações:**

- Clone o repositório dentro do sistema de arquivos do WSL2 (por exemplo `\\wsl$\Ubuntu\home\<usuario>\`) para o Docker ler os arquivos mais rápido. Em `C:\` também funciona.
- O arquivo `.gitattributes` força finais de linha LF, evitando que o Git converta os arquivos para CRLF no Windows.
- Dentro do terminal do WSL2, o separador do `COMPOSE_FILE` é `:` (e não `;`), ou use as flags `-f`.
- Para métricas reais da máquina Windows, a ferramenta indicada pelo projeto do node-exporter é o `windows_exporter`, que não faz parte desta stack.
