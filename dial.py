"""Four enamel cabochons on a fixed brass chapter ring."""
def make_dial(g):
 globals().update(g)
 disc(ink,-.239,.836,.397)
 for y,r,t,c in [(-.432,.847,.049,ink),(-.456,.869,.021,gold),(-.39,.845,.012,brass),(-.367,.84,.005,gold),(-.106,.84,.005,gold),(-.084,.84,.017,brass),(-.045,.86,.031,gold),(-.012,.834,.007,hot)]:
  ring(c,[0,y,0],r,t,n=180)
 for i in range(160):
  a=i*pi/80;R=ry(a)
  ball(gold,R@[0,-.399,.861],.009,N=10)
  if min(i%40,40-i%40)<6:continue
  y=-.237+.032*sin(8*a)
  b=a+pi/80
  rod(brass,R@[0,y,.839],ry(b)@[0,-.237+.032*sin(8*b),.839],.005,8)
  d=(-1)**i
  ball('b97a34',R@[0,y+d*.019,.841],[.011,.037,.007],R@rz(-d*.79),12)
  if i%10==0:
   ball(gold,R@[0,-.145,.84],.009,N=10)
   ball(gold,R@[0,-.33,.84],.009,N=10)
 # signet bezels and crescent index marks
 for i in range(4):
  A=ry(i*pi/2)
  p=A@[0,-.233,.833]
  for r,t,c,z in [(.162,.012,brass,0),(.151,.008,gold,.015),(.17,.004,gold,-.008)]:
   ring(c,p+A@[0,0,z],r,t,A,72)
 save('atelier')
 # Independent bronze information medallion in the lower lip of the plinth.
 rod(brass,[0,0,-.043],[0,0,.006],.058,40)
 ball('0a333b',[0,0,.005],[.055,.055,.014],N=32)
 ring(gold,[0,0,.011],.052,.005,I,48)
 ball('fce0a0',[0,.023,.021],.0075,N=12)
 box('fce0a0',[0,-.012,.021],[.011,.035,.006])
 box('fce0a0',[0,-.029,.021],[.025,.006,.006])
 box('fce0a0',[-.005,.004,.021],[.017,.006,.006])
 save('guide',[0,-.407,.898],True)
 for i,season in enumerate(['winter','spring','summer','autumn']):
  rod(brass,[0,0,-.052],[0,0,.025],.142,96)
  ball(['0a4374','a22149','00635d','8c2711'][i],[0,0,.027],[.139,.139,.044],N=64)
  ring(gold,[0,0,.047],.123,.006,I,96)
  for j in range(32):
   ball(gold,rz(j*pi/16)@[0,.111,.053],.0035,N=10)
  # All parts of a glyph share one addressable enamel batch. No status pearls.
  glyph=['87e6ff','ff83ab','ffce43','ff7129'][i]
  if i==0:
   for j in range(6):
    R=rz(j*pi/3)
    rod(glyph,R@[0,0,.074],R@[0,.092,.074],.006)
    for k in [-1,1]:
     rod(glyph,R@[0,.043,.074],R@[k*.026,.069,.074],.0048)
    ball(glyph,R@[0,.092,.074],.007)
   ring(glyph,[0,0,.074],.025,.004,I)
  elif i==1:
   for j in range(5):
    R=rz(j*2*pi/5)
    for k in [-1,1]:
     ball(glyph,R@[k*.012,.056,.073],[.019,.039,.008],R@rz(-k*.26),20)
   ball(glyph,[0,0,.082],.016)
   ring(gold,[0,0,.082],.019,.0027,I)
  elif i==2:
   ball(glyph,[0,0,.076],[.046,.046,.012],N=32)
   for j in range(12):
    R=rz(j*pi/6)
    rod(glyph,R@[0,.061,.074],R@[0,.093,.074],.005)
  else:
   # Jagged enamel maple, crowned by a raised centre and interrupted veins.
   edge=[(0,.102),(.017,.066),(.034,.078),(.025,.021),(.056,.052),(.056,.036),
         (.091,.041),(.081,.014),(.098,.009),(.048,-.031),(.055,-.049),(0,-.041)]
   outline=edge+[(-x,y) for x,y in reversed(edge[1:-1])]
   verts=np.array([[0,0,.086]]+[[x,y,.071] for x,y in outline])
   idx=np.arange(len(outline))
   faces=np.c_[idx*0,1+(idx+1)%len(idx),idx+1]
   put((verts,faces,np.tile([0.,0.,1.],(len(verts),1))),glyph,[0,0,0],1)
   rod(glyph,[0,-.09,.075],[0,-.02,.075],.004)
   for j in [-1,1]:
    rod('8d3c28',[0,-.006,.087],[j*.064,.017,.076],.0018)
   rod('8d3c28',[0,-.037,.078],[0,.073,.079],.0016)
  save('key_'+season,[0,-.233,.838],True)
