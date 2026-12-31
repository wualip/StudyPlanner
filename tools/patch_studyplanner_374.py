from pathlib import Path

root = Path('unpacked/StudyPlanner')
main = root / 'app/src/main/java/com/example/studyplanner/MainActivity.kt'
s = main.read_text(encoding='utf-8')

anchor = '''    private fun label(textValue: String, color: Int, size: Float, bold: Boolean) =
        TextView(this).apply {
            text = textValue
            textSize = size
            setTextColor(color)
            if (bold) setTypeface(null, Typeface.BOLD)
        }
'''
helper = r'''    private fun formatAiText(source: String): CharSequence {
        val accentHex = String.format(Locale.US, "#%06X", 0xFFFFFF and accent)
        fun esc(value: String): String = value
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        fun inline(raw: String): String {
            val protected = mutableListOf<String>()
            fun hold(value: String): String {
                val token = "@@SP" + protected.size + "@@"
                protected.add(value)
                return token
            }
            // Preserve a small allow-list of harmless formatting tags from model output.
            var value = Regex("(?i)</?(?:b|strong|i|em|u|s|del|mark|sup|sub|code|br)\\s*>")
                .replace(raw) { hold(it.value) }
            // Protect code spans before applying emphasis rules.
            value = Regex("\\x60([^\\x60]+)\\x60").replace(value) { hold("<tt><font color=\"" + accentHex + "\">" + esc(it.groupValues[1]) + "</font></tt>") }
            value = esc(value)
            // Links are restricted to http(s) and mailto destinations.
            value = Regex("\\[([^]\\n]+)]\\((https?://[^)\\s]+|mailto:[^)\\s]+)\\)").replace(value) {
                "<a href=\"" + it.groupValues[2] + "\">" + it.groupValues[1] + "</a>"
            }
            value = Regex("\\*\\*\\*(.+?)\\*\\*\\*").replace(value) { "<b><i>" + it.groupValues[1] + "</i></b>" }
            value = Regex("(?<!\\*)\\*\\*(.+?)\\*\\*(?!\\*)").replace(value) { "<b>" + it.groupValues[1] + "</b>" }
            value = Regex("__(.+?)__").replace(value) { "<b>" + it.groupValues[1] + "</b>" }
            value = Regex("~~(.+?)~~").replace(value) { "<del>" + it.groupValues[1] + "</del>" }
            value = Regex("==(.+?)==").replace(value) { "<font color=\"" + accentHex + "\"><b>" + it.groupValues[1] + "</b></font>" }
            value = Regex("(?<!\\*)\\*([^*\\n]+)\\*(?!\\*)").replace(value) { "<i>" + it.groupValues[1] + "</i>" }
            value = Regex("(?<![\\p{L}\\p{N}])_([^_\\n]+)_(?![\\p{L}\\p{N}])").replace(value) { "<i>" + it.groupValues[1] + "</i>" }
            value = Regex("(?i)&lt;(u|sup|sub|mark|del|s|b|strong|i|em|code)&gt;").replace(value) { "<" + it.groupValues[1].lowercase(Locale.US) + ">" }
            value = Regex("(?i)&lt;/(u|sup|sub|mark|del|s|b|strong|i|em|code)&gt;").replace(value) { "</" + it.groupValues[1].lowercase(Locale.US) + ">" }
            value = value.replace(Regex("@@SP(\\d+)@@")) { match -> protected.getOrNull(match.groupValues[1].toInt()) ?: match.value }
            return value
        }

        fun tableSeparator(line: String): Boolean {
            val cells = line.trim().trim('|').split('|')
            return cells.isNotEmpty() && cells.all { cell ->
                val clean = cell.trim().replace(":", "")
                clean.isNotEmpty() && clean.all { it == '-' }
            }
        }
        fun cells(line: String) = line.trim().removePrefix("|").removeSuffix("|").split('|').map { it.trim() }

        val lines = source.replace("\r", "").split('\n')
        val html = StringBuilder()
        var i = 0
        var listType = ""
        fun closeList() {
            if (listType.isNotEmpty()) { html.append(if (listType == "ul") "</ul>" else "</ol>"); listType = "" }
        }
        while (i < lines.size) {
            val line = lines[i]
            if (line.isBlank()) { closeList(); i++; continue }
            if (line.trimStart().startsWith(96.toChar().toString().repeat(3)) || line.trimStart().startsWith("~~~")) {
                closeList()
                val fence = line.trimStart().takeWhile { it.code == 96 || it == '~' }
                i++
                val code = mutableListOf<String>()
                while (i < lines.size && !lines[i].trimStart().startsWith(fence)) { code.add(lines[i]); i++ }
                if (i < lines.size) i++
                html.append("<pre><tt><font color=\"" + accentHex + "\">").append(esc(code.joinToString("\n"))).append("</font></tt></pre>")
                continue
            }
            val heading = Regex("^ {0,3}(#{1,6})\\s+(.+?)\\s*#*\\s*$").matchEntire(line)
            if (heading != null) {
                closeList()
                val level = heading.groupValues[1].length
                html.append("<h" + level + "><font color=\"" + accentHex + "\">").append(inline(heading.groupValues[2])).append("</font></h" + level + ">")
                i++; continue
            }
            if (Regex("^\\s{0,3}([-*_])(?:\\s*\\1){2,}\\s*$").matches(line)) {
                closeList(); html.append("<hr>"); i++; continue
            }
            if (line.trimStart().startsWith(">")) {
                closeList()
                val quote = mutableListOf<String>()
                while (i < lines.size && lines[i].trimStart().startsWith(">")) {
                    quote.add(lines[i].trimStart().removePrefix(">").trimStart()); i++
                }
                html.append("<blockquote><p>").append(quote.joinToString("<br>") { inline(it) }).append("</p></blockquote>")
                continue
            }
            if (i + 1 < lines.size && line.contains('|') && tableSeparator(lines[i + 1])) {
                closeList()
                val rows = mutableListOf(cells(line)); i += 2
                while (i < lines.size && lines[i].contains('|') && lines[i].isNotBlank()) { rows.add(cells(lines[i])); i++ }
                html.append("<table><tr>")
                rows.first().forEach { html.append("<th>").append(inline(it)).append("</th>") }
                html.append("</tr>")
                rows.drop(1).forEach { row ->
                    html.append("<tr>")
                    row.forEach { html.append("<td>").append(inline(it)).append("</td>") }
                    html.append("</tr>")
                }
                html.append("</table>")
                continue
            }
            val unordered = Regex("^\\s{0,3}[-+*]\\s+(.*)$").matchEntire(line)
            val ordered = Regex("^\\s{0,3}\\d+[.)]\\s+(.*)$").matchEntire(line)
            if (unordered != null || ordered != null) {
                val nextType = if (ordered != null) "ol" else "ul"
                if (listType != nextType) { closeList(); listType = nextType; html.append(if (nextType == "ul") "<ul>" else "<ol>") }
                val rawItem = if (ordered != null) ordered.groupValues[1] else unordered!!.groupValues[1]
                val task = Regex("^\\[([ xX])\\]\\s*(.*)$").matchEntire(rawItem)
                val item = if (task != null) (if (task.groupValues[1].isBlank()) "☐  " else "☑  ") + task.groupValues[2] else rawItem
                html.append("<li>").append(inline(item)).append("</li>")
                i++; continue
            }
            closeList()
            val paragraph = mutableListOf<String>()
            while (i < lines.size && lines[i].isNotBlank()) {
                val candidate = lines[i]
                if (candidate.trimStart().startsWith(96.toChar().toString().repeat(3)) || candidate.trimStart().startsWith("~~~") || candidate.trimStart().startsWith(">") || Regex("^ {0,3}#{1,6}\\s+").containsMatchIn(candidate) || Regex("^\\s{0,3}([-+*]|\\d+[.)])\\s+").containsMatchIn(candidate)) break
                paragraph.add(candidate); i++
                if (i + 1 < lines.size && lines[i].contains('|') && tableSeparator(lines[i + 1])) break
            }
            if (paragraph.isEmpty()) { i++; continue }
            html.append("<p>").append(paragraph.joinToString("<br>") { inline(it) }).append("</p>")
        }
        closeList()
        @Suppress("DEPRECATION")
        return if (Build.VERSION.SDK_INT >= 24) {
            android.text.Html.fromHtml(html.toString(), android.text.Html.FROM_HTML_MODE_COMPACT)
        } else {
            android.text.Html.fromHtml(html.toString())
        }
    }
'''
if anchor not in s:
    raise SystemExit('label helper anchor missing')
