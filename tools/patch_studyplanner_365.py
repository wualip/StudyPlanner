from pathlib import Path

root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = mesh.read_text(encoding="utf-8")
marker = "    private suspend fun loadOfficialAverages(studentId: Long): Triple<List<String>, String, Double?> {"
helper = '''    private fun isPointMark(mark: JSONObject): Boolean {
        val booleanKeys = listOf("is_point", "isPoint", "point", "is_planned", "isPlanned",
            "is_predicted", "isPredicted", "is_forecast", "isForecast", "is_preliminary",
            "isPreliminary", "is_draft", "isDraft", "is_temporary", "isTemporary")
        if (booleanKeys.any { key ->
                when (val value = mark.opt(key)) {
                    is Boolean -> value
                    is Number -> value.toInt() == 1
                    is String -> value.trim().equals("true", true) || value.trim() == "1" ||
                        value.trim().equals("точка", true)
                    else -> false
                }
            }) return true
        val typeText = listOf("type", "mark_type", "markType", "kind", "status", "state",
            "value_type", "assessment_type").map { mark.optString(it, "") }.joinToString(" ").lowercase()
        return listOf("точк", "point", "planned", "forecast", "predicted", "preliminary", "draft")
            .any { typeText.contains(it) }
    }

    private fun pointMetadata(mark: JSONObject): String =
        mark.keys().asSequence()
            .filter { it.contains("point", true) || it.contains("type", true) ||
                it.contains("status", true) || it.contains("plan", true) ||
                it.contains("forecast", true) || it.contains("predict", true) ||
                it.contains("draft", true) || it.contains("prelim", true) }
            .take(12)
            .joinToString(";") { key -> "$key=\${mark.opt(key)}" }
            .take(350)

'''
if marker not in s:
    raise SystemExit("3.65: loadOfficialAverages anchor missing")
s = s.replace(marker, helper + marker, 1)
old = '                        val mark = periodMarks.optJSONObject(markIndex) ?: continue\n                        val markId = mark.optString("id")'
new = '                        val mark = periodMarks.optJSONObject(markIndex) ?: continue\n                        if (isPointMark(mark)) continue\n                        val markId = mark.optString("id")'
if old not in s:
    raise SystemExit("3.65: official mark loop anchor missing")
s = s.replace(old, new, 1)
old = '''                val weight = mark.optInt("weight", 1).coerceAtLeast(1)
                val id = mark.optString("id").takeUnless { it.isBlank() || it == "null" }.orEmpty()
                val row = "$date · $subject · $value · $weight · $id"'''
new = '''                val weight = mark.optInt("weight", 1).coerceAtLeast(1)
                val id = mark.optString("id").takeUnless { it.isBlank() || it == "null" }.orEmpty()
                val pointType = if (isPointMark(mark)) "POINT" else "GRADE"
                val metadata = pointMetadata(mark)
                val row = "$date · $subject · $value · $weight · $id · $pointType · $metadata"'''
if old not in s:
    raise SystemExit("3.65: sync mark row anchor missing")
s = s.replace(old, new, 1)
mesh.write_text(s, encoding="utf-8")

s = main.read_text(encoding="utf-8")
old = '''        data class ParsedMark(val date: LocalDate?, val subject: String, val grade: Int, val weight: Int, val original: String)
        val parsed = rawRows.mapNotNull { row ->
            val parts = row.split(" · ")
            if (parts.size < 3) return@mapNotNull null
            val value = parts.getOrNull(2)?.trim() ?: return@mapNotNull null
            val gradeMatch = Regex("^([1-5])(?:[.,]0)?[+-]?$", RegexOption.IGNORE_CASE).matchEntire(value) ?: return@mapNotNull null
            val subject = parts[1].trim().ifBlank { "Без предмета" }
            val weight = parts.getOrNull(3)?.toIntOrNull()?.coerceAtLeast(1) ?: 1
            ParsedMark(StudyDates.dateOf(parts.first()), subject, gradeMatch.groupValues[1].toInt(), weight, "\${parts.first()} · $subject · $value")
        }'''
