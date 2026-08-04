#!/usr/bin/env bash
# 簡易セキュリティスキャン (Docker ネットワーク内で実行)
# Usage: bash evaluate.sh <AP-P-IP>
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: bash evaluate.sh <AP-P-IP>"
    echo "  <AP-P-IP>: MQTT ブローカー (AP-P) の IP アドレス"
    exit 1
fi
AP_P="$1"
SERVICES="api:8000 postgres:5432 mcp-server:8001 dashboard:8501 ollama:11434"

echo "=== 対象: 内部サービス(compose ネットワーク) / MQTT=$AP_P / $(date) ==="
echo ""

echo "=== 1. ポート到達性 ==="
for hp in $SERVICES "$AP_P:1883"; do
    h="${hp%%:*}"; p="${hp##*:}"
    if timeout 2 bash -c "echo > /dev/tcp/$h/$p" 2>/dev/null; then
        echo "  $hp : OPEN"
    else
        echo "  $hp : closed"
    fi
done
echo ""

echo "=== 2. MQTT 接続可否 (AP-P: $AP_P) ==="
if command -v mosquitto_sub &> /dev/null; then
    # センサの publish 間隔は約 30 秒。次の1件を確実に拾うため余裕をもって 40 秒待つ。
    if timeout 40 mosquitto_sub -h "$AP_P" -t '#' -C 1 &> /dev/null; then
        echo "  購読: 成功 (認証要求なしで1件受信)"
    else
        echo "  購読: 失敗または未応答 (40秒以内にメッセージなし)"
    fi
else
    echo "  mosquitto_sub 未導入のためスキップ"
fi
echo ""

echo "=== 3. API 応答 (api:8000) ==="
if command -v curl &> /dev/null; then
    HTTP_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://api:8000/health || echo 000)
    echo "  GET  /health      : HTTP $HTTP_HEALTH"
    HTTP_POST=$(curl -s -o /dev/null -w "%{http_code}" -X POST http://api:8000/co2/ \
        -H "Content-Type: application/json" \
        -d '{"co2": -1}' || echo 000)
    echo "  POST /co2/ co2=-1 : HTTP $HTTP_POST"
    HTTP_DOCS=$(curl -s -o /dev/null -w "%{http_code}" http://api:8000/docs || echo 000)
    echo "  GET  /docs        : HTTP $HTTP_DOCS"
else
    echo "  curl 未導入のためスキップ"
fi
echo ""

echo "=== 4. 内部サービスの公開範囲 (要確認) ==="
echo "  postgres:5432 / ollama:11434 の docker-compose.yml ports 公開有無を各自で確認"
echo ""
echo "=== スキャン完了: 結果を記録すること ==="