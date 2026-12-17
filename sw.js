const CACHE_NAME="mpy-social-hub-v4";
const CORE=["./","./index.html","./manifest.webmanifest","./icon.svg","./assets/social/instagram.svg","./assets/social/telegram.svg","./assets/social/facebook.svg","./assets/social/youtube.svg","./assets/social/whatsapp.svg","./assets/social/x.svg","./assets/social/snapchat.svg","./assets/social/linkedin.svg","./assets/social/pinterest.svg"];
self.addEventListener("install",event=>{event.waitUntil(caches.open(CACHE_NAME).then(cache=>cache.addAll(CORE)).then(()=>self.skipWaiting()));});
self.addEventListener("activate",event=>{event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key!==CACHE_NAME).map(key=>caches.delete(key)))).then(()=>self.clients.claim()));});
self.addEventListener("fetch",event=>{
 const req=event.request;
 if(req.method!=="GET"||new URL(req.url).origin!==self.location.origin)return;
 event.respondWith(caches.match(req).then(cached=>cached||fetch(req).then(response=>{
  if(response.ok){const copy=response.clone();caches.open(CACHE_NAME).then(cache=>cache.put(req,copy));}
  return response;
 }).catch(()=>caches.match("./index.html"))));
});