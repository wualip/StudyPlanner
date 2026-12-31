from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
manifest = root / "app/src/main/AndroidManifest.xml"
build = root / "app/build.gradle.kts"
package_dir = root / "app/src/main/java/com/example/studyplanner"

(package_dir / "CrashReporter.kt").write_text(r'''package com.example.studyplanner

import android.app.Application
import android.content.Context
import android.os.Build
import java.io.File
import java.io.FileOutputStream
import java.io.OutputStreamWriter
import java.io.PrintWriter
import java.io.StringWriter
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.system.exitProcess

object CrashReporter {
    private const val PREFS = "crash_diagnostics"
    private const val STAGE_KEY = "last_stage"
    private const val STAGE_TIME_KEY = "last_stage_time"
    private const val PENDING_FILE = "studyplanner-crash-report.pending"
    private const val LAST_FILE = "studyplanner-crash-report.last"

    fun install(application: Application) {
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, throwable ->
            try { writePendingReport(application, thread, throwable) } catch (_: Throwable) { }
            if (previous != null) previous.uncaughtException(thread, throwable)
            else {
                android.os.Process.killProcess(android.os.Process.myPid())
                exitProcess(10)
            }
        }
    }

    fun setStage(context: Context, stage: String) {
        try {
            context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                .putString(STAGE_KEY, stage.take(180))
                .putLong(STAGE_TIME_KEY, System.currentTimeMillis())
                .commit()
        } catch (_: Throwable) { }
    }

    fun pendingReport(context: Context): String? {
        val file = File(context.filesDir, PENDING_FILE)
        return try { if (file.isFile) file.readText(Charsets.UTF_8) else null } catch (_: Exception) { null }
    }

    fun markPendingCopied(context: Context) {
        try {
            val pending = File(context.filesDir, PENDING_FILE)
            if (!pending.isFile) return
            val last = File(context.filesDir, LAST_FILE)
            if (last.exists()) last.delete()
            if (!pending.renameTo(last)) {
                pending.copyTo(last, overwrite = true)
                pending.delete()
            }
        } catch (_: Exception) { }
    }

    fun deletePending(context: Context) {
        try {
            File(context.filesDir, PENDING_FILE).delete()
            File(context.filesDir, LAST_FILE).delete()
        } catch (_: Exception) { }
    }

    private fun writePendingReport(application: Application, thread: Thread, throwable: Throwable) {
        val prefs = application.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val stage = prefs.getString(STAGE_KEY, "Этап не определён").orEmpty()
        val stageTime = prefs.getLong(STAGE_TIME_KEY, 0L)
        val version = try {
            application.packageManager.getPackageInfo(application.packageName, 0).versionName ?: "unknown"
        } catch (_: Exception) { "unknown" }
        val timestamp = SimpleDateFormat("yyyy-MM-dd HH:mm:ss Z", Locale.US).format(Date())
        val stageTimestamp = if (stageTime > 0L)
            SimpleDateFormat("yyyy-MM-dd HH:mm:ss Z", Locale.US).format(Date(stageTime))
        else "unknown"
        val stack = StringWriter()
        try { throwable.printStackTrace(PrintWriter(stack)) }
        catch (_: Throwable) { stack.append(throwable.javaClass.name) }

        val report = buildString {
            appendLine("StudyPlanner crash report")
            appendLine("Time: " + timestamp)
            appendLine("App version: " + version)
            appendLine("Android: " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")")
            appendLine("Device: " + Build.MANUFACTURER + " " + Build.MODEL)
            appendLine("Thread: " + thread.name)
            appendLine("Last stage: " + stage)
            appendLine("Stage timestamp: " + stageTimestamp)
            appendLine()
            appendLine("Uncaught exception:")
            append(stack.toString())
            appendLine()
            appendLine("Task text and audio are not intentionally collected in this report.")
        }
        val safe = redactSecrets(report)
        val pending = File(application.filesDir, PENDING_FILE)
        val temporary = File(application.filesDir, PENDING_FILE + ".tmp")
        FileOutputStream(temporary).use { output ->
            val writer = OutputStreamWriter(output, Charsets.UTF_8)
            writer.write(safe)
            writer.flush()
            output.fd.sync()
        }
        if (pending.exists()) pending.delete()
        if (!temporary.renameTo(pending)) {
            temporary.copyTo(pending, overwrite = true)
            temporary.delete()
        }
    }

    private fun redactSecrets(value: String): String {
        var result = value
        result = Regex("(?i)([?&](?:key|api_key|token)=)[^&\\s]+")
            .replace(result) { match -> match.groupValues[1] + "[REDACTED]" }
        result = Regex("(?i)(Bearer\\s+)[A-Za-z0-9._~+/-]+")
            .replace(result) { match -> match.groupValues[1] + "[REDACTED]" }
        result = Regex("\\bAIza[0-9A-Za-z_-]{20,}\\b").replace(result, "[REDACTED_API_KEY]")
        result = Regex("\\bgsk_[A-Za-z0-9_-]{10,}\\b").replace(result, "[REDACTED_API_KEY]")
        result = Regex("\\bsk-or-v1-[A-Za-z0-9_-]{10,}\\b").replace(result, "[REDACTED_API_KEY]")
        return result
    }
}
''', encoding="utf-8")

