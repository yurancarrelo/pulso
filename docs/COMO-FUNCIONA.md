# Como funciona o pulso

Este documento percorre o código ficheiro a ficheiro. O objetivo é que, depois de o ler com o código ao lado, se consiga explicar cada parte.

## Visão geral

```
alvos.json ──► measure.py ──► history.py ──► page.py ──► index.html
                   │
                   └────────► table.py ──► terminal
```

`__main__.py` é a cola: lê os argumentos e chama os outros módulos por esta ordem.

## `pulso/measure.py`

- `connect_ms(host, port)` regista o instante com `time.perf_counter()`, abre uma ligação com `socket.create_connection` e devolve a diferença em milissegundos. Usa-se `perf_counter` e não `time.time` porque é um relógio monotónico: nunca anda para trás se a hora do sistema for acertada a meio.
- `summarise(samples, failures)` reduz as amostras a cinco números: mediana, mínimo, máximo, falhas e total. Se nenhuma amostra respondeu, a mediana é `None`.
- `measure_target(target, samples, pause, connect, sleep)` repete a medição. Uma falha de rede levanta `OSError` (o `timeout` e o erro de DNS são subclasses), que é contada como falha em vez de rebentar o programa.

Os parâmetros `connect` e `sleep` têm por omissão as funções reais, mas os testes passam funções falsas. Chama-se a isto *injeção de dependências* e é o que permite testar sem rede.

## `pulso/history.py`

O histórico é um ficheiro JSON com esta forma:

```json
{"medicoes": [
  {"quando": "2026-12-05T00:17:03+00:00",
   "alvos": {"GitHub": {"mediana": 77.5, "min": 52.2, "max": 134.7, "falhas": 0, "amostras": 5}}}
]}
```

- `load` devolve uma lista vazia se o ficheiro não existir ou estiver estragado. Na primeira execução ainda não há histórico, e isso não é um erro.
- `append` devolve uma lista **nova** com a medição acrescentada e corta para as últimas 168 com `[-limit:]`. Não altera a lista recebida, o que torna a função fácil de testar.
- `series` extrai a mediana de um alvo em cada medição; `availability` calcula a percentagem de amostras com resposta.

## `pulso/table.py`

Calcula a largura de cada coluna (`max(len(...))`) e alinha o nome à esquerda e os números à direita com `ljust` e `rjust`.

## `pulso/page.py`

Gera a página inteira como uma *string*.

- `CSS` define as cores como variáveis (`--bg`, `--ink`, …). O modo escuro troca só os valores dessas variáveis dentro de `@media (prefers-color-scheme: dark)`.
- `sparkline` desenha o gráfico. Para cada valor calcula um ponto: o `x` avança um passo fixo, o `y` é a posição do valor entre o mínimo e o máximo. Um `None` (medição falhada) interrompe a linha e desenha uma marca amarela na base.
- `target_row` monta a linha de um alvo: nome, último valor, gráfico e percentagem de respostas.
- `render` junta tudo. O parâmetro `scheme` força o modo claro ou escuro e existe só para tirar as capturas de ecrã.

Todos os nomes passam por `html.escape` antes de entrarem no HTML, para um nome com `<` ou `&` não partir a página.

## `pulso/__main__.py`

Um ficheiro com este nome é o que o Python executa em `python3 -m pulso`. Usa o `argparse` para ler as opções e devolve 0 se correu bem ou 1 se houve erro de utilização.

## `.github/workflows/`

- `ci.yml` corre os testes em cada *push*, em duas versões do Python.
- `pagina.yml` corre de hora a hora (`cron: "17 * * * *"`). Descarrega o histórico da página publicada com o `curl`, mede, e publica com as ações oficiais do GitHub Pages. O `|| echo` depois do `curl` faz com que a falta de histórico não pare o workflow.

## Os testes

Estão em `tests/test_pulso.py`, organizados numa classe por módulo. `fake_connect([10.0, None, 30.0])` cria uma função que finge ligações de 10 ms, uma falha e 30 ms. Os testes do histórico escrevem numa pasta temporária criada com `tempfile.TemporaryDirectory`.

## Perguntas que podem surgir numa entrevista

- **Porque a mediana?** Porque resiste a valores extremos. Com amostras de 10, 11, 12, 13 e 900 ms, a média dá 189 ms e a mediana 12 ms.
- **Como testas código que depende da rede?** Passando a função de ligação como parâmetro e substituindo-a por uma falsa.
- **Onde fica guardado o histórico?** Na própria página publicada. Cada execução descarrega-o, acrescenta e volta a publicar.
- **O que acontece se um sítio estiver em baixo?** A ligação falha com `OSError`, conta como falha, e a página mostra «sem resposta».
