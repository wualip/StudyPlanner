from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
build = root / "app/build.gradle.kts"
s = main.read_text(encoding="utf-8")

# 1) Repair compact C21 only when it is clearly followed by a multiplication sign
# or a decimal factor. This intentionally does not rewrite identifiers like C21A.
anchor = '''            // Render common inline math indices and powers as real typographic markup.\n'''
insert = r'''            // Recover compact combinatorics notation C21 only in a mathematical context.
            // The final look-ahead prevents rewriting ordinary identifiers such as C21A.
            value = Regex("(?i)\\b([Cc])(\\d)(\\d)(?=\\s*(?:[·⋅×*]|\\.\\s*\\d))").replace(value) {
                combination(it.groupValues[1], it.groupValues[2], it.groupValues[3])
            }
            // Also support already-rendered Unicode subscript/superscript digits, e.g. C₂¹.
            value = Regex("(?i)\\b([Cc])([₀₁₂₃₄₅₆₇₈₉]+)([⁰¹²³⁴⁵⁶⁷⁸⁹]+)").replace(value) {
                val lower = it.groupValues[2].map { digit ->
                    when (digit) {
                        '₀' -> '0'; '₁' -> '1'; '₂' -> '2'; '₃' -> '3'; '₄' -> '4'
                        '₅' -> '5'; '₆' -> '6'; '₇' -> '7'; '₈' -> '8'; '₉' -> '9'
                        else -> digit
                    }
                }.joinToString("")
                val upper = it.groupValues[3].map { digit ->
                    when (digit) {
                        '⁰' -> '0'; '¹' -> '1'; '²' -> '2'; '³' -> '3'; '⁴' -> '4'
                        '⁵' -> '5'; '⁶' -> '6'; '⁷' -> '7'; '⁸' -> '8'; '⁹' -> '9'
                        else -> digit
                    }
                }.joinToString("")
                combination(it.groupValues[1], lower, upper)
            }
            // A period immediately after a compact coefficient is often an AI-written
            // multiplication separator. Render it as a centered multiplication dot.
            value = Regex("(@@CB\\d+@@)\\.(?=\\d)").replace(value) { it.groupValues[1] + "·" }
            // Use the mathematical minus glyph between numeric operands only on
            // a line that actually contains a combinatorics expression.
            if (hasCombinatoricsNotation) {
                value = Regex("(\\d)\\s*-\\s*(\\d)").replace(value) { it.groupValues[1] + " − " + it.groupValues[2] }
            }
''' + anchor
if anchor not in s:
    raise SystemExit("3.86 math formatter insertion anchor not found")
s = s.replace(anchor, insert, 1)

# Track whether this inline segment contains combinatorics so that the
# numeric-minus normalization remains scoped to formulas, not ordinary ranges.
helper_anchor = '''            fun combination(letter: String, lower: String, upper: String): String {
                val token = "@@CB" + combinatoricsTokens.size + "@@"
'''
helper_replacement = '''            var hasCombinatoricsNotation = false
            fun combination(letter: String, lower: String, upper: String): String {
                hasCombinatoricsNotation = true
                val token = "@@CB" + combinatoricsTokens.size + "@@"
'''
if helper_anchor not in s:
    raise SystemExit("3.86 combination helper anchor not found")
s = s.replace(helper_anchor, helper_replacement, 1)

# 2) A lone Markdown '*' or '+' in front of a combinatorics calculation should
# not be rendered as a bullet; ordinary Markdown lists remain unchanged.
anchor = '''            val unordered = Regex("^\\\\s{0,3}[-+*]\\\\s+(.*)$").matchEntire(line)\n'''
insert = r'''            val mathFormulaBullet = Regex("(?i)^\\s{0,3}[*+]\\s+([Cc](?:_\\{?\\d+\\}?|_\\d+|\\d{2}|\\s*\\([^)]*\\)).+)$").matchEntire(line)
            if (mathFormulaBullet != null && Regex("(?:[·⋅×*]|\\.\\s*\\d|\\d\\s*-\\s*\\d)").containsMatchIn(mathFormulaBullet.groupValues[1])) {
                closeList()
                html.append("<p>").append(inline(mathFormulaBullet.groupValues[1])).append("</p>")
                i++
                continue
            }
''' + anchor
if anchor not in s:
    raise SystemExit("3.86 Markdown list parser insertion anchor not found")
s = s.replace(anchor, insert, 1)

# 3) Make future model output less likely to reintroduce the same ambiguity.
old_prompt = "Комбинаторное обозначение сочетаний записывай строго в математической форме C_2^1: нижний индекс ставь после _, верхний показатель после ^. Не пиши C21 и не заменяй индексы склеенными цифрами или записью C(2,1). Не склеивай индексы, степени, числители и знаменатели. Для MathML/LaTeX сохраняй структуру формул."
new_prompt = "Комбинаторное обозначение сочетаний записывай строго в математической форме C_2^1: нижний индекс ставь после _, верхний показатель после ^. Не пиши C21 и не заменяй индексы склеенными цифрами или записью C(2,1). Не склеивай индексы, степени, числители и знаменатели. Короткую формулу или вычисление выводи отдельной строкой без начального Markdown-маркера списка. Умножение обозначай символом · или ×, не точкой и не звёздочкой; вычитание обозначай математическим минусом −. Для MathML/LaTeX сохраняй структуру формул."
if old_prompt not in s:
    raise SystemExit("3.86 math prompt anchor not found")
s = s.replace(old_prompt, new_prompt, 1)

# 4) Force a fresh AI response; never reuse cached output from v3.86.
old_cache = 'val cacheKey = "task_v3_combination_fraction_${answerStyle}_${(pageUrl + number + taskSource + audioFingerprint).hashCode()}"'
new_cache = 'val cacheKey = "task_v4_math_notation_${answerStyle}_${(pageUrl + number + taskSource + audioFingerprint).hashCode()}"'
if old_cache not in s:
    raise SystemExit("3.86 cache key anchor not found")
s = s.replace(old_cache, new_cache, 1)

main.write_text(s, encoding="utf-8")

b = build.read_text(encoding="utf-8")
if 'versionCode = 96' not in b or 'versionName = "3.86-combinatorics-standard-indices"' not in b:
    raise SystemExit("3.86 version baseline mismatch")
b = b.replace("versionCode = 96", "versionCode = 97", 1)
b = b.replace(
    'versionName = "3.86-combinatorics-standard-indices"',
    'versionName = "3.87-combinatorics-output-repair"',
    1
)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.87.txt").write_text(
    "StudyPlanner 3.87 — исправление вывода комбинаторики\n\n"
    "- Компактная запись C21 распознаётся как C с нижним индексом 2 и верхним показателем 1, если рядом есть математический оператор и числовой множитель.\n"
    "- Поддержана и Unicode-запись C₂¹.\n"
    "- Маркер Markdown перед отдельной формулой сочетаний не отображается как лишняя точка списка. Обычные списки сохранены.\n"
    "- Точка между коэффициентом сочетаний и числовым множителем нормализуется в знак умножения ·; дефис между числами — в математический минус −.\n"
    "- Обновлены инструкция ИИ и версия ключа кэша, чтобы ответ генерировался заново.\n"
    "- Распознавание заданий, аудио и логика заполнения ответов не менялись.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.87 combinatorics output repair patch applied")
