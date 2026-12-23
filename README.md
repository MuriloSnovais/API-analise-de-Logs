# 🛡️ API de Análise de Logs (Security Log Analyzer)

Uma API RESTful desenvolvida em Python com FastAPI, projetada para receber, processar e analisar eventos de autenticação em formato JSON.

O principal objetivo do sistema é identificar possíveis comportamentos suspeitos, como múltiplas falhas de login associadas ao mesmo endereço IP, classificando os resultados de acordo com regras determinísticas.

O projeto também conta com integração opcional com a **Google Gemini API**, responsável por gerar resumos e recomendações de segurança a partir dos IPs já identificados pelo motor Python.

Além da API, o repositório inclui uma **camada de observabilidade e operação**: métricas com **Prometheus**, painéis com **Grafana**, monitoramento de contêineres e do host, alertas, injeção controlada de falhas e scripts para simular cenários, tudo orquestrado com **Docker Compose**.

Desenvolvido com foco em **Cybersecurity, desenvolvimento de APIs, análise de logs, observabilidade e práticas DevSecOps**.

## 📸 Demonstração

![Dashboard do Grafana com a API sob carga](docs/img/grafana-dashboard.png)
*Dashboard provisionado como código: tráfego, erros 5xx, latência p50/p95, anomalias detectadas e consumo dos contêineres.*

![Alerta disparado no Prometheus](docs/img/prometheus-alerts-firing.png)
*Alerta `ApiHighErrorRate` em estado Firing, provocado pela injeção de falhas.*

## 🚀 Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python 3.12 | Linguagem principal |
| FastAPI | Desenvolvimento da API REST |
| Uvicorn | Servidor ASGI |
| Pydantic | Validação dos dados de entrada |
| Pytest | Testes automatizados |
| HTTPX | Cliente HTTP usado pelo `TestClient` do FastAPI nos testes |
| Docker | Conteinerização da aplicação |
| Docker Compose | Orquestração da API e da stack de monitoramento |
| Google Gemini API | Geração de resumos e recomendações com IA |
| python-dotenv | Gerenciamento de variáveis de ambiente |
| prometheus_client | Instrumentação da API (métricas HTTP e de domínio) |
| Prometheus | Coleta de métricas e regras de alerta |
| Grafana | Dashboards provisionados como código |
| cAdvisor | Métricas de CPU e memória dos contêineres |
| node-exporter | Métricas do host (CPU, memória, disco) |

## ⚙️ Funcionalidades

- Recebimento de eventos de autenticação em formato JSON.
- Validação de endereços IP e status de login com Pydantic.
- Identificação de IPs com 5 ou mais falhas de autenticação.
- Contabilização de tentativas falhas e bem-sucedidas.
- Cálculo da taxa de falha por endereço IP.
- Classificação de risco em níveis médio e alto.
- Ordenação dos IPs suspeitos pela quantidade de falhas.
- Integração opcional com Google Gemini API.
- Geração de resumos e recomendações de segurança com IA.
- Endpoints `/health` e `/metrics` para verificação de saúde e coleta de métricas.
- Métricas de tráfego (requisições por rota e status, latência) e de domínio (logs ingeridos, anomalias detectadas).
- Stack de monitoramento com Prometheus, Grafana, cAdvisor e node-exporter.
- Quatro regras de alerta: API fora do ar, taxa de erros 5xx, latência p95 e memória do contêiner.
- Injeção opcional de falhas (erros e latência) e scripts de cenários para demonstrar cada alerta.
- Testes automatizados com Pytest.
- Execução em ambiente conteinerizado com Docker e Docker Compose.

## 🧠 Motor de análise e classificação de risco

A identificação dos IPs suspeitos é realizada pelo Python, utilizando regras fixas de detecção.

A regra principal considera suspeito qualquer endereço IP que apresente **5 ou mais falhas de autenticação** durante o processamento dos eventos recebidos.

### Regras de classificação

| Condição | Classificação |
|---|---|
| 10 ou mais falhas | Alto |
| 5 ou mais falhas e nenhum login bem-sucedido | Alto |
| De 5 a 9 falhas, com pelo menos um login bem-sucedido | Médio |
| Menos de 5 falhas | Não classificado como suspeito |

A taxa de falha é calculada pela seguinte fórmula:

```python
failure_rate = failed_attempts / (failed_attempts + successful_attempts)
```

**Observação sobre os campos retornados:**

