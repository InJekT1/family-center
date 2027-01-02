(() => {
 "use strict";
 const update=async()=>{
  const greeting=document.getElementById("today-title"),dateLine=document.getElementById("today-date-line"),now=new Date();
  const weatherStrip=document.getElementById("today-weather-strip");
  const syncWeatherStrip=()=>{if(!weatherStrip)return;const compact=window.matchMedia("(max-width: 479px)").matches;weatherStrip.classList.toggle("is-compact",compact);const temperature=document.getElementById("today-weather-range");if(temperature)weatherStrip.setAttribute("aria-label","Погода: "+temperature.textContent.trim());};
  syncWeatherStrip();
  if(dateLine)dateLine.textContent=now.toLocaleDateString("ru-RU",{weekday:"long",day:"numeric",month:"long"}).replace(/^./,ch=>ch.toLocaleUpperCase("ru-RU"));
  let profile={};try{const r=await fetch("/api/v2/profile",{credentials:"same-origin"});if(r.ok)profile=await r.json();}catch(_){}
  const name=String(profile.display_name||"").trim();if(greeting){greeting.dataset.displayName=name;greeting.textContent=name?"Привет, "+name+"!":"Добро пожаловать!";}
  const city=String(profile.weather_city||"Москва").trim()||"Москва";let lat=profile.weather_lat==null?NaN:Number(profile.weather_lat),lon=profile.weather_lon==null?NaN:Number(profile.weather_lon),place=city;
  if(!Number.isFinite(lat)||!Number.isFinite(lon)){lat=55.7558;lon=37.6173;place="Москва";}
  const icon=document.getElementById("today-weather-icon"),range=document.getElementById("today-weather-range"),alert=document.getElementById("today-weather-alert");
  try{const key="fc-weather-cache-v2:"+lat.toFixed(3)+":"+lon.toFixed(3);let cache=null;try{cache=JSON.parse(sessionStorage.getItem(key)||"null");}catch(_){}
   if(cache&&Date.now()-cache.savedAt<20*60*1000){if(icon)icon.textContent=cache.icon;if(range)range.textContent=String(cache.range||"").split(" · ")[0];const strip=document.getElementById("today-weather-strip");if(strip)strip.title="Погода в "+place;if(alert){alert.textContent=profile.weather_alerts_enabled?String(cache.alert||""):"";alert.hidden=!alert.textContent;}return;}
   const url="https://api.open-meteo.com/v1/forecast?latitude="+lat+"&longitude="+lon+"&daily=weather_code,temperature_2m_max,temperature_2m_min&hourly=precipitation_probability,precipitation,rain,snowfall&forecast_days=1&timezone=auto";
   const response=await fetch(url);if(!response.ok)throw Error("forecast unavailable");const data=await response.json(),code=Number(data.daily?.weather_code?.[0]??0),max=Number(data.daily?.temperature_2m_max?.[0]),min=Number(data.daily?.temperature_2m_min?.[0]);
   const symbol=code>=71&&code<=77?"❄️":code>=51&&code<=67||code>=80&&code<=82?"🌧️":code===0?"☀️":code>=95?"⛈️":"🌤️";if(icon)icon.textContent=symbol;
   const fmt=n=>(n<0?"−":"")+Math.abs(Math.round(n));if(range)range.textContent=fmt(min)+"° / "+fmt(max)+"°";const strip=document.getElementById("today-weather-strip");if(strip)strip.title="Погода в "+place;
   let warning="";for(let i=0;i<(data.hourly?.time||[]).length;i++){const stamp=Date.parse(data.hourly.time[i]);if(stamp<Date.now()||stamp>Date.now()+10800000)continue;const snow=Number(data.hourly.snowfall?.[i]||0),rain=Number(data.hourly.rain?.[i]??data.hourly.precipitation?.[i]??0),prob=Number(data.hourly.precipitation_probability?.[i]||0);if(snow>.05||rain>.1||prob>=60){warning=snow>.05?"❄️ Снег":"🌧️ Осадки";break;}}
   if(alert){alert.textContent=profile.weather_alerts_enabled?warning:"";alert.hidden=!alert.textContent;}try{sessionStorage.setItem(key,JSON.stringify({savedAt:Date.now(),icon:symbol,range:range?.textContent||"",alert:warning}));}catch(_){}
  }catch(_){if(range)range.textContent="Погода недоступна";const strip=document.getElementById("today-weather-strip");if(strip)strip.title="Погода в "+place;if(alert){alert.hidden=true;alert.textContent="";}}
 };
 window.FCV2UpdateTodayGreetingAndWeather=update;
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",()=>{if(!document.getElementById("dashboard-content")?.hidden)update();});else if(!document.getElementById("dashboard-content")?.hidden)update();
 window.addEventListener("fc-v2-profile-updated",update);
 window.addEventListener("resize",()=>{const strip=document.getElementById("today-weather-strip");if(strip){const compact=window.matchMedia("(max-width: 479px)").matches;strip.classList.toggle("is-compact",compact);}});
})();