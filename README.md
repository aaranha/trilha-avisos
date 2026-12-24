# Trilha Avisos

Biblioteca Python para organizar avisos administrativos e judiciais recebidos fora de ordem.
Um reenvio aparece uma só vez no histórico. Uma nova exigência permanece visível, mesmo
que já tenha havido outra no mesmo dia. As ambiguidades ficam disponíveis para revisão.

**Python 3.11 ou superior · sem dependências de execução · processamento local**

## Experimente em um minuto

Abra o repositório clonado ou extraia a distribuição de código-fonte.
Abra um terminal na pasta que contém este README e a pasta exemplos.
No Windows, se necessário, substitua `python` por `py -3.12`.

```sh
python -m trilha_avisos exemplos/avisos.json
python -m unittest discover -s tests -v
```

O exemplo fictício contém seis entradas. Quatro eventos formam dois históricos,
um reenvio é contado à parte e uma intimação sem referência fica retida.
Para usar em outro projeto, instale com `python -m pip install .` em um ambiente
virtual. A construção a partir do código requer setuptools 77 ou posterior.
Também é possível instalar um arquivo wheel local com pip. O wheel contém a biblioteca
e a licença. Para rodar os testes e a demonstração acima, use o código-fonte.
Com apenas a biblioteca instalada, teste uma lista vazia no terminal com o comando
`echo [] | python -m trilha_avisos -` em um ambiente com entrada UTF-8.

## Uso em Python

```python
from pathlib import Path
from trilha_avisos import Tipo, ler_lote, organizar

lote = ler_lote(Path("exemplos/avisos.json").read_text(encoding="utf-8"))
resultado = organizar(lote)
historico = next(h for h in resultado.historicos if h.referencia == "caso_A")

assert [a.tipo for a in historico.eventos] == [
    Tipo.EXIGENCIA, Tipo.EM_ANALISE, Tipo.EXIGENCIA
]
assert historico.ultimo is not None
assert historico.ultimo.prazo_informado is None
assert resultado.resumo()["reenvios"] == 1
assert resultado.revisoes[0].motivo.value == "sem_vinculo"
```

## Contrato de entrada

A entrada é uma lista JSON UTF-8 de objetos. Cada objeto representa um evento.
Para converter um dicionário individual, use `Aviso.de_registro(dados)`.
O formato é próprio da biblioteca. A conversão dos formatos de cada provedor
fica a cargo da aplicação que prepara o lote.

| Campo | Regra | Exemplo fictício |
| --- | --- | --- |
| origem | Identifica o sistema e o escopo em que o ID é único | `fonte_A` |
| id_aviso | Identificador estável do evento dentro da origem | `aviso_08` |
| instante | Data e hora com segundos, fração opcional até seis casas e fuso explícito | `2025-03-04T18:30:00Z` |
| tipo | Um de `exigencia`, `em_analise`, `publicacao`, `intimacao` ou `outro` | `publicacao` |
| referencia | Opcional. Identifica o assunto dentro da origem. Ausente ou nula exige revisão | `caso_A` |
| prazo_informado | Opcional. Apenas a data civil transcrita da origem ou nula | `2025-03-20` |

Use identificadores substitutos de 1 a 80 caracteres ASCII entre letras, dígitos,
hífen e sublinhado. Maiúsculas e minúsculas diferem. Para uma mensagem com mais
de um evento, forneça um identificador estável para cada evento. Adote a mesma
definição de instante em toda a origem. Não substitua o instante original pela hora de importação.

O leitor rejeita campos extras, chaves repetidas, datas inválidas, horas sem fuso e
o deslocamento desconhecido `-00:00`. Qualquer registro inválido interrompe o lote
com `ValueError`. No terminal, use `-` para ler da entrada padrão. O limite do
terminal é 8 MiB. A função `ler_lote` não aplica esse limite. Em integrações,
limite o tamanho antes de carregar dados em memória e separe os lotes por contexto. Erros de leitura e validação encerram o comando com código 2.

## Como interpretar os resultados

| Situação | Comportamento |
| --- | --- |
| Mesma origem, mesmo ID e dados equivalentes após conversão para UTC | Uma ocorrência mantida. Cópias contam como reenvios |
| Mesmo par origem e ID com versões divergentes | Todas as versões distintas ficam retidas em `conflito_de_id`, inclusive se a referência mudar |
| Referência ausente sem conflito de ID | Evento retido em `sem_vinculo` |
| Mesmo assunto, instante, tipo e prazo, com IDs diferentes | Ambos permanecem no histórico com sinalização de `possivel_duplicata` |
| Mesmo assunto e instante com tipos ou prazos diferentes | O grupo permanece no histórico com sinalização de `simultaneos` |
| Eventos em horários diferentes, ainda que do mesmo tipo | Histórico preservado em ordem cronológica |

Cada histórico usa o par origem e referência. Em empate, o ID organiza a exibição.
Se o último horário tiver vários eventos, `ultimo` retorna `None`.
Quando há conflitos retidos, o último evento aceito pode estar desatualizado.
Confira `resultado.revisoes` antes de decidir sobre o caso. Um grupo simultâneo
pode conter um subconjunto de possíveis duplicatas. As contagens de grupos não devem
ser somadas às de eventos. O total recebido é a soma de eventos no histórico,
reenvios e eventos retidos.

## Limites e privacidade

- A biblioteca opera sobre um lote em memória, sem rede, banco, telemetria ou gravação automática.
  Para identificar reenvios entre lotes, passe à função o conjunto acumulado de entradas originais.
- A aplicação de origem deve substituir identificadores reais por códigos opacos antes da leitura.
  A validação de formato não anonimiza dados. Não use nomes, números de documentos,
  processos reais, mensagens, links ou anexos em exemplos, relatórios de erro ou testes.
- O terminal exibe somente contagens. A API em Python conserva os metadados recebidos
  para revisão. Restrinja o acesso aos resultados. A representação de um aviso oculta
  seus campos, mas serializadores como `dataclasses.asdict` ainda os incluem. Use apenas
  `resultado.resumo()` em relatórios que precisem somente de contagens.
- Uma data explícita pertence ao aviso. A biblioteca não calcula vencimentos, interpreta
  efeitos jurídicos, acessa portais, verifica cumprimento nem encerra tarefas.

Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para contribuir. Licença [MIT](LICENSE).
