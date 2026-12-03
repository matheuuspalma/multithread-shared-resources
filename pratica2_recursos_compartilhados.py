"""
Prática 2 — Recursos compartilhados
Disciplina: Programação de Aplicações de Alto Desempenho
Tema: Threads e sincronização

Objetivo
--------
Reproduzir uma condição de corrida (race condition) em um contador
compartilhado e corrigi-la com threading.Lock.

O incremento é uma operação de leitura-modificação-escrita:

    valor = contador      # lê
    contador = valor + 1  # calcula e escreve

Sem exclusão mútua, duas threads podem ler o mesmo valor antes de
qualquer uma escrever o resultado — uma atualização é perdida.

O pequeno atraso entre a leitura e a escrita (--atraso) existe apenas
para tornar a falha visível e reproduzível. Ele NÃO é uma técnica de
sincronização.

Uso
---
    python pratica2_recursos_compartilhados.py
    python pratica2_recursos_compartilhados.py --threads 8
    python pratica2_recursos_compartilhados.py --repeticoes 5 --atraso 0.0005

Saída esperada
--------------
    Com 4 threads x 1000 incrementos, o valor correto é 4000.
    Sem Lock, o total fica próximo de 1000 (uma atualização perdida
    por "rodada" de leitura simultânea) e varia entre execuções.
    Com Lock, o total é sempre 4000.
"""

from __future__ import annotations

import argparse
import sys
import threading
from time import perf_counter, sleep

ATRASO_PADRAO = 0.0002  # 0,2 ms entre leitura e escrita (só para evidenciar a corrida)


class Contador:
    """Contador compartilhado com incremento sem e com proteção por Lock."""

    def __init__(self) -> None:
        self.valor = 0

    def incrementar_sem_lock(self, atraso: float) -> None:
        valor_lido = self.valor      # LEITURA
        sleep(atraso)                # janela de corrida (NÃO é sincronização)
        self.valor = valor_lido + 1  # CÁLCULO + ESCRITA

    def incrementar_com_lock(self, lock: threading.Lock, atraso: float) -> None:
        with lock:                   # seção crítica: só uma thread por vez
            valor_lido = self.valor
            sleep(atraso)
            self.valor = valor_lido + 1


def trabalhador(
    contador: Contador,
    iteracoes: int,
    atraso: float,
    lock: threading.Lock | None,
) -> None:
    """Executa ``iteracoes`` incrementos, com ou sem Lock."""
    if lock is None:
        for _ in range(iteracoes):
            contador.incrementar_sem_lock(atraso)
    else:
        for _ in range(iteracoes):
            contador.incrementar_com_lock(lock, atraso)


def executar(
    qtd_threads: int,
    iteracoes: int,
    atraso: float,
    usar_lock: bool,
) -> tuple[int, float]:
    """Cria as threads, espera todas com join() e devolve (valor, tempo)."""
    contador = Contador()
    lock = threading.Lock() if usar_lock else None
    threads = [
        threading.Thread(
            target=trabalhador,
            args=(contador, iteracoes, atraso, lock),
            name=f"T{i + 1}",
        )
        for i in range(qtd_threads)
    ]

    inicio = perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    total = perf_counter() - inicio

    return contador.valor, total


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prática 2 — condição de corrida e proteção com Lock."
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=4,
        help="quantidade de threads (padrão: 4).",
    )
    parser.add_argument(
        "--iteracoes",
        type=int,
        default=1000,
        help="incrementos por thread (padrão: 1000).",
    )
    parser.add_argument(
        "--repeticoes",
        type=int,
        default=3,
        help="quantas vezes cada cenário é executado (padrão: 3).",
    )
    parser.add_argument(
        "--atraso",
        type=float,
        default=ATRASO_PADRAO,
        help="atraso em segundos entre leitura e escrita (padrão: 0.0002).",
    )
    args = parser.parse_args()

    esperado = args.threads * args.iteracoes
    print("=" * 68)
    print("PRÁTICA 2 — RECURSO COMPARTILHADO")
    print("=" * 68)
    print(f"Threads.........: {args.threads}")
    print(f"Incrementos/thread: {args.iteracoes}")
    print(f"Total esperado..: {esperado}")
    print(f"Atraso artificial: {args.atraso * 1000:.3f} ms (apenas para expor a corrida)")

    resultados_sem: list[int] = []
    resultados_com: list[int] = []
    tempos_sem: list[float] = []
    tempos_com: list[float] = []

    print("\n" + "-" * 68)
    print(f"{'Execução':^9} | {'Sem Lock':^12} | {'Com Lock':^12} | {'Esperado':^10}")
    print("-" * 68)

    for i in range(1, args.repeticoes + 1):
        sem_lock, tempo_sem = executar(
            args.threads, args.iteracoes, args.atraso, usar_lock=False
        )
        com_lock, tempo_com = executar(
            args.threads, args.iteracoes, args.atraso, usar_lock=True
        )
        resultados_sem.append(sem_lock)
        resultados_com.append(com_lock)
        tempos_sem.append(tempo_sem)
        tempos_com.append(tempo_com)

        print(
            f"{i:^9} | {sem_lock:^12} | {com_lock:^12} | {esperado:^10}"
        )

    print("-" * 68)
    print(
        f"\nSem Lock -> valores: {resultados_sem} | "
        f"perdas: {[esperado - v for v in resultados_sem]}"
    )
    print(
        f"Com Lock -> valores: {resultados_com} | "
        f"perdas: {[esperado - v for v in resultados_com]}"
    )
    print(
        f"\nTempo médio sem Lock: {sum(tempos_sem) / len(tempos_sem):.2f} s | "
        f"com Lock: {sum(tempos_com) / len(tempos_com):.2f} s"
    )

    if all(v == esperado for v in resultados_com):
        print("\n✓ Com Lock o resultado foi consistente em todas as execuções.")
    if any(v != esperado for v in resultados_sem):
        print("✗ Sem Lock houve perda de atualizações (condição de corrida).")

    print(
        "\nPor que join() sozinho não resolve?\n"
        "  join() apenas espera a thread terminar; ele não impede que duas\n"
        "  threads entrem ao mesmo tempo na seção crítica. A exclusão mútua\n"
        "  é responsabilidade do Lock.\n"
        "\nO atraso entre leitura e escrita não é sincronização: ele apenas\n"
        "  aumenta a janela em que a corrida acontece."
    )

    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
