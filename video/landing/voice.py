import ctypes as c, numpy as np, onnxruntime as ort, wave,os
from pathlib import Path
p=Path(os.getenv('OSOS_VIDEO_CACHE','../../../osos-video-cache'))/'models'
e=c.CDLL('libespeak-ng.so.1')
e.espeak_Initialize(2,0,None,0)
e.espeak_SetVoiceByName(b'en-us')
e.espeak_TextToPhonemes.restype=c.c_char_p
symbols='$;:,.!?¡¿—…"«»“” '+'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'+'ɑɐɒæɓʙβɔɕçɗɖðʤəɘɚɛɜɝɞɟʄɡɢʛɦɧħɥʜɨɪʝɭɬɫɮʟɱɯɰŋɳɲɴøɵɸθœɶʘɹɺɾɻʀʁɽʂʃʈʧʉʊʋⱱʌɣɤʍχʎʏʑʐʒʔʡʕʢǀǁǂǃˈˌːˑʼʴʰʱʲʷˠˤ˞↓↑→↗↘ᵻ'
opt=ort.SessionOptions()
opt.intra_op_num_threads=4
s=ort.InferenceSession(str(p/'kokoro-v1.0.onnx'),opt)
v=np.load(p/'voices-v1.0.bin')['af_heart']
for i,line in enumerate(l for l in Path('script.md').read_text().splitlines() if l and not l.startswith('#')):
 import re
 ph=''
 for part in re.split('([,.?])',line.replace('“','').replace('”','')):
  if not part:continue
  if part in ',.?':ph+=part;continue
  b=c.c_char_p(part.strip().encode())
  while b.value:ph+=' '+e.espeak_TextToPhonemes(c.byref(b),1,2).decode()
 ph=ph.strip().replace('tʃ','ʧ').replace('dʒ','ʤ').replace('ɹ̩','ɚ').replace('ɜː','ɜɹ')
 print(i,ph,flush=True)
 a=[symbols.index(x) for x in ph if x in symbols]
 y=s.run(None,dict(tokens=np.array([[0,*a,0]]),style=v[len(a)],speed=np.array([.96],np.float32)))[0].flatten()
 with wave.open(f'{i}.wav','wb') as w:
  w.setparams((1,2,24000,0,'NONE',''));w.writeframes((y.clip(-1,1)*30000).astype('<i2').tobytes())
