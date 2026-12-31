from pathlib import Path
root = Path("unpacked/StudyPlanner")

mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
m = mesh.read_text(encoding="utf-8")
old = '''        b.method(method, body)
        return http.newCall(b.build()).execute()
'''
new = '''        b.method(method, body)
        val prepared = b.build()
        return try {
            http.newCall(prepared).execute()
        } catch (e: java.net.UnknownHostException) {
            throw java.io.IOException("Не удалось найти сервер school.mos.ru. Проверь интернет и DNS; сохранённые данные StudyPlanner не затронуты.", e)
        } catch (e: java.net.SocketTimeoutException) {
            throw java.io.IOException("МЭШ не ответил вовремя. Это тайм-аут соединения, а не ошибка пароля. Проверь интернет; попробуй переключить Wi‑Fi/мобильную сеть. Если включён VPN или прокси, временно проверь без него. Сохранённые данные не затронуты.", e)
        } catch (e: java.net.ConnectException) {
            throw java.io.IOException("Не удалось установить соединение с school.mos.ru. Возможен временный сбой сервера или сетевого маршрута. Проверь интернет и попробуй другую сеть; локальные данные сохранены.", e)
        }
'''
if old not in m: raise SystemExit("MeshApi request anchor missing")
mesh.write_text(m.replace(old, new, 1), encoding="utf-8")

ai = root / "app/src/main/java/com/example/studyplanner/StudyAi.kt"
a = ai.read_text(encoding="utf-8")
start = a.index("    private fun client() = OkHttpClient.Builder()")
end = a.index("    /** Transcribes audio captured", start)
new_block = '''    // Shared client reuses TLS connections. Bounded calls make provider failover responsive.
    private val sharedClient: OkHttpClient by lazy {
        OkHttpClient.Builder()
            .connectTimeout(10, TimeUnit.SECONDS)
            .readTimeout(32, TimeUnit.SECONDS)
            .writeTimeout(20, TimeUnit.SECONDS)
            .callTimeout(38, TimeUnit.SECONDS)
            .retryOnConnectionFailure(true)
            .build()
    }

    private fun client() = sharedClient

    /** On errors, immediately allow runWithFallback to try the next configured provider. */
    private fun executeWithRetry(request: Request, providerLabel: String): okhttp3.Response {
        return try {
            client().newCall(request).execute()
        } catch (e: IOException) {
            throw IOException("$providerLabel: ${e.message ?: "ошибка соединения"}", e)
        }
    }

'''
a = a[:start] + new_block + a[end:]
old = '''        val body = JSONObject()
            .put("system_instruction", JSONObject().put("parts", JSONArray().put(JSONObject().put("text", system))))
            .put("contents", contents)
'''
new = '''        val body = JSONObject()
            .put("system_instruction", JSONObject().put("parts", JSONArray().put(JSONObject().put("text", system))))
            .put("contents", contents)
            .put("generationConfig", JSONObject().put("temperature", 0.2).put("maxOutputTokens", 2048))
'''
if old not in a: raise SystemExit("Gemini config anchor missing")
a = a.replace(old, new, 1)
old = '''        val body = JSONObject().put("model", provider.model).put("messages", array).put("temperature", 0.3)
            .put("max_tokens", 6000)
'''
new = '''        val body = JSONObject().put("model", provider.model).put("messages", array).put("temperature", 0.2)
            .put("max_tokens", 2400)
'''
if old not in a: raise SystemExit("OpenAI token cap anchor missing")
a = a.replace(old, new, 1)
ai.write_text(a, encoding="utf-8")

main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")
anchor = '''    private fun formatAiText(source: String): CharSequence {
'''
helper = '''    private fun normalizeStudyMathFractions(source: String): String {
        val decimalPattern = Regex("(?<![\\\\p{L}\\\\p{N}])(-?0)[,.](\\\\d+)(?![\\\\p{L}\\\\p{N}%])")
        return decimalPattern.replace(source) { match ->
            try {
                val decimal = java.math.BigDecimal(match.value.replace(',', '.')).stripTrailingZeros()
                val scale = decimal.scale().coerceAtLeast(0)
                if (scale > 6) return@replace match.value
                var numerator = decimal.unscaledValue()
                var denominator = java.math.BigInteger.TEN.pow(scale)
                val divisor = numerator.abs().gcd(denominator)
                numerator = numerator.divide(divisor)
                denominator = denominator.divide(divisor)
                if (denominator > java.math.BigInteger.valueOf(20) ||
                    numerator.abs() > denominator || denominator == java.math.BigInteger.ONE) {
                    match.value
                } else if (numerator == java.math.BigInteger.ZERO) {
                    "0"
                } else {
                    numerator.toString() + "/" + denominator.toString()
                }
            } catch (_: Exception) {
                match.value
            }
        }
    }

'''
if anchor not in s: raise SystemExit("Markdown renderer anchor missing")
s = s.replace(anchor, helper + anchor, 1)

