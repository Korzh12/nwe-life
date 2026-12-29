import os, json, httpx

def configured():
    return bool(os.getenv("GEMINI_API_KEY"))

async def chat(system, user, json_mode=True):
    """Call Gemini Developer API. The key is read only from the server environment."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json" if json_mode else "text/plain"
        }
    }
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(url, params={"key": key}, json=body)
        response.raise_for_status()
        data = response.json()
    try:
        return "".join(part.get("text", "") for part in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        raise RuntimeError("Gemini вернул пустой или неподдерживаемый ответ")

async def parse_log(text, event_date):
    prompt = f"""Дата: {event_date}. Извлеки только явно сказанные факты. Верни JSON:
{{
 "nutrition_entries":[{{"product":"название","kcal":null,"protein_g":null,"fat_g":null,"carbs_g":null,"fiber_g":null,"water_ml":null,"micronutrients":{{}}}}],
 "sleep_minutes":null,
 "workout_sets":[{{"exercise":"название","weight_kg":null,"reps":null,"sets":null}}],
 "workout_status":null,
 "skill_checkins":[{{"skill":"название","completed":true}}],
 "explanations":[]
}}
Не выдумывай пищевую ценность и количества. Неизвестные значения оставляй null.
Если пользователь сообщил только воду, отрази её в water_ml соответствующей записи.
"""
    try:
        raw = await chat(
            "Ты — строгий парсер дневника Ihor Boost Life-OS. Возвращай только валидный JSON по заданной схеме.",
            prompt + "\nЗапись пользователя: " + text
        )
        if not raw:
            return {"raw_text": text, "needs_manual_review": True}
        return json.loads(raw)
    except Exception as exc:
        return {"raw_text": text, "needs_manual_review": True, "parser_error": str(exc)[:300]}

async def coach(payload):
    try:
        raw = await chat(
            "Ты — поддерживающий, честный персональный тренер Life-OS. Не ставь диагнозы, не выдумывай факты. Учитывай границы выбранного периода. Верни JSON с headline, praise[], risks_and_patterns[], action_items[], tone='motivating_coach'.",
            "Данные периода:\n" + json.dumps(payload, ensure_ascii=False) +
            '\nВерни объект JSON: {"headline":"","praise":[],"risks_and_patterns":[],"action_items":[],"tone":"motivating_coach"}'
        )
        if not raw:
            raise RuntimeError("Gemini API не настроен")
        return json.loads(raw)
    except Exception as exc:
        return {"headline":"Пока не удалось получить ИИ-разбор.","praise":[],"risks_and_patterns":[str(exc)[:250]],"action_items":["Проверь Gemini API key и доступность выбранной модели."],"tone":"motivating_coach"}
