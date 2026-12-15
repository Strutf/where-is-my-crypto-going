"""Um conector por dataset do catálogo.

Todo conector tem a assinatura ``(client, start, end) -> DataFrame`` e devolve colunas com os
nomes de ``Dataset.fields``. A deduplicação é feita pelo writer.

O Fear & Greed (`feargreed`) não entra no dataset: os termos da alternative.me não autorizam
redistribuir os valores. Ele é baixado direto da fonte só para a pesquisa local (wimcg.ml.data).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

import httpx
import pandas as pd

from wimcg.pipeline.connectors import binance, gdelt_gkg

Connector = Callable[[httpx.Client, datetime, datetime], pd.DataFrame]

CONNECTORS: dict[str, Connector] = {
    "btc-usdt-1m": binance.btc_usdt_1m,
    "gkg-hourly": gdelt_gkg.gkg_hourly,
    "btc-news": gdelt_gkg.btc_news,
}
