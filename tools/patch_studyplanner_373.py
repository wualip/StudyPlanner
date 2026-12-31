from pathlib import Path
r=Path('unpacked/StudyPlanner')
p=r/'app/src/main/java/com/example/studyplanner/MainActivity.kt'
s=p.read_text(encoding='utf-8')
anchor='''    private val CDZ_SCAN_ALL_QUESTIONS_JS = """(function(nonce){
      const clean = s => (s || '').replace(/\\s+/g,' ').trim().slice(0,6500);
      const wait = ms => new Promise(resolve => setTimeout(resolve, ms));'''
helper='''    private val CDZ_SCAN_ALL_QUESTIONS_JS = """(function(nonce){
      const clean = s => (s || '').replace(/\\s+/g,' ').trim().slice(0,6500);
      const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
      // Read MathML/LaTeX and HTML sub/sup before innerText flattens them.
      function mathMarkup(el){
        if(!el)return '';
        const ann=el.querySelector('annotation[encoding*="tex"],[data-latex],[data-tex]');
        if(ann){const v=String(ann.textContent||ann.getAttribute('data-latex')||ann.getAttribute('data-tex')||'').trim();if(v)return v.slice(0,500);}
        const m=el.matches?.('math')?el:el.querySelector('math');
        function walk(n){
          const t=String(n.localName||'').toLowerCase().replace(/^mjx-/,'');
          const c=Array.from(n.children||[]).map(walk).filter(Boolean), raw=String(n.textContent||'').replace(/\\s+/g,' ').trim();
          if(['mi','mn','mo','mtext','ms'].includes(t))return raw;
          if(t==='mfrac')return c.length>1?'('+c[0]+')/('+c[1]+')':raw;
          if(t==='msub'||t==='sub')return c.length>1?c[0]+'_('+c[1]+')':raw;
          if(t==='msup'||t==='sup')return c.length>1?c[0]+'^('+c[1]+')':raw;
          if(t==='msubsup')return c.length>2?c[0]+'_('+c[1]+')^('+c[2]+')':raw;
          if(t==='msqrt')return 'sqrt('+c.join('')+')';
          if(t==='mroot')return c.length>1?'root('+c[0]+', '+c[1]+')':raw;
          if(t==='annotation'||t==='annotation-xml')return '';
          return c.join('')||raw;
        }
        if(m){const v=walk(m);if(v)return v.slice(0,500);}
        if(el.querySelector('sub,sup')){
          const html=n=>Array.from(n.childNodes||[]).map(x=>x.nodeType===3?x.textContent.trim():x.nodeType===1?(x.localName==='sub'?'_('+html(x)+')':x.localName==='sup'?'^('+html(x)+')':html(x)):'').join('');
          const v=html(el).replace(/\\s+/g,' ').trim();if(v)return v.slice(0,500);
        }
        return String(el.getAttribute('data-latex')||el.getAttribute('data-tex')||el.getAttribute('aria-label')||'').trim().slice(0,500);
      }
      function collectMath(scope){
        const out=[];for(const el of scope.querySelectorAll('math,mjx-container,.MathJax,[data-latex],[data-tex]')){
          if(!visible(el)&&!visible(el.closest?.('mjx-container,.MathJax')))continue;
          const v=mathMarkup(el);if(v&&!out.includes(v))out.push(v);if(out.length>=50)break;
        }return out;
      }
      function collectDragOptions(scope){
        const out=[];for(const el of scope.querySelectorAll('[draggable="true"],[data-draggable="true"],[role="option"],.ui-draggable,td')){
          if(!visible(el))continue;const text=clean(el.innerText||el.textContent||''),math=mathMarkup(el);
          const marked=el.matches('[draggable="true"],[data-draggable="true"],[role="option"],.ui-draggable');
          if((!marked&&!math)||!text||text.length>220)continue;
          if(Array.from(el.children||[]).some(c=>visible(c)&&clean(c.innerText||c.textContent||'')===text))continue;
          const key=(math||text).toLowerCase();if(out.some(x=>(x.math||x.text).toLowerCase()===key))continue;
          out.push({text:text,math:math});if(out.length>=40)break;
        }return out;
      }'''