(package_dir / "StudyPlannerApp.kt").write_text('''package com.example.studyplanner

import android.app.Application

class StudyPlannerApp : Application() {
    override fun onCreate() {
        super.onCreate()
        CrashReporter.install(this)
    }
}
''', encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
if 'android:name=".StudyPlannerApp"' not in m:
    m = m.replace('<application\n', '<application\n        android:name=".StudyPlannerApp"\n', 1)
manifest.write_text(m, encoding="utf-8")

s = main.read_text(encoding="utf-8")
if 'private var crashReportDialogShown = false' not in s:
    anchor = '    private var meshReceiverRegistered = false\n'
    if anchor not in s: raise SystemExit("MainActivity field insertion point not found")
    s = s.replace(anchor, anchor + '    private var crashReportDialogShown = false\n', 1)

if 'private fun showPendingCrashReport()' not in s:
    anchor = '    override fun onStart() {\n'
    methods = r'''    private fun showPendingCrashReport() {
        if (crashReportDialogShown || isFinishing || isDestroyed) return
        if (!window.decorView.hasWindowFocus()) {
            window.decorView.postDelayed({ showPendingCrashReport() }, 700L)
            return
        }
        val report = CrashReporter.pendingReport(this) ?: return
        crashReportDialogShown = true
        val copied = copyCrashReport(report)
        if (copied) CrashReporter.markPendingCopied(this)
        val message = if (copied) {
            "Причина последнего вылета автоматически скопирована в буфер обмена. Отправь этот отчёт сюда — по нему можно будет определить место сбоя.\n\nТексты заданий и аудио в отчёт специально не добавляются."
        } else {
            "Не удалось автоматически скопировать отчёт. Нажми кнопку ниже, чтобы повторить копирование."
        }
        AlertDialog.Builder(this)
            .setTitle("Диагностика сбоя StudyPlanner")
            .setMessage(message)
            .setPositiveButton(if (copied) "Скопировать ещё раз" else "Скопировать отчёт") { _, _ ->
                if (copyCrashReport(report)) CrashReporter.markPendingCopied(this)
            }
            .setNeutralButton("Удалить отчёт") { _, _ -> CrashReporter.deletePending(this) }
            .setNegativeButton("Закрыть", null)
            .show()
    }

    private fun copyCrashReport(report: String): Boolean {
        return try {
            val clipboard = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
            clipboard.setPrimaryClip(ClipData.newPlainText("StudyPlanner crash report", report))
            Toast.makeText(this, "Отчёт о вылете скопирован", Toast.LENGTH_LONG).show()
            true
        } catch (_: Exception) { false }
    }

'''
    if anchor not in s: raise SystemExit("MainActivity onStart insertion point not found")
    s = s.replace(anchor, methods + anchor, 1)

resume_anchor = '''    override fun onResume() {
        super.onResume()
        if (getSharedPreferences("privacy", MODE_PRIVATE).getBoolean("usage_stats_consent", false)) {
'''
resume_replacement = resume_anchor.replace(
    "        super.onResume()\n",
    "        super.onResume()\n        window.decorView.postDelayed({ showPendingCrashReport() }, 700L)\n",
    1
)
if resume_anchor not in s: raise SystemExit("Existing MainActivity onResume anchor not found")
s = s.replace(resume_anchor, resume_replacement, 1)

replacements = [
    ('        tasks = TaskStorage.load(this)\n', '        CrashReporter.setStage(this, "Запуск приложения")\n        tasks = TaskStorage.load(this)\n'),
    ('        render()\n        maybeEnableUsageStats()\n', '        render()\n        CrashReporter.setStage(this, "Главный экран открыт")\n        maybeEnableUsageStats()\n'),
    ('                cdzScanBusy = true\n', '                CrashReporter.setStage(this@MainActivity, "Запуск сканирования заданий ЦДЗ")\n                cdzScanBusy = true\n'),
    ('            onProgress = { current, total ->\n                runOnUiThread {\n', '            onProgress = { current, total ->\n                CrashReporter.setStage(this@MainActivity, "Сканирование ЦДЗ: задание $current из $total")\n                runOnUiThread {\n'),
    ('            onFinished = { payload ->\n                runOnUiThread {\n', '            onFinished = { payload ->\n                CrashReporter.setStage(this@MainActivity, "Данные сканирования ЦДЗ получены")\n                runOnUiThread {\n'),
    ('                    uiScope.launch {\n                        val combined = StringBuilder()\n', '                    uiScope.launch {\n                        CrashReporter.setStage(this@MainActivity, "Разбор данных сканирования ЦДЗ")\n                        val combined = StringBuilder()\n'),
    ('                            for (i in 0 until pages.length()) {\n                                val page = pages.optJSONObject(i) ?: continue\n', '                            for (i in 0 until pages.length()) {\n                                CrashReporter.setStage(this@MainActivity, "Подготовка задания ${i + 1} из ${pages.length()}")\n                                val page = pages.optJSONObject(i) ?: continue\n'),
    ('                                    val audioTranscript = if (audioItems.length() > 0) {\n', '                                    CrashReporter.setStage(this@MainActivity, "Обработка аудио задания $taskLabel")\n                                    val audioTranscript = if (audioItems.length() > 0) {\n'),
    ('                                    val generated = withContext(Dispatchers.IO) { ai.ask(prompt) }\n', '                                    CrashReporter.setStage(this@MainActivity, "Ожидание ответа ИИ: $taskLabel")\n                                    val generated = withContext(Dispatchers.IO) { ai.ask(prompt) }\n                                    CrashReporter.setStage(this@MainActivity, "Ответ ИИ получен: $taskLabel")\n'),
    ('                            aiStatus.text = "Готово · разобрано ${pages.length()} заданий · ${newFillPlan.length()} можно заполнить · ${ai.lastProvider()}"\n', '                            CrashReporter.setStage(this@MainActivity, "Обработка ЦДЗ завершена")\n                            aiStatus.text = "Готово · разобрано ${pages.length()} заданий · ${newFillPlan.length()} можно заполнить · ${ai.lastProvider()}"\n'),
]
for old, new in replacements:
    if old not in s: raise SystemExit("MainActivity patch anchor not found: " + old[:100].replace("\n", "\\n"))
    s = s.replace(old, new, 1)
main.write_text(s, encoding="utf-8")

b = build.read_text(encoding="utf-8")
if 'versionCode = 92' not in b or 'versionName = "3.82-combinatorics-index-rendering"' not in b:
    raise SystemExit("3.82 version baseline mismatch")
b = b.replace('versionCode = 92', 'versionCode = 93', 1)
b = b.replace('versionName = "3.82-combinatorics-index-rendering"', 'versionName = "3.83-crash-diagnostics"', 1)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.83.txt").write_text(
    "StudyPlanner 3.83 — диагностика аварийного завершения\n\n"
    "- Добавлен глобальный обработчик необработанных ошибок приложения.\n"
    "- При вылете локально сохраняются стек ошибки, версия, Android, устройство и последний этап обработки ЦДЗ/ИИ.\n"
    "- При следующем открытии отчёт автоматически копируется в буфер обмена; его можно скопировать повторно или удалить.\n"
    "- Секреты API в отчёте маскируются. Тексты заданий и аудио специально не записываются в отчёт.\n"
    "- Логика аудио, тайминги и объём передаваемых данных не изменялись.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.83 crash diagnostics patch applied")
