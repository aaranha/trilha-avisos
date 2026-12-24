# Trilha Avisos

**Python 3.11+ · Licença MIT · Processamento local · Sem dependências de execução**

O Trilha Avisos organiza avisos administrativos e judiciais que chegam fora de ordem.
A biblioteca distingue reenvios de novos eventos e separa os casos que precisam de revisão humana.

Imagine um pedido que recebe **duas exigências no mesmo dia**. Se você guardar apenas o tipo
e a data, pode perder a segunda. O Trilha Avisos usa a origem e o identificador de cada evento
para reconhecer reenvios e ordena o histórico pelo instante informado.

| Horário em UTC−03:00 | ID | Aviso | Resultado |
| --- | --- | --- | --- |
| 08:00 | `m1` | Exigência | Entra no histórico |
| 11:00 | `m2` | Em análise | Entra no histórico |
| 11:00 | `m2` | Mesmo aviso reenviado com horário `14:00Z` | Conta como reenvio |
| 15:30 | `m3` | Nova exigência | Entra no histórico como evento mais recente |

A tabela mostra o primeiro caso do [exemplo fictício](exemplos/avisos.json), em ordem cronológica.
O arquivo traz a segunda exigência primeiro para demonstrar que a ordem de chegada não muda o resultado.

> **Escopo** — A aplicação fornece uma lista JSON de avisos já estruturados. A biblioteca
> não acessa portais ou e-mails, não calcula prazos legais e não encerra tarefas.

**English overview** — A local Python library for ordering structured administrative and court notices.
It identifies retries, preserves distinct events and flags conflicting records for human review.
[Sample input](exemplos/avisos.json) · [Tests](tests/test_triagem.py) · [MIT license](LICENSE)

## Experimente com dados fictícios

Na raiz do repositório ou da distribuição de código-fonte extraída, execute o comando abaixo.
No Windows, você pode substituir `python` por `py -3.11` se essa versão estiver instalada.

```sh
python -m trilha_avisos exemplos/avisos.json
```

O exemplo completo inclui também uma publicação e uma intimação sem referência.
A saída contém apenas contagens.

```json
{
  "recebidos": 6,
  "eventos_no_historico": 4,
  "historicos": 2,
  "reenvios": 1,
  "retidos": 1,
  "grupos_para_revisao": {
    "conflito_de_id": 0,
    "sem_vinculo": 1,
    "possivel_duplicata": 0,
    "simultaneos": 0
  }
}
```

## Instalação e uso em Python

Para usar a biblioteca em outro projeto, ative um ambiente virtual e instale a partir
da pasta que contém `pyproject.toml`.

```sh
python -m pip install .
```

A construção requer setuptools 77 ou posterior. Também é possível instalar um wheel local
com pip. Os exemplos e os testes acompanham a distribuição de código-fonte.
Para testar só a instalação, use `echo [] | python -m trilha_avisos -` em um terminal UTF-8.

Este exemplo lê o mesmo arquivo e verifica a sequência de eventos do primeiro caso.

```python
from pathlib import Path
from trilha_avisos import Tipo, ler_lote, organizar

texto = Path("exemplos/avisos.json").read_text(encoding="utf-8")
resultado = organizar(ler_lote(texto))
historico = next(
    h for h in resultado.historicos
    if (h.origem, h.referencia) == ("inss_demo", "caso_A")
)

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
limite o tamanho antes de carregar dados em memória e separe os lotes por contexto.
Erros de leitura e validação encerram o comando com código 2.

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

## Testes e contribuições

```sh
python -m unittest discover -s tests -v
```

O [fluxo de testes](.github/workflows/testes.yml) usa Windows e Linux com Python 3.11 e 3.13.
Em cada ambiente, verifica o repositório, a distribuição de código-fonte extraída e
a instalação do wheel em um ambiente virtual limpo.

Para sugerir uma melhoria, descreva o comportamento esperado e inclua um exemplo
fictício que reproduza o problema. Não envie dados pessoais, mensagens reais ou
documentos de processos. Veja o [guia de contribuição](CONTRIBUTING.md).

## Licença

[MIT](LICENSE)
