"""Página do dataset no Hugging Face (README.md) e LICENSE.md, gerados a partir do catálogo.

São regravados junto com o catálogo. Só trazem informação estável (o início de cada tabela, não
o fim), para os arquivos não mudarem a cada coleta.

Licenças (decididas em 18/11/2026, ver docs/contexto.md): o que o projeto calcula fica sob
CC-BY-4.0; os dados de terceiros seguem os termos de cada fonte, e o projeto não concede direitos
sobre eles. Os termos citados em `SOURCES` foram lidos nas páginas das fontes em 15/12/2026; a
página de termos de dados de mercado da Coinbase não pôde ser lida automaticamente.
"""

from __future__ import annotations

from wimcg.catalog import Dataset

REPO = "https://github.com/Strutf/where-is-my-crypto-going"
KEY = "README.md"
LICENSE_KEY = "LICENSE.md"

# Fontes e o que os termos delas exigem. A ordem é a da seção de licenças.
SOURCES = {
    "project": {
        "name": "Where Is My Crypto Going? (este projeto)",
        "terms": "Creative Commons Attribution 4.0 (CC-BY-4.0)",
        "url": "https://creativecommons.org/licenses/by/4.0/",
        "rule": "uso livre, inclusive comercial, com crédito ao projeto (Victor Miranda Florido, "
        f"*Where Is My Crypto Going?*, {REPO}) e indicação de mudanças. Vale para o que o projeto "
        "calcula: grandes movimentos, estado do mercado, contagens de notícias por hora, previsões, "
        "verificações, modelos e relatórios.",
    },
    "coinbase": {
        "name": "Coinbase Exchange",
        "terms": "Market Data Terms of Use",
        "url": "https://www.coinbase.com/legal/market_data",
        "rule": "os preços e volumes vêm da API pública de dados de mercado da Coinbase, cujo uso está "
        "sujeito a esses termos. **Este projeto não concede nenhum direito sobre esses dados**: leia os "
        "termos da Coinbase antes de reutilizá-los.",
    },
    "alternative": {
        "name": "alternative.me (Crypto Fear & Greed Index)",
        "terms": "regras de uso do índice",
        "url": "https://alternative.me/crypto/fear-and-greed-index/",
        "rule": "exigem citar a alternative.me de forma visível (ao lado dos dados, quando exibidos); "
        "permitem uso comercial com essa atribuição; proíbem se passar pela alternative.me ou criar um "
        "serviço que se confunda com o dela. A página não trata de redistribuição; veja também "
        "https://alternative.me/terms/.",
    },
    "gdelt": {
        "name": "The GDELT Project",
        "terms": "Terms of Use do GDELT",
        "url": "https://www.gdeltproject.org/about.html",
        "rule": "uso e redistribuição livres, inclusive comerciais, desde que com citação ao GDELT "
        "Project e link para https://www.gdeltproject.org/.",
    },
    "outlets": {
        "name": "Veículos de imprensa",
        "terms": "direitos de cada veículo",
        "url": None,
        "rule": "os títulos e endereços das notícias pertencem aos veículos que as publicaram. O "
        "dataset guarda só o título e o link, nunca o texto da notícia.",
    },
}
_SHORT = {"project": "CC-BY-4.0", "coinbase": "termos da Coinbase", "alternative": "regras da alternative.me", "gdelt": "termos do GDELT", "outlets": "direitos dos veículos"}
_PARTITION = {"day": "dia", "month": "mês", "year": "ano"}
_SCHEDULE = {
    "realtime": "coletada a cada 15 min pelo GitHub Actions",
    "daily": "coletada uma vez por dia",
    "derived": "calculada pelo projeto a cada coleta",
    "manual": "carregada por um comando próprio",
}


def _front_matter(datasets: list[Dataset], starts: dict[str, str | None]) -> str:
    # Licença "other": cada tabela tem a sua (ver LICENSE.md); é o que ferramentas automáticas leem.
    lines = ["---", "pretty_name: Where Is My Crypto Going?", "license: other", "license_name: per-table-terms",
             f"license_link: {LICENSE_KEY}", "language:", "- pt", "tags:"]
    lines += [f"- {tag}" for tag in ("bitcoin", "cryptocurrency", "time-series", "news", "gdelt")]
    # Uma configuração por tabela, para o visualizador do Hugging Face. Só as que já têm dados:
    # uma pasta vazia faz o visualizador acusar erro.
    with_data = [ds for ds in datasets if starts.get(ds.id)]
    if with_data:
        lines.append("configs:")
    for ds in with_data:
        lines += [f"- config_name: {ds.id}", f'  data_files: "parquet/{ds.id}/*.parquet"']
    return "\n".join([*lines, "---"])


