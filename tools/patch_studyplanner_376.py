from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")

# Remove the 3.75 blanket decimal-to-fraction rewrite. The model must decide
# whether the exact result terminates or repeats; the UI must not guess.
start = s.find("    private fun normalizeStudyMathFractions(source: String): String {")
end = s.find("    private fun formatAiText(source: String): CharSequence {", start)
if start < 0 or end < 0:
    raise SystemExit("3.75 fraction normalizer block not found")
s = s[:start] + s[end:]

old = '''                                    val generatedRaw = withContext(Dispatchers.IO) { ai.ask(prompt) }
                                    val mathTaskDetected = hasMathEditors || hasMathExpressions ||
                                        Regex("(?i)(вероятност|дроб|уравнен|формул|степен|корень|процент|комбинац|[=√∑∫])").containsMatchIn(taskSource)
                                    val generated = if (mathTaskDetected) normalizeStudyMathFractions(generatedRaw) else generatedRaw
                                    withContext(Dispatchers.IO) { cache.edit().putString(cacheKey, generated).commit() }
                                    generated'''
new = '''                                    val generated = withContext(Dispatchers.IO) { ai.ask(prompt) }
                                    withContext(Dispatchers.IO) { cache.edit().putString(cacheKey, generated).commit() }
                                    generated'''
if old not in s:
    raise SystemExit("3.75 post-processing generation block not found")
s = s.replace(old, new, 1)

start = s.find("                                    val mathFormatInstruction = if (hasMathEditors)")
if start < 0:
    raise SystemExit("mathFormatInstruction declaration not found")
end_marker = ' else "В математических ответах используй обыкновенные дроби вида 1/2 вместо десятичных 0,5; не округляй и не заменяй дробь десятичной записью, если задание явно этого не требует."'
marker = s.find(end_marker, start)
if marker < 0:
    raise SystemExit("3.75 math-format instruction end not found")
end = marker + len(end_marker)
new_block = '''                                    val mathFormatInstruction = if (hasMathEditors) {
                                        "В MathQuill выбирай точную запись по результату: если значение имеет конечную и удобную десятичную запись (не более 4 знаков после запятой), введи её десятичным числом, например 0.5 или 0.25. Если десятичная запись бесконечная периодическая либо точное значение нельзя выразить конечной десятичной дробью, используй сокращённую обыкновенную дробь через \\\\frac{a}{b}; не округляй. Степени и индексы пиши через ^{} и _{}."
                                    } else {
                                        "Правило точности для математики: НЕ превращай все ответы в дроби. Если точный результат имеет конечную и удобную десятичную запись (до 4 знаков после запятой), пиши десятичное число: 1/2 = 0,5; 1/4 = 0,25; 3/4 = 0,75; 1/5 = 0,2. Если точная десятичная запись бесконечная периодическая или потребовала бы округления, оставляй сокращённую обыкновенную дробь: 1/3, 2/7, 5/6 — не 0,333, 0,286 или 0,833. Никогда не выдавай приближение вместо точного ответа. Не меняй вид исходного варианта ответа. Комбинаторное обозначение C с нижним индексом 2 и верхним индексом 1 записывай однозначно как C(2,1), а не C21; не склеивай индексы, степени, числители и знаменатели. Для MathML/LaTeX сохраняй структуру формул."
                                    }'''
s = s[:start] + new_block + s[end:]

main.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 85' not in b or 'versionName = "3.75-mesh-ai-speed-fractions"' not in b:
    raise SystemExit("3.75 version baseline mismatch")
b = b.replace("versionCode = 85", "versionCode = 86", 1)
b = b.replace('versionName = "3.75-mesh-ai-speed-fractions"', 'versionName = "3.76-exact-decimal-or-fraction"', 1)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.76.txt").write_text(
    "StudyPlanner 3.76 — точный выбор между десятичной и обыкновенной дробью\n\n"
    "- Удалена безусловная конвертация десятичных значений вроде 0,5 в 1/2.\n"
    "- Конечные точные десятичные значения до 4 знаков остаются десятичными: 0,5; 0,25; 0,75.\n"
    "- Периодические/бесконечные десятичные результаты записываются сокращённой обыкновенной дробью: 1/3; 2/7; 5/6.\n"
    "- Запрещено подменять точные значения приближёнными десятичными результатами.\n"
    "- Комбинаторное C с индексами записывается однозначно как C(2,1), а не C21.\n"
    "- Ответы сохраняются без автоматического изменения цифр после генерации.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.76 exact decimal/fraction rule patch applied")
