from pathlib import Path
import re

ROOT_CANDIDATES = [Path('unpacked/StudyPlanner'), Path('StudyPlanner'), Path('.')]
project = next((p for p in ROOT_CANDIDATES if (p / 'app/src/main/java/com/example/studyplanner/MainActivity.kt').is_file()), None)
if project is None:
    raise SystemExit('StudyPlanner project not found')

main_path = project / 'app/src/main/java/com/example/studyplanner/MainActivity.kt'
source = main_path.read_text(encoding='utf-8')

old_block = '''        if(window.Sortable&&typeof window.Sortable.get==='function'){
          const containers=[root,...root.querySelectorAll('*')];
          for(const container of containers){
            let instance=null;try{instance=window.Sortable.get(container);}catch(e){}
            if(!instance)continue;
            const opts=instance.options||{},group=opts.group||{};
            const selector=typeof opts.draggable==='string'?opts.draggable.trim():'';
            let matched=[];
            if(selector){
              if(/^(?:>\\s*\\*|:scope\\s*>\\s*\\*)$/.test(selector))matched=Array.from(container.children||[]);
              else{try{matched=Array.from(container.querySelectorAll(selector));}catch(e){matched=[];}}
            }
            if(!matched.length&&group.pull!==false){
              const direct=Array.from(container.children||[]).filter(visible);
              if(direct.length>=2)matched=direct;
            }
            for(const item of matched){
              if(!item||item===container||!container.contains(item)||!visible(item))continue;
              sortableItems.add(item);candidates.add(item);
            }
          }
        }
'''
new_block = '''        if(window.Sortable&&typeof window.Sortable.get==='function'){
          // Digital Teacher keeps its answer bank as a sibling of .drag-n-drop.
          // The regular task-root scan therefore misses it even though Sortable sees it.
          const visibleSortable=Array.from(document.querySelectorAll('body *')).filter(visible).map(el=>{
            let instance=null;try{instance=window.Sortable.get(el);}catch(e){}
            return instance?{el:el,instance:instance}:null;
          }).filter(Boolean);
          function domDistance(a,b){
            const ancestors=new Map();let node=a,distance=0;
            while(node){ancestors.set(node,distance++);node=node.parentElement;}
            node=b;distance=0;
            while(node){if(ancestors.has(node))return ancestors.get(node)+distance;distance++;node=node.parentElement;}
            return 999999;
          }
          const sourceBanks=visibleSortable.filter(entry=>
            entry.el.matches('.drag-n-drop-answers--variants,[class*="drag-n-drop-answers--variants"]')
          ).sort((a,b)=>domDistance(root,a.el)-domDistance(root,b.el));
          const selectedSourceBank=sourceBanks[0]?.el||null;
          const containers=Array.from(new Set([root,...root.querySelectorAll('*'),...(selectedSourceBank?[selectedSourceBank]:[])]));
          for(const container of containers){
            let instance=null;try{instance=window.Sortable.get(container);}catch(e){}
            if(!instance)continue;
            const opts=instance.options||{},group=opts.group||{};
            const selector=typeof opts.draggable==='string'?opts.draggable.trim():'';
            let matched=[];
            if(selector){
              if(/^(?:>\\s*\\*|:scope\\s*>\\s*\\*)$/.test(selector))matched=Array.from(container.children||[]);
              else{try{matched=Array.from(container.querySelectorAll(selector));}catch(e){matched=[];}}
            }
            if(!matched.length&&group.pull!==false){
              const direct=Array.from(container.children||[]).filter(visible);
              if(direct.length>=2)matched=direct;
            }
            for(const item of matched){
              if(!item||item===container||!container.contains(item)||!visible(item))continue;
              sortableItems.add(item);candidates.add(item);
            }
          }
        }
'''
if old_block in source:
    source = source.replace(old_block, new_block, 1)
elif "const visibleSortable=Array.from(document.querySelectorAll('body *'))" not in source:
    raise SystemExit('Could not locate the Sortable scanner block')

old_guard = "if(!tableCell&&Array.from(el.children||[]).some(c=>visible(c)&&clean(c.innerText||c.textContent||'')===text))return;"
new_guard = "if(!tableCell&&!sortableItems.has(el)&&Array.from(el.children||[]).some(c=>visible(c)&&clean(c.innerText||c.textContent||'')===text))return;"
if old_guard in source:
    source = source.replace(old_guard, new_guard, 1)
elif new_guard not in source:
    raise SystemExit('Could not locate the repeated-child text guard')

old_dedupe = "const key=(math||text).toLowerCase();if(out.some(x=>(x.math||x.text).toLowerCase()===key))return;"
new_dedupe = "const key=(math||text).toLowerCase();if(!sortableItems.has(el)&&out.some(x=>(x.math||x.text).toLowerCase()===key))return;"
if old_dedupe in source:
    source = source.replace(old_dedupe, new_dedupe, 1)
elif new_dedupe not in source:
    raise SystemExit('Could not locate the duplicate-option guard')

main_path.write_text(source, encoding='utf-8')

build_path = project / 'app/build.gradle.kts'
build = build_path.read_text(encoding='utf-8')
build, count_code = re.subn(r'versionCode\s*=\s*\d+', 'versionCode = 103', build, count=1)
build, count_name = re.subn(r'versionName\s*=\s*"[^"]+"', 'versionName = "3.93-sortable-answer-bank-fix"', build, count=1)
if count_code != 1 or count_name != 1:
    raise SystemExit('Could not update versionCode/versionName')
build_path.write_text(build, encoding='utf-8')

changelog = project / 'CHANGELOG_3.93.txt'
changelog.write_text(
    'StudyPlanner 3.93\n\n'
    '- Fixed Digital Teacher drag-and-drop option detection when the Sortable answer bank is a sibling of the task root.\n'
    '- Collects direct children from the active .drag-n-drop-answers--variants Sortable container.\n'
    '- Preserves sortable option cards whose rendered MathJax child repeats the parent text.\n'
    '- Keeps repeated identical Sortable options as distinct draggable choices.\n'
    '- Keeps source cards addressable through global option markers during verified drag-and-drop.\n',
    encoding='utf-8'
)
print('Applied StudyPlanner 3.93 Sortable answer-bank fix')
