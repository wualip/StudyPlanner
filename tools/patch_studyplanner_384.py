from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
build = root / "app/build.gradle.kts"

s = main.read_text(encoding="utf-8")
lines = s.splitlines(keepends=True)
fixed = 0
for i, line in enumerate(lines):
    if 'Regex("(?i)' in line and '([Cc])' in line:
        # The 3.82 patch emitted four backslashes into Kotlin source.
        # Kotlin then passed two backslashes to java.util.regex, leaving
        # the opening brace as an invalid quantifier. Keep exactly two
        # backslashes in Kotlin source so the regex engine receives \{.
        corrected = line.replace("\\\\\\\\", "\\\\")
        if corrected != line:
            lines[i] = corrected
            fixed += 1
if fixed < 3:
    raise SystemExit(f"Expected to fix 3 combinatorics regexes, fixed {fixed}")
main.write_text("".join(lines), encoding="utf-8")

b = build.read_text(encoding="utf-8")
if 'versionCode = 93' not in b or 'versionName = "3.83-crash-diagnostics"' not in b:
    raise SystemExit("3.83 version baseline mismatch")
b = b.replace("versionCode = 93", "versionCode = 94", 1)
b = b.replace(
    'versionName = "3.83-crash-diagnostics"',
    'versionName = "3.84-regex-crash-fix"',
    1
)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.84.txt").write_text(
    "StudyPlanner 3.84 — исправление вылета форматтера\n\n"
    "- Исправлено экранирование фигурных скобок в регулярных выражениях отображения C(n,k).\n"
    "- Исправлен краш PatternSyntaxException в formatAiText после получения ответа ИИ.\n"
    "- Сохранены диагностика сбоев 3.83 и форматирование индексов/степеней.\n"
    "- Обработка аудио, тайминги и объём передаваемых данных не ограничивались.\n",
    encoding="utf-8"
)
print(f"StudyPlanner 3.84 regex crash fix applied ({fixed} regexes)")
