"""Демо-скрипт для Kie.ai Wan 2.7 text-to-video.

Использование:
    KIE_API_KEY=... python test_kie_wan.py "Закат над морем, кинематографично"
"""
import sys

from ai.kie_wan import KieWanClient, KieWanError
from config import KIE_API_KEY


def main() -> int:
    prompt = sys.argv[1] if len(sys.argv) > 1 else "Закат над морем, кинематографично"

    if not KIE_API_KEY:
        print("❌ KIE_API_KEY не задан (положите в .env или переменную окружения)")
        return 1

    client = KieWanClient(KIE_API_KEY)
    try:
        task_id = client.create_text_to_video(
            prompt=prompt,
            resolution="1080p",
        )
        print(f"✅ Задача создана: {task_id}")
        print("⏳ Ожидание результата...")
        result = client.wait_for_result(task_id, poll_interval=5, max_wait=600)
        print("✅ Готово:")
        print(result)
        return 0
    except KieWanError as e:
        print(f"❌ Ошибка: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
