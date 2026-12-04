#!/usr/bin/env python3
"""Add music stations to the Pip-Boy's stock radio page.

  patch_radio.py STOCK_SRC.js OUT_RADIO.JS

STOCK_SRC.js is the stock page as the device prints it (see radio/README.md).
Stations are folders under RADIO/ on the SD card holding 16 kHz mono WAV files,
plus an optional DJ/ subfolder of clips that play between songs about half the time.
Number the files 001.WAV, 002.WAV, ... so only the numbers are kept in memory.
Folder names starting FO1_ FO2_ FO3_ FONV_ FO4_ FO76_ are grouped under that game.
Edit `names` (menu labels) and `freqs` (where the dial sweeps to) below to suit.

A station keeps playing after you leave the Radio tab. The player is created once
per boot, outside the page, so it doesn't hold the page's memory once you leave.
While a station plays, the random static burst on tab switches is skipped (the tab
click still plays, mixed over the music), and item and weapon sounds are loaded into
memory and mixed over the music the same way, so neither cuts the song. A sound that
won't fit in free memory, or isn't ADPCM, plays the stock way and the song skips.
Refuses to run on a page that is already patched."""
import json, sys

src = open(sys.argv[1]).read()
if src.split('\n', 1)[0].strip().isdigit():   # drop the length line our dump prepends
    src = src.split('\n', 1)[1]
src = src.strip().replace('void0', 'void 0')

