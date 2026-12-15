"""Tabelas usadas na pesquisa, baixadas para `data/hf/`.

As do dataset vêm do Hugging Face. O Fear & Greed não fica no dataset (os termos da alternative.me
não autorizam redistribuir os valores): é baixado direto da fonte, só para uso local, com crédito
à alternative.me.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

TABLES = ("btc-usdt-1h", "market-state", "gkg-hourly")
FEAR_GREED = "fear-greed"
DEFAULT_REPO = "Strutf/where-is-my-crypto-going"
DEFAULT_DIR = Path("data/hf")


def download(dest: Path = DEFAULT_DIR, repo: str | None = None) -> str:
    """Baixa (ou atualiza) as tabelas de treino. Devolve o commit do dataset, para reproduzir."""
    from huggingface_hub import HfApi, snapshot_download

    repo = repo or os.environ.get("FS_HF_REPO") or DEFAULT_REPO
    revision = HfApi().repo_info(repo, repo_type="dataset").sha
    snapshot_download(
        repo,
        repo_type="dataset",
        revision=revision,
        local_dir=dest,
        allow_patterns=[f"parquet/{t}/*" for t in TABLES],
    )
    (dest / "REVISION").write_text(revision + "\n")
    download_fear_greed(dest)
    return revision


def download_fear_greed(dest: Path = DEFAULT_DIR) -> None:
    """Histórico inteiro do Fear & Greed, da API da alternative.me, em `parquet/fear-greed/`."""
    from datetime import UTC, datetime

    from wimcg.pipeline.connectors.feargreed import fear_greed
    from wimcg.pipeline.http import make_client

    with make_client() as client:
        df = fear_greed(client, datetime(2018, 1, 1, tzinfo=UTC), datetime.now(UTC))
    out = dest / "parquet" / FEAR_GREED
    out.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out / "all.parquet", index=False)


def revision(dest: Path = DEFAULT_DIR) -> str | None:
    path = dest / "REVISION"
    return path.read_text().strip() if path.exists() else None


def load(table: str, dest: Path = DEFAULT_DIR) -> pd.DataFrame:
    files = sorted((dest / "parquet" / table).glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"{table}: nada em {dest}; rode `wimcg ml-data` antes")
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
