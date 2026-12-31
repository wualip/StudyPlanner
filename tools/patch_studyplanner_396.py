from pathlib import Path
import re

ROOT_CANDIDATES = [Path('unpacked/StudyPlanner'), Path('StudyPlanner'), Path('.')]
project = next((p for p in ROOT_CANDIDATES if (p / 'app/src/main/java/com/example/studyplanner/MainActivity.kt').is_file()), None)
if project is None:
    raise SystemExit('StudyPlanner project not found')

main_path = project / 'app/src/main/java/com/example/studyplanner/MainActivity.kt'
source = main_path.read_text(encoding='utf-8')

old_containers = """          const selectedSourceBank=sourceBanks[0]?.el||null;
          const containers=Array.from(new Set([root,...root.querySelectorAll('*'),...(selectedSourceBank?[selectedSourceBank]:[])]));
"""
new_containers = """          const selectedSourceBank=sourceBanks[0]?.el||null;
          const isResultArea=el=>!!(el&&(el.matches('.drag-n-drop-result,[class*="drag-n-drop-result"]')||el.closest('.drag-n-drop-result,[class*="drag-n-drop-result"]')));
          // The result Sortable is a destination, not an answer source. Its existing
          // child must never be exposed to the model as another draggable option.
          const containers=Array.from(new Set([root,...root.querySelectorAll('*'),...(selectedSourceBank?[selectedSourceBank]:[])])).filter(el=>!isResultArea(el));
"""
if old_containers not in source:
    raise SystemExit('Could not locate 3.95 Sortable container collection')
source = source.replace(old_containers, new_containers, 1)

old_loop = """        for(const el of candidates){
          const isTableCell=el.tagName==='TD'||el.tagName==='TH';
"""
new_loop = """        for(const el of candidates){
          if(el.matches('.drag-n-drop-result,[class*="drag-n-drop-result"]')||el.closest('.drag-n-drop-result,[class*="drag-n-drop-result"]'))continue;
          const isTableCell=el.tagName==='TD'||el.tagName==='TH';
"""
if old_loop not in source:
    raise SystemExit('Could not locate candidate extraction loop')
source = source.replace(old_loop, new_loop, 1)

scan_decl = '    private val CDZ_SCAN_ALL_QUESTIONS_JS = """(function(nonce){'
if scan_decl not in source:
    raise SystemExit('Could not locate CDZ scan script declaration')
source = source.replace(scan_decl, '    private val CDZ_SCAN_ALL_QUESTIONS_JS = """(async function(nonce){', 1)

wait_line = """      const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
"""
wait_logic = """      const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
      const pageVisible = e => { if(!e||!e.getBoundingClientRect)return false;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'&&Number(s.opacity||1)>0; };
      async function waitForDigitalTeacherReady(){
        const started=Date.now();let previous='',stable=0;
        while(Date.now()-started<5500){
          const root=document.querySelector('.drag-n-drop');
          const bank=document.querySelector('.drag-n-drop-answers--variants,[class*="drag-n-drop-answers--variants"]');
          const result=document.querySelector('.drag-n-drop-result,[class*="drag-n-drop-result"]');
          let bankSortable=false,resultSortable=false;
          try{if(window.Sortable&&typeof window.Sortable.get==='function'){bankSortable=!!window.Sortable.get(bank);resultSortable=!!window.Sortable.get(result);}}catch(e){}
          const signature=[!!root,!!bank,!!result,bank?.children?.length||0,result?.children?.length||0,bankSortable,resultSortable].join(':');
          if(root&&bank&&result&&pageVisible(root)&&pageVisible(bank)&&pageVisible(result)&&bank.children.length>=2&&bankSortable&&resultSortable){
            stable=signature===previous?stable+1:0;previous=signature;
            if(stable>=2){await wait(180);return true;}
          }else{stable=0;previous=signature;}
          await wait(250);
        }
        // Continue with the best available DOM snapshot after the bounded wait;
        // diagnostics will show which part of the task failed to initialize.
        await wait(250);
        return false;
      }
"""
if wait_line not in source:
    raise SystemExit('Could not locate scanner wait helper')
source = source.replace(wait_line, wait_logic, 1)

math_route_line = """      if (mathRoute) {
        const fields = [];
"""
math_route_new = """      if (mathRoute) {
        await waitForDigitalTeacherReady();
        const fields = [];
"""
if math_route_line not in source:
    raise SystemExit('Could not locate Digital Teacher math route branch')
source = source.replace(math_route_line, math_route_new, 1)