new = '''        data class ParsedMark(val date: LocalDate?, val subject: String, val grade: Int, val weight: Int, val original: String, val isPoint: Boolean, val metadata: String)
        val parsed = rawRows.mapNotNull { row ->
            val parts = row.split(" · ")
            if (parts.size < 3) return@mapNotNull null
            val value = parts.getOrNull(2)?.trim() ?: return@mapNotNull null
            val gradeMatch = Regex("^([1-5])(?:[.,]0)?[+-]?$", RegexOption.IGNORE_CASE).matchEntire(value) ?: return@mapNotNull null
            val subject = parts[1].trim().ifBlank { "Без предмета" }
            val weight = parts.getOrNull(3)?.toIntOrNull()?.coerceAtLeast(1) ?: 1
            val isPoint = parts.getOrNull(5) == "POINT"
            val metadata = parts.getOrNull(6).orEmpty()
            ParsedMark(StudyDates.dateOf(parts.first()), subject, gradeMatch.groupValues[1].toInt(), weight, "\${parts.first()} · $subject · $value", isPoint, metadata)
        }'''
if old not in s:
    raise SystemExit("3.65: parsed mark model anchor missing")
s = s.replace(old, new, 1)
old = '''        val marks = parsed.filter { mark ->
            mark.date != null && !mark.date.isBefore(periodStart) && !mark.date.isAfter(periodEnd)
        }'''
new = '''        val marks = parsed.filter { mark ->
            !mark.isPoint && mark.date != null && !mark.date.isBefore(periodStart) && !mark.date.isAfter(periodEnd)
        }'''
if old not in s:
    raise SystemExit("3.65: period marks filter anchor missing")
s = s.replace(old, new, 1)
old = '''        val latest = marks.sortedByDescending { it.date ?: LocalDate.MIN }.take(8).map { it.original }
        renderTextDateSection("ПОСЛЕДНИЕ ОЦЕНКИ", latest, "Оценок пока нет.")'''
new = '''        val latest = marks.sortedByDescending { it.date ?: LocalDate.MIN }.take(8).map { it.original }
        renderTextDateSection("ПОСЛЕДНИЕ ОЦЕНКИ", latest, "Оценок пока нет.")
        val pointRows = parsed.filter { it.isPoint && it.date != null && !it.date.isBefore(periodStart) && !it.date.isAfter(periodEnd) }
        if (pointRows.isNotEmpty()) {
            val pointsCard = card()
            pointsCard.addView(label("ТОЧКИ · НЕ УЧИТЫВАЮТСЯ В СРЕДНЕМ", white, 11f, true))
            pointRows.sortedByDescending { it.date }.forEach { point ->
                pointsCard.addView(label("\${point.date} · \${point.subject}: \${point.grade} (вес \${point.weight})", muted, 10f, false),
                    LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(6) })
                if (point.metadata.isNotBlank()) pointsCard.addView(label("Поля МЭШ: \${point.metadata}", muted, 9f, false))
            }
            content.addView(pointsCard, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(12) })
        }
        val pointMetadataSamples = parsed.map { it.metadata }.filter { it.isNotBlank() }.distinct().take(3)
        if (pointRows.isEmpty() && pointMetadataSamples.isNotEmpty()) {
            content.addView(label("Служебные поля оценок МЭШ: \${pointMetadataSamples.joinToString(" | ")}", muted, 9f, false))
        }'''
if old not in s:
    raise SystemExit("3.65: latest grades anchor missing")
s = s.replace(old, new, 1)
main.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 74' not in b or 'versionName = "3.64-trimester-grade-statistics"' not in b:
    raise SystemExit("3.65: expected 3.64 baseline version")
b = b.replace("versionCode = 74", "versionCode = 75", 1)
b = b.replace('versionName = "3.64-trimester-grade-statistics"', 'versionName = "3.65-mesh-points-exclusion"', 1)
build.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.65.txt").write_text(
    "StudyPlanner 3.65 — точки МЭШ\n\n"
    "- Распознаются предварительные точки по явным полям/типам МЭШ.\n"
    "- Точки исключаются из средних и показываются отдельно.\n"
    "- Сохраняются служебные поля типа/статуса для проверки формата ответа МЭШ.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.65 MESH points handling applied")
