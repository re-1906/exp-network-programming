"""API integration tests.

TODO: 各テストを実装してください。
docker compose up した状態で `pytest tests/` を実行します。
"""

import httpx
import pytest


class TestHealth:
    def test_health_endpoint(self, client: httpx.Client):
        """GET /health が 200 を返すことを確認。"""
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestCO2Endpoints:
    def test_post_reading(self, client: httpx.Client):
        """POST /co2/ で測定値を登録できることを確認。

        TODO:
          1. client.post("/co2/", json={...}) でデータ送信
          2. status_code == 201 を確認
          3. レスポンスに id, timestamp, co2 が含まれることを確認
        """
        # --- ここから実装 ---
        resp = client.post("/co2/", json={
            "co2": 500.0, 
            "temperature": 25.0, 
            "humidity": 50.0
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "id" in data
        assert "timestamp" in data
        assert data["co2"] == 500.0
        # --- ここまで ---

    def test_get_readings(self, client: httpx.Client):
        """GET /co2/ で測定値一覧を取得できることを確認。

        TODO:
          1. まずPOSTでデータを1件登録
          2. client.get("/co2/") でデータ取得
          3. status_code == 200 を確認
          4. レスポンスがリストであることを確認
        """
        # --- ここから実装 ---
        # 1. まずPOSTでデータを1件登録
        client.post("/co2/", json={"co2": 400.0, "temperature": 20.0, "humidity": 40.0})
        
        # 2. client.get("/co2/") でデータ取得
        resp = client.get("/co2/")
        
        # 3. status_code == 200 を確認
        assert resp.status_code == 200
        
        # 4. レスポンスがリストであることを確認
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        # --- ここまで ---


    def test_get_readings_with_limit(self, client: httpx.Client):
        """GET /co2/?limit=5 で件数制限が効くことを確認。

        TODO:
          1. 複数件のデータを登録
          2. limit パラメータ付きで取得
          3. 返却件数が limit 以下であることを確認
        """
        # --- ここから実装 ---
        # 1. 複数件（3件）のデータを登録
        for i in range(3):
            client.post("/co2/", json={"co2": 400.0 + i, "temperature": 25.0, "humidity": 50.0})
            
        # 2. limit=2 パラメータ付きで取得
        limit_val = 2
        resp = client.get("/co2/", params={"limit": limit_val})
        
        # 3. status_code == 200 を確認
        assert resp.status_code == 200
        
        # 4. 返却件数が limit 以下であることを確認
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) <= limit_val
        # --- ここまで ---

    def test_get_stats(self, client: httpx.Client):
        """GET /co2/stats で統計情報を取得できることを確認。

        TODO:
          1. 数件のデータを登録
          2. client.get("/co2/stats") でstats取得
          3. count, mean, min, max が正しいことを確認
        """
        # --- ここから実装 ---
        # 1. 数件のデータを登録（最小400.0、最大600.0）
        client.post("/co2/", json={"co2": 400.0, "temperature": 20.0, "humidity": 40.0})
        client.post("/co2/", json={"co2": 600.0, "temperature": 20.0, "humidity": 40.0})
        
        # 2. client.get("/co2/stats") でstats取得
        resp = client.get("/co2/stats")
        
        # 3. status_code == 200 を確認
        assert resp.status_code == 200
        
        # 4. 必要な項目が含まれ、値が妥当であることを確認
        data = resp.json()
        # 必須キーの存在確認
        for key in ["count", "mean", "min", "max"]:
            assert key in data
            
        # 値の検証
        assert data["count"] >= 2
        assert data["min"] >= 0     # 0以上の数値であること
        assert data["max"] >= 600.0 # 今回入れた 600 以上であること
        assert data["mean"] >= 0    # 数値として計算されていること
        # --- ここまで ---
