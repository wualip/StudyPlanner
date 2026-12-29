from pathlib import Path
root=Path('unpacked/StudyPlanner')
p=root/'app/src/main/java/com/example/studyplanner/MainActivity.kt'
s=p.read_text(encoding='utf-8')
old='''        aiPane.addView(analyzeButton, LinearLayout.LayoutParams(-1, dp(48)).apply { bottomMargin = dp(6) })
        aiPane.addView(fillButton, LinearLayout.LayoutParams(-1, dp(46)).apply { bottomMargin = dp(6) })'''
new='''        aiPane.addView(analyzeButton, LinearLayout.LayoutParams(-1, dp(48)).apply { bottomMargin = dp(6) })
        val diagnosticButton = Button(this).apply {
            text = "⌕  Диагностика интерфейса МЭШ"; isAllCaps = false; textSize = 12f
            setTextColor(accent); background = rounded(panel, 10); minHeight = dp(42); minimumHeight = dp(42)
            setOnClickListener {
                aiStatus.text = "Собираем безопасную структуру страницы…"
                webView.evaluateJavascript(CDZ_DOM_SNAPSHOT_JS) { raw ->
                    try { showCdzSnapshot(org.json.JSONTokener(raw).nextValue() as String); aiStatus.text = "Диагностика страницы готова" }
                    catch (e: Exception) { aiStatus.text = "Ошибка диагностики: \${e.message ?: "неизвестно"}" }
                }
            }
        }
        aiPane.addView(diagnosticButton, LinearLayout.LayoutParams(-1, dp(42)).apply { bottomMargin = dp(6) })
        aiPane.addView(fillButton, LinearLayout.LayoutParams(-1, dp(46)).apply { bottomMargin = dp(6) })'''
if old not in s: raise SystemExit('3.66 button anchor missing')
s=s.replace(old,new,1)
old='''        const buttons = Array.from(document.querySelectorAll('button,[role=button],input[type=submit]')).filter(visible).slice(0,80).map(e=>clean(e.innerText||e.value||e.getAttribute('aria-label')).slice(0,200)).filter(Boolean);
        const u=new URL(location.href);
        return JSON.stringify({title:document.title,page:u.origin+u.pathname,text:clean(document.body?.innerText).slice(0,12000),candidates,controls,buttons});'''
new='''        const buttons = Array.from(document.querySelectorAll('button,[role=button],input[type=submit]')).filter(visible).slice(0,80).map(e=>clean(e.innerText||e.value||e.getAttribute('aria-label')).slice(0,200)).filter(Boolean);
        const mathNodes = Array.from(document.querySelectorAll('math,math-field,[class*=math i],[class*=formula i],[class*=editor i],[data-testid*=math i],[data-testid*=answer i],svg,canvas')).filter(visible).slice(0,100).map(e=>({tag:e.tagName.toLowerCase(),class:clean(typeof e.className==='string'?e.className:(e.className?.baseVal||'')).slice(0,160),role:e.getAttribute('role')||'',aria:e.getAttribute('aria-label')||'',testid:e.getAttribute('data-testid')||'',text:clean(e.innerText||e.textContent).slice(0,180)}));
        const customElements = Array.from(new Set(Array.from(document.querySelectorAll('*')).map(e=>e.tagName.toLowerCase()).filter(t=>t.includes('-')))).slice(0,80);
        const frames = Array.from(document.querySelectorAll('iframe')).slice(0,20).map(e=>{try{const u=new URL(e.getAttribute('src')||'',location.href);return {title:e.title||'',src:u.origin+u.pathname};}catch(_){return {title:e.title||'',src:''};}});
        const resources=[]; try{performance.getEntriesByType('resource').forEach(e=>{try{const u=new URL(e.name);if(/math|lesson|activity|lrs|dhw|answer|task|question|editor/i.test(u.pathname))resources.push(u.origin+u.pathname);}catch(_){}});}catch(_){}
        const u=new URL(location.href);
        return JSON.stringify({title:document.title,page:u.origin+u.pathname,text:clean(document.body?.innerText).slice(0,12000),candidates,controls,buttons,mathNodes,customElements,frames,resources:Array.from(new Set(resources)).slice(0,80)});'''
if old not in s: raise SystemExit('3.66 JS anchor missing')
s=s.replace(old,new,1)
old='''            for (i in 0 until buttons.length()) appendLine("• \${buttons.optString(i)}")'''
new='''            for (i in 0 until buttons.length()) appendLine("• \${buttons.optString(i)}")
            appendLine("\\\\n--- МАТЕМАТИЧЕСКИЕ / РЕДАКТОРНЫЕ ЭЛЕМЕНТЫ ---")
            val mathNodes = report.optJSONArray("mathNodes") ?: JSONArray()
            for (i in 0 until mathNodes.length()) { val n = mathNodes.optJSONObject(i) ?: continue; appendLine("\${n.optString("tag")} class=\${n.optString("class")} role=\${n.optString("role")} aria=\${n.optString("aria")} testid=\${n.optString("testid")} text=\${n.optString("text")}") }
            appendLine("\\\\n--- CUSTOM ELEMENTS ---")
            val custom = report.optJSONArray("customElements") ?: JSONArray()
            for (i in 0 until custom.length()) appendLine("• \${custom.optString(i)}")
            appendLine("\\\\n--- IFRAME (БЕЗ QUERY-ПАРАМЕТРОВ) ---")
            val frames = report.optJSONArray("frames") ?: JSONArray()
            for (i in 0 until frames.length()) { val f = frames.optJSONObject(i) ?: continue; appendLine("\${f.optString("title")} · \${f.optString("src")}") }
            appendLine("\\\\n--- РЕСУРСЫ УРОКА (БЕЗ QUERY-ПАРАМЕТРОВ) ---")
            val resources = report.optJSONArray("resources") ?: JSONArray()
            for (i in 0 until resources.length()) appendLine("• \${resources.optString(i)}")'''
if old not in s: raise SystemExit('3.66 report anchor missing')
s=s.replace(old,new,1)
p.write_text(s,encoding='utf-8')
bp=root/'app/build.gradle.kts'; b=bp.read_text(encoding='utf-8')
if 'versionCode = 75' not in b or 'versionName = "3.65-mesh-points-exclusion"' not in b: raise SystemExit('3.66 baseline mismatch')
b=b.replace('versionCode = 75','versionCode = 76',1).replace('versionName = "3.65-mesh-points-exclusion"','versionName = "3.66-digital-teacher-diagnostics"',1)
bp.write_text(b,encoding='utf-8')
(root/'CHANGELOG_3.66.txt').write_text('StudyPlanner 3.66 — диагностика «Цифрового учителя»\n\n- Добавлена отдельная диагностика интерфейса математического ЦДЗ.\n- Снимок собирает видимые поля, математические/редакторные DOM-элементы, custom elements, iframe и безопасные пути ресурсов.\n- Query-параметры, токены, cookies и значения полей не сохраняются в отчёт.\n- Обычный анализ и заполнение ЦДЗ не изменены.\n',encoding='utf-8')
print('StudyPlanner 3.66 Digital Teacher diagnostics applied')