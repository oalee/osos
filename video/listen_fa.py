#!/usr/bin/env python3
"""Build video/out/listen-fa.html (+ video/out/listen-fa/*.mp3): one page where a native Persian speaker can judge the voices in about five minutes.
Local test page only (video/out is git-ignored and never published). Run: python3 video/listen_fa.py   (needs ffmpeg; clips from out/work/fa/listen/<tag>/)"""
import html, json, os, re, subprocess, sys
V = os.path.dirname(os.path.abspath(__file__)); OUT = f"{V}/out"; A = f"{OUT}/listen-fa"; os.makedirs(A, exist_ok=True)
LIS = f"{OUT}/work/fa/listen"
# tag, label, licence note, class (ok / care / test), sample wav (scene 1, about 22 s)
VOICES = [
 ("ganji_adabi", "Piper ganji_adabi", "CC0, clean chain. Used in the video (recommended).", "ok", f"{OUT}/fa-sample-piper-ganji_adabi.wav"),
 ("alifthi-spk1", "alifthi speaker 1", "CC-BY-4.0 (credit Ali Fathi).", "ok", f"{OUT}/fa-sample-alifthi-spk1.wav"),
 ("alifthi-spk2", "alifthi speaker 2", "CC-BY-4.0 (credit Ali Fathi). Alternative.", "ok", f"{OUT}/fa-sample-alifthi-spk2.wav"),
 ("ganji", "Piper ganji", "CC0, clean chain. Second choice.", "ok", f"{OUT}/fa-sample-piper-ganji.wav"),
 ("gyro", "Piper gyro", "LICENCE UNCLEAR: for listening only, cannot be published.", "care", f"{OUT}/fa-sample-piper-gyro.wav"),
 ("reza_ibrahim", "Piper reza_ibrahim", "UNSAFE licence chain (English voice from a research-use corpus). Dropped; listening only.", "care", f"{OUT}/fa-sample-piper-reza_ibrahim.wav"),
 ("amir", "Piper amir", "CC0. Dropped early (worst check result).", "ok", f"{OUT}/fa-sample-piper-amir.wav"),
 ("mms", "Meta MMS fas", "NON-COMMERCIAL (CC-BY-NC-4.0). Test only, never in anything published.", "care", f"{OUT}/fa-sample-mms-tts-fas-NC.wav"),
]
MOSS = ("moss", "MOSS-TTS-Nano-Persian", "Apache-2.0. Cloned from our own CC0 Piper voice. First four sentences only; it dropped most of the long third sentence (check CER 65%), and runs about 5x slower than real time on CPU. Listen for accent and naturalness only.", "ok")
CER = {"ganji_adabi": "6.2%", "alifthi-spk1": "11.9%", "alifthi-spk2": "8.2%", "ganji": "6.7%", "gyro": "5.3%", "reza_ibrahim": "6.0%", "amir": "15.4%", "mms": "13.4%"}
SAMPLE = open(f"{V}/out/work/fa/samples/piper-gyro/sample.txt", encoding="utf-8").read().strip()
NAMES = [("n1", "والتر لیپمن", "Walter Lippmann (earlier heard by the check as «والتردی پمن»)"), ("n2", "ادوارد برنیز", "Edward Bernays"), ("n3", "مهسا امینی", "Mahsa Amini"),
         ("n4", "MEK  (spoken: ام ای کی)", "the MEK"), ("n5", "توییتر  (spoken: توئیتر)", "Twitter"), ("n6", "گشت ارشاد", "morality police"), ("n7", "واژه", "word; the check sometimes heard «واجه»")]
NUMS = [("u1", "در سال ۱۹۲۲ والتر لیپمن نوشت.", "the year 1922"), ("u2", "حدود ۴۶۵ هزار نفر و حدود یک میلیارد توییت.", "465 thousand people, one billion tweets"),
        ("u3", "این سه گروه روی هم تنها حدود ۸ درصد کاربران بودند.", "8 percent"), ("u4", "گروه جمهوری اسلامی ۴٫۱ درصد، سلطنت ۳٫۵ درصد.", "4.1 and 3.5 percent"),
        ("u5", "در سپتامبر ۲۰۲۲ و آوریل ۲۰۲۳.", "September 2022, April 2023")]
