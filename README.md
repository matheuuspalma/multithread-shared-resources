# Prática 2 — Recursos Compartilhados

Trabalho da disciplina **Programação de Aplicações de Alto Desempenho**.

O programa reproduz uma **condição de corrida** (*race condition*) em um
contador compartilhado e mostra como corrigi-la com `threading.Lock`.

## O problema

O incremento é uma operação de leitura-modificação-escrita:

```python
valor = contador      # leitura
# outra thread pode entrar aqui
contador = valor + 1  # cálculo + escrita
```

Se duas threads leem o mesmo valor antes de qualquer uma escrever, ambas
calculam o mesmo resultado e uma atualização é perdida. No exemplo do roteiro,
o contador vale 10, as duas threads escrevem 11, e o esperado era 12.

## Implementação

- `Contador.incrementar_sem_lock()` — executa os três passos sem proteção.
- `Contador.incrementar_com_lock()` — envolve os mesmos passos em `with lock:`.
- Entre a leitura e a escrita há um atraso artificial de **0,2 ms**. Ele serve
  apenas para ampliar a janela de corrida e tornar a falha reproduzível; **não
  é uma técnica de sincronização**.
- O programa repete cada cenário 3 vezes, conforme o roteiro.

## Como executar

Requisito: **Python 3.10+** (testado com Python 3.14.2). Só usa a biblioteca
padrão — não há dependências para instalar.

```bash
# 4 threads x 1000 incrementos, 3 execuções
python pratica2_recursos_compartilhados.py

# Exercício: aumenta a disputa para 8 threads
python pratica2_recursos_compartilhados.py --threads 8

# Opções disponíveis
python pratica2_recursos_compartilhados.py --threads 8 --iteracoes 2000 --repeticoes 5
```

No Windows, se os acentos aparecerem trocados no terminal:

```powershell
$env:PYTHONIOENCODING="utf-8"
```

## Resultados

### 4 threads × 1000 incrementos (esperado: 4000)

| Execução | Sem `Lock` | Com `Lock` | Esperado |
|---|---:|---:|---:|
| 1 | 1002 | 4000 | 4000 |
| 2 | 1001 | 4000 | 4000 |
| 3 | 1001 | 4000 | 4000 |
| **Perdas** | **2998 / 2999 / 2999** | **0** | — |

Tempo médio: **0,54 s** sem `Lock` e **2,22 s** com `Lock`.

### 8 threads × 1000 incrementos (esperado: 8000)

| Execução | Sem `Lock` | Com `Lock` | Esperado |
|---|---:|---:|---:|
| 1 | 1003 | 8000 | 8000 |
| 2 | 1002 | 8000 | 8000 |
| 3 | 1001 | 8000 | 8000 |
| **Perdas** | **6997 / 6998 / 6999** | **0** | — |

Tempo médio: **0,55 s** sem `Lock` e **4,42 s** com `Lock`.

## Análise

**Por que sem `Lock` o valor fica perto de 1000?**
Porque as threads leem o contador praticamente no mesmo instante. Em cada
rodada, todas leem o mesmo valor `v`, calculam `v + 1` e escrevem `v + 1`. O
contador avança uma unidade por rodada, não uma por thread. Como cada thread
faz 1000 iterações, o total fica próximo de 1000.

**Por que aumentar para 8 threads não aproxima o resultado de 8000?**
O número de rodadas continua sendo 1000, mas agora sete atualizações são
perdidas por rodada em vez de três. As perdas passam de ≈3000 para ≈7000:
mais concorrência aumenta o impacto da corrida.

**Por que com `Lock` o resultado é sempre exato?**
A exclusão mútua garante que leitura, cálculo e escrita sejam concluídos por
uma thread antes que outra entre na seção crítica.

**Por que com `Lock` o tempo é maior?**
O trecho protegido é serializado. O tempo passa a acompanhar o total de
incrementos (4000 ≈ 2,2 s; 8000 ≈ 4,4 s), enquanto sem proteção ele acompanha
apenas o número de rodadas (≈1000 ≈ 0,55 s). O `Lock` troca velocidade por
correção — e essa troca é necessária.

**Por que `join()` sozinho não resolve?**
`join()` apenas espera a thread terminar; ele não impede que duas threads
entrem ao mesmo tempo na seção crítica. A exclusão mútua é responsabilidade do
`Lock`. `join()` sincroniza o ciclo de vida da thread; o `Lock` sincroniza o
acesso ao dado.

## Estrutura

```
pratica2_recursos_compartilhados.py   # programa principal
resultados/                           # saídas reais das execuções
  pratica2_4threads.txt
  pratica2_8threads.txt
README.md
LICENSE
```

## Licença

Este projeto está licenciado sob a **GNU General Public License v3.0**.
Consulte o arquivo [LICENSE](LICENSE).
