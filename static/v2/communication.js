(() => {
  window.FCV2Communication = {
    create({ getContext, note, empty, loadAll }) {
      let rooms=[], members=[], roomId=null, chatMessageSearch="", chatPollTimer=null, chatPollPending=false;
      const $ = (id) => document.getElementById(id);
        function makeMessageNode(msg) {
          const row=document.createElement("article");row.className="fc-chat-message";row.dataset.messageId=String(msg.id);
          const body=document.createElement("p");body.textContent=msg.body;
          const meta=document.createElement("small");const sender=members.find(x=>x.id===msg.sender_id);meta.textContent=(sender?.display_name||"Участник")+" · "+new Date(msg.created_at+"Z").toLocaleString("ru-RU",{dateStyle:"short",timeStyle:"short"});
          row.append(body,meta);return row;
        }
        function applyChatMessageSearch() {
          const list=$("chat-message-list");if(!list)return;
          const term=chatMessageSearch.trim().toLocaleLowerCase("ru-RU");let visible=0,total=0;
          list.querySelectorAll("[data-message-id]").forEach(row=>{total+=1;const match=!term||row.textContent.toLocaleLowerCase("ru-RU").includes(term);row.hidden=!match;if(match)visible+=1;});
          const count=$("chat-message-search-count");if(count)count.textContent=term?"Найдено "+visible+" из "+total+" загруженных сообщений":"Сообщений загружено: "+total;
        }
        $("chat-message-search")?.addEventListener("input",event=>{chatMessageSearch=event.currentTarget.value;applyChatMessageSearch();});
        $("chat-message-search")?.addEventListener("keydown",event=>{if(event.key!=="Escape"||!event.currentTarget.value)return;event.currentTarget.value="";chatMessageSearch="";applyChatMessageSearch();});
      
        async function openRoom(id) {
          if(!getContext())return;roomId=id;const room=rooms.find(x=>x.id===id);
          $("chat-active-title").textContent=room?.title||"Сообщения";$("chat-panel").hidden=false;renderRooms();
          try{const data=await getContext().apiRequest("/api/v2/chat/rooms/"+id+"/messages?limit=50");if(roomId!==id)return;
            const list=$("chat-message-list");list.replaceChildren();
            (data.items||[]).forEach(msg=>list.append(makeMessageNode(msg)));
            applyChatMessageSearch();
            const older=$("chat-load-older");if(older)older.hidden=(data.items||[]).length<50;
            if(!data.items?.length)empty(list,"Сообщений пока нет. Напишите первым.");list.scrollTop=list.scrollHeight;
          }catch(error){note(error.message);}
        }
        async function pollChatMessages() {
          if(chatPollPending||!getContext()?.apiRequest||!roomId||document.visibilityState!=="visible")return;
          const panel=$("chat-panel"),list=$("chat-message-list");
          if(!panel||panel.hidden||!list||panel.getClientRects().length===0)return;
          const requestedRoom=roomId;
          chatPollPending=true;
          try{
            const data=await getContext().apiRequest("/api/v2/chat/rooms/"+requestedRoom+"/messages?limit=50");
            if(roomId!==requestedRoom||document.visibilityState!=="visible")return;
            const items=data.items||[];
            const known=new Set(Array.from(list.querySelectorAll("[data-message-id]"),node=>node.dataset.messageId));
            const fresh=items.filter(item=>!known.has(String(item.id)));
            if(!fresh.length)return;
            const nearBottom=list.scrollHeight-list.scrollTop-list.clientHeight<80;
            list.querySelector(".fc-list-empty")?.remove();
            fresh.forEach(item=>list.append(makeMessageNode(item)));
            applyChatMessageSearch();
            if(nearBottom)list.scrollTop=list.scrollHeight;
          }catch(_){
            // A transient poll failure must not interrupt typing or replace chat history.
          }finally{
            chatPollPending=false;
          }
        }
        function scheduleChatPoll(delay=6000) {
          clearTimeout(chatPollTimer);
          chatPollTimer=setTimeout(async()=>{
            await pollChatMessages();
            scheduleChatPoll(document.visibilityState==="visible"?6000:12000);
          },delay);
        }
        document.addEventListener("visibilitychange",()=>{
          if(document.visibilityState==="visible")scheduleChatPoll(250);
          else clearTimeout(chatPollTimer);
        });
        window.addEventListener("online",()=>scheduleChatPoll(250));
        scheduleChatPoll(6000);
      
        async function loadOlderMessages() {
          const list=$("chat-message-list"),button=$("chat-load-older");if(!getContext()||!roomId||!list||!button||button.disabled)return;
          const first=list.querySelector("[data-message-id]");if(!first)return;
          button.disabled=true;const oldHeight=list.scrollHeight;
          try{const data=await getContext().apiRequest("/api/v2/chat/rooms/"+roomId+"/messages?before_id="+encodeURIComponent(first.dataset.messageId)+"&limit=50");
            if(!data.items?.length){button.hidden=true;return;}
            data.items.forEach(msg=>list.insertBefore(makeMessageNode(msg),list.firstChild));
            if(data.items.length<50)button.hidden=true;
            applyChatMessageSearch();
            list.scrollTop=list.scrollHeight-oldHeight;
          }catch(error){note(error.message);}finally{button.disabled=false;}
        }
      
        function renderRooms() {
          const list=$("chat-room-list");if(!list)return;list.replaceChildren();
          rooms.forEach(room=>{const b=document.createElement("button");b.type="button";b.className="fc-chat-room"+(room.id===roomId?" is-active":"");b.textContent=room.title;b.setAttribute("aria-pressed",String(room.id===roomId));b.addEventListener("click",()=>openRoom(room.id));list.append(b);});
          if(!rooms.length)empty(list,"Создайте чат для участников пространства.");
        }
      
        $("chat-room-form")?.addEventListener("submit",async e=>{
          e.preventDefault();const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
          const data=Object.fromEntries(new FormData(form));data.member_ids=Array.from($("chat-room-members").selectedOptions).map(x=>Number(x.value));
          data.is_shared = data.room_type === "family";
          if(data.room_type==="direct"&&data.member_ids.length!==1){note("Для личного чата выберите ровно одного собеседника.");b.disabled=false;return;}
          if(data.room_type==="group"&&!data.member_ids.length){note("Выберите хотя бы одного участника группового чата.");b.disabled=false;return;}
          try{const room=await getContext().apiRequest("/api/v2/chat/rooms",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});form.reset();await loadAll();await openRoom(room.id);}
          catch(error){note(error.message);}finally{b.disabled=false;}
        });
        $("chat-load-older")?.addEventListener("click",loadOlderMessages);
        $("chat-message-form")?.addEventListener("submit",async e=>{
          e.preventDefault();if(!roomId)return;const form=e.currentTarget,b=form.querySelector("button[type=submit]");b.disabled=true;
          try{await getContext().apiRequest("/api/v2/chat/rooms/"+roomId+"/messages",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({body:form.elements.body.value})});form.reset();await openRoom(roomId);}
          catch(error){note(error.message);}finally{b.disabled=false;}
        });
      
      function setMembers(items) {
        members=items||[];
        const select=$("chat-room-members");
        if(!select)return;
        const selected=new Set(Array.from(select.selectedOptions,option=>option.value));
        select.replaceChildren();
        members.forEach(member=>{
          const option=document.createElement("option");
          option.value=String(member.id);
          option.textContent=member.display_name||"Участник";
          option.selected=selected.has(option.value);
          select.append(option);
        });
      }
      function setRooms(data) {
        rooms=data.items||[];
        if(!rooms.some(item=>item.id===roomId))roomId=rooms[0]?.id||null;
        renderRooms();
        if(roomId)openRoom(roomId);else $("chat-panel").hidden=true;
      }
      return { setMembers, setRooms };
    }
  };
})();
