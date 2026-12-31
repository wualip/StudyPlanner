from pathlib import Path
import re

ROOT_CANDIDATES = [Path('unpacked/StudyPlanner'), Path('StudyPlanner'), Path('.')]
project = next((p for p in ROOT_CANDIDATES if (p / 'app/src/main/java/com/example/studyplanner/MainActivity.kt').is_file()), None)
if project is None:
    raise SystemExit('StudyPlanner project not found')

main_path = project / 'app/src/main/java/com/example/studyplanner/MainActivity.kt'
source = main_path.read_text(encoding='utf-8')

old_add = """        const optionEls=new Set(options.map(o=>{try{return document.querySelector(o.path)||root.querySelector(o.path);}catch(e){return null;}}).filter(Boolean));
        function add(el,kind,allowExternal){
          if(!el||el===root||!visible(el)||seen.has(el)||optionEls.has(el)||Array.from(optionEls).some(o=>el.contains(o)))return;
          const r=el.getBoundingClientRect();if(r.width<18||r.height<18)return;
          const localPath=dragPath(root,el);if(!localPath&&!allowExternal)return;
          seen.add(el);const index=out.length;el.setAttribute('data-studyplanner-drop-target',String(index));
          // Some Digital Teacher pages put the Sortable result container beside .drag-n-drop.
          // A global marker keeps that target addressable even though it has no root-relative path.
          const path=localPath||'[data-studyplanner-drop-target="'+index+'"]';
          out.push({index:index,path:path,rootIndex:info.rootIndex,kind:kind,tag:el.tagName.toLowerCase(),className:String(el.className?.baseVal||el.className||'').slice(0,180),text:clean(el.innerText||el.textContent||'').slice(0,180),external:!localPath});
        }
"""
new_add = """        const optionEls=new Set(options.map(o=>{try{return document.querySelector(o.path)||root.querySelector(o.path);}catch(e){return null;}}).filter(Boolean));
        const targetEntryByNode=new Map();
        function add(el,kind,allowExternal){
          const forcedSortableResult=kind==='sortable_result';
          if(!el||el===root||!visible(el))return;
          // A known Sortable result container is the destination even if it wraps a
          // draggable child or is itself nested in a wrapper that was also seen.
          const priorIndex=targetEntryByNode.get(el);
          if(priorIndex!==undefined){
            if(forcedSortableResult){out[priorIndex].kind='sortable_result';out[priorIndex].forced=true;}
            return;
          }
          if(seen.has(el))return;
          if(!forcedSortableResult&&(optionEls.has(el)||Array.from(optionEls).some(o=>el.contains(o))))return;
          const r=el.getBoundingClientRect();
          if(forcedSortableResult?(r.width<1||r.height<1):(r.width<18||r.height<18))return;
          const localPath=dragPath(root,el);if(!localPath&&!allowExternal)return;
          seen.add(el);const index=out.length;targetEntryByNode.set(el,index);el.setAttribute('data-studyplanner-drop-target',String(index));
          // Sortable result areas can be smaller than ordinary drop panels and may contain
          // a placeholder/draggable node. Keep the actual Sortable container as the target.
          const path=localPath||'[data-studyplanner-drop-target="'+index+'"]';
          out.push({index:index,path:path,rootIndex:info.rootIndex,kind:kind,tag:el.tagName.toLowerCase(),className:String(el.className?.baseVal||el.className||'').slice(0,180),text:clean(el.innerText||el.textContent||'').slice(0,180),external:!localPath,forced:forcedSortableResult});
        }
"""
if old_add not in source:
    raise SystemExit('Could not locate exact 3.94 collectDragTargets add() block')
source = source.replace(old_add, new_add, 1)

old_filter = """        const filtered=out.filter(candidate=>{
          const el=resolveTargetPath(candidate.path);
          if(!el)return false;
          return !out.some(other=>{if(other===candidate)return false;const child=resolveTargetPath(other.path);return !!(child&&el!==child&&el.contains(child));});
        });
"""
new_filter = """        const filtered=out.filter(candidate=>{
          const el=resolveTargetPath(candidate.path);
          if(!el)return false;
          // Never discard the explicit Sortable destination just because it wraps
          // an inner placeholder or child node that also looks like a target.
          if(candidate.kind==='sortable_result'||candidate.forced)return true;
          return !out.some(other=>{if(other===candidate)return false;const child=resolveTargetPath(other.path);return !!(child&&el!==child&&el.contains(child));});
        });
"""
if old_filter not in source:
    raise SystemExit('Could not locate exact 3.94 nested-target filter')
source = source.replace(old_filter, new_filter, 1)

old_diag = """        const root=dragRootInfo(scope).root;
        const rootText=root?clean(root.innerText||root.textContent).slice(0,100):'';
        return 'roots='+roots.length+',tables='+tables.length+',cells='+cells.length+',mathCells='+formulaCells.length+',marked='+marked.length+',sortable='+sortable+',mathNodes='+mathNodes.length+',rootText='+rootText+',sortableInfo='+sortableInfo.join(' || ');
"""
new_diag = """        const resultInfo=Array.from(document.querySelectorAll('.drag-n-drop-result,[class*="drag-n-drop-result"]')).slice(0,4).map(el=>{
          const r=el.getBoundingClientRect();let instance=null;try{instance=window.Sortable&&typeof window.Sortable.get==='function'?window.Sortable.get(el):null;}catch(e){}
          const containsOption=Array.from(el.querySelectorAll('[data-studyplanner-drag-option]')).length;
          return el.tagName.toLowerCase()+'.'+String(el.className?.baseVal||el.className||'').trim().replace(/\\s+/g,'.')+' rect='+Math.round(r.width)+'x'+Math.round(r.height)+' visible='+visible(el)+' sortable='+!!instance+' children='+Array.from(el.children||[]).filter(visible).length+' markedOptions='+containsOption;
        });
        const root=dragRootInfo(scope).root;
        const rootText=root?clean(root.innerText||root.textContent).slice(0,100):'';
        return 'roots='+roots.length+',tables='+tables.length+',cells='+cells.length+',mathCells='+formulaCells.length+',marked='+marked.length+',sortable='+sortable+',mathNodes='+mathNodes.length+',rootText='+rootText+',sortableInfo='+sortableInfo.join(' || ')+',resultInfo='+resultInfo.join(' || ');
"""
if old_diag not in source:
    raise SystemExit('Could not locate diagnostics return line')
source = source.replace(old_diag, new_diag, 1)

main_path.write_text(source, encoding='utf-8')

build_path = project / 'app/build.gradle.kts'
build = build_path.read_text(encoding='utf-8')
build, count_code = re.subn(r'versionCode\s*=\s*\d+', 'versionCode = 105', build, count=1)
build, count_name = re.subn(r'versionName\s*=\s*"[^"]+"', 'versionName = "3.95-sortable-result-target-force"', build, count=1)
if count_code != 1 or count_name != 1:
    raise SystemExit('Could not update versionCode/versionName')
build_path.write_text(build, encoding='utf-8')

(project / 'CHANGELOG_3.95.txt').write_text(
    'StudyPlanner 3.95\n\n'
    '- Keeps the known Sortable result container as a valid drop target even when it contains a placeholder/draggable child.\n'
    '- Does not apply the generic 18px minimum panel size to the explicit Sortable destination.\n'
    '- Preserves explicit Sortable result targets during nested-target filtering.\n'
    '- Adds result-container geometry and visibility diagnostics for any remaining DOM mismatch.\n',
    encoding='utf-8'
)
print('Applied StudyPlanner 3.95 Sortable result target fix')
