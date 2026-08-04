"""MCP Server integration tests.

MCP Server は内部で FastAPI の /co2/ エンドポイントを呼び出すため、
API が正しく動作していればツールも動作します。
ここでは API 経由で間接的に確認します。

TODO: 各テストを実装してください。
docker compose up した状態で `pytest tests/` を実行します。
"""

import os

import httpx
import pytest

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


@pytest.fixture
def client():
    """MCP テスト用の HTTP クライアント (conftest.py とは別定義・timeout=30)。"""
    with httpx.Client(base_url=API_BASE_URL, timeout=30) as c:
        yield c


class TestMCPDependencies:
    """MCP ツールが依存する API エンドポイントの動作確認。"""

    def test_get_co2_endpoint(self, client: httpx.Client):
        """get_latest_co2 / get_co2_trend が依存する GET /co2/ の確認。

        TODO:
          1. GET /co2/?limit=5 にリクエスト
          2. ステータスコード 200 を確認
          3. レスポンスがリストであることを確認
        """
        # --- ここから実装 ---
        # 1. GET /co2/?limit=5 にリクエスト
        resp = client.get("/co2/", params={"limit": 5})
        
        # 2. ステータスコード 200 を確認
        assert resp.status_code == 200
        
        # 3. レスポンスがリストであることを確認
        assert isinstance(resp.json(), list)
        # --- ここまで ---

    def test_get_co2_stats_endpoint(self, client: httpx.Client):
        """get_co2_stats が依存する GET /co2/stats の確認。

        TODO:
          1. GET /co2/stats にリクエスト
          2. ステータスコード 200 を確認
          3. レスポンスに count, mean, min, max キーが含まれることを確認
        """
        # --- ここから実装 ---
        # 1. GET /co2/stats にリクエスト
        resp = client.get("/co2/stats")
        
        # 2. ステータスコード 200 を確認
        assert resp.status_code == 200
        
        # 3. レスポンスに count, mean, min, max キーが含まれることを確認
        data = resp.json()
        for key in ["count", "mean", "min", "max"]:
            assert key in data, f"Key '{key}' not found in response"
        # --- ここまで ---

    def test_get_co2_with_limit(self, client: httpx.Client):
        """check_co2_level が依存する GET /co2/?limit=1 の確認。

        TODO:
          1. テストデータを POST /co2/ で登録
          2. GET /co2/?limit=1 にリクエスト
          3. 結果が1件であることを確認
        """
        # --- ここから実装 ---
        # 1. テストデータを POST /co2/ で登録
        client.post("/co2/", json={
            "co2": 500.0,
            "temperature": 25.0,
            "humidity": 50.0
        })
        
        # 2. GET /co2/?limit=1 にリクエスト
        resp = client.get("/co2/", params={"limit": 1})
        
        # 3. ステータスコード 200 を確認
        assert resp.status_code == 200
        
        # 4. 結果が1件であることを確認
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 1
        # --- ここまで ---
