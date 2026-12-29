from pathlib import Path
root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")
old = """            val year = (0 until years.length()).mapNotNull { years.optJSONObject(it) }
                .firstOrNull { it.optBoolean("current_year") } ?: error("не найден текущий учебный год")
            val yearId = year.optLong("id")"""
new = """            val yearItems = (0 until years.length()).mapNotNull { years.optJSONObject(it) }
            if (yearItems.isEmpty()) error("МЭШ вернул пустой список учебных лет")
            fun dateValue(obj: JSONObject, vararg keys: String): Long? {
                for (key in keys) {
                    val raw = obj.optString(key).trim()
                    if (raw.isBlank() || raw == "null") continue
                    val parsed = runCatching { java.time.LocalDate.parse(raw.take(10)).toEpochDay() }.getOrNull()
                    if (parsed != null) return parsed
                    val millis = raw.toLongOrNull()
                    if (millis != null) return if (millis > 100000000000L) millis / 86400000L else millis / 86400L
                }
                return null
            }
            val today = java.time.LocalDate.now().toEpochDay()
            val year = yearItems.firstOrNull { it.optBoolean("current_year") || it.optBoolean("is_current") }
                ?: yearItems.firstOrNull { item ->
                    val start = dateValue(item, "start_date", "begin_date", "date_start", "start_at")
                    val finish = dateValue(item, "end_date", "finish_date", "date_end", "end_at")
                    start != null && finish != null && today in start..finish
                }
                ?: yearItems.filter { dateValue(it, "end_date", "finish_date", "date_end", "end_at") != null }
                    .maxByOrNull { dateValue(it, "end_date", "finish_date", "date_end", "end_at") ?: Long.MIN_VALUE }
                ?: yearItems.last()
            val yearId = year.optLong("id")"""
if old not in s: raise SystemExit("3.56: current-year selection block not found")
s = s.replace(old, new, 1)
mesh.write_text(s, encoding="utf-8")
build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if "versionCode = 65" not in b or 'versionName = "3.55-mesh-average-diagnostics"' not in b: raise SystemExit("3.56: expected 3.55 baseline")
b = b.replace("versionCode = 65", "versionCode = 66", 1).replace('versionName = "3.55-mesh-average-diagnostics"', 'versionName = "3.56-mesh-current-year-detection"', 1)
build.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.56.txt").write_text("StudyPlanner 3.56 — исправление определения текущего учебного года МЭШ\\n\\n- Учитывается флаг current_year/is_current.\\n- Добавлено определение года по датам начала и окончания.\\n- Добавлен запасной выбор последнего доступного учебного года.\\n", encoding="utf-8")
print("StudyPlanner 3.56 patch applied")