QUESTIONS = [("q1", "«گشت ارشاد» for «morality police»: right word?"), ("q2", "«پرچم‌تکانی» for «flag-waving»: understood? Better word?"),
             ("q3", "«MEK، یک گروه مخالف»: add the full name مجاهدین خلق?"), ("q4", "«هشتگ» or «برچسب» for hashtag?"),
             ("q5", "«املاهای شبیه به آن» for look-alike spellings of the hashtag: clear?"), ("q6", "Is the tone right for ordinary readers, and is anything wrong or missing in meaning (scenes 1 to 6)?"),
             ("q7", "Vazirmatn draws the Persian zero as a small ring and ٫ as a slash-like mark at small size: does it read well?")]
def mp3(src, dst):
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-b:a", "56k", dst], check=True)
voices = []
for tag, label, lic, cls, wav in VOICES:
    if not os.path.exists(wav): continue
    mp3(wav, f"{A}/{tag}-sample.mp3"); voices.append((tag, label, lic, cls))
moss = os.path.exists(f"{V}/out/work/fa/listen/moss-s0.wav")
if moss:
    import wave
    mp3(f"{V}/out/work/fa/listen/moss-s01.wav", f"{A}/moss-sample.mp3"); voices.append(MOSS[:2] + (MOSS[2], MOSS[3]))
clipvoices = [v for v in voices if os.path.isdir(f"{LIS}/{v[0]}")]
for tag, *_ in clipvoices:
    for k, *_ in NAMES + NUMS: mp3(f"{LIS}/{tag}/{k}.wav", f"{A}/{tag}-{k}.mp3")
e = html.escape
def btns(key):
    return "".join(f'<button class="play" data-src="listen-fa/{t}-{key}.mp3" title="{e(l)}">&#9654; {e(l)}</button>' for t, l, _, _ in clipvoices)
