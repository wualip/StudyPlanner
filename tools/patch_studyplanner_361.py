from pathlib import Path

root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")

start = s.find('    /** Returns official averages and a secret-free diagnostic. */')
end = s.find('\n    suspend fun sync(): SyncResult {', start)
if start < 0 or end < 0:
    raise SystemExit("3.61: official averages method markers not found")

method = r'''    /** Reads official subject averages from the current mobile MESH API. */
    private suspend fun loadOfficialAverages(studentId: Long): Pair<List<String>, String> {
        return try {
            val token = store.access() ?: error("нужен повторный вход в МЭШ")
            val url = "https://school.mos.ru/api/family/mobile/v1/subject_marks?student_id=$studentId"
            val headers = mapOf(
                "Auth-Token" to token,
                "Cookie" to "auth_token=$token; student_id=$studentId;",
                "X-Mes-Subsystem" to "familymp",
                "Accept" to "application/json"
            )
            var response = request(url, auth = false, extra = headers)
            if (response.code == 401) {
                response.close()
                ensureFresh()
                val freshToken = store.access() ?: error("нужен повторный вход в МЭШ")
                response = request(url, auth = false, extra = headers +
                    ("Auth-Token" to freshToken) +
                    ("Cookie" to "auth_token=$freshToken; student_id=$studentId;"))
            }
            val (json, info) = response.use {
                val body = it.body?.string().orEmpty()
                val contentType = it.header("Content-Type").orEmpty().substringBefore(';')
                val finalUrl = "${it.request.url.host}${it.request.url.encodedPath}"
                val details = "HTTP ${it.code}, $contentType, ${body.length} символов, URL=$finalUrl"
                if (!it.isSuccessful) error("$details; запрос средних МЭШ отклонён")
                val parsed = runCatching { JSONTokener(body).nextValue() }
                    .getOrElse { error("$details; ответ не является JSON") }
                parsed to details
            }
            val payload = when (json) {
                is JSONArray -> json
                is JSONObject -> json.optJSONArray("payload")
                    ?: json.optJSONArray("response")
                    ?: error("$info; в JSON нет массива payload")
                else -> error("$info; неожиданный тип ответа")
            }
            val averages = (0 until payload.length()).mapNotNull { index ->
                val item = payload.optJSONObject(index) ?: return@mapNotNull null
                val subject = item.optString("subject_name").trim()
                if (subject.isBlank()) return@mapNotNull null

                // average_by_all is the API's average across all marks;
                // average is retained as a fallback for older response variants.
                val value = sequenceOf(
                    item.optString("average_by_all"),
                    item.optString("average")
                ).map { it.trim().replace(',', '.') }
                    .firstOrNull { it.toDoubleOrNull() != null }
                    ?: return@mapNotNull null

                "$subject · $value"
            }
            if (averages.isEmpty()) error("$info; предметов=${payload.length()}, средние не найдены")
            averages to "$info; предметов=${payload.length()}, средние получены=${averages.size}"
        } catch (e: Exception) {
            val msg = (e.message ?: e.javaClass.simpleName)
                .replace(Regex("(?i)bearer\\s+\\S+"), "Bearer [скрыто]")
                .replace(Regex("(?i)(token|cookie|authorization)=?[^ ;,]+"), "$1=[скрыто]")
                .take(200)
            emptyList<String>() to "Средние МЭШ: $msg"
        }
    }
'''
s = s[:start] + method + s[end:]
mesh.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if "versionCode = 70" not in b or 'versionName = "3.60-mesh-auth-restore"' not in b:
    raise SystemExit("3.61: expected 3.60 baseline")
b = b.replace("versionCode = 70", "versionCode = 71", 1)
b = b.replace('versionName = "3.60-mesh-auth-restore"', 'versionName = "3.61-mesh-subject-averages-api"', 1)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.61.txt").write_text(
    "StudyPlanner 3.61 — новый источник средних оценок МЭШ\\n\\n"
    "- Для официальных средних подключён отдельный мобильный API МЭШ family/mobile/v1/subject_marks.\\n"
    "- Используется average_by_all из ответа МЭШ; average — резервное поле.\\n"
    "- Старые задания и оценки сохраняются; обычная синхронизация не зависит от доступности отчёта.\\n"
    "- Диагностика показывает HTTP-статус и число распознанных предметов без токенов и cookies.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.61 patch applied")