if anchor not in s: raise SystemExit('scanner anchor missing')
s=s.replace(anchor,helper,1)
old='''        window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:taskNumber,text:body,menus:[],controls:[],mathFields:fields,audio:[],audioExpected:false}],count:1,digitalTeacher:true}),nonce);'''
new='''        const mathExpressions=collectMath(document), dragOptions=collectDragOptions(document);
        window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:taskNumber,text:body,menus:[],controls:[],mathFields:fields,mathExpressions:mathExpressions,dragOptions:dragOptions,audio:[],audioExpected:false}],count:1,digitalTeacher:true}),nonce);'''
if old not in s: raise SystemExit('digital teacher result anchor missing')
s=s.replace(old,new,1)
old='''        const body = clean(document.body && document.body.innerText);
        captureAudio().then(function(audio){
          window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:1,text:body,menus:[],audio:audio.items,audioExpected:audio.expected}], warning:'Не найдена навигация по заданиям; собрана текущая страница.'}),nonce);
        });'''
new='''        const body = clean(document.body && document.body.innerText);
        const mathExpressions=collectMath(document), dragOptions=collectDragOptions(document);
        captureAudio().then(function(audio){
          window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:1,text:body,menus:[],mathExpressions:mathExpressions,dragOptions:dragOptions,audio:audio.items,audioExpected:audio.expected}], warning:'Не найдена навигация по заданиям; собрана текущая страница.'}),nonce);
        });'''
if old not in s: raise SystemExit('no-pagination result anchor missing')
s=s.replace(old,new,1)
old='''          const text=clean(document.body && document.body.innerText);
          const menus=[];'''
new='''          const text=clean(document.body && document.body.innerText);
          const mathExpressions=collectMath(document), dragOptions=collectDragOptions(document);
          const menus=[];'''
if old not in s: raise SystemExit('page snapshot anchor missing')
s=s.replace(old,new,1)
old='''          pages.push({number:item.n,text:text,menus:menus,controls:controls,audio:audioResult.items,audioExpected:audioResult.expected});'''
new='''          pages.push({number:item.n,text:text,menus:menus,controls:controls,mathExpressions:mathExpressions,dragOptions:dragOptions,audio:audioResult.items,audioExpected:audioResult.expected});'''
if old not in s: raise SystemExit('page output anchor missing')
s=s.replace(old,new,1)
old='''                                    val mathFields = page.optJSONArray("mathFields") ?: JSONArray()
                                    if (mathFields.length() > 0) appendLine("Математические редакторы MathQuill: ${mathFields.length()}. Нужен отдельный LaTeX-ответ для каждого редактора по порядку. Идентификаторы: " + (0 until mathFields.length()).map { mathFields.optJSONObject(it)?.optString("editorId").orEmpty() }.joinToString(", "))
                                    val controls = page.optJSONArray("controls") ?: JSONArray()'''