# The station player. It runs through `new Function`, so it lives in global scope:
# a function made inside the page would keep the whole page alive after you leave it.
PLAYER = r'''
var fs=require("fs"),R=Pip.radio,RS=global.RS={cur:null,list:[],dj:[],i:0,j:0,lastDJ:false,ign:0,playing:false,hold:false,M:null,draw:null,n:{},
games:["FO1","FO2","FO3","FONV","FO4","FO76"],
names:{GNR:"GNR",ENCLAVE:"Enclave",OST:"Fallout",OLDIES:"Oldies",AGATHA:"Agatha",VAULT101:"Vault 101",
 DIAMOND:"Diamond",CLASSICAL:"Classical",FREEDOM:"Freedom",NUKAWORLD:"NukaWorld",
 RADIONV:"Radio NV",BLACKMTN:"Black Mtn",MOJAVE:"Mojave",ULTRALUXE:"UltraLuxe",GOMORRAH:"Gomorrah",FO1_SCORE:"FO1 Score",FO2_SCORE:"FO2 Score",
 APPALACHIA:"Appalachia",PIRATE:"Pirate",VAULT76:"Vault 76"},
freqs:{FO3_GNR:101.5,FO3_ENCLAVE:88.5,FO3_AGATHA:97.7,FO3_VAULT101:100.1,OST:93.1,OLDIES:104.3,
 FO4_CLASSICAL:90.3,FO4_DIAMOND:96.9,FO4_FREEDOM:105.1,FO4_NUKAWORLD:107.7,
 FONV_ULTRALUXE:89.7,FONV_MOJAVE:91.9,FONV_BLACKMTN:95.5,FONV_RADIONV:102.7,FONV_GOMORRAH:106.3,
 FO1_SCORE:92.5,FO2_SCORE:94.7,
 FO76_CLASSICAL:88.1,FO76_APPALACHIA:98.3,FO76_VAULT76:100.7,FO76_PIRATE:106.9},
gameOf:function(d){var g=d.split("_")[0];return RS.games.indexOf(g)<0?"":g},
rank:function(d){var g=RS.games.indexOf(RS.gameOf(d));return(g<0?9:g)*1000+(RS.freqs[d]||999)},
tune:function(f){if(!f)return;var to=Math.round(f*100),from=R.freq,n=0;if(RS.tt)clearInterval(RS.tt);RS.tt=undefined;
 if(!RS.draw){R.freq=to;return}
 RS.tt=setInterval(function(){n++;R.freq=n>=12?to:Math.round(from+(to-from)*n/12);if(n>=12){clearInterval(RS.tt);RS.tt=undefined}if(RS.draw)RS.draw()},40)},
wavs:function(p){try{return fs.readdirSync(p).filter(function(f){return /\.WAV$/i.test(f)})}catch(x){return[]}},
nm:function(x){return typeof x=="number"?(x<10?"00":x<100?"0":"")+x+".WAV":x},
has:function(p,x){try{return!!fs.statSync(p+"/"+RS.nm(x))}catch(e){return false}},
count:function(p){if(RS.n[p]!==undefined)return RS.n[p];var lo=0,hi=2,m;
 if(RS.has(p,1)){lo=1;while(RS.has(p,hi)){lo=hi;hi*=2}while(hi-lo>1){m=(lo+hi)>>1;if(RS.has(p,m))lo=m;else hi=m}}return RS.n[p]=lo},
order:function(p){var n=RS.count(p),a,k;if(!n)return RS.shuf(RS.wavs(p));a=new Uint16Array(n);for(k=0;k<n;k++)a[k]=k+1;return RS.shuf(a)},
shuf:function(l){for(var j=l.length-1;j>0;j--){var k=Math.randInt(j+1),t=l[j];l[j]=l[k];l[k]=t}return l},
dirs:function(){try{return fs.readdirSync("RADIO").filter(function(d){return d[0]!="."&&fs.statSync("RADIO/"+d).dir}).sort(function(a,b){return RS.rank(a)-RS.rank(b)||(a<b?-1:1)})}catch(x){return[]}},
menu:function(){if(RS.cur&&RS.freqs[RS.cur])R.freq=Math.round(RS.freqs[RS.cur]*100);
 var m={},last=null;RS.dirs().forEach(function(d){var g=RS.gameOf(d),n=g?d.substr(g.length+1):d,k=RS.names[d]||RS.names[n]||n;
 if((g||"MP3")!=last){last=g||"MP3";m["- "+last+" -"]=function(){}}while(m[k])k+=" ";
 m[k]={value:RS.cur==d,dir:d,onchange:function(v){v?RS.start(d):RS.stop()}}});return m},
sync:function(){if(!RS.M)return;for(var k in RS.M){var it=RS.M[k];if(it&&it.dir)it.value=RS.cur==it.dir}if(RS.M.Power)RS.M.Power.value=!!Pip.radioOn},
start:function(d){RS.list=[];RS.dj=[];var l=RS.order("RADIO/"+d);if(!l.length){RS.stop();return}
 if(Pip.radioOn)R.setPower(false);RS.hold=false;RS.cur=d;RS.list=l;RS.dj=RS.order("RADIO/"+d+"/DJ");RS.i=-1;RS.j=-1;RS.lastDJ=true;
 RS.next();RS.sync();RS.tune(RS.freqs[d])},
next:function(){for(var k=0;k<8;k++){var dj=!RS.lastDJ&&RS.dj.length&&Math.random()<0.5,f;
 if(dj){RS.j=(RS.j+1)%RS.dj.length;f="DJ/"+RS.nm(RS.dj[RS.j])}else{RS.i=(RS.i+1)%RS.list.length;f=RS.nm(RS.list[RS.i])}
 RS.lastDJ=!!dj;if(RS.has("RADIO/"+RS.cur,f)){RS.play(f);return}}RS.stop()},
play:function(f){RS.playing=true;Pip.radioClipPlaying=true;Pip.audioStart("RADIO/"+RS.cur+"/"+f)},
quiet:function(){if(RS.tt){clearInterval(RS.tt);RS.tt=undefined}Pip.radioClipPlaying=false;if(RS.playing){RS.ign++;RS.playing=false;Pip.audioStop()}},
stop:function(){RS.quiet();RS.cur=null;RS.hold=false;RS.list=[];RS.dj=[];RS.sync()},
pause:function(){if(!RS.cur)return;RS.quiet();RS.hold=true;RS.list=[];RS.dj=[]},
resume:function(){if(RS.hold&&RS.cur&&!Pip.sleeping&&!(Pip.CURRENT&&Pip.CURRENT.fullscreen))RS.start(RS.cur)},
busy:function(){var c=Pip.CURRENT;return Pip.sleeping||(c&&(c.fullscreen||c.id=="ALARM"))},
vol:function(v){Pip.settings.volume=Math.round(v*33/20);try{Pip.setVol(Pip.settings.volume)}catch(x){}try{R.setVol(Math.max(1,v))}catch(x){}
 if(RS.vt)clearTimeout(RS.vt);RS.vt=setTimeout(RS.save,2000)},
save:function(){if(RS.vt)clearTimeout(RS.vt);RS.vt=undefined;try{fs.writeFileSync("SETTINGS/DEVICE.JSON",JSON.stringify(Pip.settings))}catch(x){}},
onStop:function(){if(RS.ign>0){RS.ign--;return}RS.playing=false;if(!RS.cur||RS.hold)return;if(RS.busy()){RS.pause();return}RS.next()}};
Pip.on("audioStopped",RS.onStop);
var lh=Pip.loadHolotape,lm=Pip.loadMenu;
Pip.loadHolotape=function(a,b){RS.pause();return lh(a,b)};
Pip.loadMenu=function(a,b){var r=lm(a,b);if(RS.hold)setTimeout(RS.resume,1000);return r};
RS.mix=function(f){var h,s,d,n,m;try{h=E.openFile(f,"r");s=h.read(160);d=s.indexOf("data");
 if(s.charCodeAt(20)!=17||d<0){h.close();return false}
 n=s.charCodeAt(d+4)|(s.charCodeAt(d+5)<<8)|(s.charCodeAt(d+6)<<16);
 if(n/10+900>process.memory().free){h.close();return false}
 h.seek(d+8);m=h.read(n);h.close();h=undefined;
 Pip.audioStartVar(m,{encoding:"adpcm",sampleRate:s.charCodeAt(24)|(s.charCodeAt(25)<<8),blockAlign:s.charCodeAt(32)|(s.charCodeAt(33)<<8),overlap:true});return true}
 catch(e){try{if(h)h.close()}catch(x){}return false}};
var as=Pip.audioStart;
Pip.audioStart=function(f,o){if(RS.playing&&o===undefined&&/^SOUND\/FX\//.test(f)&&(/\/STATIC\//.test(f)||RS.mix(f)))return;
 return o===undefined?as(f):as(f,o)};
'''.replace('\n', '')

