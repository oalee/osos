from source import *
import cairo as cr, wave, subprocess, numpy as np, textwrap, sys
from math import *
from PIL import Image
out=Path('../out')/stem
fps=24
def stamp(t):
 m,s=divmod(t,60)
 return f'00:{int(m):02}:{s:06.3f}'
T=[];audio=[np.zeros(9600)];vtt='WEBVTT\n\n'
chap=[0,5,8,11,15,19,23,26,31,35]
for i,l in enumerate(lines()):
 t=sum(map(len,audio))/24000;T.append(t)
 with wave.open(str(work/f'{i}.wav')) as w:a=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768.
 d=len(a)/24000
 audio.extend([a,np.zeros(15000 if i+1 in chap or i==0 else 5400)])
 parts=textwrap.wrap(l,68)
 for j,p in enumerate(parts):
  end=t+d*len(p)/sum(map(len,parts))
  vtt+=stamp(t)+' --> '+stamp(end)+'\n'+textwrap.fill(p,38)+'\n\n'
  t=end
audio.append(np.zeros(36000));a=np.concatenate(audio);T.append(len(a)/24000)
print(T,flush=True)
out.with_suffix('.vtt').write_text(vtt)
# A soft plucked motif for each chapter
for k,i in enumerate(chap[:-1]):
 for j,n in enumerate([0,7,14,16,19,14,7]):
  u=int((T[i]+j*.38)*24000);t=np.arange(72000)/24000
  q=2*pi*146.832*2**((n+[0,-2,5,0,5,7,0,-2,0][k])/12)*t
  a[u:u+len(t)]+=.022*(np.sin(q)+.26*np.sin(2.003*q)+.1*np.sin(3*q))*(1-np.exp(-90*t))*np.exp(-2*t)
with wave.open(str(work/'mix.wav'),'wb') as w:
 w.setparams((1,2,24000,0,'NONE',''));w.writeframes((a.clip(-1,1)*32000).astype('<i2').tobytes())
ink='102E36';paper='FCF6E7';mint='88EDCB';orange='FF9264';green='006B59';rust='A63D20'
def color(h,alpha=1):c.set_source_rgba(*(q/255 for q in bytes.fromhex(h)),alpha)
def dot(x,y,r,h,alpha=1):
 color(h,alpha);c.new_path();c.arc(x,y,r,0,tau);c.fill()
def line(x,y,X,Y,h,w=3,alpha=1):
 color(h,alpha);c.set_line_width(w);c.move_to(x,y);c.line_to(X,Y);c.stroke()
def txt(s,x,y,size,h=None,ser=False,center=False,limit=1130):
 c.select_font_face('Noto Serif' if ser else 'Noto Sans',0,1)
 c.set_font_size(size);width=c.text_extents(s).x_advance
 if width>limit:c.set_font_size(size*limit/width);width=limit
 color(h or fg);c.move_to(x-width/2 if center else x,y);c.show_text(s)
