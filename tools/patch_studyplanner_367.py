from pathlib import Path

root = Path("unpacked/StudyPlanner")
p = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '''                val schema = buildCdzSchema(parsed)
                val clipboard = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
                clipboard.setPrimaryClip(ClipData.newPlainText("Структура ЦДЗ", schema))
                Toast.makeText(this@MainActivity, "Структура скопирована. Можешь прислать её сюда.", Toast.LENGTH_LONG).show()'''
new = '''                val snapshot = buildCdzSnapshot(parsed)
                val clipboard = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
                clipboard.setPrimaryClip(ClipData.newPlainText("Данные материалов ЦДЗ", snapshot))
                Toast.makeText(this@MainActivity, "Данные материалов скопированы без токенов и секретных параметров.", Toast.LENGTH_LONG).show()'''
if old not in s:
    raise SystemExit("copy button anchor missing")
s = s.replace(old, new, 1)

old_label = 'text = "Скопировать структуру материалов"'
new_label = 'text = "Скопировать данные материалов"'
if old_label not in s:
    raise SystemExit("copy button label anchor missing")
s = s.replace(old_label, new_label, 1)

marker = '''    /** Builds a value-free description of the MESH materials tree for diagnostics. */
    private fun buildCdzSchema(value: Any?, depth: Int = 0): String {'''
helper = '''    /** Copies actual MESH material values while recursively removing credentials and URL query strings. */
    private fun buildCdzSnapshot(value: Any?, depth: Int = 0): String {
        val secretKey = Regex("""(?i)(token|auth|authorization|cookie|password|passwd|secret|session|credential|private.?key|refresh.?key|access.?key)""")
        val secretValue = Regex("""(?i)(token|authorization|cookie|password|secret|session)\\s*[:=]\\s*[^,;\\s}]+""")
        val url = Regex("""https?://[^\\s"'<>]+""", RegexOption.IGNORE_CASE)
        fun cleanString(raw: String): String {
            var result = url.replace(raw) { match ->
                match.value.substringBefore('?').substringBefore('#')
            }
            result = secretValue.replace(result) { match ->
                match.value.substringBefore(':').substringBefore('=') + "=[REDACTED]"
            }
            return result.take(1600)
        }
        fun safe(item: Any?, level: Int): Any? {
            if (level > 10) return "[MAX_DEPTH]"
            return when (item) {
                null, JSONObject.NULL -> JSONObject.NULL
                is JSONObject -> {
                    val out = JSONObject()
                    val keys = item.keys()
                    var count = 0
                    while (keys.hasNext() && count < 150) {
                        val key = keys.next()
                        if (secretKey.containsMatchIn(key)) continue
                        out.put(key, safe(item.opt(key), level + 1))
                        count++
                    }
                    out
                }
                is JSONArray -> {
                    val out = JSONArray()
                    for (i in 0 until minOf(item.length(), 100)) {
                        out.put(safe(item.opt(i), level + 1))
                    }
                    if (item.length() > 100) out.put("[TRUNCATED: ${item.length() - 100} more items]")
                    out
                }
                is String -> cleanString(item)
                is Number, is Boolean -> item
                else -> cleanString(item.toString())
            }
        }
        val result = safe(value, depth)
        val json = when (result) {
            is JSONObject -> result.toString(2)
            is JSONArray -> result.toString(2)
            else -> JSONObject().put("value", result).toString(2)
        }
        return if (json.length > 28000) json.take(28000) + "\\n[REPORT TRUNCATED]" else json
    }

    /** Builds a value-free description of the MESH materials tree for diagnostics. */
    private fun buildCdzSchema(value: Any?, depth: Int = 0): String {'''
if marker not in s:
    raise SystemExit("schema helper anchor missing")
s = s.replace(marker, helper, 1)
p.write_text(s, encoding="utf-8")

bp = root / "app/build.gradle.kts"
b = bp.read_text(encoding="utf-8")
if 'versionCode = 76' not in b or 'versionName = "3.66-digital-teacher-diagnostics"' not in b:
    raise SystemExit("3.66 baseline mismatch")
b = b.replace("versionCode = 76", "versionCode = 77", 1)
b = b.replace('versionName = "3.66-digital-teacher-diagnostics"', 'versionName = "3.67-cdz-material-data-snapshot"', 1)
bp.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.67.txt").write_text(
    "StudyPlanner 3.67 — реальные данные материалов ЦДЗ\\n\\n"
    "- Кнопка копирует фактические JSON-значения материалов МЭШ, а не только схему полей.\\n"
    "- Сохраняются полезные идентификаторы, типы, названия, действия и вложенные данные.\\n"
    "- Поля с токенами, авторизацией, cookies, паролями и секретами исключаются.\\n"
    "- Query/fragment URL удаляются; длинные отчёты ограничиваются.\\n",
    encoding="utf-8",
)
print("StudyPlanner 3.67 real materials snapshot applied")
