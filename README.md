<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/capa-pulso-dark.svg">
  <img src="docs/capa-pulso-light.svg" width="100%" alt="pulso: monitor de latência com página de estado">
</picture>

# pulso

[![CI](https://github.com/yurancarrelo/pulso/actions/workflows/ci.yml/badge.svg)](https://github.com/yurancarrelo/pulso/actions/workflows/ci.yml)

Mede quanto tempo demora a abrir uma ligação a uma lista de sítios e publica o resultado numa página de estado estática, atualizada de hora a hora pelo GitHub Actions.

**Página ao vivo:** <https://yurancarrelo.github.io/pulso/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/captura-escuro.png">
  <img src="docs/captura-claro.png" width="100%" alt="Página de estado do pulso: para cada sítio, a mediana em milissegundos, um gráfico da evolução e a percentagem de respostas">
</picture>

A captura mostra 14 medições reais feitas de seguida a partir do meu portátil, em Aveiro, a 4 de dezembro de 2026.

## O que faz

- Lê os alvos de um ficheiro `alvos.json` (nome, host e porta).
- Abre várias ligações TCP a cada um, com uma pausa entre elas, e calcula a mediana, o mínimo e o máximo em milissegundos.
- Mostra uma tabela no terminal.
- Acumula as medições num ficheiro JSON, limitado às últimas 168 (uma semana, de hora a hora).
- Gera uma página HTML única, sem JavaScript nem ficheiros externos, com modo claro e escuro.

Só usa a biblioteca-padrão do Python. Não há nada para instalar.

## Usar

Precisa de Python 3.10 ou superior.

```bash
git clone https://github.com/yurancarrelo/pulso.git
cd pulso
python3 -m pulso medir
```

```
ALVO                     MEDIANA      MÍN       MÁX  FALHAS
GitHub                  161,7 ms  51,5 ms  226,6 ms     0/5
Universidade de Aveiro   20,6 ms  19,9 ms   81,8 ms     0/5
Wikipédia               105,4 ms  52,1 ms  110,9 ms     0/5
Cloudflare               18,2 ms  15,7 ms   62,0 ms     0/5
```

(Saída real, na minha ligação de casa.)

Para acumular histórico e gerar a página:

```bash
python3 -m pulso medir --historico historico.json --pagina index.html
```

| Opção | Para que serve |
|---|---|
| `--alvos FICHEIRO` | Ficheiro com os alvos. Por omissão, `alvos.json`. |
| `--historico FICHEIRO` | Onde acumular as medições. Sem esta opção, nada é guardado. |
| `--pagina FICHEIRO` | Página HTML a gerar. |
| `--amostras N` | Ligações por alvo, entre 1 e 20. Por omissão, 5. |

`python3 -m pulso pagina --historico historico.json --pagina index.html` gera a página sem medir de novo.

### Alvos

```json
[
  {"nome": "GitHub", "host": "github.com", "porta": 443}
]
```

## Como é publicada a página

O workflow [`pagina.yml`](.github/workflows/pagina.yml) corre de hora a hora:

1. descarrega o `historico.json` que a execução anterior publicou;
2. mede e acrescenta uma entrada;
3. publica a página e o histórico no GitHub Pages.

O histórico vive na própria página publicada, por isso o workflow não faz commits: o repositório só muda quando o código muda.

## Decisões

- **Mediana em vez de média.** Uma única ligação lenta desloca muito a média; a mediana mostra o valor típico. O máximo continua visível na tabela.
- **Ligação TCP em vez de `ping`.** O ICMP precisa de permissões de administrador e é bloqueado em muitas redes. Abrir uma ligação à porta 443 funciona em todo o lado e mede o que um navegador sente primeiro.
- **Poucas amostras, com pausa.** Cinco ligações por alvo e por hora. O objetivo é observar, não pôr carga em ninguém.
- **Sem JavaScript.** Os gráficos são SVG gerados em Python. A página abre em qualquer navegador e pesa poucos kB.
- **Funções injetáveis.** `measure_target` recebe a função que abre a ligação e a função de pausa, para os testes correrem sem rede e sem esperar.

A explicação ficheiro a ficheiro está em [docs/COMO-FUNCIONA.md](docs/COMO-FUNCIONA.md).

## Testes

```bash
python3 -m unittest
```

São 27 testes, sem acesso à rede. No GitHub Actions correm em Python 3.10 e 3.13.

## Limitações

- As medições publicadas partem dos servidores do GitHub Actions. Não dizem nada sobre a latência de casa de ninguém.
- O `schedule` do GitHub Actions não é pontual: as execuções podem atrasar-se ou ser saltadas quando a plataforma está ocupada.
- Mede só o tempo de abertura da ligação TCP. Não inclui o TLS nem a resposta HTTP, e a primeira amostra inclui a resolução DNS.
- Se a página publicada ficar inacessível no momento da execução, o histórico recomeça do zero.

## Licença

[MIT](LICENSE).