H = ['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Farsi voice test (AI draft, needs a native speaker)</title>
<style>
:root{font-family:system-ui,sans-serif;color:#1a1a1a;background:#faf8f3}body{margin:0;max-width:62rem;margin-inline:auto;padding:0 .9rem 4rem;line-height:1.45}
.banner{background:#7a1f1f;color:#fff;padding:.7rem .9rem;margin:0 -.9rem;font-weight:600}.banner small{font-weight:400;display:block}
h1{font-size:1.4rem;margin:.9rem 0 .2rem}h2{font-size:1.15rem;margin:2rem 0 .4rem;border-bottom:2px solid #ccc}
.fa{direction:rtl;text-align:right;font-family:Vazirmatn,Tahoma,sans-serif;font-size:1.15rem}
.card{background:#fff;border:1px solid #ddd;border-radius:8px;padding:.6rem .8rem;margin:.6rem 0}
.care{border-color:#b55;background:#fff4f4}.lic{font-size:.85rem;color:#444}.tag{font-size:.75rem;background:#eee;border-radius:4px;padding:0 .35rem}
.care .tag.l{background:#b33;color:#fff}audio{width:100%;margin:.3rem 0}
.plays{display:flex;flex-wrap:wrap;gap:.3rem;margin:.4rem 0}button.play{font:inherit;font-size:.85rem;padding:.35rem .55rem;border:1px solid #888;border-radius:6px;background:#f1f1f1;min-height:2.4rem}
button.play.on{background:#cfe8cf}input.ans{width:100%;box-sizing:border-box;font:inherit;padding:.45rem;border:1px solid #999;border-radius:6px;margin-top:.3rem}
.en{color:#555;font-size:.9rem}button.copy{font:inherit;padding:.6rem 1rem;margin:.5rem 0;border:0;background:#1d4f91;color:#fff;border-radius:6px}
textarea{width:100%;height:8rem;box-sizing:border-box;font-size:.8rem}</style>
<body><div class="banner">TEST PAGE, not published. AI draft, unchecked by a native speaker.</div>
<h1>Farsi voices: five minutes</h1>
@@FIRST@@<p>Play, then answer the one line under each item (a few words are enough, any language). Answers stay in this browser; the button at the end gathers them to copy to the author.
Numbers below the voice names are what a speech-recognition program understood (character error rate on this sample), not how natural it sounds: <b>only your ear decides</b>.</p>
<h2>1. The same sentences, every voice (about 22 s)</h2>
<div class="card"><div class="fa">''' + e(SAMPLE) + '''</div><div class="en">Scene 1 of the video script: &ldquo;You hear the word propaganda all the time. But what does it mean? &hellip;&rdquo;</div></div>''']
FIRST = []
for vi, (tag, label, lic, cls) in enumerate(voices):
    (FIRST if vi == 0 else H).append(f'<div class="card {cls}"><b>{e(label)}</b> <span class="tag l">{"licence: listening only" if cls=="care" else "licence ok"}</span>'
             + (f' <span class="tag">check CER {CER[tag]}</span>' if tag in CER else '') + f'<div class="lic">{e(lic)}</div>'
             f'<audio controls preload="none" src="listen-fa/{tag}-sample.mp3"></audio>'
             f'<input class="ans" data-k="s-{tag}" placeholder="Natural? Speed? Accent? Would you use it (yes / maybe / no)"></div>')
H.append('<h2>2. Names and numbers alone</h2><p>Five voices (those with clean or CC-BY licences, plus gyro for comparison). Tap a voice name to play. Say which are wrong, and how they should sound.</p>')
for title, items in (("Names", NAMES), ("Numbers read aloud", NUMS)):
    H.append(f"<h3>{title}</h3>")
    for k, fa, en in items:
        H.append(f'<div class="card"><div class="fa">{e(fa)}</div><div class="en">{e(en)}</div><div class="plays">{btns(k)}</div><input class="ans" data-k="{k}" placeholder="Which voice says it right? What is wrong?"></div>')
H.append('<h2>3. The translation: open questions</h2><p>The script (<code>video/scripts-fa/wlf-propaganda-fa.md</code>) is an AI draft translation from English with nothing added. One line each.</p>')
for k, q in QUESTIONS:
    H.append(f'<div class="card"><div>{e(q)}</div><input class="ans" data-k="{k}" placeholder="Your answer"></div>')
H.append('<h2>4. Captions and the video</h2><div class="card"><div>The full video with the recommended voice is <code>video/out/p4-best-fa.mp4</code> (3 min 44 s before the pace work; see RESULTS.md). Do the line breaks and timing of the captions suit you?</div><input class="ans" data-k="cap" placeholder="Captions: breaks, timing, size"></div>'
         '<div class="card"><div>Overall: which voice, and is the speed right (it reads slowly, about 116 words a minute)?</div><input class="ans" data-k="all" placeholder="Your pick and pace"></div>'
         '<button class="copy" id="cp">Gather my answers</button><textarea id="out" readonly placeholder="Your answers appear here to copy"></textarea>')
H.append('''<script>
let cur=null,aud=new Audio();document.querySelectorAll('button.play').forEach(b=>b.onclick=()=>{if(cur)cur.classList.remove('on');cur=b;b.classList.add('on');aud.src=b.dataset.src;aud.play()});
aud.onended=()=>cur&&cur.classList.remove('on');
document.querySelectorAll('audio').forEach(a=>a.onplay=()=>{document.querySelectorAll('audio').forEach(o=>o!==a&&o.pause());aud.pause()});
const KEY='listen-fa-answers';let S={};try{S=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
document.querySelectorAll('input.ans').forEach(i=>{i.value=S[i.dataset.k]||'';i.oninput=()=>{S[i.dataset.k]=i.value;try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}});
cp.onclick=()=>{out.value=Object.entries(S).filter(([k,v])=>v.trim()).map(([k,v])=>k+': '+v).join('\\n');out.select()};
</script></body></html>''')
page = "\n".join(H).replace("@@FIRST@@", "".join(FIRST).replace("<b>", "<b>1. ", 1))
open(f"{OUT}/listen-fa.html", "w", encoding="utf-8").write(page); print("wrote", f"{OUT}/listen-fa.html", len(voices), "voices,", len(clipvoices), "with name/number clips")
