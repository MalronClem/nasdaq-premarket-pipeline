import datetime as dt
from unittest.mock import Mock

import pandas as pd

from market_pipeline.extraction import get_session_candles, get_session_cost


def test_get_session_cost():
    client = Mock()
    client.metadata.get_cost.return_value = 2.13

    cost = get_session_cost(client, dt.date(2026, 11, 17))

    assert cost == 2.13
    params = client.metadata.get_cost.call_args.kwargs
    assert params["dataset"] == "GLBX.MDP3"
    assert params["schema"] == "ohlcv-1m"
    assert params["stype_in"] == "continuous"
    assert params["symbols"] == ["NQ.v.0"]
    assert params["start"] == pd.Timestamp("2026-11-16 23:00:00", tz="UTC")
    assert params["end"] == pd.Timestamp("2026-11-17 22:00:00", tz="UTC")


def test_get_session_candles():
    client = Mock()
    expected_df = pd.DataFrame({"open": [1], "close": [2]})
    raw = client.timeseries.get_range.return_value
    expected_df = raw.to_df.return_value = pd.DataFrame({"open": [1], "close": [2]})

    candles = get_session_candles(client, dt.date(2026, 11, 17))

    assert candles is expected_df
    params = client.timeseries.get_range.call_args.kwargs
    assert params["dataset"] == "GLBX.MDP3"
    assert params["schema"] == "ohlcv-1m"
    assert params["stype_in"] == "continuous"
    assert params["symbols"] == ["NQ.v.0"]
    assert params["start"] == pd.Timestamp("2026-11-16 23:00:00", tz="UTC")
    assert params["end"] == pd.Timestamp("2026-11-17 22:00:00", tz="UTC")
