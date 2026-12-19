(() => {
  'use strict';
  const KEY='familyCenterEnglishSRS_v1',INTERVALS=[1,3,7,14,30],RETRY_MS=10*60*1000;
  const LEGACY_KEYS={a1:'familyCenterEnglishWordReview_v1','a1-course':'familyCenterEnglishVocab_v1',a2:'familyCenterEnglishA2WordReview_v1',b1:'familyCenterEnglishB1Words_v1',b2:'familyCenterEnglishB2Words_v1',c1:'familyCenterEnglishC1Words_v1',c2:'familyCenterEnglishC2Words_v1'};
  const pendingImports=new Map();
  const registry=()=>window.FamilyEnglishWordRegistry;
  const read=()=>{try{const value=JSON.parse(localStorage.getItem(KEY)||'null');return value&&value.items?value:{version:1,items:{},imports:{}};}catch(e){return {version:1,items:{},imports:{}};}};
  let state=read();
  const idOf=word=>word&&(word.canonicalId||(registry()?.identity(word.word,word.translation||word.ru,word.senseId)))||'';
  const clone=value=>JSON.parse(JSON.stringify(value));
  function persist(){try{localStorage.setItem(KEY,JSON.stringify(state));}catch(e){}}
  function mergeRecord(id,record){
    const old=state.items[id];
    if(!old){state.items[id]=record;return;}
    old.attempts=Math.max(Number(old.attempts)||0,Number(record.attempts)||0);
    old.step=Math.max(Number(old.step)||0,Number(record.step)||0);
    old.streak=Math.max(Number(old.streak)||0,Number(record.streak)||0);
    old.intervalDays=Math.max(Number(old.intervalDays)||0,Number(record.intervalDays)||0);
    const dates=[Number(old.dueAt)||0,Number(record.dueAt)||0].filter(x=>x>0);
    old.dueAt=dates.length?Math.max(...dates):0;
    old.lastReviewedAt=[old.lastReviewedAt,record.lastReviewedAt].filter(Boolean).sort().at(-1)||'';
    old.senseId=old.senseId||record.senseId||'';
    old.levels=[...new Set([...(old.levels||[]),...(record.levels||[])])];
    old.updatedAt=new Date().toISOString();
  }
  function fromLegacy(item,word,level){
    const rawStep=level==='a2'?(Number(item.repetitions)||Math.max(0,INTERVALS.indexOf(Number(item.interval))+1)):(item.step!==undefined?Number(item.step):item.interval!==undefined?Number(item.interval):Number(item.repetitions)||0);
    const step=Math.max(0,Math.min(INTERVALS.length,rawStep));
    const attempts=Number(item.attempts)||Number(item.seen)||0;
    if(!attempts&&!step&&!Number(item.streak||item.repetitions||0))return null;
    const rawDue=item.dueAt??item.due??0;
    const parsedDue=typeof rawDue==='string'?(/^\d{4}-\d{2}-\d{2}$/.test(rawDue)?Date.parse(rawDue+'T12:00:00'):Date.parse(rawDue)):Number(rawDue);
    return {id:idOf(word),word:word.word,translation:word.translation||word.ru||'',senseId:word.senseId||'',step,streak:Number(item.streak||item.repetitions||step)||0,attempts,intervalDays:Number(item.intervalDays)||INTERVALS[Math.max(0,step-1)]||0,dueAt:Number.isFinite(parsedDue)?parsedDue:0,lastReviewedAt:item.lastReviewedAt||item.updatedAt||'',levels:[level],updatedAt:item.updatedAt||item.lastReviewedAt||new Date().toISOString(),migrated:true};
  }
  function importLegacyNow(level,words,legacy){
    // A2's earlier review store wrapped its array in an {items: [...]} object;
    // accept both persisted formats so no completed reviews disappear.
    if(legacy&&!Array.isArray(legacy)&&Array.isArray(legacy.items))legacy=legacy.items;
    const byLocal=new Map((words||[]).map(word=>[String(word.id??word.index??''),word]));
    const byCanonical=new Map((words||[]).map(word=>[idOf(word),word]));
    let imported=0;
    if(Array.isArray(legacy)){
      legacy.forEach(item=>{
        if(!item)return;
        const word=byCanonical.get(String(item.canonicalId||item.id||''))||byLocal.get(String(item.id||''))||(words||[]).find(w=>w.word===item.word&&(!item.translation||item.translation===(w.translation||w.ru)));
        if(!word)return;const id=idOf(word);if(!id)return;
        const record=fromLegacy(item,word,level);if(!record)return;
        mergeRecord(id,record);imported++;
      });
    }else if(legacy&&typeof legacy==='object'){
      Object.entries(legacy).forEach(([localId,item])=>{
        if(!item||typeof item!=='object')return;
        const word=byLocal.get(String(localId));if(!word)return;
        const id=idOf(word);if(!id)return;
        const record=fromLegacy(item,word,level);if(!record)return;
        mergeRecord(id,record);imported++;
      });
    }
    state.imports[level]={at:new Date().toISOString(),count:imported};
    persist();return {imported,skipped:false};
  }
  function storedLegacy(level,fallback){
    const key=LEGACY_KEYS[level];
    if(!key)return fallback;
    try{
      const raw=localStorage.getItem(key);
      if(raw===null)return fallback;
      const parsed=JSON.parse(raw);
      return parsed===null?fallback:parsed;
    }catch(_){return fallback;}
  }
  function legacyRegistryId(word){
    const normalizeLegacy=value=>String(value||'').normalize('NFKC').toLocaleLowerCase('en')
      .replace(/[’‘]/g,"'").replace(/^[\s"'“”([{]+|[\s"'“”.,!?;:)}\]]+$/g,'').replace(/\s+/g,' ').trim();
    const key=normalizeLegacy(word?.word)+'::'+normalizeLegacy(word?.senseId||'default');
    let h=2166136261,g=0x9e3779b9;
    for(let i=0;i<key.length;i++){const code=key.charCodeAt(i);h^=code;h=Math.imul(h,16777619);g=Math.imul(g^code,0x85ebca6b);}
    return 'ev1-'+(h>>>0).toString(36)+(g>>>0).toString(36);
  }
  function maybeImportLegacyRegistryProgress(){
    if(window.FamilyEnglishSyncReady!==true||window.FamilyEnglishLegacyImportPending===true)return 0;
    if(state.imports['legacy-registry-v1'])return 0;
    const api=registry(),snapshot=api?.snapshot?.();
    const required=['a1','a2','b1','b2','c1','c2'];
    if(!snapshot||!required.every(level=>snapshot.levels?.[level]))return 0;
    let legacy=null;
    try{legacy=JSON.parse(localStorage.getItem('familyCenterEnglishVocabularyProgress_v1')||'null');}
    catch(_){return 0;}
    // Do not mark the migration complete when this key is absent: an account
    // snapshot or a later sync event may make the old progress available.
    if(!legacy||typeof legacy!=='object'||Array.isArray(legacy))return 0;
    let imported=0;
    required.forEach(level=>{
      (api.wordsForLevel(level)||[]).forEach(word=>{
        const item=legacy[legacyRegistryId(word)];
        if(!item||typeof item!=='object')return;
        const record=fromLegacy(item,word,level);
        if(!record)return;
        mergeRecord(idOf(word),record);imported++;
      });
    });
    state.imports['legacy-registry-v1']={at:new Date().toISOString(),count:imported};
    persist();
    return imported;
  }
  function importLegacy(level,words,legacy){
    if(window.FamilyEnglishSyncReady!==true||window.FamilyEnglishLegacyImportPending===true){
      pendingImports.set(level,{words,legacy});
      return {imported:0,skipped:true,pending:true};
    }
    const result=importLegacyNow(level,words,storedLegacy(level,legacy));
    maybeImportLegacyRegistryProgress();
    return result;
  }
  function drainPendingImports(){
    if(window.FamilyEnglishSyncReady!==true)return;
    // The account snapshot may have arrived after this module first read local
    // storage. Refresh the shared SRS state before importing or reviewing words.
    state=read();
    rekeyExisting();
    if(window.FamilyEnglishLegacyImportPending===true)return;
    for(const [level,pending] of pendingImports){
      importLegacyNow(level,pending.words,storedLegacy(level,pending.legacy));
      pendingImports.delete(level);
    }
    maybeImportLegacyRegistryProgress();
  }
  window.addEventListener?.('family-english-sync-ready',drainPendingImports);
  window.addEventListener?.('family-english-legacy-imported',drainPendingImports);
  if(window.FamilyEnglishSyncReady===true&&window.FamilyEnglishLegacyImportPending!==true)drainPendingImports();
  function rekeyExisting(){
    const previous=Object.entries(state.items||{});state.items={};
    previous.forEach(([oldId,record])=>{const id=idOf(record)||oldId;mergeRecord(id,{...record,id});});
    persist();
  }
  rekeyExisting();
  function get(word){const id=idOf(word);return id?state.items[id]||null:null;}
  function isDue(word,now=Date.now()){const record=get(word);return !record||Number(record.dueAt||0)<=now;}
  function due(words,now=Date.now()){const seen=new Set();return (words||[]).filter(word=>{const id=idOf(word);if(!id||seen.has(id))return false;seen.add(id);return isDue(word,now);});}
  function rate(word,known,now=Date.now()){
    const id=idOf(word);if(!id)return null;
    const old=state.items[id]||{id,word:word.word,translation:word.translation||word.ru||'',senseId:word.senseId||'',step:0,streak:0,attempts:0,levels:[]};
    old.word=word.word;old.translation=word.translation||word.ru||old.translation;old.senseId=word.senseId||old.senseId||'';old.attempts=(Number(old.attempts)||0)+1;
    if(known){old.step=Math.min(INTERVALS.length,Math.max(0,Number(old.step)||0)+1);old.streak=(Number(old.streak)||0)+1;old.intervalDays=INTERVALS[Math.max(0,old.step-1)];old.dueAt=now+old.intervalDays*86400000;}
    else{old.step=0;old.streak=0;old.intervalDays=0;old.dueAt=now+RETRY_MS;}
    old.lastReviewedAt=new Date(now).toISOString();old.updatedAt=old.lastReviewedAt;
    old.levels=[...new Set([...(old.levels||[]),...(word.level?[word.level]:[])])];
    state.items[id]=old;persist();window.dispatchEvent(new Event('family-english-progress'));return clone(old);
  }
  function stats(level){
    const words=level?registry()?.wordsForLevel(level)||[]:registry()?.allUniqueWords()||[];
    const ids=[...new Set(words.map(idOf).filter(Boolean))],learned=ids.filter(id=>Number(state.items[id]?.step||0)>0||Number(state.items[id]?.streak||0)>0).length,dueCount=ids.filter(id=>!state.items[id]||Number(state.items[id].dueAt||0)<=Date.now()).length;
    return {total:ids.length,learned,due:dueCount,unique:ids.length};
  }
  function dueCount(level){return stats(level).due;}
  window.FamilyEnglishSRS={key:KEY,intervals:INTERVALS.slice(),idOf,importLegacy,get,isDue,due,rate,stats,dueCount,snapshot:()=>clone(state)};
})();