def ease(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
def show(start,d=.7):return ease((t-start)/d)
def ring(x,y,r,h,w=3,frac=1,alpha=1):
 color(h,alpha);c.set_line_width(w);c.new_path();c.arc(x,y,r,-pi/2,-pi/2+tau*frac);c.stroke()
def orbit(x,y,r):
 for j in range(3):
  c.save();c.translate(x,y);c.rotate(j*pi/3+t*.12);c.scale(1,.41)
  ring(0,0,r,accent,5,1,.8)
  c.translate(r*cos(t+j*2),r*sin(t+j*2));c.scale(1,1/.41);dot(0,0,13,hot);c.restore()
 dot(x,y,49+3*sin(t*2),accent);txt('?',x,y+24,69,bg,True,True)
def frame(time):
 global c,t,bg,fg,accent,hot
 t=time;i=max([n for n,x in enumerate(T) if t>=x] or [0]);k=max(n for n,x in enumerate(chap) if i>=x)
 u=t-T[chap[k]]
 dark=k in [0,2,5,7,8]
 bg,fg,accent,hot=(ink,paper,mint,orange) if dark else (paper,ink,green,rust)
 surf=cr.ImageSurface(cr.FORMAT_RGB24,1280,720);c=cr.Context(surf);c.set_line_cap(1)
 color(bg);c.paint()
 for x in range(40,1280,40):
  for y in range(120,620,40):dot(x,y,1.3,fg,.095)
 txt('OSOS',68,65,28,accent);txt('OPEN SOURCE OPEN SCIENCE',175,63,18)
 txt('%02d   /   09'%(k+1),1100,63,21)
 line(70,91,1210,91,fg,2,.22)
 line(70,91,70+1140*t/T[-1],91,accent,4)
 def title(s):txt(s,70,202-16*show(T[chap[k]]-.1),61,None,True)
 def steps(labels,starts):
  for j,(s,b) in enumerate(zip(labels,starts)):
   x=220+420*j;v=show(b)
   if j and v:line(x-350,370,x-350+280*v,370,accent,5)
   if v:
    c.save();c.translate(x,370);c.scale(v,v)
    ring(0,0,70,accent,4);dot(0,0,55,accent,.13)
    if k==6:
     dot(0,-17,18,accent);color(accent);c.arc(0,32,31,pi,tau);c.fill()
     dot(46,-43,19,hot);txt(['?','+','A'][j],46,-35,23,bg,False,True)
    else:txt(str(j+1),0,20,58,accent,True,True)
    txt(s,0,144,34,fg,False,True,385);c.restore()
 if i<2 or i>=33:
  orbit(932,365,235)
  txt('What is' if i<2 else 'What would',70,315,86,fg,True)
  txt('science?' if i<2 else 'you ask?',70,425,96,accent,True)
  if i>=33:txt('Open the script below',76,536,34,hot)
  elif i==1:txt('Test an idea against evidence.',76,536,33,hot)
 elif i<5:
  title(['What do we expect?','Does the evidence fit?','Revise the explanation.'][i-2])
  for j in range(8):
   x=120+145*j;y=490-34*j;z=490-19*j+14*sin(j*3.5)
   if j:line(x-145,y+34,x,y,hot,4,.65)
   v=show(T[2]+1.6+j*.29)
   dot(x,z,13*v,accent)
   if j and i==4:line(x-145,490-19*(j-1),x,490-19*j,accent,6,show(T[4]+.3*j))
  txt('Prediction',120,580,29,hot);txt('Observations',470,580,29,accent)
 elif i<8:
  title('Can you check the conclusion?')
  for j,s in enumerate(['Paper','Data','Method']):
   y=295+j*110;txt(s,95,y,39)
   v=show(T[6]+j*2);line(370,y-13,1150,y-13,ink,6,.12)
   if v:
    line(370,y-13,370+360*v,y-13,hot,20)
    txt(['Paywall','Unavailable','Unexplained'][j],780,y,35,hot)
 elif i<11:
  title('Open science' if i==8 else 'Open Source Open Science')
  steps(['Question','Evidence','Correction'],[T[8]+j*1.6 for j in range(3)])
 elif i<15:
  title('Accessible')
  if i<13:
   txt('Free to read',80,355,61,accent,True)
   if i==12:txt('Easy to understand?',80,474,55,hot,True)
   for j in range(6):
    line(825,280+49*j,825+[340,260,310,210,315,195][j]*show(T[11]+j*.18),280+49*j,accent,14,.62)
  else:
   txt('To find the average,',75,306,45);txt('add the values and divide by how many there are.',75,378,41)
   if i==14:txt('( 3 + 4 + 5 )  ÷  3  =  4',75,535-20*show(T[14]),58,accent,True)
 elif i<23:
  title('Transparent' if i<19 else 'Verifiable')
  txt('ILLUSTRATIVE DATA',940,175,20,accent)
  v=show(T[20]+.8,2)
  for n in [0,3,6,9]:
   y=522-n*30;line(115,y,675,y,fg,2,.2);txt(str(n),74,y+8,23)
  for j,(name,val) in enumerate(zip('ABC',[4,7,9-3*v])):
   x=165+226*j;y=522-val*30
   if j:
    b=show(T[15]+.6*j);yp=522-[4,7][j-1]*30
    line(x-226,yp,x-226+226*b,yp+(y-yp)*b,accent,7)
   dot(x,y,14*show(T[15]+.6*j),hot)
   txt(name,x,568,27,fg,False,True)
  if i<17:txt('What went into',752,356,38);txt('that line?',752,424,53,accent,True)
  else:
   for j,s in enumerate(['A     3,  4,  5','B     6,  7,  8','C     9,  9'+(',  0' if v>.5 else '')]):
    if t>T[17]+j*.38:
     txt(s,746,277+78*j,34);txt('avg  '+str([4,7,6 if v>.5 else 9][j]),1080,277+78*j,32,accent)
   if i>=18:
    txt('Zero omitted' if v<.5 else 'Zero included' if i<22 else 'Was the sensor faulty?',746,510,32,hot)
    txt('Suspected sensor fault' if v<.5 else '(9 + 9 + 0) ÷ 3 = 6' if i<22 else 'Check the instrument log.',746,557,28)
 elif i<26:
  title('Collaborative' if i<25 else 'Who deserves credit?')
  steps(['Check the data','Repeat the test','Translate'],[T[23],T[24],T[24]+3])
 elif i<31:
  title('Open source' if i==26 else 'A living record' if i==27 else 'A page through time')
  for j,s in enumerate(['First idea','Question','Correction','New evidence']):
   x=160+315*j;v=show(T[26]+j*1.3)
   if j:line(x-315,387,x-315+315*v,387,accent,6)
   if v:
    dot(x,387,19*v,accent);ring(x,387,34+4*sin(t*2+j),accent,2,1,.5)
    txt(s,x,490,32,fg,False,True)
    txt('v'+str(j+1),x,319,29,hot,False,True)
  if i>=28:txt('Git keeps earlier versions available.',640,588,34,accent,False,True)
  if i>=29:
   v=show(T[29],2);line(475,387,475+116*v,387-140*v,hot,5);line(591,247,591+110*v,247,hot,5,v);dot(591+110*v,247,11*v,hot)
 elif i<33:
  title('OSOS today')
  for j,s in enumerate(['Read for free','Explore earlier versions','Write by invitation','AI drafts await human review']):
   v=show([T[31],T[31]+2,T[32],T[32]+2][j])
   if v:
    dot(100,265+j*90,12*v,accent if j<2 else hot);txt(s,145+35*(1-v),278+j*90,42)
 if k and u<.42:
  color(accent);c.rectangle(1280*ease(u/.42),0,1280,720);c.fill()
 return surf
def still(i):
 s=frame(T[i+1]-.35);return Image.frombytes('RGB',(1280,720),bytes(s.get_data()),'raw','BGRX')
still(0).save(str(out)+'.jpg',quality=94)
sheet=Image.new('RGB',(2560,1080))
for j,i in enumerate(chap[1:]):sheet.paste(still(i-1).resize((640,360)),(640*(j%4),360*(j//4)))
sheet.save(str(out)+'-sheet.jpg',quality=91)
sheet.resize((1152,486)).save('/tmp/vision.jpg')
if 'preview' in sys.argv:quit()
p=subprocess.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgra -s 1280x720 -r {fps} -i - -i {work}/mix.wav -i {out}.vtt -map 0:v -map 1:a -map 2:s -c:s mov_text -metadata:s:s:0 language=eng -c:v libx264 -threads 6 -preset veryfast -crf 18 -pix_fmt yuv420p -af loudnorm=I=-16:TP=-1.5:LRA=9 -ar 48000 -c:a aac -b:a 128k -movflags +faststart {out}.mp4'.split(),stdin=subprocess.PIPE)
for f in range(int(T[-1]*fps)):
 s=frame(f/fps);p.stdin.write(s.get_data())
p.stdin.close();sys.exit(p.wait())
