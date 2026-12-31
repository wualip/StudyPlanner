from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")

anchor = '''        fun inline(raw: String): String {
'''
helper = r'''        // Render explicit LaTeX/MathJax spans as safe HTML for Android TextView.
        fun renderMath(rawMath: String): String {
            var math = rawMath.trim()
            math = math.replace(Regex("\\\\(?:left|right|displaystyle|textstyle)\\b"), "")
            math = math.replace(Regex("\\\\(?:,|;|:|!|quad|qquad)"), " ")

            // Repair malformed MЭШ decimal fragments, but only inside an explicit math span.
            math = Regex("(?i)\\bO\\s*\\{,\\}\\s*(\\d+)").replace(math) { "0," + it.groupValues[1] }
            math = Regex("(?i)\\bO([,.])(\\d+)").replace(math) { "0," + it.groupValues[2] }
            math = Regex("(\\d)\\{,\\}(\\d)").replace(math) { it.groupValues[1] + "," + it.groupValues[2] }
            math = Regex("0\\s*\\{\\}\\s*(\\d+)").replace(math) { "0," + it.groupValues[1] }

            val symbols = listOf(
                "\\cdot" to " · ", "\\times" to " × ", "\\div" to " ÷ ",
                "\\pm" to " ± ", "\\mp" to " ∓ ", "\\leq" to " ≤ ", "\\le" to " ≤ ",
                "\\geq" to " ≥ ", "\\ge" to " ≥ ", "\\neq" to " ≠ ",
                "\\approx" to " ≈ ", "\\infty" to "∞", "\\pi" to "π",
                "\\alpha" to "α", "\\beta" to "β", "\\gamma" to "γ"
            )
            for ((command, symbol) in symbols) math = math.replace(command, symbol)

            val fractions = mapOf("1/2" to "½", "1/3" to "⅓", "2/3" to "⅔", "1/4" to "¼", "3/4" to "¾",
                "1/5" to "⅕", "2/5" to "⅖", "3/5" to "⅗", "4/5" to "⅘", "1/6" to "⅙", "5/6" to "⅚",
                "1/8" to "⅛", "3/8" to "⅜", "5/8" to "⅝", "7/8" to "⅞")
            val fractionPattern = Regex("\\\\(?:dfrac|tfrac|frac)\\s*\\{(\\d+)}\\s*\\{(\\d+)}")
            math = fractionPattern.replace(math) { match ->
                val key = match.groupValues[1] + "/" + match.groupValues[2]
                fractions[key] ?: (match.groupValues[1] + "⁄" + match.groupValues[2])
            }
            math = Regex("\\\\sqrt\\s*\\{([^{}]+)}").replace(math) { "√(" + it.groupValues[1] + ")" }

            // C2^{1} is a flattened form of C₂¹; also support ordinary indexed powers.
            math = Regex("\\b([Cc])(\\d+)\\s*\\^\\{([^{}]+)}").replace(math) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            math = Regex("([A-Za-zА-Яа-я])_\\{([^{}]+)}\\s*\\^\\{([^{}]+)}").replace(math) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            math = Regex("([A-Za-zА-Яа-я])_\\{([^{}]+)}\\s*\\^([A-Za-z0-9]+)").replace(math) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            math = Regex("([A-Za-zА-Яа-я])_([A-Za-z0-9]+)\\s*\\^\\{([^{}]+)}").replace(math) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            math = Regex("([A-Za-zА-Яа-я])_([A-Za-z0-9]+)\\^([A-Za-z0-9]+)").replace(math) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            math = Regex("([A-Za-zА-Яа-я0-9)])\\^\\{([^{}]+)}").replace(math) { it.groupValues[1] + "<sup>" + it.groupValues[2] + "</sup>" }
            math = Regex("([A-Za-zА-Яа-я0-9)])_\\{([^{}]+)}").replace(math) { it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub>" }
            math = Regex("([A-Za-zА-Яа-я0-9)])\\^([0-9]+)").replace(math) { it.groupValues[1] + "<sup>" + it.groupValues[2] + "</sup>" }
            math = Regex("([A-Za-zА-Яа-я0-9)])_([0-9]+)").replace(math) { it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub>" }
            return math.replace("{", "").replace("}", "").trim()
        }

''' + anchor
if anchor not in s:
    raise SystemExit("inline formatter insertion point not found")
s = s.replace(anchor, helper, 1)

needle = '''            value = esc(value)
            // Links are restricted to http(s) and mailto destinations.
'''
replacement = r'''            value = esc(value)
            // Protect complete math spans before Markdown can alter their contents.
            val mathDelimiters = Regex("\\$\\$([\\s\\S]+?)\\$\\$|\\$([^$\\n]+)\\$|\\\\\\((.+?)\\\\\\)|\\\\\\[([\\s\\S]+?)\\\\\\]")
            value = mathDelimiters.replace(value) { match ->
                val expression = (1..4).firstNotNullOfOrNull { index -> match.groups[index]?.value } ?: match.value
                hold(renderMath(expression))
            }
            // Also support flattened indices/powers when the model omits math delimiters.
            value = Regex("\\b([Cc])(\\d+)\\s*\\^\\{([^{}]+)}").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            value = Regex("([A-Za-zА-Яа-я])_\\{([^{}]+)}\\s*\\^\\{([^{}]+)}").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            value = Regex("([A-Za-zА-Яа-я])_\\{([^{}]+)}\\s*\\^([A-Za-z0-9]+)").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            value = Regex("([A-Za-zА-Яа-я])_([A-Za-z0-9]+)\\s*\\^\\{([^{}]+)}").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            value = Regex("([A-Za-zА-Яа-я])_([A-Za-z0-9]+)\\^([A-Za-z0-9]+)").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
            // Links are restricted to http(s) and mailto destinations.
'''
if needle not in s:
    raise SystemExit("Markdown formatter math insertion point not found")
s = s.replace(needle, replacement, 1)

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
old_version = '''        versionCode = 87
        versionName = "3.77-math-indices-powers"'''
if old_version not in b:
    raise SystemExit("3.77 version baseline mismatch")
b = b.replace("versionCode = 87", "versionCode = 88", 1)
b = b.replace('versionName = "3.77-math-indices-powers"', 'versionName = "3.78-latex-math-rendering"', 1)
build.write_text(b, encoding="utf-8")
main.write_text(s, encoding="utf-8")

(root / "CHANGELOG_3.78.txt").write_text(
    "StudyPlanner 3.78 — корректное отображение формул\\n\\n"
    "- Формулы в $...$, $$...$$, \\\\( ... \\\\) и \\\\[ ... \\\\] отображаются как математика.\\n"
    "- Степени и индексы, включая C₂¹, отображаются надстрочно/подстрочно.\\n"
    "- LaTeX-команды умножения, деления, сравнений, корня и дробей преобразуются в символы.\\n"
    "- Исправляются искажения MЭШ O{,}5 и 0{}5 в десятичные 0,5 внутри формул.\\n"
    "- Обычный текст и фрагменты кода не проходят математическую нормализацию.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.78 LaTeX math rendering patch applied")