- `Try`: quantidade de tentativas que falharam, não o total de tentativas.
- `successful_attempts`: quantidade de autenticações bem-sucedidas.
- `failure_rate`: proporção de falhas em relação ao total de eventos de autenticação reconhecidos.
- `risk`: classificação de risco atribuída pelo motor Python.

A análise considera todos os eventos recebidos na requisição. Não existe, nesta versão, verificação de tentativas consecutivas ou análise por janelas temporais.

### Integração com inteligência artificial

A integração com a Google Gemini API é opcional.

O Python é responsável por processar os eventos, calcular as métricas e classificar os IPs. O Gemini recebe somente os resultados já identificados e gera um resumo explicativo e recomendações.

**A IA não contabiliza tentativas, não identifica os IPs suspeitos e não altera a classificação feita pelo Python.**

## 📊 Observabilidade e operação

A API expõe métricas em `/metrics`, e o Docker Compose sobe a stack que as coleta, visualiza e transforma em alertas.

### Arquitetura

```mermaid
flowchart LR
    U["Usuário / scripts/send_logs.py"]

    subgraph compose["Docker Compose (rede observability)"]
        API["API FastAPI<br/>:8000"]
        PROM["Prometheus<br/>:9090"]
        GRAF["Grafana<br/>:3000"]
        CAD["cAdvisor<br/>métricas dos contêineres"]
        NODE["node-exporter<br/>métricas do host"]
    end

    U -->|"POST /analise"| API
    PROM -->|"scrape /metrics (15 s)"| API
    PROM -->|scrape| CAD
    PROM -->|scrape| NODE
    GRAF -->|"consultas PromQL"| PROM
    PROM -->|"regras de alerta"| ALERTS["Alertas (aba Alerts do Prometheus)"]
```

### Serviços e portas

Todas as portas publicadas ficam acessíveis **somente em `127.0.0.1`**. O cAdvisor e o node-exporter não publicam porta: apenas o Prometheus os acessa pela rede interna.

| Serviço | Imagem (versão fixada) | URL |
|---|---|---|
| API | `log-analyzer-api:1.0.0` (build local) | http://localhost:8000 |
| Prometheus | `prom/prometheus:v3.16.0` | http://localhost:9090 |
| Grafana | `grafana/grafana:13.3.2` | http://localhost:3000 |
| cAdvisor | `ghcr.io/google/cadvisor:v0.61.1` | rede interna |
| node-exporter | `prom/node-exporter:v1.12.1` | rede interna |

### Métricas expostas pela API

| Métrica | Tipo | Labels | O que mede |
|---|---|---|---|
| `http_requests_total` | Counter | `method`, `handler`, `status` | Requisições por rota e código de status |
| `http_request_duration_seconds` | Histogram | `handler` | Latência das requisições (base para p50 e p95) |
| `logs_ingested_total` | Counter | — | Eventos de login recebidos em `/analise` |
| `anomalies_detected_total` | Counter | — | IPs classificados como suspeitos |

As rotas `/health` e `/metrics` não entram nas métricas de tráfego, para não distorcer a taxa de requisições e a latência. O label `handler` guarda o padrão da rota (`/analise`) e não o caminho real; caminhos desconhecidos viram `unmatched`, o que evita explosão de cardinalidade. Além dessas, o `prometheus_client` expõe as métricas padrão do processo Python (`process_*` e `python_*`).

### Dashboard

O dashboard **"API de Análise de Logs — Visão geral"** é carregado automaticamente pelo Grafana (provisionamento por arquivos) e tem 11 painéis:

- Status da API (up/down), requisições por segundo e taxa de erros 5xx.
- Logs ingeridos e anomalias detectadas no período.
- Requisições por segundo por rota e taxa de erros 5xx ao longo do tempo.
- Latência p50 e p95.
- Logs ingeridos e anomalias a cada 5 minutos.
- CPU e memória por contêiner.

### Alertas

