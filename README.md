# Where Is My Crypto Going?

Previsão experimental da **direção do Bitcoin** (sobe ou desce) e análise das **notícias por
trás dos grandes movimentos**, com dados abertos, avaliação honesta contra referências
simples e tudo publicado de forma reprodutível.

> **Não é recomendação de investimento.** As previsões são experimentais, feitas para estudo
> e pesquisa. O preço de criptomoedas é muito volátil, e nenhum resultado passado garante
> resultado futuro.

## Autoria

**Victor Miranda Florido**

- Graduação em Ciência da Computação, Universidade Federal Fluminense (UFF)
- ORCID: [0009-0002-4580-2122](https://orcid.org/0009-0002-4580-2122)
- [Currículo Lattes](https://lattes.cnpq.br/6491049181958052)

Projeto irmão do [Future Space](https://github.com/Strutf/future-space) (DOI
[10.5281/zenodo.24119038](https://doi.org/10.5281/zenodo.24119038)), do qual reaproveita a
arquitetura de coleta e publicação.

## Perguntas

1. **Direção:** o preço do BTC daqui a 1 h, 4 h e 24 h estará acima ou abaixo do atual? O
   modelo responde com uma probabilidade, por exemplo "58% de chance de subir", e não só com
   "sobe" ou "desce".
2. **Tamanho:** quanto vai variar? É a segunda medida, que diz se a previsão chegou perto do
   que aconteceu.
3. **Notícias:** o que se noticiou **antes, durante e depois** de cada grande movimento? As
   notícias publicadas antes ajudam a prever a direção?

## Arquitetura

Mesmo esquema do Future Space, todo em planos gratuitos. Nenhum servidor roda continuamente.

```mermaid
flowchart LR
    subgraph Fontes
        BN["Binance Vision<br/>velas de 1 min"]
        GD["GDELT<br/>notícias do mundo"]
    end
    subgraph Actions["GitHub Actions (a cada 15 min)"]
        Coleta["Coleta"]
        Moves["Grandes movimentos"]
        News["Notícias por movimento"]
        Modelo["Modelo de direção<br/>(fase 3)"]
    end
    HF[("Hugging Face<br/>dados + modelos")]
    API["API + site<br/>(fase 4)"]
    Fontes --> Coleta --> HF
    HF --> Moves --> HF
    HF --> News --> HF
    HF --> Modelo --> HF
    HF --> API
```

**Granularidade e frequência:**

- **Dados de preço:** granularidade de 1 minuto. O histórico vem dos arquivos do Binance Vision; as
  velas do dia corrente vêm do endereço público de dados de mercado da Binance e são trocadas
  pelas do arquivo diário quando ele sai.
- **Coletas e previsões:** a cada 15 minutos, que é o ritmo do GDELT. Previsões a cada minuto
  exigiriam um servidor ligado o tempo todo, fora do esquema gratuito.

## Fases

| Fase | O que entrega | Situação |
|---|---|---|
| **1. Dados e grandes movimentos** | coleta do preço (1 min); detecção dos grandes movimentos; notícias de antes, durante e depois de cada um | **implementada** |
| 2. Mais variáveis | notícias e clima global ao vivo pelos arquivos brutos do GDELT; derivativos (financiamento, contratos em aberto); blockchain (mempool.space); macro (FRED) | planejada |
| 3. Modelo de direção | probabilidade de alta em 1 h, 4 h e 24 h, e retorno previsto; avaliação contra as referências | **primeira comparação feita** (ver abaixo) |
| 4. API e site | previsões ao vivo, linha do tempo "o que moveu o Bitcoin", verificação pública | planejada |

## Fontes de dados (fase 1)

| Dataset | Fonte | O que fornece | Cadência | Cobertura |
|---|---|---|---|---|
| `btc-usdt-1m` | [Binance Vision](https://data.binance.vision/) | abertura, máxima, mínima, fechamento e volume do BTC/USDT | 1 min | ago/2017– |
| `btc-usdt-1h` | este projeto | as velas de 1 minuto agrupadas por hora (o que o gráfico do site lê) | 1 h | ago/2017– |
| `market-state` | este projeto | estado do mercado a cada hora: volatilidade contra o último ano, regime de alta ou baixa, queda desde o pico | 1 h | ago/2017– |
| `big-moves` | este projeto | grandes movimentos detectados nas velas | evento | set/2017– |
| `move-news` | [GDELT DOC 2.0](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) | notícias em inglês sobre bitcoin e cripto em torno de cada movimento | evento | a depender da cobertura do GDELT |
| `gkg-hourly` | [GDELT GKG](https://www.gdeltproject.org/data.html#rawdatafiles) | notícias por hora: total, tom médio, as de bitcoin e as de assuntos do mundo (juros, bolsas, regulação, ataques hackers, guerras, sanções) | 1 h | fev/2015– |
| `btc-news` | [GDELT GKG](https://www.gdeltproject.org/data.html#rawdatafiles) | cada notícia marcada com o tema de bitcoin: título, endereço, veículo, idioma, tom e assuntos | 15 min | nov/2026– |

Todas são gratuitas e não exigem cadastro.

O preço vinha da Coinbase até 15/12/2026. Os termos de dados de mercado dela proíbem redistribuir
os dados e o que deriva deles, exibi-los num site e usá-los para treinar modelos sem autorização
por escrito; por isso a fonte passou a ser o Binance Vision, que publica o histórico sob CC BY-NC-SA
4.0. O par é BTC/USDT: o USDT é atrelado ao dólar, mas não é o dólar. A API principal da Binance
recusa os servidores do GitHub Actions (nos EUA); os arquivos do Binance Vision e o endereço só de
dados de mercado (data-api.binance.vision) respondem normalmente (testado em
`.github/workflows/binance-probe.yml`).

O índice Fear & Greed da alternative.me fica fora do dataset: os termos dela não autorizam
redistribuir os valores. A pesquisa local o baixa direto da fonte (`wimcg ml-data`).

## Metodologia

### Grandes movimentos

Um movimento na escala de *s* horas (1 h ou 24 h) termina na hora *t* quando a variação entre
*t − s* e *t* passa de **3 vezes a volatilidade típica**.

- **Volatilidade típica:** é o desvio-padrão dos retornos horários nos 30 dias que terminam no
  **início** do movimento, multiplicado por √*s*. Assim, nada do próprio movimento entra no
  limiar.
- **Agrupamento:** horas seguidas acima do limiar, no mesmo sentido, formam um único
  movimento, representado pela hora de maior variação relativa.
- **Por que um critério relativo:** "5% em um dia" era comum em 2018 e é raro hoje. Medir em
  vezes a volatilidade típica torna os períodos comparáveis.

### Notícias de cada movimento

Para cada movimento, o GDELT é consultado em três janelas:

| Fase | Janela | Interpretação |
|---|---|---|
| `before` | 24 h antes do início | candidatas a causa: o que interessa para prever |
| `during` | do início ao fim | notícia e preço reagindo juntos |
| `after` | 24 h depois do fim | em geral, a imprensa explicando o que já aconteceu |

Num teste com a queda de −14% de 05/02/2026, a maioria das manchetes do próprio dia
descrevia a queda ("crash accelerates", "what's going on?"). Separar as fases evita
confundir explicação a posteriori com causa.

**Categorias de causa** (por palavras-chave no título; uma notícia pode ter várias):

- macro (juros, inflação, Fed);
- regulação;
- ETF e fluxo institucional;
- segurança (hack, falência, fraude);
- geopolítica (guerra, sanções, acordos de paz, tarifas);
- liquidações e alavancagem.

**Movimentos sem notícia de causa** também são um resultado. Muitas quedas fortes vêm de
cascatas de liquidação de posições alavancadas. Os dados de derivativos da fase 2 servem para
identificá-las.

**Limites do GDELT:**

- aceita uma consulta a cada 5 s por IP e devolve 429 acima disso. A coleta espera 6 s entre
  consultas e 60 s depois de um 429;
- cada consulta traz até 250 notícias, as mais relevantes da janela;
- o horário registrado é quando o GDELT viu a notícia, que pode ser minutos depois da
  publicação.

**Duas formas de acesso ao GDELT:**

| Uso | Fonte | Por quê |
|---|---|---|
| Histórico dos grandes movimentos (fase 1) | API de busca (DOC 2.0), rodando localmente com paciência | buscar uma janela antiga nos arquivos brutos exigiria baixar ~700 MB por movimento |
| Notícias ao vivo (fase 2) | [arquivos brutos GKG](http://data.gdeltproject.org/gdeltv2/lastupdate.txt), a cada 15 min | são arquivos estáticos, sem limite de requisições |

A API de busca limita por IP. Num teste, este IP ficou bloqueado por vários minutos depois
de poucas consultas, e os servidores do GitHub Actions compartilham IPs. Por isso a coleta
ao vivo usa os arquivos brutos.

Nos arquivos brutos, as notícias de cripto vêm marcadas com o tema `ECON_BITCOIN`. Eles
também trazem os temas de todas as notícias do mundo, como conflito armado, desastre natural
e acordos de paz. Isso permite medir o "clima global" a cada 15 minutos como variável do
modelo.

### Primeira comparação de modelos (fase 3)

> Os números abaixo foram calculados com os preços da Coinbase, antes da troca de fonte, e serão
> refeitos com os da Binance.

Três famílias de modelos, avaliadas mês a mês de jan/2019 a out/2026, cada uma treinada só com os
3 anos anteriores ao mês testado: gradient boosting, uma rede neural densa e uma rede recorrente
que lê as últimas 168 horas. Cada uma com quatro conjuntos de variáveis: só preço; + estado do
mercado; + Fear & Greed; + notícias. Números completos, com intervalos de confiança, em
[`research/results/direction_eval.md`](research/results/direction_eval.md).

- **1 h:** todos os modelos de preço acertam ~54%, contra 50,7% de "sempre alta". Mas uma regra
  trivial, dizer o contrário da última hora, já acerta 53,1%: os modelos ganham só ~1 ponto dela.
  O ganho cai com o tempo (55% em 2019-2020, 52,4% em 2025-2026), e o retorno médio na direção
  prevista é de 0,8 pb por hora antes de custos, negativo em 2025-2026, muito abaixo de qualquer
  taxa de negociação. A reversão de curto prazo é real, mas pequena e sumindo.
- **4 h:** ~53,7% contra 51,1% de "sempre alta", mas igual à regra de inverter (53,2%); a
  probabilidade não é melhor que a taxa de alta da janela de treino.
- **24 h:** nenhum modelo supera "sempre alta" (52,2%). As probabilidades são piores que a taxa de
  alta da janela de treino (Brier skill de −2% a −17%): os modelos se ajustam a padrões que não
  se repetem no mês seguinte.
- **Grupos de variáveis:** estado do mercado, Fear & Greed e notícias não acrescentam nada ao
  gradient boosting. Nas redes neurais, pioram: mais variáveis, mais ajuste ao ruído (a rede
  simples cai de 54,1% para 52,5% em 1 h com as notícias).
- **Redes neurais:** não superam o gradient boosting. A rede de sequência, que lê as últimas 168
  horas, empata com a rede simples sobre as mesmas variáveis: ler a sequência não acrescentou nada.

**Conclusão:** não há sinal de direção aproveitável nestes dados e horizontes. É o resultado
esperado para um mercado líquido e fica publicado assim. Para reproduzir:
`pip install -e ".[ml,nn]" && wimcg ml-data && wimcg ml-eval && wimcg ml-report`.

### Previsões publicadas e verificação

A partir das comparações, o projeto publica dois modelos de gradient boosting, para 1, 4 e 24 h:

- **direção**, só com as variáveis de preço e com a regularização escolhida por horizonte numa
  validação temporal (desde 18/11/2026). A vantagem sobre regras simples é pequena (cerca de 1
  ponto; em 4 h, a primeira com intervalo de confiança acima de zero contra a regra de inverter) e
  fica publicada para ser conferida ao vivo, com transparência
  ([resultados](research/results/research_eval.md));
- **volatilidade** (o quanto o preço vai oscilar): na avaliação de 2019 a 2026, erra de 20% a 25%
  menos que repetir a volatilidade recente e de 4% a 8% menos que o HAR, a referência clássica.
- **faixa provável do preço**, com 90% e 50% de chance, a partir da volatilidade prevista: no
  teste de 2020 a 2026, a faixa de 90% conteve o preço final em 89,9% a 90,1% das vezes e a de 50%
  em 49,5% a 49,7%, em todos os anos ([resultados](research/results/interval_eval.md));
- a **probabilidade de alta** é calibrada (encolhida em direção à proporção habitual de horas de
  alta), porque o modelo exagerava a confiança em 4 h e 24 h.

Como no Future Space:

- **treino mensal** (workflow `train`): avalia mês a mês desde 2019 e só substitui o modelo em
  uso se a avaliação não piorar; os treinos recusados também ficam registrados;
- **previsão** a cada hora, na coleta: a tabela `predictions` guarda cada previsão uma única vez,
  com as referências simples calculadas no mesmo instante;
- **verificação**: quando o horizonte passa, a tabela `verification` registra o que aconteceu, se
  a direção acertou e o erro da volatilidade, ao lado das referências. O resumo dos últimos 7 e
  30 dias fica em `/v1/verification/summary`.

### Avaliação (fase 3)

- **Direção:** acerto, contra 50%, contra "sempre alta" e contra "inverter a última direção";
  Brier e diagrama de confiabilidade para a probabilidade.
- **Tamanho:** MAE do retorno, contra o passeio aleatório (retorno zero) e contra a média
  histórica.
- **Volatilidade:** contra a persistência, o HAR (a referência padrão) e o GARCH. O gradient
  boosting erra menos que os três; o GARCH, medido contra o tamanho realizado do movimento, fica
  atrás do HAR ([resultados](research/results/volatility_eval.md)).
- **Cuidados:**
  - divisão temporal com validação andando para a frente;
  - avaliação em blocos não sobrepostos, para não contar a mesma janela várias vezes;
  - movimentos acima de um limiar avaliados à parte;
  - variáveis disponíveis só depois de publicadas: a vela só depois de fechada, a notícia só
    depois de vista pelo GDELT.
- **Verificação ao vivo diária**, com histórico público, como no Future Space.

### Lacuna conhecida no histórico de notícias por hora

O `gkg-hourly` tem duas origens, com as mesmas definições de assunto:

| Período | Origem | Situação |
|---|---|---|
| fev/2015 a 15/11/2026 | GDELT no Google BigQuery | **incompleto em cerca de um quarto das horas** |
| de 16/11/2026 em diante | arquivos brutos do GDELT, lidos pelo GitHub Actions | completo |

O GDELT publica dois arquivos a cada 15 minutos (notícias em inglês e notícias traduzidas). Em
várias horas, a cópia do BigQuery está sem um desses arquivos, quase sempre o de traduções, e a
hora fica com 10% a 20% menos notícias do que realmente houve. Nas horas em que o BigQuery tem
os 8 arquivos, a agregação dos arquivos brutos dá números idênticos aos dele.

- **Tamanho:** 26.748 das 101.789 horas (26,3%), pela comparação entre a contagem do BigQuery e
  o tamanho dos arquivos publicados (`python research/gkg_gaps.py`). É uma estimativa, não uma
  contagem.
- **Efeito:** as contagens do histórico estão subestimadas nessas horas, e as da coleta ao vivo
  não. Proporções (assunto ÷ total de notícias) sofrem menos que contagens brutas.
- **Marcação:** as colunas `en_files` e `translated_files` dizem quantos arquivos formaram cada
  hora (4 = completa). No histórico elas estão vazias, porque a cota gratuita do BigQuery acabou
  antes da consulta que as preencheria.
- **Conserto, ainda não feito:** refazer o histórico pelos arquivos brutos (7,2 TB).

## Como reproduzir

Requer Python 3.11 ou mais recente.

```bash
git clone https://github.com/Strutf/where-is-my-crypto-going.git
cd where-is-my-crypto-going
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,hf]"

wimcg backfill btc-usdt-1m --start 2017-08-17    # histórico de 1 min (arquivos mensais do Binance Vision)
wimcg update                                     # dados recentes
wimcg derive                                     # velas de 1 h, grandes movimentos e estado do mercado
wimcg news --limit 20                            # notícias dos 20 maiores movimentos pendentes
pytest -q
```

Para a API local, lendo os mesmos dados: `uvicorn wimcg.api.app:app`
(documentação interativa em `/docs`).

Os dados ficam em `./data`, em Parquet e JSON. As variáveis de ambiente são as mesmas do
Future Space (ver [`.env.example`](.env.example)).

## Licença

O código é distribuído sob a licença [MIT](LICENSE). Os dados seguem a licença das fontes de cada
tabela, descrita na [página do dataset](https://huggingface.co/datasets/Strutf/where-is-my-crypto-going)
(seção "Licenças e fontes", gerada por `src/wimcg/card.py`):

- preços do Binance Vision e tudo o que o projeto calcula a partir deles (velas por hora, estado
  do mercado, grandes movimentos, previsões, verificações e modelos):
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), como exigem a licença e os
  [termos do Binance Vision](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf): uso não
  comercial, crédito ao Binance Vision e a mesma licença nos derivados. O projeto não tem relação
  com a Binance;
- contagens de notícias por hora, calculadas pelo projeto: [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/);
- GDELT: uso e redistribuição livres com citação ao [GDELT Project](https://www.gdeltproject.org/)
  e link para o site. Os títulos das notícias pertencem aos veículos originais.

**Nada aqui é recomendação de investimento.**
