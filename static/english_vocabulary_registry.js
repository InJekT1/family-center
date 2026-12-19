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
    return lemma?'lex:'+encodeURIComponent(lemma):'';
  };
  const entries=new Map(),levels=new Map(),levelItems=new Map();
  function registerLevel(level,items){
    if(!TARGETS[level]||!Array.isArray(items))return {level,count:0,unique:0};
    const ids=[],registered=[];
    items.forEach(item=>{
      if(!item||!item.word||!(item.translation||item.ru))return;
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
    });
    levels.set(level,ids);levelItems.set(level,registered);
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
  function snapshot(){return {version:VERSION,targets:{...TARGETS},levels:Object.fromEntries([...levels].map(([k,v])=>[k,{entries:v.length,unique:new Set(v).size}])),uniqueTotal:entries.size};}
  window.FamilyEnglishWordRegistry={version:VERSION,targets:{...TARGETS},normalize,identity,registerLevel,uniqueCount,cumulativeCount,uniqueWords,wordsForLevel,allUniqueWords,get:id=>entries.get(id)||null,snapshot};
})();