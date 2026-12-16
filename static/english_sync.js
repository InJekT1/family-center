(() => {
  'use strict';
  // The shared template also renders the login screen; never sync before authentication.
  if (!document.body?.dataset.userId || !document.body?.dataset.familyId) return;
  const API='/api/english/progress';
  const KEYS=[
    'familyCenterEnglishA0_v1','familyCenterEnglishReading_v1',
    'familyCenterEnglishVocab_v1','familyCenterEnglishGrammarA1_v1',
    'familyCenterEnglishDialogsA1_v1','familyCenterEnglishUnitsA1_v1',
    'familyCenterEnglishDailyPlan_v1','familyCenterEnglishDailyHistory_v1',
    'familyCenterEnglishStats_v1','familyCenterEnglishExams_v1',
    'familyCenterEnglishCertificateName_v1',
    'familyCenterEnglishListeningA0_v1','familyCenterEnglishListeningA1_v1'
  ];
  const status=document.getElementById('english-sync-status');
  let revision=0,ready=false,busy=false,timer=null,lastServerUpdated='',applyingRemote=false;
  const say=(message,good=false)=>{
    if(!status)return;
    status.textContent=message;
    status.style.color=good?'var(--success)':'var(--muted)';
  };
  const parse=value=>{try{return JSON.parse(value);}catch(e){return null;}};
  const localSnapshot=()=>{
    const result={};
    KEYS.forEach(key=>{const raw=localStorage.getItem(key);if(raw!==null){const value=parse(raw);if(value!==null)result[key]=value;else if(key==='familyCenterEnglishCertificateName_v1')result[key]=raw;}});
    return result;
  };
  const merge=(remote,local)=>{
    if(Array.isArray(remote)&&Array.isArray(local)){
      const out=[],seen=new Set();
      [...remote,...local].forEach(value=>{
        const signature=JSON.stringify(value);
        if(!seen.has(signature)){seen.add(signature);out.push(value);}
      });
      return out;
    }
    if(remote&&local&&typeof remote==='object'&&typeof local==='object'&&!Array.isArray(remote)&&!Array.isArray(local)){
      const out={...remote};
      Object.keys(local).forEach(key=>{out[key]=Object.prototype.hasOwnProperty.call(remote,key)?merge(remote[key],local[key]):local[key];});
      return out;
    }
    return local===undefined?remote:local;
  };
  const applySnapshot=data=>{
    applyingRemote=true;
    try{
      KEYS.forEach(key=>{
        if(Object.prototype.hasOwnProperty.call(data,key)){
          try{localStorage.setItem(key,JSON.stringify(data[key]));}catch(e){}
        }
      });
    }finally{applyingRemote=false;}
  };
  const getServer=async()=>{
    const response=await fetch(API,{credentials:'same-origin',headers:{'Accept':'application/json'}});
    if(!response.ok)throw new Error(response.status===401?'Войди в аккаунт, чтобы синхронизировать прогресс.':response.status===403?'Для аккаунта отключён доступ к английскому.':'Не удалось получить прогресс с сервера.');
    return response.json();
  };
  const putServer=async(progress,rev)=>{
    const response=await fetch(API,{method:'PUT',credentials:'same-origin',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify({revision:rev,progress})});
    const data=await response.json().catch(()=>({}));
    if(response.status===409)return {conflict:true,data};
    if(!response.ok)throw new Error(response.status===413?'Объём прогресса слишком велик для синхронизации.':'Не удалось сохранить прогресс на сервере.');
    return {conflict:false,data};
  };
  async function syncNow(){
    if(!ready||busy)return;
    busy=true;
    try{
      const server=await getServer();
      const combined=merge(server.progress||{},localSnapshot());
      applySnapshot(combined);
      revision=Number(server.revision)||0;
      lastServerUpdated=server.updated_at||'';
      const result=await putServer(combined,revision);
      if(result.conflict){
        const latest=result.data||{};
        const reconciled=merge(latest.progress||{},localSnapshot());
        revision=Number(latest.revision)||0;
        applySnapshot(reconciled);
        const retry=await putServer(reconciled,revision);
        if(retry.conflict)throw new Error('Прогресс изменился одновременно на другом устройстве. Повтори синхронизацию через минуту.');
        revision=Number(retry.data.revision)||revision+1;
        lastServerUpdated=retry.data.updated_at||lastServerUpdated;
      }else{
        revision=Number(result.data.revision)||revision+1;
        lastServerUpdated=result.data.updated_at||lastServerUpdated;
      }
      say('✓ Прогресс синхронизирован с этим аккаунтом.',true);
    }catch(error){say('Синхронизация: '+(error.message||'ошибка сети')+' Изменения пока остаются на этом устройстве.');}
    finally{busy=false;}
  }
  function schedule(){if(!ready||applyingRemote)return;clearTimeout(timer);timer=setTimeout(()=>{timer=null;syncNow();},1200);}
  const originalSetItem=Storage.prototype.setItem;
  Storage.prototype.setItem=function(key,value){
    const result=originalSetItem.call(this,key,value);
    if(this===localStorage&&KEYS.includes(String(key)))schedule();
    return result;
  };
  async function poll(){
    if(!ready||busy||timer!==null)return;
    try{
      const server=await getServer();
      const remoteRevision=Number(server.revision)||0;
      if(remoteRevision>revision){
        applySnapshot(server.progress||{});
        revision=remoteRevision;
        lastServerUpdated=server.updated_at||'';
        say('✓ Получены обновления с другого устройства.',true);
      }
    }catch(e){/* Offline polling is intentionally silent. */}
  }
  window.addEventListener('storage',event=>{if(KEYS.includes(event.key))schedule();});
  window.addEventListener('online',schedule);
  getServer().then(async server=>{
    const combined=merge(server.progress||{},localSnapshot());
    applySnapshot(combined);
    revision=Number(server.revision)||0;
    lastServerUpdated=server.updated_at||'';
    ready=true;
    await syncNow();
    window.setInterval(poll,45000);
  }).catch(error=>{ready=true;say('Синхронизация недоступна: '+(error.message||'проверь подключение')) ;});
})();