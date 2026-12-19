(() => {
  'use strict';
  const VERSION=1;
  const TARGETS={a1:700,a2:1200,b1:2000,b2:4000,c1:6000,c2:8000};
  const normalize=value=>String(value??'').normalize('NFKC').toLocaleLowerCase('en')
    .replace(/[’‘\u0060]/g,"'").replace(/[‐‑‒–—]/g,'-')
    .replace(/[^\p{L}\p{N}' -]+/gu,' ').replace(/\s+/g,' ').trim();
  // One canonical learning identity per headword. Alternate translations and
  // examples are retained on the registry entry instead of creating duplicates.
  const identity=(word,translation,senseId='')=>{
    const lemma=normalize(word);
    if(!lemma)return '';
    const sense=normalize(senseId);
    // Keep legacy IDs stable when no explicit sense is supplied; distinguish
    // homonyms/polysemes only when the vocabulary source defines a senseId.
    return 'lex:'+encodeURIComponent(lemma)+(sense?'::sense:'+encodeURIComponent(sense):'');
  };
  const LEVEL_ORDER=['a1','a2','b1','b2','c1','c2'];
  const entries=new Map(),levels=new Map(),levelItems=new Map();
  const sourceCounts=new Map(),sourceErrorsByLevel=new Map(),occurrencesByLevel=new Map();
  function registerLevel(level,items){
    if(!TARGETS[level]||!Array.isArray(items))return {level,count:0,unique:0};
    const ids=[],registered=[],occurrences=[],sourceErrors=[];
    sourceCounts.set(level,items.length);
    items.forEach((item,index)=>{
      if(!item||!item.word){sourceErrors.push({level,index,reason:'missing-word'});return;}
      if(!(item.translation||item.ru)){sourceErrors.push({level,index,word:String(item.word),reason:'missing-translation'});return;}
      const translation=item.translation||item.ru;
      const id=item.canonicalId||identity(item.word,translation,item.senseId);
      if(!id)return;
      const current=entries.get(id)||{id,word:item.word,translation,translations:[],levels:[],aliases:[],examples:[]};
      if(!current.translations.includes(translation))current.translations.push(translation);
      if(!current.levels.includes(level))current.levels.push(level);
      const alias=String(item.word);
      if(!current.aliases.includes(alias))current.aliases.push(alias);
      if(item.example)current.examples.push({level,text:item.example,translation:item.exampleRu||''});
      entries.set(id,current);ids.push(id);registered.push({...item,word:String(item.word),translation,canonicalId:id,level});
      occurrences.push({level,id,word:String(item.word),index});
    });
    levels.set(level,ids);levelItems.set(level,registered);
    sourceErrorsByLevel.set(level,sourceErrors);occurrencesByLevel.set(level,occurrences);
    return {level,count:items.length,unique:new Set(ids).size};
  }
  function uniqueCount(level){return new Set(levels.get(level)||[]).size;}
  function cumulativeCount(level){
    const order=['a1','a2','b1','b2','c1','c2'],end=order.indexOf(level);
    if(end<0)return 0;
    return new Set(order.slice(0,end+1).flatMap(key=>levels.get(key)||[])).size;
  }
  function uniqueWords(items){const seen=new Set();return (items||[]).filter(item=>{const id=identity(item&&item.word,item&&(item.translation||item.ru),item&&item.senseId);if(!id||seen.has(id))return false;seen.add(id);return true;});}
  function wordsForLevel(level){const seen=new Set();return (levelItems.get(level)||[]).filter(item=>{const id=item.canonicalId;if(!id||seen.has(id))return false;seen.add(id);return true;}).map(item=>{const entry=entries.get(item.canonicalId);return {...entry,...item,translations:entry.translations,levels:entry.levels,aliases:entry.aliases,examples:entry.examples};});}
  function allUniqueWords(){return [...entries.values()];}
  function audit(){
    const occurrences=LEVEL_ORDER.flatMap(level=>occurrencesByLevel.get(level)||[]);
    const sourceErrors=LEVEL_ORDER.flatMap(level=>sourceErrorsByLevel.get(level)||[]);
    const groups=new Map();
    occurrences.forEach(row=>{if(!groups.has(row.id))groups.set(row.id,[]);groups.get(row.id).push(row);});
    const duplicateGroups=[...groups.entries()].filter(([,rows])=>rows.length>1).map(([id,rows])=>({
      canonicalId:id,word:rows[0].word,levels:[...new Set(rows.map(row=>row.level))],occurrences:rows.length
    }));
    const byLevel={},levelSummary={},seen=new Set();
    LEVEL_ORDER.forEach(level=>{
      const rows=occurrencesByLevel.get(level)||[];
      const unique=new Set(rows.map(row=>row.id));
      const introduced=[...unique].filter(id=>!seen.has(id));
      introduced.forEach(id=>seen.add(id));
      byLevel[level]={
        sourceEntries:sourceCounts.get(level)||0,
        registeredEntries:rows.length,
        uniqueEntries:unique.size,
        duplicateEntries:rows.length-unique.size
      };
      levelSummary[level]={uniqueNew:introduced.length,cumulativeUnique:seen.size};
    });
    return {
      version:VERSION,uniqueUnits:entries.size,
      sourceEntries:[...sourceCounts.values()].reduce((sum,count)=>sum+count,0),
      registeredEntries:occurrences.length,
      duplicateOccurrences:Math.max(0,occurrences.length-entries.size),
      duplicateGroups,
      missingTranslations:sourceErrors.filter(error=>error.reason==='missing-translation'),
      sourceErrors,byLevel,levels:levelSummary
    };
  }
  function snapshot(){return {version:VERSION,targets:{...TARGETS},levels:Object.fromEntries([...levels].map(([k,v])=>[k,{entries:v.length,unique:new Set(v).size}])),uniqueTotal:entries.size};}
  window.FamilyEnglishWordRegistry={version:VERSION,targets:{...TARGETS},normalize,identity,registerLevel,uniqueCount,cumulativeCount,uniqueWords,wordsForLevel,allUniqueWords,get:id=>entries.get(id)||null,audit,snapshot};
})();