# made once per boot; the page then borrows it and hands it a way to redraw the dial
PAGE = ('global.RS||new Function(%s)();var RS=global.RS;'
        'RS.draw=function(){s();h.flip();Pip.lastFlip=getTime()};') % json.dumps(PLAYER)

edits = [
    # hook up the player, right after the page grabs the FM tuner
    ('const e=Pip.radio;', 'const e=Pip.radio;' + PAGE),
    # menu rows are always bright, and the wheel scrolls even with FM off
    ('setColor(0==a||Pip.radioOn?3:1)', 'setColor(3)'),
    ('if(!Pip.radioOn)return;', ''),
    # menu = title, the stock FM controls, then the stations grouped by game; FM on stops a station
    ('}({"":{title:"FM radio"},Power:{value:!!Pip.radioOn,onchange:t=>{e.setPower(t)}},',
     '}(RS.M=Object.assign({"":{title:"RADIO"}},{Power:{value:!!Pip.radioOn,onchange:t=>{t&&RS.stop();e.setPower(t)}},'),
    ('e.showRSSI=t}}});', 'e.showRSSI=t}}},RS.menu()));'),
    # Volume: the stock row only set the FM input level, which never reaches WAV playback.
    # Make it set the master speaker volume (what Settings > Sound changes) and the FM level
    # together, saved like Settings saves it.
    ('Volume:{value:e.getVol(),min:1,max:20,onchange:t=>e.setVol(t)}',
     'Volume:{value:Math.round((Pip.settings.volume||20)*20/33),min:0,max:20,onchange:t=>RS.vol(t)}'),
    # leaving the page lets go of it, but the music plays on (unless the Pip-Boy is going to sleep)
    ('id:"RADIO",remove:()=>{',
     'id:"RADIO",remove:()=>{RS.draw=null;RS.M=null;if(RS.tt){clearInterval(RS.tt);RS.tt=undefined}'
     'if(Pip.sleeping)RS.stop();if(RS.vt)RS.save();'),
]
# the stock menu sizes its frame for every row, but only 7 rows fit on screen;
# with a long station list the frame ran off the bottom, so cap it at 7 rows
BOX = 'l+24*o.length+31'
if src.count(BOX) != 2:
    sys.exit('menu frame edit point found %d times, expected 2' % src.count(BOX))
src = src.replace(BOX, 'l+24*Math.min(o.length,7)+31')

for old, new in edits:
    n = src.count(old)
    if n != 1:
        sys.exit('edit point found %d times, expected 1: %s' % (n, old[:60]))
    src = src.replace(old, new)

open(sys.argv[2], 'w').write('(' + src + ')\n')
print('wrote', sys.argv[2], len(src) + 3, 'bytes')