old_prompt = """                                        "ЭТО ЗАДАНИЕ С ПЕРЕТАСКИВАНИЕМ. Не ограничивайся числовым итогом. Сопоставь варианты с зонами по смыслу формулы и условию. Для КАЖДОЙ зоны из списка «ЗОНЫ ДЛЯ ПЕРЕТАСКИВАНИЯ» обязательно выведи отдельную строку строго в формате «ЦЕЛЬ 1: ВАРИАНТ 3», используя только номера из списков зон и вариантов. Сначала выведи все строки сопоставления, затем отдельной строкой «Ответ: ...». Не переписывай формулу и не придумывай другие варианты. Если соответствие хотя бы для одной зоны нельзя определить однозначно, напиши «недостаточно данных» и не угадывай."
"""
new_prompt = """                                        "ЭТО ЗАДАНИЕ С ПЕРЕТАСКИВАНИЕМ. Сначала реши математическую задачу по условию и извлечённым формулам, затем выбери соответствующий реальный вариант. Сопоставляй формулы по математическому смыслу и значению, а не только по буквальному совпадению текста. Если зона одна, выбери ровно один лучший вариант. Пустая или неподписанная зона не означает нехватку данных: её смысл определяется условием. Для КАЖДОЙ зоны обязательно выведи отдельную строку строго в формате «ЦЕЛЬ 1: ВАРИАНТ 3», используя только номера из списков зон и вариантов. Сначала выведи все строки сопоставления, затем отдельной строкой «Ответ: ...». Не переписывай формулу и не придумывай варианты. Пиши «недостаточно данных» только если действительно отсутствует необходимое число/условие или среди вариантов нет подходящего ответа."
"""
if old_prompt not in source:
    raise SystemExit('Could not locate drag task model instruction')
source = source.replace(old_prompt, new_prompt, 1)

old_diag = """        const root=dragRootInfo(scope).root;
        const rootText=root?clean(root.innerText||root.textContent).slice(0,100):'';
        return 'roots='+roots.length+',tables='+tables.length+',cells='+cells.length+',mathCells='+formulaCells.length+',marked='+marked.length+',sortable='+sortable+',mathNodes='+mathNodes.length+',rootText='+rootText+',sortableInfo='+sortableInfo.join(' || ')+',resultInfo='+resultInfo.join(' || ');
"""
new_diag = """        const optionInfo=Array.from(document.querySelectorAll('[data-studyplanner-drag-option]')).slice(0,8).map((el,index)=>'v'+(index+1)+'='+clean(el.innerText||el.textContent||'').slice(0,65));
        const root=dragRootInfo(scope).root;
        const rootText=root?clean(root.innerText||root.textContent).slice(0,100):'';
        return 'roots='+roots.length+',tables='+tables.length+',cells='+cells.length+',mathCells='+formulaCells.length+',marked='+marked.length+',sortable='+sortable+',mathNodes='+mathNodes.length+',rootText='+rootText+',sortableInfo='+sortableInfo.join(' || ')+',resultInfo='+resultInfo.join(' || ')+',optionInfo='+optionInfo.join(' | ');
"""
if old_diag not in source:
    raise SystemExit('Could not locate diagnostics return')
source = source.replace(old_diag, new_diag, 1)

old_end = """      })().catch(e=>window.StudyPlannerBridge.onFinished(JSON.stringify({error:String(e),pages:[]}),nonce));
    })"""
new_end = """      })().catch(e=>window.StudyPlannerBridge.onFinished(JSON.stringify({error:String(e),pages:[]}),nonce));
    })().catch(e=>window.StudyPlannerBridge.onFinished(JSON.stringify({error:String(e),pages:[]}),nonce))"""
if old_end not in source:
    raise SystemExit('Could not locate end of CDZ scan script')
source = source.replace(old_end, new_end, 1)

main_path.write_text(source, encoding='utf-8')

build_path = project / 'app/build.gradle.kts'
build = build_path.read_text(encoding='utf-8')
build, count_code = re.subn(r'versionCode\s*=\s*\d+', 'versionCode = 106', build, count=1)
build, count_name = re.subn(r'versionName\s*=\s*"[^"]+"', 'versionName = "3.96-drag-options-stability"', build, count=1)
if count_code != 1 or count_name != 1:
    raise SystemExit('Could not update versionCode/versionName')
build_path.write_text(build, encoding='utf-8')

(project / 'CHANGELOG_3.96.txt').write_text(
    'StudyPlanner 3.96\n\n'
    '- Excludes the result/drop Sortable container and its children from the source answer list.\n'
    '- Waits for the Digital Teacher task, source bank, result target, and Sortable instances to stabilize before the first scan.\n'
    '- Improves drag-task reasoning instructions: solve the task first, then choose from the actual options.\n'
    '- Adds compact option-text diagnostics to troubleshoot any remaining model-to-option mismatch.\n',
    encoding='utf-8'
)
print('Applied StudyPlanner 3.96 drag options and readiness fix')
