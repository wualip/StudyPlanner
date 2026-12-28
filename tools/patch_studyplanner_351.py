from pathlib import Path

root = Path("unpacked/StudyPlanner")

worker = root / "app/src/main/java/com/example/studyplanner/MeshSyncWorker.kt"
s = worker.read_text(encoding="utf-8")
old = '''object MeshCache {
    private const val PREFS = "mesh_cache"
'''
new = '''object MeshCache {
    private const val PREFS = "mesh_cache"
    const val ACTION_SYNC_COMPLETED = "com.example.studyplanner.MESH_SYNC_COMPLETED"
'''
if old not in s:
    raise SystemExit("MeshCache declaration not found")
s = s.replace(old, new, 1)
old = '''            .putLong("updated", System.currentTimeMillis()).apply()
    }
'''
new = '''            .putLong("updated", System.currentTimeMillis()).apply()
        // Notify the visible activity so grade cards and statistics are recalculated
        // after both background and manual MESH syncs, not only on the next launch.
        context.sendBroadcast(android.content.Intent(ACTION_SYNC_COMPLETED).setPackage(context.packageName))
    }
'''
if old not in s:
    raise SystemExit("MeshCache save tail not found")
s = s.replace(old, new, 1)
worker.write_text(s, encoding="utf-8")

main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")
for import_line, anchor in [
    ("import android.content.BroadcastReceiver\n", "import android.content.Intent\n"),
    ("import android.content.IntentFilter\n", "import android.content.Intent\n"),
    ("import android.os.Build\n", "import android.os.Bundle\n"),
]:
    if import_line.strip() not in s:
        if anchor not in s:
            raise SystemExit(f"import anchor missing: {anchor.strip()}")
        s = s.replace(anchor, anchor + import_line, 1)

anchor = '''    private val googleSignInRequestCode = 7401

    override fun onCreate(savedInstanceState: Bundle?) {
'''
replacement = '''    private val googleSignInRequestCode = 7401
    private val meshSyncReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: android.content.Context?, intent: Intent?) {
            tasks = TaskStorage.load(this@MainActivity)
            render()
        }
    }
    private var meshReceiverRegistered = false

    override fun onStart() {
        super.onStart()
        if (!meshReceiverRegistered) {
            val filter = IntentFilter(MeshCache.ACTION_SYNC_COMPLETED)
            if (Build.VERSION.SDK_INT >= 33) {
                registerReceiver(meshSyncReceiver, filter, RECEIVER_NOT_EXPORTED)
            } else {
                @Suppress("DEPRECATION")
                registerReceiver(meshSyncReceiver, filter)
            }
            meshReceiverRegistered = true
        }
    }

    override fun onStop() {
        if (meshReceiverRegistered) {
            unregisterReceiver(meshSyncReceiver)
            meshReceiverRegistered = false
        }
        super.onStop()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
'''
if anchor not in s:
    raise SystemExit("MainActivity lifecycle insertion anchor not found")
s = s.replace(anchor, replacement, 1)
old = '            else -> "Вся загруженная история (до 180 дней); числовые оценки от 1 до 5"\n'
new = '            else -> "Вся загруженная история текущего учебного года; числовые оценки от 1 до 5"\n'
if old not in s:
    raise SystemExit("statistics period description not found")
s = s.replace(old, new, 1)
main.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
s = build.read_text(encoding="utf-8")
if 'versionCode = 60' not in s or 'versionName = "3.50-current-academic-year-homework"' not in s:
    raise SystemExit("Expected 3.50 version baseline")
s = s.replace("versionCode = 60", "versionCode = 61", 1)
s = s.replace('versionName = "3.50-current-academic-year-homework"', 'versionName = "3.51-live-grade-refresh"', 1)
build.write_text(s, encoding="utf-8")

(root / "CHANGELOG_3.51.txt").write_text(
    "StudyPlanner 3.51 — обновление среднего балла после синхронизации\n\n"
    "- После фоновой синхронизации МЭШ открытый экран автоматически перечитывает оценки и пересчитывает средний балл.\n"
    "- Обновление работает и для главного экрана, и для подробной статистики.\n"
    "- Исправлено устаревшее описание периода статистики: показывается вся загруженная история текущего учебного года.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.51 patch applied")