old = '''                                val cacheKey = "task_${answerStyle}_${(pageUrl + number + taskSource + audioFingerprint).hashCode()}"'''
new = '''                                val cacheKey = "task_v2_fraction_${answerStyle}_${(pageUrl + number + taskSource + audioFingerprint).hashCode()}"'''
if old not in s: raise SystemExit("CDZ cache key anchor missing")
s = s.replace(old, new, 1)

old = '''                                    val generated = withContext(Dispatchers.IO) { ai.ask(prompt) }
                                    withContext(Dispatchers.IO) { cache.edit().putString(cacheKey, generated).commit() }
                                    generated'''
new = '''                                    val generatedRaw = withContext(Dispatchers.IO) { ai.ask(prompt) }
                                    val mathTaskDetected = hasMathEditors || hasMathExpressions ||
                                        Regex("(?i)(вероятност|дроб|уравнен|формул|степен|корень|процент|комбинац|[=√∑∫])").containsMatchIn(taskSource)
                                    val generated = if (mathTaskDetected) normalizeStudyMathFractions(generatedRaw) else generatedRaw
                                    withContext(Dispatchers.IO) { cache.edit().putString(cacheKey, generated).commit() }
                                    generated'''
if old not in s: raise SystemExit("generated answer anchor missing")
s = s.replace(old, new, 1)

old = '''                                    val mathFormatInstruction = if (hasMathEditors) {
                                        "Для MathQuill используй корректный LaTeX: дроби через \\\\frac{a}{b}, степени через ^{}, индексы через _{}. Не заменяй точную дробь десятичным числом."
                                    } else if (hasMathExpressions) {
                                        "Сохраняй математическую запись: точные дроби пиши как 1/2, а не 0,5; степени как x^(2), индексы как a_(n); C_2^1 записывай как C(2,1), чтобы не получилось C21. При выборе варианта сначала укажи его номер и полностью перепиши выражение, затем отдельно дай вычисленное значение. Не теряй дробную черту, скобки и индексы."
                                    } else "В математических ответах сохраняй точные дроби вида 1/2, не округляй и не заменяй их десятичными числами без просьбы задания."'''
new = '''                                    val mathFormatInstruction = if (hasMathEditors) {
                                        "Для MathQuill используй корректный LaTeX: обыкновенные дроби только через \\\\frac{a}{b}, степени через ^{}, индексы через _{}. Не заменяй дроби десятичными числами."
                                    } else if (hasMathExpressions) {
                                        "ОБЯЗАТЕЛЬНО: математические ответы записывай обыкновенными дробями, не десятичными: 0,5 = 1/2; 0,25 = 1/4; 0,75 = 3/4. Для теста сначала укажи номер и полностью перепиши исходный вариант без изменения его записи, затем отдельно результат вычисления дробью. C_2^1 записывай как C(2,1), не как C21. Не теряй дробную черту, скобки и индексы."
                                    } else "В математических ответах используй обыкновенные дроби вида 1/2 вместо десятичных 0,5; не округляй и не заменяй дробь десятичной записью, если задание явно этого не требует."'''
if old not in s: raise SystemExit("math format instruction anchor missing")
s = s.replace(old, new, 1)
main.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 84' not in b or 'versionName = "3.74-markdown-rendering"' not in b:
    raise SystemExit("3.74 version baseline mismatch")
b = b.replace("versionCode = 84", "versionCode = 85", 1)
b = b.replace('versionName = "3.74-markdown-rendering"', 'versionName = "3.75-mesh-ai-speed-fractions"', 1)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.75.txt").write_text(
    "StudyPlanner 3.75 — стабильность МЭШ, обыкновенные дроби и ускорение Study AI\\n\\n"
    "- Ошибки подключения к school.mos.ru разделяются на DNS, тайм-аут и отказ соединения; сообщение подсказывает проверку сети/VPN. Локальный кеш не очищается.\\n"
    "- AI HTTP-клиент общий, повторно использует соединения; connect/read/call timeout уменьшены.\\n"
    "- Убраны дополнительные ожидания и повторы 429/5xx: при ошибке сразу переключается следующий настроенный провайдер.\\n"
    "- Ограничена длина ответов ИИ, чтобы быстрее выдавать решения.\\n"
    "- Для математических заданий конечные десятичные вероятности с простыми знаменателями автоматически показываются обыкновенными дробями (например 0,5 → 1/2).\\n"
    "- Кеш результатов ЦДЗ обновлён, чтобы старые десятичные ответы не повторялись.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.75 patch applied")
