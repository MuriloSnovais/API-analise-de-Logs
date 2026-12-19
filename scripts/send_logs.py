#!/usr/bin/env python3
"""Envia cenários de logs de login para a API e confere o resultado.

Só usa a biblioteca padrão do Python (não precisa instalar nada).

Uso:
  python scripts/send_logs.py normal            # IPs sem comportamento suspeito
  python scripts/send_logs.py suspect           # risco médio
  python scripts/send_logs.py brute             # risco alto (força bruta)
  python scripts/send_logs.py mixed             # todos juntos
  python scripts/send_logs.py mixed --ai        # com resumo do Gemini (?with_ai=true)
  python scripts/send_logs.py load --seconds 180 --rps 3   # tráfego contínuo

Os IPs são de documentação (RFC 5737), ou seja, não pertencem a ninguém.
"""

import argparse
import json
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

# (ip, falhas, sucessos, risco esperado; None = não deve ser marcado como suspeito)
NORMAL = [
    ("203.0.113.10", 0, 4, None),  # só acertos
    ("203.0.113.11", 1, 5, None),  # um erro de senha, normal
    ("203.0.113.12", 4, 0, None),  # 4 falhas: logo abaixo do limite de 5
    ("203.0.113.13", 2, 3, None),
]
SUSPECT = [  # 5 a 9 falhas COM ao menos um sucesso -> médio
    ("198.51.100.20", 5, 2, "medium"),
    ("198.51.100.21", 7, 1, "medium"),
    ("198.51.100.22", 9, 3, "medium"),
]
BRUTE = [  # 10+ falhas, ou 5+ falhas sem nenhum sucesso -> alto
    ("192.0.2.30", 5, 0, "high"),  # limite mínimo do "alto" (sem sucesso)
    ("192.0.2.31", 12, 0, "high"),
    ("192.0.2.32", 25, 1, "high"),  # muitas falhas e um acerto no meio
    ("192.0.2.33", 60, 0, "high"),  # força bruta evidente
]
SCENARIOS = {
    "normal": NORMAL,
    "suspect": SUSPECT,
    "brute": BRUTE,
    "mixed": NORMAL + SUSPECT + BRUTE,
}


def build_events(name: str) -> list[dict]:
    events = []
    for ip, failed, success, _ in SCENARIOS[name]:
        events += [{"ip": ip, "login": "failed"}] * failed
        events += [{"ip": ip, "login": "success"}] * success
    random.Random(7).shuffle(events)  # ordem misturada, mas sempre a mesma
    return events


def post(url: str, events: list) -> tuple[int, object, float]:
    request = urllib.request.Request(
        url,
        data=json.dumps(events).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.loads(response.read())
            return response.status, body, time.perf_counter() - start
    except urllib.error.HTTPError as exc:
        return exc.code, None, time.perf_counter() - start
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return 0, None, time.perf_counter() - start


def run_scenario(base_url: str, name: str, with_ai: bool) -> int:
    events = build_events(name)
    url = f"{base_url}/analise" + ("?with_ai=true" if with_ai else "")
    status, body, elapsed = post(url, events)
    print(f"Cenário '{name}': {len(events)} eventos -> {url} (HTTP {status}, {elapsed:.2f}s)")
    if status != 200:
        print("A API não respondeu como esperado (status 0 = sem conexão).")
        return 1

    ai = None
    if with_ai:
        body, ai = body["suspects"], body["ai"]
    found = {item["Suspect IP"]: item for item in body}
    expected = {ip: (f, s, risk) for ip, f, s, risk in SCENARIOS[name] if risk}

    problems = 0
    if expected:
        print(f"\n{'IP':<16}{'falhas':>7}{'sucessos':>10}{'taxa':>7}  {'risco':<7}{'esperado':<9}")
    else:
        print("\nNenhum IP suspeito era esperado neste cenário.")
    for ip, (failed, success, risk) in expected.items():
        item = found.get(ip)
        ok = (
            item is not None
            and item["Try"] == failed
            and item["successful_attempts"] == success
            and item["risk"] == risk
        )
        problems += 0 if ok else 1
        if item:
            print(f"{ip:<16}{item['Try']:>7}{item['successful_attempts']:>10}"
                  f"{item['failure_rate']:>7}  {item['risk']:<7}{risk:<9}{'OK' if ok else 'DIVERGE'}")
        else:
            print(f"{ip:<16}{'-':>7}{'-':>10}{'-':>7}  {'-':<7}{risk:<9}NÃO DETECTADO")

    unexpected = set(found) - set(expected)
    for ip in unexpected:
        print(f"{ip:<16} marcado como suspeito, mas não era esperado")
    problems += len(unexpected)

    quiet = [ip for ip, _, _, risk in SCENARIOS[name] if not risk]
    if quiet:
        print(f"\nNão suspeitos (corretamente fora da lista): {', '.join(quiet)}")

    if ai:
        print(f"\nIA habilitada: {ai['enabled']}")
        print(f"Resumo: {ai.get('summary') or ai.get('detail')}")

    print("\nResultado:", "tudo conforme o esperado." if problems == 0 else f"{problems} divergência(s).")
    return 0 if problems == 0 else 1


def run_load(base_url: str, seconds: int, rps: float, workers: int) -> int:
    url = f"{base_url}/analise"
    names = ["normal"] * 5 + ["suspect"] * 3 + ["brute"] * 2  # mistura realista
    stats, latencies, lock = Counter(), [], threading.Lock()

    def one_request():
        events = build_events(random.choice(names))
        status, _, elapsed = post(url, events)
        with lock:
            stats[status] += 1
            latencies.append(elapsed)

    print(f"Gerando carga: ~{rps} req/s por {seconds}s em {url} (Ctrl+C para parar)")
    start = time.time()
    next_report = start + 10
    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            while time.time() - start < seconds:
                pool.submit(one_request)
                time.sleep(1 / rps)
                if time.time() >= next_report:
                    next_report += 10
                    with lock:
                        avg = sum(latencies) / len(latencies) if latencies else 0
                        print(f"[{int(time.time() - start):>4}s] status={dict(stats)} média={avg:.2f}s")
    except KeyboardInterrupt:
        print("\nInterrompido.")
    with lock:
        print(f"Final: status={dict(stats)}  (0 = sem conexão)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Envia cenários de logs para a API.")
    parser.add_argument("command", choices=[*SCENARIOS, "load"])
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--ai", action="store_true", help="usa ?with_ai=true")
    parser.add_argument("--seconds", type=int, default=180)
    parser.add_argument("--rps", type=float, default=3)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    if args.command == "load":
        return run_load(args.url, args.seconds, args.rps, args.workers)
    return run_scenario(args.url, args.command, args.ai)


if __name__ == "__main__":
    sys.exit(main())
