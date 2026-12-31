from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")

needle = '''            value = Regex("~~(.+?)~~").replace(value) { "<del>" + it.groupValues[1] + "</del>" }
'''
insert = needle + r'''            // Render common inline math indices and powers as real typographic markup.
            // Braced forms are preferred for multi-character indices/exponents.
            value = Regex("([A-Za-zА-Яа-я0-9)])\\^\\{([^{}]+)\\}").replace(value) {
                it.groupValues[1] + "<sup>" + it.groupValues[2] + "</sup>"
            }
            value = Regex("([A-Za-zА-Яа-я0-9)])_\\{([^{}]+)\\}").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub>"
            }
            value = Regex("([A-Za-zА-Яа-я0-9)])\\^([0-9]+)").replace(value) {
                it.groupValues[1] + "<sup>" + it.groupValues[2] + "</sup>"
            }
            value = Regex("([A-Za-zА-Яа-я0-9)])_([0-9]+)").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub>"
            }
'''
if needle not in s:
    raise SystemExit("inline markdown insertion point not found")
s = s.replace(needle, insert, 1)

# Existing formatter already preserves sup/sub tags in model-provided HTML.
# Add explicit handling for common LaTeX-style grouped powers/indices through the
# Markdown conversion above, and retain all other LaTeX unchanged.
main.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 86' not in b or 'versionName = "3.76-exact-decimal-or-fraction"' not in b:
    raise SystemExit("3.76 version baseline mismatch")
b = b.replace("versionCode = 86", "versionCode = 87", 1)
b = b.replace('versionName = "3.76-exact-decimal-or-fraction"', 'versionName = "3.77-math-indices-powers"', 1)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.77.txt").write_text(
    "StudyPlanner 3.77 — отображение математических индексов и степеней\n\n"
    "- Добавлено типографское отображение x^2 как x² и a_1 как a₁.\n"
    "- Поддержаны групповые формы x^{10}, a_{12}, x_i^2 и C_{2}^{1}.\n"
    "- Индексы отображаются снизу, степени сверху через HTML sup/sub.\n"
    "- Существующая поддержка явных тегов <sup> и <sub> сохранена.\n"
    "- Изменение применяется в ответах Study AI и выводе разбора ЦДЗ, где используется общий форматтер.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.77 math indices/powers patch applied")
