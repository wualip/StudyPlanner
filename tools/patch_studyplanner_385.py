from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
build = root / "app/build.gradle.kts"

s = main.read_text(encoding="utf-8")

span_anchor = "    private fun formatAiText(source: String): CharSequence {"
span_class = r'''
    // Draw combinatorics notation with the upper and lower indices in one
    // shared right-hand column, rather than as two consecutive inline spans.
    private class CombinatoricsSpan(
        private val lower: String,
        private val upper: String
    ) : android.text.style.ReplacementSpan() {
        override fun getSize(
            paint: android.graphics.Paint,
            text: CharSequence,
            start: Int,
            end: Int,
            fm: android.graphics.Paint.FontMetricsInt?
        ): Int {
            val baseSize = paint.textSize
            val indexPaint = android.graphics.Paint(paint).apply {
                textSize = baseSize * 0.58f
            }
            val indexMetrics = indexPaint.fontMetricsInt
            val upperBaseline = -baseSize * 0.25f
            val lowerBaseline = baseSize * 0.25f
            fm?.let {
                it.ascent = minOf(it.ascent, (upperBaseline + indexMetrics.ascent).toInt())
                it.top = minOf(it.top, (upperBaseline + indexMetrics.top).toInt())
                it.descent = maxOf(it.descent, (lowerBaseline + indexMetrics.descent).toInt())
                it.bottom = maxOf(it.bottom, (lowerBaseline + indexMetrics.bottom).toInt())
            }
            val base = text.subSequence(start, end).toString()
            val indexWidth = maxOf(indexPaint.measureText(upper), indexPaint.measureText(lower))
            return (paint.measureText(base) + indexWidth + baseSize * 0.04f).toInt().coerceAtLeast(1)
        }

        override fun draw(
            canvas: android.graphics.Canvas,
            text: CharSequence,
            start: Int,
            end: Int,
            x: Float,
            top: Int,
            y: Int,
            bottom: Int,
            paint: android.graphics.Paint
        ) {
            val base = text.subSequence(start, end).toString()
            canvas.drawText(base, x, y.toFloat(), paint)
            val indexPaint = android.graphics.Paint(paint).apply {
                textSize = paint.textSize * 0.58f
            }
            val indexX = x + paint.measureText(base) + paint.textSize * 0.015f
            canvas.drawText(upper, indexX, y - paint.textSize * 0.25f, indexPaint)
            canvas.drawText(lower, indexX, y + paint.textSize * 0.25f, indexPaint)
        }
    }

'''
if span_anchor not in s:
    raise SystemExit("formatAiText insertion point not found")
if "private class CombinatoricsSpan(" not in s:
    s = s.replace(span_anchor, span_class + span_anchor, 1)

local_anchor = '''        val accentHex = String.format(Locale.US, "#%06X", 0xFFFFFF and accent)
        fun esc(value: String): String = value
'''
local_replacement = '''        val accentHex = String.format(Locale.US, "#%06X", 0xFFFFFF and accent)
        val combinatoricsTokens = mutableListOf<Triple<String, String, String>>()
        fun esc(value: String): String = value
'''
if local_anchor not in s:
    raise SystemExit("formatAiText local state insertion point not found")
s = s.replace(local_anchor, local_replacement, 1)

hold_anchor = '''            fun hold(value: String): String {
                val token = "@@SP" + protected.size + "@@"
                protected.add(value)
                return token
            }
            // Preserve a small allow-list of harmless formatting tags from model output.
            var value = Regex("(?i)</?(?:b|strong|i|em|u|s|del|mark|sup|sub|code|br)\\\\s*>")
                .replace(raw) { hold(it.value) }
'''
hold_replacement = '''            fun hold(value: String): String {
                val token = "@@SP" + protected.size + "@@"
                protected.add(value)
                return token
            }
            fun combination(letter: String, lower: String, upper: String): String {
                val token = "@@CB" + combinatoricsTokens.size + "@@"
                combinatoricsTokens.add(Triple(letter, lower, upper))
                return token
            }
            // Normalize already-rendered HTML first, before the generic tag sanitizer protects it.
            var value = Regex("(?i)\\\\b([Cc])\\\\s*<sub>([^<>]+)</sub>\\\\s*<sup>([^<>]+)</sup>").replace(raw) {
                combination(it.groupValues[1], it.groupValues[2], it.groupValues[3])
            }
            value = Regex("(?i)\\\\b([Cc])\\\\s*<sup>([^<>]+)</sup>\\\\s*<sub>([^<>]+)</sub>").replace(value) {
                combination(it.groupValues[1], it.groupValues[3], it.groupValues[2])
            }
            // Preserve a small allow-list of harmless formatting tags from model output.
            value = Regex("(?i)</?(?:b|strong|i|em|u|s|del|mark|sup|sub|code|br)\\\\s*>")
                .replace(value) { hold(it.value) }
'''
if hold_anchor not in s:
    raise SystemExit("inline token insertion point not found")
s = s.replace(hold_anchor, hold_replacement, 1)

