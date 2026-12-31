from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")

anchor = '''            // Render common inline math indices and powers as real typographic markup.
'''
insert = r'''            // Convert the unambiguous combinatorics form C(2,1) into a visible
            // lower index and upper exponent: C₂¹. Handle this before generic
            // subscript/superscript rules so neither part is lost.
            value = Regex("(?i)\\\\b([Cc])\\\\s*\\\\(\\\\s*(\\\\d+)\\\\s*,\\\\s*(\\\\d+)\\\\s*\\\\)").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            // Also support paired LaTeX and plain-text forms such as C_{2}^{1} and C_2^1.
            value = Regex("(?i)\\\\b([Cc])_\\\\{([^{}]+)\\\\}\\\\s*\\\\^\\\\{([^{}]+)\\\\}").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            value = Regex("(?i)\\\\b([Cc])_(\\\\d+)\\\\s*\\\\^\\\\{?([A-Za-zА-Яа-я0-9]+)\\\\}?").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
''' + anchor
if anchor not in s:
    raise SystemExit("Math indices rendering insertion point not found")
s = s.replace(anchor, insert, 1)

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 91' not in b or 'versionName = "3.81-rollback-stable-ai-processing"' not in b:
    raise SystemExit("3.81 version baseline mismatch")
b = b.replace("versionCode = 91", "versionCode = 92", 1)
b = b.replace(
    'versionName = "3.81-rollback-stable-ai-processing"',
    'versionName = "3.82-combinatorics-index-rendering"',
    1
)
build.write_text(b, encoding="utf-8")
main.write_text(s, encoding="utf-8")

(root / "CHANGELOG_3.82.txt").write_text(
    "StudyPlanner 3.82 — отображение комбинаторных индексов и степеней\n\n"
    "- Запись C(2,1) отображается с нижним индексом 2 и верхней степенью 1.\n"
    "- Поддержаны эквивалентные формы C_{2}^{1} и C_2^1.\n"
    "- Обычные степени x^2 и индексы a_1 продолжают обрабатываться прежним форматтером.\n"
    "- Логика обработки ЦДЗ и запросов ИИ из стабильной 3.81 не менялась.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.82 combinatorics index/superscript rendering patch applied")
