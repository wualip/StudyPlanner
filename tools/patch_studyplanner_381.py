from pathlib import Path

root = Path("unpacked/StudyPlanner")
build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")

# The workflow intentionally stops after the known pre-3.78 baseline.
if 'versionCode = 87' not in b or 'versionName = "3.77-math-indices-powers"' not in b:
    raise SystemExit("Expected stable 3.77 baseline; refusing to apply rollback to another source")

# Keep Android upgrade compatibility while restoring the previous AI/CDZ processing path.
b = b.replace("versionCode = 87", "versionCode = 91", 1)
b = b.replace(
    'versionName = "3.77-math-indices-powers"',
    'versionName = "3.81-rollback-stable-ai-processing"',
    1
)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.81.txt").write_text(
    "StudyPlanner 3.81 — откат изменений обработки ИИ и сканирования ЦДЗ\n\n"
    "- Возвращена логика обработки заданий из версии 3.77.\n"
    "- Удалены изменения математического Markdown/LaTeX-обработчика 3.78–3.79.\n"
    "- Удалён экспериментальный захват аудио и изменения ожидания провайдеров из 3.80.\n"
    "- Сохранены исправления 3.76 и отображение индексов/степеней 3.77.\n"
    "- Повышен versionCode для установки поверх 3.80 без удаления приложения.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.81 rollback applied: stable 3.77 processing path restored")
