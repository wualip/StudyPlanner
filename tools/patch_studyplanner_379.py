from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")

# Drop the experimental formatter helper that introduced an unnecessary
# runtime parsing path in 3.78. Keep the stable 3.77 TextView/HTML renderer.
start = s.find("        // Render explicit LaTeX/MathJax spans as safe HTML for Android TextView.")
end = s.find("        fun inline(raw: String): String {", start)
if start < 0 or end < 0:
    raise SystemExit("3.78 math helper block not found")
s = s[:start] + s[end:]

old = r'''            // Protect complete math spans before Markdown can alter their contents.
            val mathDelimiters = Regex("\\$\\$([\\s\\S]+?)\\$\\$|\\$([^$\\n]+)\\$|\\\\\\((.+?)\\\\\\)|\\\\\\[([\\s\\S]+?)\\\\\\]")
            value = mathDelimiters.replace(value) { match ->
                val expression = (1..4).firstNotNullOfOrNull { index -> match.groups[index]?.value } ?: match.value
                hold(renderMath(expression))
            }
'''
if old not in s:
    raise SystemExit("3.78 math delimiter processing block not found")

new = r'''            // Conservative inline math cleanup: no recursive parser or HTML injection.
            // Convert only a narrow set of common MЭШ/LaTeX tokens.
            value = value.replace("\\cdot", " · ").replace("\\times", " × ").replace("\\div", " ÷ ")
                .replace("\\pm", " ± ").replace("\\pi", "π").replace("\\infty", "∞")
            value = Regex("(?i)\\bO\\s*\\{,\\}\\s*(\\d+)").replace(value) { "0," + it.groupValues[1] }
            value = Regex("(?i)\\bO([,.])(\\d+)").replace(value) { "0," + it.groupValues[2] }
            value = Regex("(\\d)\\{,\\}(\\d)").replace(value) { it.groupValues[1] + "," + it.groupValues[2] }
            value = Regex("0\\s*\\{\\}\\s*(\\d+)").replace(value) { "0," + it.groupValues[1] }
            val mathDelimiters = Regex("\\$\\$([\\s\\S]+?)\\$\\$|\\$([^$\\n]+)\\$|\\\\\\((.+?)\\\\\\)|\\\\\\[([\\s\\S]+?)\\\\\\]")
            value = mathDelimiters.replace(value) { match ->
                val groups = match.groupValues
                val expression = groups.drop(1).firstOrNull { it.isNotEmpty() } ?: match.value
                val cleaned = expression
                    .replace("\\cdot", " · ").replace("\\times", " × ").replace("\\div", " ÷ ")
                    .replace("\\pm", " ± ").replace("\\pi", "π").replace("\\infty", "∞")
                    .replace("{,}", ",").replace("O,", "0,").replace("O.", "0,")
                    .replace("0{}", "0,")
                    .replace("{", "").replace("}", "")
                    .trim()
                hold(cleaned)
            }
'''
s=s.replace(old,new,1)

# Version bump 3.78 -> 3.79
build=root/"app/build.gradle.kts"
b=build.read_text(encoding="utf-8")
if 'versionCode = 88' not in b or 'versionName = "3.78-latex-math-rendering"' not in b:
    raise SystemExit("3.78 version baseline mismatch")
b=b.replace("versionCode = 88","versionCode = 89",1)
b=b.replace('versionName = "3.78-latex-math-rendering"','versionName = "3.79-math-crash-hotfix"',1)
build.write_text(b,encoding="utf-8")
main.write_text(s,encoding="utf-8")
(root/"CHANGELOG_3.79.txt").write_text(
    "StudyPlanner 3.79 — исправление вылета после 3.78\n\n"
    "- Удалён экспериментальный обработчик формул 3.78.\n"
    "- Возвращён стабильный рендерер ответов 3.77.\n"
    "- Оставлены безопасные преобразования знаков умножения и десятичных фрагментов МЭШ.\n"
    "- Сохранено отображение индексов и степеней через существующие sup/sub правила.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.79 math crash hotfix applied")
