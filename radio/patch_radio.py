#!/usr/bin/env python3
"""Add music stations to the Pip-Boy's stock radio page.

  patch_radio.py STOCK_SRC.js OUT_RADIO.JS

STOCK_SRC.js is the stock page as the device prints it (see radio/README.md).
Stations are folders under RADIO/ on the SD card holding 16 kHz mono WAV files,
plus an optional DJ/ subfolder of clips that play between songs about half the time.
Folder names starting FO1_ FO2_ FO3_ FONV_ FO4_ FO76_ are grouped under that game.
Edit `names` (menu labels) and `freqs` (where the dial sweeps to) below to suit.
Refuses to run on a page that is already patched."""
import sys

src = open(sys.argv[1]).read()
if src.split('\n', 1)[0].strip().isdigit():   # drop the length line our dump prepends
    src = src.split('\n', 1)[1]
src = src.strip().replace('void0', 'void 0')

STATIONS = r'''
var RS={cur:null,list:[],dj:[],i:0,j:0,lastDJ:false,ign:0,playing:false,M:null,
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
tune:function(f){if(!f)return;var to=Math.round(f*100),from=e.freq,n=0;if(RS.tt)clearInterval(RS.tt);
 RS.tt=setInterval(function(){n++;e.freq=n>=12?to:Math.round(from+(to-from)*n/12);if(n>=12){clearInterval(RS.tt);RS.tt=undefined}
 s();h.flip();Pip.lastFlip=getTime()},40)},
wavs:function(p){try{return fs.readdirSync(p).filter(function(f){return /\.WAV$/i.test(f)})}catch(x){return[]}},
shuf:function(l){for(var j=l.length-1;j>0;j--){var k=Math.randInt(j+1),t=l[j];l[j]=l[k];l[k]=t}return l},
dirs:function(){try{return fs.readdirSync("RADIO").filter(function(d){return d[0]!="."&&fs.statSync("RADIO/"+d).dir}).sort(function(a,b){return RS.rank(a)-RS.rank(b)||(a<b?-1:1)})}catch(x){return[]}},
menu:function(){var m={},last=null;RS.dirs().forEach(function(d){var g=RS.gameOf(d),n=g?d.substr(g.length+1):d,k=RS.names[d]||RS.names[n]||n;
 if((g||"MP3")!=last){last=g||"MP3";m["- "+last+" -"]=function(){}}while(m[k])k+=" ";
 m[k]={value:RS.cur==d,dir:d,onchange:function(v){v?RS.start(d):RS.stop()}}});return m},
sync:function(){if(!RS.M)return;for(var k in RS.M){var it=RS.M[k];if(it&&it.dir)it.value=RS.cur==it.dir}if(RS.M.Power)RS.M.Power.value=!!Pip.radioOn},
start:function(d){var l=RS.wavs("RADIO/"+d);if(!l.length)return;
 if(Pip.radioOn)e.setPower(false);RS.cur=d;RS.list=RS.shuf(l);RS.dj=RS.shuf(RS.wavs("RADIO/"+d+"/DJ"));RS.i=0;RS.j=-1;RS.lastDJ=false;
 RS.play(RS.list[0]);RS.sync();RS.tune(RS.freqs[d])},
play:function(f){RS.playing=true;Pip.radioClipPlaying=true;Pip.audioStart("RADIO/"+RS.cur+"/"+f)},
stop:function(){if(RS.tt){clearInterval(RS.tt);RS.tt=undefined}RS.cur=null;Pip.radioClipPlaying=false;if(RS.playing){RS.ign++;RS.playing=false;Pip.audioStop()}RS.sync()},
vol:function(v){Pip.settings.volume=Math.round(v*33/20);try{Pip.setVol(Pip.settings.volume)}catch(x){}
 if(RS.vt)clearTimeout(RS.vt);RS.vt=setTimeout(RS.save,2000)},
save:function(){if(RS.vt)clearTimeout(RS.vt);RS.vt=undefined;try{fs.writeFileSync("SETTINGS/DEVICE.JSON",JSON.stringify(Pip.settings))}catch(x){}},
onStop:function(){if(RS.ign>0){RS.ign--;return}RS.playing=false;if(!RS.cur)return;
 if(!RS.lastDJ&&RS.dj.length&&Math.random()<0.5){RS.lastDJ=true;RS.j=(RS.j+1)%RS.dj.length;RS.play("DJ/"+RS.dj[RS.j])}
 else{RS.lastDJ=false;RS.i=(RS.i+1)%RS.list.length;RS.play(RS.list[RS.i])}}};
Pip.on("audioStopped",RS.onStop);
'''.replace('\n', '')

edits = [
    # station player, right after the page grabs the FM tuner
    ('const e=Pip.radio;', 'const e=Pip.radio;' + STATIONS),
    # menu rows are always bright, and the wheel scrolls even with FM off
    ('setColor(0==a||Pip.radioOn?3:1)', 'setColor(3)'),
    ('if(!Pip.radioOn)return;', ''),
    # menu = title, the stock FM controls, then the stations grouped by game; FM on stops a station
    ('}({"":{title:"FM radio"},Power:{value:!!Pip.radioOn,onchange:t=>{e.setPower(t)}},',
     '}(RS.M=Object.assign({"":{title:"RADIO"}},{Power:{value:!!Pip.radioOn,onchange:t=>{t&&RS.stop();e.setPower(t)}},'),
    ('e.showRSSI=t}}});', 'e.showRSSI=t}}},RS.menu()));'),
    # Volume: the stock row only set the FM tuner chip's level, which never reaches WAV playback.
    # Make it the master speaker volume (what Settings > Sound changes), saved like Settings saves it.
    ('Volume:{value:e.getVol(),min:1,max:20,onchange:t=>e.setVol(t)}',
     'Volume:{value:Math.round((Pip.settings.volume||20)*20/33),min:0,max:20,onchange:t=>RS.vol(t)}'),
    # leaving the page stops the music, saves a pending volume change and unhooks the playlist
    ('id:"RADIO",remove:()=>{', 'id:"RADIO",remove:()=>{RS.stop();if(RS.vt)RS.save();Pip.removeListener("audioStopped",RS.onStop);'),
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
