
import logging

from apscheduler.schedulers.blocking import BlockingScheduler

from backend.server import (
    app,
    check_expired_orders,
    clean_expired_jwt_blocklist
)


# 設定 logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


# 包裝清理函式，確保有 Flask Application Context
def run_with_app_context(func):

    with app.app_context():

        try:
            logger.info("開始執行：%s", func.__name__)

            result = func()

            logger.info("完成執行：%s，結果：%s", func.__name__, result)

        except Exception:
            logger.exception("執行失敗：%s", func.__name__)

        finally:
            # 清除目前執行緒的 SQLAlchemy Session
            from main import db
            db.session.remove()


# 建立排程器
scheduler = BlockingScheduler(
    timezone="Asia/Taipei"
)


# 每分鐘檢查一次過期訂單
scheduler.add_job(
    run_with_app_context,
    trigger="interval",
    args=[check_expired_orders],
    minutes=1,
    id="check_expired_orders",
    max_instances=1,
    coalesce=True
)


# 每 10 分鐘清理一次 JWT 黑名單
scheduler.add_job(
    run_with_app_context,
    trigger="interval",
    args=[clean_expired_jwt_blocklist],
    minutes=10,
    id="clean_expired_jwt_blocklist",
    max_instances=1,
    coalesce=True
)


if __name__ == "__main__":

    logger.info("清理排程器啟動")

    try:
        scheduler.start()

    except (KeyboardInterrupt, SystemExit):
        logger.info("清理排程器停止")