s = s.replace(anchor, anchor + '\n' + helper, 1)

old = '''                bubble.addView(label(message.text, white, 13f, false).apply { setPadding(0, dp(5), 0, 0) })'''
new = '''                val messageBody = TextView(this).apply {
                    text = formatAiText(message.text)
                    textSize = 13f
                    setTextColor(white)
                    setPadding(0, dp(5), 0, 0)
                    setTextIsSelectable(true)
                    movementMethod = android.text.method.LinkMovementMethod.getInstance()
                    linksClickable = true
                }
                bubble.addView(messageBody)'''
if old not in s: raise SystemExit('chat bubble anchor missing')
s = s.replace(old, new, 1)

old = '''        aiResult = TextView(this).apply { text = "Здесь появятся задания и разборы после анализа."; textSize = 14f; setTextColor(white); setTextIsSelectable(true); setPadding(dp(14), dp(14), dp(14), dp(22)); background = rounded(panel, 14) }'''
new = '''        aiResult = TextView(this).apply {
            text = "Здесь появятся задания и разборы после анализа."
            textSize = 14f
            setTextColor(white)
            setTextIsSelectable(true)
            setPadding(dp(14), dp(14), dp(14), dp(22))
            background = rounded(panel, 14)
            movementMethod = android.text.method.LinkMovementMethod.getInstance()
            linksClickable = true
        }'''
