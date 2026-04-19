"""Клиент для Kie.ai Wan 2.7 Text-to-Video API.

Документация: https://docs.kie.ai/market/wan/2-7-text-to-video
"""
import time
from typing import Optional

import requests


API_BASE = "https://api.kie.ai/api/v1"
CREATE_TASK_URL = f"{API_BASE}/jobs/createTask"
TASK_DETAIL_URL = f"{API_BASE}/jobs/recordInfo"
MODEL = "wan/2-7-text-to-video"


class KieWanError(Exception):
    pass


class KieWanClient:
    def __init__(self, api_key: str, timeout: int = 60):
        if not api_key:
            raise KieWanError("KIE_API_KEY не задан")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def create_text_to_video(
        self,
        prompt: str,
        *,
        negative_prompt: Optional[str] = None,
        resolution: str = "1080p",
        duration: Optional[int] = None,
        seed: Optional[int] = None,
        watermark: bool = False,
        prompt_extend: bool = False,
        callback_url: Optional[str] = None,
    ) -> str:
        """Создать задачу text-to-video. Возвращает taskId."""
        input_payload: dict = {
            "prompt": prompt,
            "resolution": resolution,
            "watermark": watermark,
            "prompt_extend": prompt_extend,
        }
        if negative_prompt is not None:
            input_payload["negative_prompt"] = negative_prompt
        if duration is not None:
            input_payload["duration"] = duration
        if seed is not None:
            input_payload["seed"] = seed

        body: dict = {"model": MODEL, "input": input_payload}
        if callback_url:
            body["callBackUrl"] = callback_url

        resp = requests.post(
            CREATE_TASK_URL,
            headers=self._headers(),
            json=body,
            timeout=self.timeout,
        )
        data = self._parse(resp)
        task_id = (data.get("data") or {}).get("taskId") or data.get("taskId")
        if not task_id:
            raise KieWanError(f"taskId отсутствует в ответе: {data}")
        return task_id

    def get_task(self, task_id: str) -> dict:
        """Получить статус и результат задачи."""
        resp = requests.get(
            TASK_DETAIL_URL,
            headers=self._headers(),
            params={"taskId": task_id},
            timeout=self.timeout,
        )
        data = self._parse(resp)
        return data.get("data") or data

    def wait_for_result(
        self,
        task_id: str,
        *,
        poll_interval: float = 5.0,
        max_wait: float = 600.0,
    ) -> dict:
        """Ожидает завершения задачи. Возвращает data при успехе."""
        deadline = time.monotonic() + max_wait
        while True:
            task = self.get_task(task_id)
            state = (task.get("state") or task.get("status") or "").lower()
            if state in {"success", "succeeded", "completed"}:
                return task
            if state in {"fail", "failed", "error"}:
                raise KieWanError(f"Задача завершилась ошибкой: {task}")
            if time.monotonic() >= deadline:
                raise KieWanError(f"Таймаут ожидания задачи {task_id}")
            time.sleep(poll_interval)

    @staticmethod
    def _parse(resp: requests.Response) -> dict:
        try:
            data = resp.json()
        except ValueError as e:
            raise KieWanError(
                f"Невалидный JSON ({resp.status_code}): {resp.text[:200]}"
            ) from e
        if resp.status_code >= 400:
            raise KieWanError(f"HTTP {resp.status_code}: {data}")
        code = data.get("code")
        if code is not None and code != 200 and code != 0:
            raise KieWanError(f"API error code={code}: {data.get('msg') or data}")
        return data