old1 = '''            value = Regex("(?i)\\\\b([Cc])\\\\s*\\\\(\\\\s*(\\\\d+)\\\\s*,\\\\s*(\\\\d+)\\\\s*\\\\)").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
'''
new1 = '''            value = Regex("(?i)\\\\b([Cc])\\\\s*\\\\(\\\\s*(\\\\d+)\\\\s*,\\\\s*(\\\\d+)\\\\s*\\\\)").replace(value) {
                combination(it.groupValues[1], it.groupValues[2], it.groupValues[3])
            }
'''
if old1 not in s:
    raise SystemExit("C( n, k ) combinatorics formatter not found")
s = s.replace(old1, new1, 1)

old2 = '''            value = Regex("(?i)\\\\b([Cc])_\\\\{([^{}]+)\\\\}\\\\s*\\\\^\\\\{([^{}]+)\\\\}").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
'''
new2 = '''            value = Regex("(?i)\\\\b([Cc])_\\\\{([^{}]+)\\\\}\\\\s*\\\\^\\\\{([^{}]+)\\\\}").replace(value) {
                combination(it.groupValues[1], it.groupValues[2], it.groupValues[3])
            }
'''
if old2 not in s:
    raise SystemExit("C_{n}^{k} combinatorics formatter not found")
s = s.replace(old2, new2, 1)

old3 = '''            value = Regex("(?i)\\\\b([Cc])_(\\\\d+)\\\\s*\\\\^\\\\{?([A-Za-zА-Яа-я0-9]+)\\\\}?").replace(value) {
                it.groupValues[1] + "<sub>" + it.groupValues[2] + "</sub><sup>" + it.groupValues[3] + "</sup>"
            }
'''
new3 = '''            value = Regex("(?i)\\\\b([Cc])_(\\\\d+)\\\\s*\\\\^\\\\{?([A-Za-zА-Яа-я0-9]+)\\\\}?").replace(value) {
                combination(it.groupValues[1], it.groupValues[2], it.groupValues[3])
            }
            // Also accept compact Unicode notation such as C2¹ from AI output.
            value = Regex("(?i)\\\\b([Cc])\\\\s*(\\\\d+)([⁰¹²³⁴⁵⁶⁷⁸⁹]+)").replace(value) {
                val normalUpper = it.groupValues[3].map { digit ->
                    when (digit) {
                        '⁰' -> '0'; '¹' -> '1'; '²' -> '2'; '³' -> '3'; '⁴' -> '4'
                        '⁵' -> '5'; '⁶' -> '6'; '⁷' -> '7'; '⁸' -> '8'; '⁹' -> '9'
                        else -> digit
                    }
                }.joinToString("")
                combination(it.groupValues[1], it.groupValues[2], normalUpper)
            }
'''
if old3 not in s:
    raise SystemExit("C_n^k combinatorics formatter not found")
s = s.replace(old3, new3, 1)

return_anchor = '''        @Suppress("DEPRECATION")
        return if (Build.VERSION.SDK_INT >= 24) {
            android.text.Html.fromHtml(html.toString(), android.text.Html.FROM_HTML_MODE_COMPACT)
        } else {
            android.text.Html.fromHtml(html.toString())
        }
'''
return_replacement = '''        @Suppress("DEPRECATION")
        val parsed = if (Build.VERSION.SDK_INT >= 24) {
            android.text.Html.fromHtml(html.toString(), android.text.Html.FROM_HTML_MODE_COMPACT)
        } else {
            android.text.Html.fromHtml(html.toString())
        }
        val rendered = android.text.SpannableStringBuilder(parsed)
        combinatoricsTokens.forEachIndexed { index, notation ->
            val token = "@@CB" + index + "@@"
            var position = rendered.indexOf(token)
            while (position >= 0) {
                rendered.replace(position, position + token.length, notation.first)
                rendered.setSpan(
                    CombinatoricsSpan(notation.second, notation.third),
                    position,
                    position + notation.first.length,
                    android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                )
                position = rendered.indexOf(token, position + notation.first.length)
            }
        }
        return rendered
'''
if return_anchor not in s:
    raise SystemExit("formatAiText return block not found")
s = s.replace(return_anchor, return_replacement, 1)

main.write_text(s, encoding="utf-8")

b = build.read_text(encoding="utf-8")
if 'versionCode = 94' not in b or 'versionName = "3.84-regex-crash-fix"' not in b:
    raise SystemExit("3.84 version baseline mismatch")
b = b.replace("versionCode = 94", "versionCode = 95", 1)
b = b.replace(
    'versionName = "3.84-regex-crash-fix"',
    'versionName = "3.85-stacked-combinatorics-indices"',
    1
)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.85.txt").write_text(
    "StudyPlanner 3.85 — вертикальное расположение индексов сочетаний\n\n"
    "- Верхний и нижний индексы C(n,k) теперь выравниваются в одной колонке справа от C.\n"
    "- Поддержаны C(2,1), C_{2}^{1}, C_2^1, HTML sub/sup и компактная запись C2¹.\n"
    "- Обычные степени и индексы других выражений остаются без изменений.\n"
    "- Логика ИИ, аудио и передача данных не менялись.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.85 stacked combinatorics indices patch applied")
