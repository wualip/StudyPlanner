from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
build = root / "app/build.gradle.kts"

s = main.read_text(encoding="utf-8")

# Use normal mathematical subscript/superscript placement.
replacements = [
    ("textSize = baseSize * 0.58f", "textSize = baseSize * 0.62f"),
    ("val upperBaseline = -baseSize * 0.25f", "val upperBaseline = -baseSize * 0.42f"),
    ("val lowerBaseline = baseSize * 0.25f", "val lowerBaseline = baseSize * 0.24f"),
    ("textSize = paint.textSize * 0.58f", "textSize = paint.textSize * 0.62f"),
    ("y - paint.textSize * 0.25f", "y - paint.textSize * 0.42f"),
    ("y + paint.textSize * 0.25f", "y + paint.textSize * 0.24f"),
]
for old, new in replacements:
    if old not in s:
        raise SystemExit("Expected 3.85 notation drawing anchor not found: " + old)
    s = s.replace(old, new, 1)

old_prompt = "Комбинаторное обозначение C с нижним индексом 2 и верхним индексом 1 записывай однозначно как C(2,1), а не C21; не склеивай индексы, степени, числители и знаменатели. Для MathML/LaTeX сохраняй структуру формул."
new_prompt = "Комбинаторное обозначение сочетаний записывай строго в математической форме C_2^1: нижний индекс ставь после _, верхний показатель после ^. Не пиши C21 и не заменяй индексы склеенными цифрами или записью C(2,1). Не склеивай индексы, степени, числители и знаменатели. Для MathML/LaTeX сохраняй структуру формул."
if old_prompt not in s:
    raise SystemExit("3.85 combinatorics prompt anchor not found")
s = s.replace(old_prompt, new_prompt, 1)

dollar = chr(36)
old_cache = 'val cacheKey = "task_v2_fraction_' + dollar + '{answerStyle}_' + dollar + '{(pageUrl + number + taskSource + audioFingerprint).hashCode()}"'
new_cache = 'val cacheKey = "task_v3_combination_fraction_' + dollar + '{answerStyle}_' + dollar + '{(pageUrl + number + taskSource + audioFingerprint).hashCode()}"'
if old_cache not in s:
    raise SystemExit("3.85 AI cache key anchor not found")
s = s.replace(old_cache, new_cache, 1)

main.write_text(s, encoding="utf-8")

b = build.read_text(encoding="utf-8")
if 'versionCode = 95' not in b or 'versionName = "3.85-stacked-combinatorics-indices"' not in b:
    raise SystemExit("3.85 version baseline mismatch")
b = b.replace("versionCode = 95", "versionCode = 96", 1)
b = b.replace(
    'versionName = "3.85-stacked-combinatorics-indices"',
    'versionName = "3.86-combinatorics-standard-indices"',
    1
)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.86.txt").write_text(
    "StudyPlanner 3.86 — стандартное расположение индексов сочетаний\n\n"
    "- Запись сочетаний отображается в стандартном виде C₂¹: нижний индекс 2 и верхний показатель 1 справа от C.\n"
    "- Исправлено вертикальное положение индексов: верхний поднят, нижний опущен относительно базовой линии C.\n"
    "- ИИ теперь получает однозначное требование использовать C_2^1, а не склеивать обозначение в C21.\n"
    "- Обновлён ключ кэша ответов ЦДЗ, чтобы старый некорректный ответ не подменял повторную генерацию.\n"
    "- Обработка аудио, логика заполнения и остальная логика ИИ не менялись.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.86 standard combinatorics notation patch applied")
