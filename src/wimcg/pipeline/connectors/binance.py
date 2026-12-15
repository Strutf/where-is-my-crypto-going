"""Velas de 1 minuto do BTC/USDT na Binance, sem chave.

Duas fontes, as duas testadas dos servidores do GitHub Actions (ver docs/contexto.md, 15/12/2026):

- **Binance Vision** (data.binance.vision): arquivos .zip com um CSV por mês ou por dia, sob os
  Binance Vision Dataset Terms e a licença CC BY-NC-SA 4.0. O arquivo de um dia sai no dia
  seguinte, e o de um mês, no começo do mês seguinte. É a fonte do histórico.
- **Endereço só de dados de mercado** (data-api.binance.vision): as velas das últimas horas, que
  os arquivos ainda não trazem, sob os Termos de Uso gerais da Binance. A coleta relê os dois
  últimos dias, e essas velas são trocadas pelas do arquivo assim que ele sai. No máximo 1000 velas por requisição. A API principal
  (api.binance.com) recusa os servidores dos EUA, onde roda o Actions, e não é usada.

Colunas dos dois: [abertura, open, high, low, close, volume, fechamento, ...]. Os horários dos
arquivos estão em milissegundos até 2024 e em microssegundos de 2025 em diante.
"""

from __future__ import annotations

import io
import logging
import time
import zipfile
from datetime import UTC, datetime, timedelta

import httpx
import pandas as pd

from wimcg.pipeline.http import get, get_json

log = logging.getLogger(__name__)

SYMBOL = "BTCUSDT"
VISION = "https://data.binance.vision/data/spot/{period}/klines/{symbol}/1m/{symbol}-1m-{label}.zip"
API = "https://data-api.binance.vision/api/v3/klines"
MAX_CANDLES = 1000
PAUSE_SECONDS = 0.2
# Todo dia anterior a hoje vem do arquivo diário, se já saiu; o resto, do endereço ao vivo. Como a
# coleta relê os últimos dois dias, as velas ao vivo são trocadas pelas do arquivo quando ele sai.
LIVE_DAYS = 0
# Um arquivo diário que falta nestes últimos dias ainda vai sair; mais antigo, é dia sem dados.
RECENT_FILE_DAYS = 7
COLUMNS = ["time", "open", "high", "low", "close", "volume"]

# Último arquivo mensal baixado: os blocos do backfill pedem o mesmo mês mais de uma vez.
_month_cache: dict[str, pd.DataFrame | None] = {}


def _empty() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUMNS)


def _to_time(values: pd.Series) -> pd.Series:
    v = pd.to_numeric(values).astype("int64")
    # Microssegundos a partir de 2025; antes, milissegundos.
    return pd.to_datetime(v.where(v < 10**14, v // 1000), unit="ms", utc=True)


def _frame(rows: pd.DataFrame, now: datetime | None = None) -> pd.DataFrame:
    """Converte as colunas cruas; com `now`, descarta a vela ainda em andamento."""
    if rows.empty:
        return _empty()
    df = pd.DataFrame({"time": _to_time(rows[0])})
    for i, name in enumerate(["open", "high", "low", "close", "volume"], start=1):
        df[name] = pd.to_numeric(rows[i], errors="coerce")
    if now is not None:
        closes = _to_time(rows[6])
        df = df[closes < pd.Timestamp(now)]
    return df


def _vision_file(client: httpx.Client, period: str, lbl: str) -> pd.DataFrame | None:
    """Um arquivo do Binance Vision; None se ainda não existe."""
    try:
        resp = get(client, VISION.format(period=period, symbol=SYMBOL, label=lbl))
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            return None
        raise
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        raw = zf.read(zf.namelist()[0])
    rows = pd.read_csv(io.BytesIO(raw), header=None)
    # Alguns arquivos antigos têm uma linha de cabeçalho.
    if not str(rows.iloc[0, 0]).isdigit():
        rows = rows.iloc[1:].reset_index(drop=True)
    return _frame(rows)


def _month(client: httpx.Client, lbl: str) -> pd.DataFrame | None:
    if lbl not in _month_cache:
        _month_cache.clear()
        _month_cache[lbl] = _vision_file(client, "monthly", lbl)
    return _month_cache[lbl]


def _live(client: httpx.Client, start: datetime, end: datetime, now: datetime) -> pd.DataFrame:
    frames, cur = [], start
    while cur < end:
        raw = get_json(client, API, {
            "symbol": SYMBOL, "interval": "1m", "limit": MAX_CANDLES,
            "startTime": int(cur.timestamp() * 1000), "endTime": int(end.timestamp() * 1000) - 1,
        })
        if not raw:
            break
        frames.append(_frame(pd.DataFrame(raw), now))
        nxt = datetime.fromtimestamp(raw[-1][0] / 1000, UTC) + timedelta(minutes=1)
        if nxt <= cur or len(raw) < MAX_CANDLES:
            break
        cur = nxt
        time.sleep(PAUSE_SECONDS)
    return pd.concat(frames, ignore_index=True) if frames else _empty()


def candles(client: httpx.Client, start: datetime, end: datetime, now: datetime | None = None) -> pd.DataFrame:
    """Velas fechadas com início em [start, end)."""
    now = now or datetime.now(UTC)
    end = min(end, now)
    live_from = (now - timedelta(days=LIVE_DAYS)).replace(hour=0, minute=0, second=0, microsecond=0)
    this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    frames = []
    day = start.replace(hour=0, minute=0, second=0, microsecond=0)
    live_start = None
    while day < min(end, live_from):
        month = day.replace(day=1)
        data = _month(client, f"{month:%Y-%m}") if month < this_month else None
        if data is not None:
            frames.append(data)
            day = (month + timedelta(days=32)).replace(day=1)
            continue
        data = _vision_file(client, "daily", f"{day:%Y-%m-%d}")
        if data is None and day >= now - timedelta(days=RECENT_FILE_DAYS):
            # Arquivo do dia ainda não publicado: daqui em diante, endereço de dados ao vivo.
            live_start = day
            break
        if data is not None:
            frames.append(data)
        else:
            log.warning("binance: sem arquivo para %s (dia sem negociação ou fora do ar)", f"{day:%Y-%m-%d}")
        day += timedelta(days=1)
    if live_start is None and end > live_from:
        live_start = max(start, live_from)
    if live_start is not None:
        frames.append(_live(client, max(start, live_start), end, now))
    if not frames:
        return _empty()
    df = pd.concat(frames, ignore_index=True)
    df = df[(df["time"] >= pd.Timestamp(start)) & (df["time"] < pd.Timestamp(end))]
    return df.drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)


def btc_usdt_1m(client: httpx.Client, start: datetime, end: datetime) -> pd.DataFrame:
    return candles(client, start, end)