As regras ficam em `monitoring/prometheus/alerts.yml` e aparecem na aba **Alerts** do Prometheus (http://localhost:9090/alerts).

| Alerta | Condição | Duração | Severidade |
|---|---|---|---|
| `ApiDown` | `up{job="api"} == 0` | 1 min | critical |
| `ApiHighErrorRate` | Mais de 5% das requisições com status 5xx (janela de 5 min) | 2 min | critical |
| `ApiHighLatencyP95` | p95 da latência acima de 1 s (janela de 5 min) | 2 min | warning |
| `ContainerMemoryHigh` | Uso de memória acima de 80% do limite do contêiner | 5 min | warning |

O Alertmanager não faz parte desta versão: os alertas são avaliados e exibidos pelo Prometheus, sem envio de notificações.

### Consultas PromQL úteis

```promql
# Requisições por segundo (total e por rota)
sum(rate(http_requests_total{job="api"}[1m]))
sum by (handler) (rate(http_requests_total{job="api"}[1m]))

# Taxa de erros 5xx
sum(rate(http_requests_total{job="api", status=~"5.."}[5m]))
  / sum(rate(http_requests_total{job="api"}[5m]))

# Latência p95 (use 0.5 para o p50)
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{job="api"}[5m])))

# Logs ingeridos e anomalias detectadas na última hora
sum(increase(logs_ingested_total[1h]))
sum(increase(anomalies_detected_total[1h]))

# A API está no ar? (1 = sim, 0 = não)
up{job="api"}

# CPU por contêiner (1.0 = um núcleo inteiro)
sum by (name) (rate(container_cpu_usage_seconds_total{name!=""}[1m]))

# Memória por contêiner e percentual do limite
container_memory_working_set_bytes{name!=""}
container_memory_working_set_bytes{name!=""}
  / on (name) (container_spec_memory_limit_bytes{name!=""} > 0)
```

### Decisões técnicas

- **`prometheus_client` direto, sem biblioteca de instrumentação:** nomes e labels das métricas ficam sob controle do projeto e há menos dependências acopladas à versão do Starlette.
- **Rota como label, não o caminho real:** mantém o número de séries pequeno e previsível.
- **Healthcheck com o próprio Python:** a imagem `python:3.12-slim` não tem `curl`.
- **Limite de memória na API (`mem_limit: 256m`):** é o que permite calcular a porcentagem usada e alertar.
- **Imagens com versão fixada e sem `latest`:** o ambiente é reproduzível com um comando.
- **Segredos fora do repositório:** a senha do Grafana vem do `.env`, e o Compose recusa subir sem ela. O repositório traz apenas o `.env.example`.
- **Volumes de configuração com `:z`:** rótulo do SELinux, necessário em sistemas Linux com SELinux ativo (o ajuste para Windows o remove). Os volumes de dados são nomeados.
- **cAdvisor com `privileged` e node-exporter com `label=disable`:** ambos precisam ler recursos do host. A exceção vale só para esses dois contêineres.
- **Injeção de falhas só por variável de ambiente, sem endpoint de controle:** não cria superfície de ataque numa API de segurança.

## 📁 Arquitetura do projeto

O projeto possui uma estrutura modular, separando a configuração da API, a lógica de análise, a observabilidade, os testes e os arquivos de demonstração.

```text
/
├── app/
│   ├── __init__.py
│   ├── main.py             # Configuração do FastAPI e rotas
│   ├── services.py         # Motor de análise e integração com IA
│   ├── observability.py    # Métricas Prometheus (HTTP e domínio) e rota /metrics
│   └── chaos.py            # Injeção opcional de falhas, para demonstrar alertas
├── tests/
│   ├── __init__.py
│   ├── test_main.py            # API e regras de detecção
│   ├── test_observability.py   # /health e /metrics
│   └── test_chaos.py           # Injeção de falhas
├── monitoring/
│   ├── prometheus/
│   │   ├── prometheus.yml          # Alvos de coleta
│   │   ├── prometheus.windows.yml  # Alvos sem cAdvisor/node-exporter (ajuste para Windows)
│   │   └── alerts.yml              # Regras de alerta
│   └── grafana/provisioning/
│       ├── datasources/prometheus.yml
│       └── dashboards/
│           ├── dashboards.yml
│           └── api-overview.json   # Dashboard como código
├── scripts/
│   └── send_logs.py        # Cenários de IPs e geração de carga
├── data/
│   └── test_logs.json      # Cenário misto (normal, suspeito, força bruta) para curl
├── docs/
│   └── img/                # Imagens usadas neste README
├── docker-compose.yml      # API + Prometheus + Grafana + cAdvisor + node-exporter
├── docker-compose.windows.yml  # Ajustes para Docker Desktop no Windows (não testado)
├── Dockerfile              # Configuração do contêiner (com HEALTHCHECK)
├── requirements.txt        # Dependências do projeto
├── check_gemini.py         # Teste manual de conexão com Gemini
├── .env.example            # Modelo das variáveis de ambiente
├── .env                    # Variáveis de ambiente (não versionado)
├── .dockerignore           # Arquivos excluídos da imagem Docker
├── .gitattributes          # Força finais de linha LF em qualquer sistema
├── .gitignore              # Arquivos ignorados pelo Git
└── README.md
```

## 🖥️ Ambiente de desenvolvimento e compatibilidade

Desenvolvi, utilizei e testei este projeto **em Linux**. Os comandos deste README foram escritos para esse ambiente (bash).

**Não testei as funcionalidades no Windows.** Mesmo assim, tentei dar um jeito de facilitar a execução por lá: criei a seção [Executando no Windows](#-executando-no-windows) e alguns arquivos de apoio (`docker-compose.windows.yml`, `monitoring/prometheus/prometheus.windows.yml` e `.gitattributes`). Eles se baseiam na documentação das ferramentas e em problemas conhecidos do Docker Desktop, mas nunca foram executados em uma máquina Windows e podem precisar de correções.

## 💻 Como executar o projeto

Existem três formas de executar a aplicação: com Docker Compose (stack completa), apenas a API com Docker, ou diretamente no ambiente Python. Os comandos foram testados em Linux; para Windows, veja [Executando no Windows](#-executando-no-windows).

### Opção 1 — Docker Compose: API + monitoramento (recomendado)

Requer Docker com o plugin Compose v2 (`docker compose`).

**1. Crie o arquivo de variáveis de ambiente:**

```bash
cp .env.example .env
```

Edite o `.env` e troque o valor de `GF_ADMIN_PASSWORD`. A chave do Gemini (`GEMINI_API_KEY`) é opcional.

**2. Valide e suba os serviços:**

```bash
docker compose config -q
docker compose up -d --build
docker compose ps
```

Durante o build, os testes automatizados rodam pelo `RUN pytest` do Dockerfile. Em cerca de 25 segundos os 5 serviços devem estar `Up`, e a API deve aparecer como `(healthy)`.

**3. Acesse:**

| O quê | Onde |
|---|---|
| API e documentação interativa | http://localhost:8000/docs |
| Prometheus: alvos | http://localhost:9090/targets (4 alvos `UP`) |
| Prometheus: alertas | http://localhost:9090/alerts |
| Grafana | http://localhost:3000 (usuário e senha do `.env`) |

No Grafana, abra **Dashboards** e procure "API de Análise de Logs — Visão geral". Os painéis só enchem depois que há tráfego (veja [Cenários de teste](#-cenários-de-teste-com-ips-normais-suspeitos-e-força-bruta)).

![Alvos do Prometheus](docs/img/prometheus-targets.png)
*Os quatro alvos de coleta (prometheus, api, cadvisor, node-exporter) com estado UP.*

**4. Para encerrar:**

```bash
docker compose down        # para os serviços e mantém os dados
docker compose down -v     # também apaga os dados do Prometheus e do Grafana
```

### Opção 2 — Apenas a API com Docker

O Docker executa a aplicação em um ambiente isolado. Durante a construção da imagem, os testes automatizados também são executados pelo comando `RUN pytest`, configurado no Dockerfile.

**1. Construa a imagem Docker:**

```bash
docker build -t api-analise-logs .
```

**2. Inicie o contêiner:**

Para executar a API com a integração Gemini habilitada, forneça sua chave por meio de uma variável de ambiente:

```bash
docker run -p 8000:8000 -e GEMINI_API_KEY="SUA_CHAVE_AQUI" api-analise-logs
```

Caso não queira utilizar a integração com IA, execute sem fornecer a chave:

```bash
docker run -p 8000:8000 api-analise-logs
```

### Opção 3 — Localmente com Python

**1. Crie um ambiente virtual:**

```bash
python -m venv venv
```

**2. Ative o ambiente virtual:**

Linux/macOS:

```bash
source venv/bin/activate
```

Windows:

```powershell
venv\Scripts\activate
```

**3. Instale as dependências:**

```bash
pip install -r requirements.txt
```

**4. Configure a variável de ambiente para utilizar o Gemini:**

Na raiz do projeto, crie um arquivo chamado `.env`:

```env
GEMINI_API_KEY=sua_chave_aqui
```

Opcionalmente, você pode definir o modelo utilizado:

```env
GEMINI_MODEL=gemini-3.6-flash
```

O projeto utiliza `load_dotenv()` para carregar as variáveis desse arquivo automaticamente.

**5. Inicie o servidor:**

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

A API estará disponível em:

```text
http://localhost:8000
```

A documentação interativa do FastAPI pode ser acessada em:

```text
http://localhost:8000/docs
```

Nesta opção não há Prometheus nem Grafana, mas `/health` e `/metrics` continuam disponíveis.

### 🔐 Proteção das credenciais

A chave da Google Gemini API e a senha do Grafana devem ser mantidas fora do código-fonte e dos repositórios públicos. O repositório versiona apenas o `.env.example`, sem valores reais.

Certifique-se de que o arquivo `.env` esteja incluído no `.gitignore` e no `.dockerignore`.

Exemplo de conteúdo para o `.gitignore`:

```text
.env
venv/
.venv/
__pycache__/
.pytest_cache/
```

Exemplo de conteúdo para o `.dockerignore`:

```text
.env
.env.example
.git/
venv/
.venv/
__pycache__/
.pytest_cache/
monitoring/
docs/
docker-compose.yml
```

Dessa forma, as credenciais locais não são incorporadas à imagem durante o processo de build, e alterações na configuração de monitoramento não invalidam o cache do build.

## 🪟 Executando no Windows

> ⚠️ **Não testado.** O projeto foi desenvolvido e testado em Linux. Esta seção reúne os ajustes que preparei para o Windows com Docker Desktop (backend WSL2), com base na documentação e em problemas conhecidos das ferramentas. Eles **não foram executados em uma máquina Windows** e podem precisar de correções.

O cAdvisor e o node-exporter dependem de um Linux de verdade e tendem a não funcionar no Docker Desktop, então o ajuste os desliga. Com isso, espera-se o seguinte:

| Recurso | Expectativa no Windows (não verificada) |
|---|---|
| API, `/health`, `/metrics` e cenários de IPs | deve funcionar |
| Prometheus, Grafana e painéis de tráfego, erros, latência e anomalias | deve funcionar |
| Alertas `ApiDown`, `ApiHighErrorRate` e `ApiHighLatencyP95` | devem funcionar |
| Painéis "CPU/Memória por contêiner" e alerta `ContainerMemoryHigh` | sem dados (dependem do cAdvisor) |

**Requisitos:** Docker Desktop com o backend WSL2 ativo (e aberto), Git e Python 3.12.

**1. Prepare o ambiente (PowerShell):**

```powershell
Copy-Item .env.example .env
notepad .env
```

No `.env` (a cópia, não o `.env.example`), defina `GF_ADMIN_PASSWORD` e **apague o `#` do início da linha** `COMPOSE_FILE=docker-compose.yml;docker-compose.windows.yml`, mantendo a linha onde está. Ela faz o Docker Compose aplicar o `docker-compose.windows.yml`, que remove o rótulo SELinux (`:z`) dos volumes, desliga o cAdvisor e o node-exporter e usa o `prometheus.windows.yml`. Os comentários no topo do `docker-compose.windows.yml` são apenas documentação e não precisam ser alterados.

Se preferir não mexer no `.env`, passe os arquivos a cada comando:

```powershell
docker compose -f docker-compose.yml -f docker-compose.windows.yml up -d --build
```

**2. Suba e confira:**

```powershell
docker compose up -d --build
docker compose ps
```

Em http://localhost:9090/targets devem aparecer 2 alvos `UP` (`prometheus` e `api`).

**3. Cenários de IPs.** Use `127.0.0.1` em vez de `localhost` (o `send_logs.py` já faz isso por padrão):

```powershell
python scripts\send_logs.py mixed
python scripts\send_logs.py load --seconds 180 --rps 3

# no Windows PowerShell 5.1, curl é alias de outro comando: use curl.exe
curl.exe -s -X POST http://127.0.0.1:8000/analise -H "Content-Type: application/json" -d "@data/test_logs.json"
```

**4. Simulação de falhas.** No PowerShell, a variável existe só na sessão e precisa ser removida depois (senão a falha continua ligada):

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

**5. Somente com Python (sem Docker):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1      # se o PowerShell bloquear: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --port 8000 --reload
```

**Observações:**

- Clone o repositório dentro do sistema de arquivos do WSL2 (por exemplo `\\wsl$\Ubuntu\home\<usuario>\`) para o Docker ler os arquivos mais rápido. Em `C:\` também deve funcionar.
- O `.gitattributes` força finais de linha LF, para o Git não converter os arquivos para CRLF no Windows.
- Dentro do terminal do WSL2, o separador do `COMPOSE_FILE` é `:` (e não `;`). Também é possível usar as flags `-f`.
- Para métricas reais da máquina Windows, o projeto do node-exporter indica o `windows_exporter`, que não faz parte desta stack.

## 🔍 Como utilizar a API

A aplicação disponibiliza os seguintes endpoints:

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/` | Verifica se a API está online |
| GET | `/health` | Verificação de saúde (usada pelo HEALTHCHECK do Docker) |
| GET | `/metrics` | Métricas no formato Prometheus |
| POST | `/analise` | Recebe e analisa eventos de autenticação |
| POST | `/analyse` | Alias em inglês para a rota de análise |

A integração com IA pode ser habilitada utilizando o parâmetro `with_ai=true`.

![Documentação interativa da API (Swagger)](docs/img/swagger-docs.png)
*Documentação gerada automaticamente pelo FastAPI em `/docs`.*

### Exemplo de requisição

O exemplo abaixo envia eventos de autenticação para a rota `/analise`:

```bash
curl -X POST "http://localhost:8000/analise" \
  -H "Content-Type: application/json" \
  -d '[
    {"ip": "10.0.0.5", "login": "success"},
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"}
  ]'
```

### Exemplo de resposta sem IA

Quando a requisição é realizada sem o parâmetro `with_ai=true`, a API retorna somente os IPs classificados como suspeitos:

```json
[
  {
    "Suspect IP": "192.168.1.15",
    "Try": 5,
    "successful_attempts": 0,
    "failure_rate": 1.0,
    "risk": "high"
  }
]
```

### Exemplo de requisição com IA

Para habilitar a integração com Gemini, utilize:

```bash
curl -X POST "http://localhost:8000/analise?with_ai=true" \
  -H "Content-Type: application/json" \
  -d '[
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"},
    {"ip": "192.168.1.15", "login": "failed"}
  ]'
```

### Exemplo de resposta com IA

Quando a integração está habilitada, a API retorna a lista de suspeitos dentro de `suspects` e as informações geradas pela IA dentro de `ai`.

```json
{
  "suspects": [
    {
      "Suspect IP": "192.168.1.15",
      "Try": 5,
      "successful_attempts": 0,
      "failure_rate": 1.0,
      "risk": "high"
    }
  ],
  "ai": {
    "enabled": true,
    "summary": "Identificado um IP com cinco falhas de autenticação e 100% de taxa de insucesso.",
    "recommendations": [
      "Investigar a origem das tentativas de autenticação.",
      "Avaliar a aplicação de políticas de rate limiting.",
      "Verificar possíveis acessos indevidos às contas envolvidas."
    ]
  }
}
```

*Exemplo ilustrativo: o texto do resumo e as recomendações variam conforme a resposta gerada pelo Gemini.*

Caso existam IPs suspeitos e a chave da API não esteja configurada, o processamento feito pelo Python continua funcionando normalmente. Nesse caso, o campo `ai.enabled` será `false`, indicando que a integração não pôde ser utilizada.

## 🧪 Cenários de teste com IPs normais, suspeitos e força bruta

O script `scripts/send_logs.py` envia cenários prontos para a API e **confere o resultado**: para cada IP, imprime `OK` ou `DIVERGE`. Ele usa apenas a biblioteca padrão do Python. Os IPs são de documentação (RFC 5737) e não pertencem a ninguém.

| Categoria | IP | Falhas / sucessos | Resultado esperado |
|---|---|---|---|
| Normal | 203.0.113.10 | 0 / 4 | não aparece na lista |
| Normal | 203.0.113.11 | 1 / 5 | não aparece na lista |
| Normal | 203.0.113.12 | 4 / 0 | não aparece (logo abaixo do limite) |
| Normal | 203.0.113.13 | 2 / 3 | não aparece na lista |
| Suspeito | 198.51.100.20, .21, .22 | 5/2, 7/1, 9/3 | risco `medium` |
| Força bruta | 192.0.2.30 | 5 / 0 | risco `high` (nenhum sucesso) |
| Força bruta | 192.0.2.31, .32, .33 | 12/0, 25/1, 60/0 | risco `high` |

```bash
python scripts/send_logs.py normal      # ou: suspect | brute | mixed
python scripts/send_logs.py mixed --ai  # com resumo do Gemini, se houver chave
python scripts/send_logs.py load --seconds 180 --rps 3   # tráfego contínuo para os painéis

# o mesmo cenário misto, via curl
curl -s -X POST localhost:8000/analise -H 'Content-Type: application/json' -d @data/test_logs.json
```

![Resultado do cenário misto no terminal](docs/img/cenario-mixed.png)
*O cenário `mixed` detecta 7 IPs suspeitos e deixa os 4 normais fora da lista.*

Depois de cada cenário, os painéis "Logs ingeridos" e "Anomalias detectadas" aumentam:

| Cenário | Logs ingeridos | Anomalias |
|---|---|---|
| `normal` | +19 | +0 |
| `suspect` | +27 | +3 |
| `brute` | +103 | +4 |
| `mixed` | +149 | +7 |

## 🔥 Simulando falhas e disparando alertas

Os comandos desta seção são para Linux (bash); os equivalentes em PowerShell estão em [Executando no Windows](#-executando-no-windows).

Os IPs acima alimentam as métricas de domínio. **Os quatro alertas medem a saúde da API e dos contêineres**, não o conteúdo dos logs. Para disparar cada um, existe um gatilho próprio.

A API aceita duas variáveis de ambiente para falhas simuladas, **desligadas por padrão**:

| Variável | Efeito |
|---|---|
| `FAULT_ERROR_PERCENT` | Porcentagem (0 a 100) de requisições que respondem 500 |
| `FAULT_LATENCY_MS` | Atraso artificial, em milissegundos, em cada requisição |

`/health` e `/metrics` não são afetadas, então o Docker e o Prometheus continuam enxergando a API como no ar, e o alerta correto passa a ser o de erro ou o de latência. Acompanhe os estados `Pending` e `Firing` em http://localhost:9090/alerts. Faça um alerta por vez e espere limpar: os de erro e latência usam janela de 5 minutos e continuam ativos por alguns minutos depois que a falha é removida.

| Alerta | Gatilho | Tempo aproximado |
|---|---|---|
| `ApiDown` | `docker compose stop api` | ~1 min 15 s |
| `ApiHighErrorRate` | 100% de erros injetados + carga | ~3 min |
| `ApiHighLatencyP95` | 1,5 s de atraso + carga | ~3 min |
| `ContainerMemoryHigh` | reduzir o limite de memória da API | ~6 min |

```bash
# 1) ApiDown
docker compose stop api
docker compose start api

# 2) ApiHighErrorRate
FAULT_ERROR_PERCENT=100 docker compose up -d api
python scripts/send_logs.py load --seconds 300 --rps 3
docker compose up -d api        # sem a variável: volta ao normal

# 3) ApiHighLatencyP95
FAULT_LATENCY_MS=1500 docker compose up -d api
python scripts/send_logs.py load --seconds 300 --rps 3
docker compose up -d api

# 4) ContainerMemoryHigh: limite 15% acima do uso atual (a API passa a usar ~87% dele)
USO=$(docker stats --no-stream --format '{{.MemUsage}}' loganalyzer-api | awk '{print $1}' | sed 's/MiB//')
LIMITE=$(awk -v u="$USO" 'BEGIN{printf "%d", u*1.15+1}')
docker update --memory ${LIMITE}m --memory-swap ${LIMITE}m loganalyzer-api
# depois de ver o alerta, restaure:
docker update --memory 256m --memory-swap 256m loganalyzer-api
```

No cenário de latência, o p95 aparece perto de 2,4 s e o p50 perto de 1,75 s, embora cada requisição demore 1,5 s. O histograma só conhece os limites dos buckets (1 s e 2,5 s) e interpola dentro deles, por isso o percentil é uma aproximação.

![Dashboard durante a simulação de erros](docs/img/grafana-incidente.png)
*Simulação com `FAULT_ERROR_PERCENT=100`: a taxa de erros 5xx sobe para perto de 100% e o alerta dispara.*

## 🧰 Solução de problemas

- **`docker compose up` falha pedindo `GF_ADMIN_PASSWORD`:** o arquivo `.env` não existe ou não define a senha. Rode `cp .env.example .env` e edite o valor.
- **Painéis de CPU e memória vazios:** no Prometheus, execute `container_memory_working_set_bytes{name!=""}`. Se não houver resultado, confira `docker compose logs cadvisor`. Em sistemas com SELinux ativo, o cAdvisor depende de `privileged: true`.
- **Porta em uso (8000, 9090 ou 3000):** pare o processo que a ocupa ou altere o mapeamento de portas no `docker-compose.yml`.
- **Alvo `api` em `DOWN` em `/targets`:** verifique `docker compose ps` e `docker compose logs api`.

## 🧪 Testes automatizados

O projeto utiliza Pytest e HTTPX (via `TestClient`) para validar o funcionamento da API, as regras de detecção, as métricas e a injeção de falhas. A versão atual tem 18 testes em três arquivos.

Execute os testes manualmente com:

```bash
pytest -v
```

Os testes incluem cenários como:

- Identificação de IP com seis falhas de autenticação e nenhum sucesso.
- Verificação de IPs sem quantidade suficiente de falhas.
- Validação de IP inválido.
- Funcionamento da análise sem chave da API Gemini.
- Verificação de que a IA recebe IPs previamente classificados pelo motor Python.
- `/health` responde `ok` e `/metrics` usa o formato de texto do Prometheus.
- As métricas usam o padrão da rota e o código de status, e `/health` e `/metrics` não são contadas.
- Caminhos desconhecidos são agrupados em `unmatched`, e erros de validação (422) são contados.
- As métricas de domínio acompanham a análise (logs ingeridos e anomalias detectadas).
- A injeção de falhas vem desligada, devolve 500 sem afetar `/health`, é contada como 5xx e adiciona latência.

Os testes também são executados automaticamente durante a construção da imagem Docker, por meio do comando `RUN pytest` no Dockerfile.

## 🛤️ Jornada de desenvolvimento (Roadmap)

O projeto foi desenvolvido em etapas incrementais, com foco na construção da API, implementação das regras de análise e integração de ferramentas do ecossistema de segurança e infraestrutura.

- [x] **Fase 1 — Estrutura da API:** configuração inicial do FastAPI e validação do servidor Uvicorn.
- [x] **Fase 2 — Mock de dados:** criação de arquivos JSON simulando eventos de autenticação.
- [x] **Fase 3 — Motor de análise:** implementação da lógica de contagem e classificação com Python e `defaultdict`.
- [x] **Fase 4 — Integração:** criação dos endpoints POST para recebimento e processamento de eventos.
- [x] **Fase 5 — Validação:** implementação de schemas Pydantic para validar endereços IP e status de autenticação.
- [x] **Fase 6 — Garantia de qualidade:** criação de testes automatizados com Pytest e TestClient.
- [x] **Fase 7 — Conteinerização:** criação do Dockerfile baseado em `python:3.12-slim`, com execução dos testes durante o build.
- [x] **Fase 8 — Integração com IA:** utilização da Google Gemini API para geração de resumos e recomendações.
- [x] **Fase 9 — Observabilidade:** métricas em `/metrics`, `/health`, Docker Compose com Prometheus, Grafana, cAdvisor e node-exporter, e dashboard provisionado como código.
- [x] **Fase 10 — Alertas e simulação de falhas:** quatro regras de alerta, injeção opcional de falhas e scripts de cenários de IPs e carga.
- [ ] **Fase 11 — Documentação operacional:** runbook por alerta e relatório de incidente (post-mortem).
- [ ] **Fase 12 — Automação CI/CD:** GitHub Actions para validar o `docker compose config` e rodar o `pytest` a cada alteração.
- [ ] **Fase 13 (opcional) — Orquestração com Airflow:** DAG simples para verificar a saúde da API e enviar lotes de logs de exemplo.

## ⚠️ Limitações do projeto

Este projeto possui finalidade educacional e demonstrativa.

- A detecção utiliza regras fixas, não modelos de Machine Learning.
- A análise considera os eventos recebidos em cada requisição, sem janelas temporais.
- A aplicação não confirma que um endereço IP representa um ataque; ela identifica comportamentos que merecem investigação.
- As recomendações geradas pela IA devem ser avaliadas por um analista antes de qualquer ação operacional.
- Os logs utilizados para demonstração são fictícios.
- Os limiares dos alertas (5% de erros, 1 s de latência, 80% de memória) são valores iniciais e não foram ajustados com tráfego real.
- Os alertas aparecem apenas no Prometheus: não há Alertmanager nem envio de notificações.
- A stack roda em um único host. As métricas de rede do node-exporter refletem o próprio contêiner, não a rede do host.
- A injeção de falhas existe só para demonstração e deve permanecer desligada em qualquer uso real.
- A API não possui autenticação nem limite de tamanho do corpo da requisição.
- O projeto foi desenvolvido e testado apenas em Linux. O suporte ao Windows (seção própria e arquivos de apoio) **não foi testado**.
- No Windows, o cAdvisor e o node-exporter ficam desligados: os painéis de CPU/memória por contêiner e o alerta `ContainerMemoryHigh` dependem de um host Linux.

## 👨‍💻 Autor

Desenvolvido por **Murilo Santana Novais**.

Projeto desenvolvido com foco em Python, Cybersecurity, análise de logs, observabilidade, automação e práticas DevSecOps.
