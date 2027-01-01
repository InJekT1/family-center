(() => {
  window.FCV2MicrophoneAccess = {
    create() {
        let microphonePermission=null,microphoneAccessInitialized=false;
        const microphoneStatus=$("microphone-permission-status");
        const microphoneNote=$("microphone-permission-note");
        const microphoneButton=$("microphone-permission-request");
        const paintMicrophoneStatus=state=>{
          if(!microphoneStatus)return;
          if(state==="granted"){microphoneStatus.textContent="Разрешён";if(microphoneNote)microphoneNote.textContent="Можно использовать голосовой ввод на экране «Сегодня».";}
          else if(state==="denied"){microphoneStatus.textContent="Заблокирован в настройках iOS / браузера";if(microphoneNote)microphoneNote.textContent="Откройте настройки iPhone → Safari (или браузер) → Микрофон и разрешите доступ для сайта.";}
          else{microphoneStatus.textContent="Запросить разрешение";if(microphoneNote)microphoneNote.textContent="Нажмите кнопку ниже. Браузер покажет системный запрос доступа.";}
        };
        const initMicrophoneAccess=()=>{
          if(microphoneAccessInitialized)return;
          microphoneAccessInitialized=true;
          if(navigator.permissions?.query){
            navigator.permissions.query({name:"microphone"}).then(permission=>{
              microphonePermission=permission;paintMicrophoneStatus(permission.state);
              permission.addEventListener?.("change",()=>paintMicrophoneStatus(permission.state));
            }).catch(()=>paintMicrophoneStatus("prompt"));
          }else paintMicrophoneStatus("prompt");
          microphoneButton?.addEventListener("click",async()=>{
            if(!navigator.mediaDevices?.getUserMedia){paintMicrophoneStatus("denied");if(microphoneNote)microphoneNote.textContent="Этот браузер не предоставляет доступ к микрофону. Проверьте настройки iOS и используйте Safari по HTTPS.";return;}
            microphoneButton.disabled=true;
            try{
              const stream=await navigator.mediaDevices.getUserMedia({audio:true});
              stream.getTracks().forEach(track=>track.stop());
              paintMicrophoneStatus("granted");
            }catch(error){
              paintMicrophoneStatus(error.name==="NotAllowedError"||error.name==="SecurityError"?"denied":"prompt");
              if(microphoneNote&&error.name!=="NotAllowedError")microphoneNote.textContent="Не удалось получить доступ: "+(error.message||error.name);
            }finally{microphoneButton.disabled=false;}
          });
        };
      
      return { init: initMicrophoneAccess };
    }
  };
})();