def _table(ds: Dataset, start: str | None) -> str:
    out = [f"### `{ds.id}`: {ds.title}", "", ds.description, ""]
    out.append(f"- **Fonte:** {ds.provider}")
    out.append(f"- **Cadência:** {ds.cadence}, {_SCHEDULE[ds.schedule]}")
    out.append(f"- **Desde:** {start[:10] if start else 'ainda sem dados'}")
    out.append(f"- **Arquivos:** `parquet/{ds.id}/`, um por {_PARTITION[ds.partition]}")
    out.append(f"- **Licença:** {ds.license} ({', '.join(_SHORT[k] for k in ds.sources)}; ver [Licenças e fontes](#licenças-e-fontes))")
    if ds.notes:
        out.append(f"- **Atenção:** {ds.notes}")
    out += ["", "| Coluna | Tipo | Unidade | Descrição |", "|---|---|---|---|"]
    out += [f"| `{f.name}` | {f.type} | {f.unit or ''} | {f.description} |" for f in ds.fields]
    return "\n".join(out)


def render(datasets: list[Dataset], starts: dict[str, str | None]) -> str:
    """Texto do README.md. `starts` traz o início da cobertura de cada tabela (ou None)."""
    tables = "\n\n".join(_table(ds, starts.get(ds.id)) for ds in datasets)
    return f"""{_front_matter(datasets, starts)}

# Where Is My Crypto Going?

*Open research data on Bitcoin price direction and the news around its large moves. The
documentation below is in Portuguese.*

Dados do projeto de pesquisa [Where Is My Crypto Going?]({REPO}), de Victor Miranda Florido
(UFF). O projeto estuda a **direção do Bitcoin** em 1 h, 4 h e 24 h e as **notícias em torno
dos grandes movimentos** do preço.

**Não é recomendação de investimento.** Nada aqui sugere compra ou venda.

## Como usar

Cada tabela é uma pasta de arquivos Parquet. Toda tabela tem uma coluna `time`, em UTC.

```python
import pandas as pd

hourly = pd.read_parquet("hf://datasets/Strutf/where-is-my-crypto-going/parquet/btc-usd-1h")
```

Também há uma cópia em JSON das tabelas pequenas, lida pelo site: `json/<tabela>/latest.json`
(últimos valores), `json/<tabela>/manifest.json` (cobertura) e `json/catalog.json` (este
catálogo, em formato de máquina).

A coleta roda no GitHub Actions a cada 15 minutos. O código, os testes e o histórico das
decisões estão no [repositório]({REPO}).

## Tabelas

{tables}

{license_section(datasets)}

## Como citar

Florido, V. M. *Where Is My Crypto Going?* {REPO}

E as fontes da tabela usada: The GDELT Project (https://www.gdeltproject.org/), alternative.me
(Crypto Fear & Greed Index) e Coinbase Exchange.
"""


def license_section(datasets: list[Dataset]) -> str:
    """Seção "Licenças e fontes", igual no README.md e no LICENSE.md."""
    used = [k for k in SOURCES if any(k in ds.sources for ds in datasets)]
    out = [
        "## Licenças e fontes",
        "",
        ("Este dataset junta dados de fontes diferentes, e **cada tabela segue a licença das suas "
        "fontes**. Não existe uma licença única para tudo."),
        "",
    ]
    for k in used:
        src = SOURCES[k]
        terms = f"[{src['terms']}]({src['url']})" if src["url"] else src["terms"]
        out.append(f"- **{src['name']}** ({terms}): {src['rule']}")
    out += ["", "| Tabela | Fontes | O que vale |", "|---|---|---|"]
    out += [f"| `{ds.id}` | {', '.join(SOURCES[k]['name'] for k in ds.sources)} | {ds.license} |" for ds in datasets]
    out += [
        "",
        f"O código do projeto (coleta, modelos, site) está sob a licença MIT, no [repositório]({REPO}).",
        "",
        ("Os dados e as previsões são fornecidos como estão, sem garantia de exatidão ou de "
        "disponibilidade. **Nada aqui é recomendação de investimento.**"),
    ]
    return "\n".join(out)


def render_license(datasets: list[Dataset]) -> str:
    """Texto do LICENSE.md (o mesmo da seção do README, para o link da licença)."""
    return f"# Where Is My Crypto Going? · licenças do dataset\n\n{license_section(datasets).split(chr(10), 1)[1].lstrip()}\n"
