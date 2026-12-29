from pathlib import Path
import re

root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")

old = 'var response = request(url, auth = true, extra = headers)'
new = 'var response = request(url, auth = false, extra = headers + ("Accept" to "application/json"))'
if old not in s:
    raise SystemExit("3.59: first report request not found")
s = s.replace(old, new, 1)

old = 'response = request(url, auth = true, extra = headers)'
new = 'response = request(url, auth = false, extra = headers + ("Accept" to "application/json"))'
if old not in s:
    raise SystemExit("3.59: report retry request not found")
s = s.replace(old, new, 1)

old = '''                    info = "HTTP ${it.code}, ${it.header("Content-Type").orEmpty().substringBefore(';')}, ${body.length} символов"
                    if (!it.isSuccessful) { lastError = "HTTP ${it.code}"; null }
                    else runCatching { JSONTokener(body).nextValue() }.getOrElse { lastError = "невалидный JSON"; null }'''
new = '''                    val contentType = it.header("Content-Type").orEmpty().substringBefore(';')
                    val finalUrl = it.request.url.let { u -> "${u.host}${u.encodedPath}" }
                    var redirects = 0
                    var prior = it.priorResponse
                    while (prior != null && redirects < 10) { redirects++; prior = prior.priorResponse }
                    val preview = body
                        .replace(Regex("(?is)<script[^>]*>.*?</script>|<style[^>]*>.*?</style>"), " ")
                        .replace(Regex("<[^>]+>"), " ")
                        .replace(Regex("[[:space:]]+"), " ")
                        .replace(Regex("(?i)(auth_token|aupd_token|authorization|cookie)[^ ]*"), "[скрыто]")
                        .trim().take(180)
                    info = "HTTP ${it.code}, $contentType, ${body.length} символов, URL=$finalUrl, redirect=$redirects" +
                        if (contentType.contains("html", ignoreCase = true)) "; HTML: $preview" else ""
                    if (!it.isSuccessful) { lastError = "HTTP ${it.code}"; null }
                    else runCatching { JSONTokener(body).nextValue() }.getOrElse { lastError = "невалидный JSON"; null }'''
if old not in s:
    raise SystemExit("3.59: report diagnostic block not found")
s = s.replace(old, new, 1)

old = 'versionCode = 68'
if old not in (root / "app/build.gradle.kts").read_text(encoding="utf-8"):
    raise SystemExit("3.59: expected versionCode 68")
build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionName = "3.58-mesh-report-cookie-match"' not in b:
    raise SystemExit("3.59: expected 3.58 baseline")
b = b.replace("versionCode = 68", "versionCode = 69", 1)
b = b.replace('versionName = "3.58-mesh-report-cookie-match"', 'versionName = "3.59-mesh-report-auth-diagnostic"', 1)
build.write_text(b, encoding="utf-8")
mesh.write_text(s, encoding="utf-8")
(root / "CHANGELOG_3.59.txt").write_text(
    "StudyPlanner 3.59 — точные заголовки отчёта МЭШ и безопасная диагностика HTML\n\n"
    "- Запрос отчёта отправляется только с Auth-Token, Profile-Id и Cookie, без дополнительных Authorization Bearer и X-Mes-Subsystem.\n"
    "- При HTML-ответе диагностика показывает конечный URL, число редиректов и очищенный фрагмент страницы без токенов и cookies.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.59 patch applied")