if old not in s: raise SystemExit('CDZ result TextView anchor missing')
s = s.replace(old, new, 1)

replacements = {
    'aiResult.text = combined.toString()': 'aiResult.text = formatAiText(combined.toString())',
    'aiResult.text = combined.toString().ifBlank { "Нет заданий для анализа." }': 'aiResult.text = formatAiText(combined.toString().ifBlank { "Нет заданий для анализа." })',
    'aiResult.text = partial + "\\n\\nНе удалось обработать оставшиеся задания: " + (e.message ?: "временная ошибка ИИ") + "\\n\\nНажми «Продолжить анализ» после восстановления соединения. Готовые ответы будут взяты из локального кэша."': 'aiResult.text = formatAiText(partial + "\\n\\nНе удалось обработать оставшиеся задания: " + (e.message ?: "временная ошибка ИИ") + "\\n\\nНажми «Продолжить анализ» после восстановления соединения. Готовые ответы будут взяты из локального кэша.")',
}
for old, new in replacements.items():
    if old not in s: raise SystemExit(f'AI result assignment anchor missing: {old[:90]}')
    s = s.replace(old, new, 1)

old = '''                        answer.text = result'''
new = '''                        answer.text = formatAiText(result)
                        answer.movementMethod = android.text.method.LinkMovementMethod.getInstance()
                        answer.linksClickable = true'''
if old not in s: raise SystemExit('AI answer dialog anchor missing')
s = s.replace(old, new, 1)

main.write_text(s, encoding='utf-8')

build = root / 'app/build.gradle.kts'
b = build.read_text(encoding='utf-8')
if 'versionCode = 83' not in b or 'versionName = "3.73-digital-math-format"' not in b:
    raise SystemExit('3.73 version baseline mismatch')
b = b.replace('versionCode = 83', 'versionCode = 84', 1)
b = b.replace('versionName = "3.73-digital-math-format"', 'versionName = "3.74-markdown-rendering"', 1)
build.write_text(b, encoding='utf-8')
(root / 'CHANGELOG_3.74.txt').write_text(
    'StudyPlanner 3.74 — форматирование ответов Study AI\n\n'
    '- Добавлено отображение Markdown: жирный, курсив, жирный курсив, зачёркивание, подчёркивание и цветное выделение.\n'
    '- Поддержаны заголовки, абзацы, цитаты, горизонтальные линии, нумерованные и маркированные списки, чек-листы.\n'
    '- Добавлены встроенный и многострочный код с моноширинным оформлением.\n'
    '- Поддержаны Markdown-ссылки и таблицы GitHub Flavored Markdown.\n'
    '- Поддержаны безопасные теги форматирования HTML: b/strong, i/em, u, s/del, mark, sup/sub.\n'
    '- Фигурные скобки и LaTeX-конструкции вроде \\frac{1}{2} сохраняются как есть; шаблоны {{...}} не удаляются.\n'
    '- Форматирование применяется к ответам в ЦДЗ, чату Study AI и окну ответа; история хранит исходный текст.\n',
    encoding='utf-8'
)
print('StudyPlanner 3.74 Markdown rendering patch applied')