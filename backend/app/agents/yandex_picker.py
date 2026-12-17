import json
import logging
from dataclasses import dataclass

from openai import AsyncOpenAI, OpenAIError

from app.config import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PurchaseOption:
    ids: tuple[str, ...]
    price: float


async def choose_option(options: list[PurchaseOption], settings: Settings) -> int | None:
    """Выбирает позицию в уже проверенном списке."""
    api_key = settings.yandex_api_key
    folder_id = settings.yandex_folder_id
    if not api_key or not folder_id:
        logger.warning("Для модели подбора нужны YANDEX_API_KEY и YANDEX_FOLDER_ID")
        return None

    summary = [
        {"number": number, "total_rub": option.price, "items": len(option.ids)}
        for number, option in enumerate(options)
    ]
    try:
        async with AsyncOpenAI(
            api_key=api_key.get_secret_value(),
            project=folder_id,
            base_url="https://ai.api.cloud.yandex.net/v1",
            timeout=20,
            max_retries=0,
        ) as client:
            response = await client.chat.completions.create(
                model=f"gpt://{folder_id}/qwen3.6-35b-a3b/latest",
                max_tokens=1024,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Выбери вариант покупки с наименьшей общей ценой. "
                            "При равенстве предпочитай меньше деталей. Ответь только "
                            "его номером (поле number)."
                        ),
                    },
                    {"role": "user", "content": json.dumps(summary)},
                ],
            )
    except OpenAIError as exc:
        logger.warning("Ошибка вызова модели подбора (%s)", type(exc).__name__)
        return None

    if response.usage:
        logger.info("Вызов модели подбора: %d токенов", response.usage.total_tokens)
    choice = response.choices[0].message.content if response.choices else None
    for number in range(len(options)):
        if choice and choice.strip() == str(number):
            return number
    logger.warning("Модель подбора не вернула номер варианта")
    return None