new='''                                    val mathFields = page.optJSONArray("mathFields") ?: JSONArray()
                                    if (mathFields.length() > 0) appendLine("Математические редакторы MathQuill: ${mathFields.length()}. Нужен отдельный LaTeX-ответ для каждого редактора по порядку. Идентификаторы: " + (0 until mathFields.length()).map { mathFields.optJSONObject(it)?.optString("editorId").orEmpty() }.joinToString(", "))
                                    val mathExpressions = page.optJSONArray("mathExpressions") ?: JSONArray()
                                    if (mathExpressions.length() > 0) {
                                        appendLine("МАТЕМАТИЧЕСКАЯ РАЗМЕТКА ИЗ СТРАНИЦЫ:")
                                        for (j in 0 until mathExpressions.length()) appendLine("Формула ${j + 1}: ${mathExpressions.optString(j)}")
                                    }
                                    val dragOptions = page.optJSONArray("dragOptions") ?: JSONArray()
                                    if (dragOptions.length() > 0) {
                                        appendLine("ВАРИАНТЫ ДЛЯ ПЕРЕТАСКИВАНИЯ:")
                                        for (j in 0 until dragOptions.length()) {
                                            val option = dragOptions.optJSONObject(j) ?: continue
                                            appendLine("Вариант ${j + 1}: ${option.optString("text")}" + option.optString("math").takeIf { it.isNotBlank() }?.let { " [LaTeX/MathML: $it]" }.orEmpty())
                                        }
                                    }
                                    val controls = page.optJSONArray("controls") ?: JSONArray()'''
if old not in s: raise SystemExit('task context anchor missing')
s=s.replace(old,new,1)
old='''                                    val hasMathEditors = (page.optJSONArray("mathFields")?.length() ?: 0) > 0
                                    val answerInstruction = if (hasMathEditors) {'''
new='''                                    val hasMathEditors = (page.optJSONArray("mathFields")?.length() ?: 0) > 0
                                    val hasMathExpressions = (page.optJSONArray("mathExpressions")?.length() ?: 0) > 0 || (page.optJSONArray("dragOptions")?.length() ?: 0) > 0
                                    val mathFormatInstruction = if (hasMathEditors) {
                                        "Для MathQuill используй корректный LaTeX: дроби через \\\\frac{a}{b}, степени через ^{}, индексы через _{}. Не заменяй точную дробь десятичным числом."
                                    } else if (hasMathExpressions) {
                                        "Сохраняй математическую запись: точные дроби пиши как 1/2, а не 0,5; степени как x^(2), индексы как a_(n); C_2^1 записывай как C(2,1), чтобы не получилось C21. При выборе варианта сначала укажи его номер и полностью перепиши выражение, затем отдельно дай вычисленное значение. Не теряй дробную черту, скобки и индексы."
                                    } else "В математических ответах сохраняй точные дроби вида 1/2, не округляй и не заменяй их десятичными числами без просьбы задания."
                                    val answerInstruction = if (hasMathEditors) {'''
if old not in s: raise SystemExit('math guidance anchor missing')
s=s.replace(old,new,1)
old='''                                    val prompt = taskScope + "$answerInstruction Пиши по-русски, английские ответы сохраняй на английском.'''
new='''                                    val prompt = taskScope + "$answerInstruction $mathFormatInstruction Пиши по-русски, английские ответы сохраняй на английском.'''
if old not in s: raise SystemExit('prompt prefix anchor missing')
s=s.replace(old,new,1)
p.write_text(s,encoding='utf-8')

bp=r/'app/build.gradle.kts'; b=bp.read_text(encoding='utf-8')
if 'versionCode = 82' not in b or 'versionName = "3.72-digital-teacher-task-detect"' not in b: raise SystemExit('3.72 version baseline mismatch')
b=b.replace('versionCode = 82','versionCode = 83',1).replace('versionName = "3.72-digital-teacher-task-detect"','versionName = "3.73-digital-math-format"',1)
bp.write_text(b,encoding='utf-8')
(r/'CHANGELOG_3.73.txt').write_text('StudyPlanner 3.73 — математические ответы без потери дробей и индексов\\n\\n- Сканер извлекает MathML/LaTeX и HTML-индексы/степени до уплощения innerText.\\n- Считываются математические варианты в перетаскиваемых карточках и ячейках.\\n- Study AI получает математическую разметку и точные тексты вариантов.\\n- Для математических ответов сохраняются точные дроби, степени и индексы; десятичная подмена запрещена без просьбы задания.\\n- Отправка ответов в МЭШ автоматически не выполняется.\\n',encoding='utf-8')
print('StudyPlanner 3.73 mathematical formatting patch applied')
