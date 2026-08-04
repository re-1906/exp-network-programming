"""MQTT Subscriber: sensor/co2 → PostgreSQL.

同期 SQLAlchemy を使用（paho のコールバックスレッドで async は複雑なため）。

TODO: on_message コールバックを実装してください。
"""

import json
import logging
import time

import paho.mqtt.client as mqtt
from sqlalchemy import create_engine, text

from .config import DATABASE_URL, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# ── DB 接続 (同期) ─────────────────────────────────────────
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

INSERT_SQL = text("""
    INSERT INTO co2_readings (timestamp, co2, temperature, humidity)
    VALUES (:timestamp, :co2, :temperature, :humidity)
""")


def save_reading(payload: dict) -> None:
    """Parse JSON payload and insert into DB."""
    with engine.begin() as conn:
        conn.execute(INSERT_SQL, payload)


# ── MQTT コールバック ──────────────────────────────────────
def on_connect(client, userdata, flags, reason_code, properties):
    logger.info(f"Connected to MQTT broker (rc={reason_code})")
    client.subscribe(MQTT_TOPIC)
    logger.info(f"Subscribed to {MQTT_TOPIC}")


def on_message(client, userdata, msg):
    """MQTTメッセージを受信してDBに保存する。

    TODO: 以下を実装してください。
      1. msg.payload を JSON としてデコード
      2. timestamp, co2, temperature, humidity を取り出す
      3. save_reading() を呼び出してDBに保存
      4. エラー時は logger.error() でログ出力

    受信メッセージ例:
      {"timestamp": "2026-06-01T10:00:00+00:00", "co2": 523.0,
       "temperature": 25.3, "humidity": 45.2}
    """
    # --- ここから実装 ---
    try:
        # 1. msg.payload (バイト列) を文字列に変換し、JSON としてデコード
        payload_str = msg.payload.decode("utf-8")
        data = json.loads(payload_str)

        # 2. ログに出力（受信したことを確認するため）
        logger.info(f"Received message: {data}")

        # 3. すでに用意されている save_reading() を呼び出して DB に保存
        # data は dict なので、そのまま渡せます
        save_reading(data)
        
        logger.info("Successfully saved to DB.")

    except Exception as e:
        # 4. エラー時は logger.error() でログ出力
        logger.error(f"Error processing MQTT message: {e}")
    # --- ここまで ---


# ── メインループ ──────────────────────────────────────────
def main():
    # DB が起動するまでリトライ
    for attempt in range(30):
        try:
            with engine.begin() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database is ready")
            break
        except Exception:
            logger.info(f"Waiting for database... ({attempt + 1}/30)")
            time.sleep(2)
    else:
        raise RuntimeError("Database not available after 60s")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    logger.info(f"Connecting to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")
    client.connect(MQTT_BROKER, MQTT_PORT)
    client.loop_forever()


if __name__ == "__main__":
    main()
