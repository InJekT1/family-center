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
    'familyCenterEnglishStats_v1',
    'familyCenterEnglishVocabularyRegistry_v1','familyCenterEnglishVocabularyProgress_v1',
    'familyCenterEnglishSRS_v1','familyCenterEnglishExams_v1',
    'familyCenterEnglishCertificateName_v1',
    'familyCenterEnglishListeningA0_v1','familyCenterEnglishListeningA1_v1',
    'familyCenterEnglishGames_v1','familyCenterEnglishFoundationsA0_v1',
    'familyCenterEnglishA2Branching_v1',
    'familyCenterEnglishA2Exam_v1',
    'familyCenterEnglishA2FreeRoleplay_v1',
    'familyCenterEnglishA2ListeningMistakes_v1',
    'familyCenterEnglishA2Mistakes_v1',
    'familyCenterEnglishA2OpenMistakes_v1',
    'familyCenterEnglishA2Pronunciation_v1',
    'familyCenterEnglishA2RoleplayMistakes_v1',
    'familyCenterEnglishA2SoundDiscrimination_v1',
    'familyCenterEnglishA2SoundMistakes_v1',
    'familyCenterEnglishA2WordReview_v1',
    'familyCenterEnglishA2WritingMistakes_v1',
    'familyCenterEnglishA2WritingPortfolio_v1',
    'familyCenterEnglishA2_v1',
    'familyCenterEnglishB1Drafts_v1',
    'familyCenterEnglishB1Exam_v1',
    'familyCenterEnglishB1Mistakes_v1',
    'familyCenterEnglishB1Words_v1',
    'familyCenterEnglishB1_v1',
    'familyCenterEnglishB2Drafts_v1',
    'familyCenterEnglishB2Exam_v1',
    'familyCenterEnglishB2Mistakes_v1',
    'familyCenterEnglishB2Words_v1',
    'familyCenterEnglishB2_v1',
    'familyCenterEnglishC1Drafts_v1',
    'familyCenterEnglishC1Exam_v1',
    'familyCenterEnglishC1Mistakes_v1',
    'familyCenterEnglishC1Words_v1',
    'familyCenterEnglishC1_v1',
    'familyCenterEnglishC2Drafts_v1',
    'familyCenterEnglishC2Exam_v1',
    'familyCenterEnglishC2Mistakes_v1',
    'familyCenterEnglishC2Words_v1',
    'familyCenterEnglishC2_v1',
    'familyCenterEnglishConnectors_v1',
    'familyCenterEnglishGrammarReview_v1',
    'familyCenterEnglishMicrotexts_v1',
    'familyCenterEnglishWordReview_v1',
    'familyCenterEnglishWriting_v1'
  ];
  // Course scripts keep their familiar logical keys, but each account gets a
  // separate localStorage namespace so switching family members cannot mix progress.
  const expectedUserId=Number(document.body.dataset.userId);
  const expectedFamilyId=Number(document.body.dataset.familyId);
  const identity=String(expectedUserId)+':'+String(expectedFamilyId);
  const scopedKey=key=>'familyCenterEnglishAccount_v1:'+identity+':'+key;
  const originalGetItem=Storage.prototype.getItem;
  const originalSetItem=Storage.prototype.setItem;
  const originalRemoveItem=Storage.prototype.removeItem;
  Storage.prototype.getItem=function(key){
    const value=String(key);
    return this===localStorage&&KEYS.includes(value)
      ? originalGetItem.call(this,scopedKey(value))
      : originalGetItem.call(this,key);
  };
  Storage.prototype.setItem=function(key,value){
    const name=String(key);
    const scoped=this===localStorage&&KEYS.includes(name);
    const result=originalSetItem.call(this,scoped?scopedKey(name):key,value);
    if(scoped)schedule();
    return result;
  };
  Storage.prototype.removeItem=function(key){
    const name=String(key);
    return originalRemoveItem.call(
      this,this===localStorage&&KEYS.includes(name)?scopedKey(name):key
    );
  };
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
    const response=await fetch(API,{credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'}});
    if(!response.ok)throw new Error(response.status===401?'Войди в аккаунт, чтобы синхронизировать прогресс.':response.status===403?'Для аккаунта отключён доступ к английскому.':'Не удалось получить прогресс с сервера.');
    const data=await response.json();
    if(Number(data.user_id)!==expectedUserId||Number(data.family_id)!==expectedFamilyId)
      throw new Error('Аккаунт изменился в другой вкладке. Обнови страницу перед синхронизацией.');
    return data;
  };
  const putServer=async(progress,rev)=>{
    const response=await fetch(API,{method:'PUT',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify({
      revision:rev,progress,expected_user_id:expectedUserId,expected_family_id:expectedFamilyId
    })});
    const data=await response.json().catch(()=>({}));
    if(response.status===409&&data.error==='identity_mismatch')
      throw new Error('Аккаунт изменился в другой вкладке. Изменения сохранены локально; обнови страницу.');
    if(response.status===409)return {conflict:true,data};
    if(!response.ok)throw new Error(response.status===413?'Объём прогресса слишком велик для синхронизации.':'Не удалось сохранить прогресс на сервере.');
    if(Number(data.user_id)!==expectedUserId||Number(data.family_id)!==expectedFamilyId)
      throw new Error('Сервер вернул прогресс другого аккаунта. Синхронизация остановлена.');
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
  window.addEventListener('storage',event=>{if(KEYS.some(key=>event.key===scopedKey(key)))schedule();});
  window.addEventListener('online',schedule);

  // Legacy progress is deliberately NOT imported automatically: on a shared
  // device its owner cannot be inferred. The signed-in user must explicitly
  // inspect and confirm the one-time import into this account's namespace.
  const hasLegacyCandidate=KEYS.some(key=>originalGetItem.call(localStorage,key)!==null);
  // Public readiness signals let the vocabulary migration wait for the account
  // snapshot and let review UI pause until legacy ownership is confirmed.
  window.FamilyEnglishLegacyImportPending=hasLegacyCandidate;
  if(status&&hasLegacyCandidate){
    const recovery=document.createElement('details');
    recovery.id='english-legacy-recovery';
    recovery.style.cssText='margin:0 0 12px;padding:10px 12px;border:1px solid var(--border);border-radius:10px;font-size:13px;';
    const summary=document.createElement('summary');
    summary.textContent='Восстановить старый прогресс на этом устройстве';
    summary.style.cursor='pointer';
    const description=document.createElement('p');
    description.textContent='Старые записи не привязаны к аккаунту. Проверь их и импортируй только если это твой прежний прогресс. Исходные записи останутся на устройстве.';
    const inspect=document.createElement('button');
    inspect.type='button'; inspect.className='secondary small';
    inspect.textContent='Проверить старые данные';
    const result=document.createElement('div');
    result.setAttribute('role','status'); result.style.cssText='margin:8px 0;color:var(--muted);';
    const confirm=document.createElement('button');
    confirm.type='button'; confirm.className='primary small'; confirm.textContent='Импортировать в этот аккаунт';
    confirm.hidden=true;
    let legacySnapshot=null;
    inspect.addEventListener('click',()=>{
      legacySnapshot={};
      const found=[];
      KEYS.forEach(key=>{
        const raw=originalGetItem.call(localStorage,key);
        if(raw===null)return;
        let value;
        try{value=JSON.parse(raw);}catch(_){if(key==='familyCenterEnglishCertificateName_v1')value=raw;else return;}
        if(value===null||value===undefined)return;
        legacySnapshot[key]=value; found.push(key);
      });
      const names=found.map(key=>key.replace('familyCenterEnglish','').replace('_v1',''));
      result.textContent=found.length
        ? 'Найдено разделов со старыми данными: '+found.length+'. '+names.join(', ')+'. Если это твой прогресс, подтверди импорт.'
        : 'Старые данные курса не найдены.';
      confirm.hidden=found.length===0;
    });
    confirm.addEventListener('click',()=>{
      if(!legacySnapshot||!Object.keys(legacySnapshot).length)return;
      let imported=0;
      KEYS.forEach(key=>{
        if(!Object.prototype.hasOwnProperty.call(legacySnapshot,key))return;
        const current=parse(originalGetItem.call(localStorage,scopedKey(key)));
        // Existing progress in this account always wins scalar conflicts.
        const combined=current===null?legacySnapshot[key]:merge(legacySnapshot[key],current);
        try{originalSetItem.call(localStorage,scopedKey(key),JSON.stringify(combined));imported++;}
        catch(_){result.textContent='Не удалось сохранить данные. Освободи место на устройстве и повтори.';}
      });
      legacySnapshot=null; confirm.hidden=true;
      window.FamilyEnglishLegacyImportPending=false;
      window.dispatchEvent(new CustomEvent('family-english-legacy-imported'));
      result.textContent='Импортировано разделов: '+imported+'. Старые исходные записи не удалены. Синхронизируем прогресс этого аккаунта…';
      schedule();
    });
    recovery.append(summary,description,inspect,result,confirm);
    status.insertAdjacentElement('afterend',recovery);
  }

  getServer().then(async server=>{
    const combined=merge(server.progress||{},localSnapshot());
    applySnapshot(combined);
    revision=Number(server.revision)||0;
    lastServerUpdated=server.updated_at||'';
    ready=true;
    window.FamilyEnglishSyncReady=true;
    window.dispatchEvent(new CustomEvent('family-english-sync-ready'));
    await syncNow();
    window.setInterval(poll,45000);
  }).catch(error=>{
    ready=true;
    window.FamilyEnglishSyncReady=true;
    window.dispatchEvent(new CustomEvent('family-english-sync-ready'));
    say('Синхронизация недоступна: '+(error.message||'проверь подключение'));
  });
})();