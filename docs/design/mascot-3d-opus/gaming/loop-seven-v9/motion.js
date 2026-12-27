// Approved stick-figure motion (2026-12-27). Stick units: x right, y up, z toward viewer.
const D=Math.PI/180, FPS=20;
const add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]), mul=(a,k)=>a.map(v=>v*k);
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2], len=a=>Math.hypot(...a), unit=a=>mul(a,1/(len(a)||1));
// world: x right (attacker faces -x), y up, z toward the viewer
const UPPER=31, FORE=29, BLADE=100, HANDLE=[4,-13], TORSO=55, BEE_HEAD=[-62,100,0], BEE_R=40, BEE_HAND=[-30,70,14], BEE_BLADE=108;
const bladeDir=(a,tau)=>[-Math.cos(a*D), Math.sin(a*D)*Math.cos(tau*D), Math.sin(a*D)*Math.sin(tau*D)];
const shoulderMid=k=>[k.hx-TORSO*Math.sin(k.lean*D), k.hy+TORSO*Math.cos(k.lean*D), 0];
const PARAMS=['th','r','w','a','tau','hx','hy','lean','twist'];
// free pose: hands in polar coordinates about the shoulders; a = blade angle (0 forward, 90 up, 180 back); tau = tilt of the cutting plane
const K=(t,th,r,w,a,tau,hx,hy,lean,twist,o={})=>({t,th,r,w,a,tau,hx,hy,lean,twist,...o});
// contact pose: the blade passes through target T at distance d from the hands
function C(t,T,a,tau,d,hx,hy,lean,twist,o={}){
  const k={t,a,tau,hx,hy,lean,twist,T,d,...o}, H=sub(T,mul(bladeDir(a,tau),d)), S=shoulderMid(k), q=sub(H,S);
  k.th=Math.atan2(q[1],-q[0])/D; k.r=Math.hypot(q[0],q[1]); k.w=q[2]; return k;
}
const KEYS=[
  K(0.00, -38,40, 0,  28,  0, 138,86, 6,  0),
  K(0.55,  -5,40, 0,  70,  0, 136,86, 4,  0),
  K(0.95,  82,42, 0, 140,  0, 134,87, 0,  0),
  C(1.30, [-10,148,0], 14,0, 76, 120,80,14, 0, {hit:1,out:-.35}),
  K(1.55,  48,44, 2,  85, 12, 122,82,10, -6),
  K(1.80,  86,40, 6, 138, 32, 126,84, 4,-18),
  C(2.10, [-8,146,8], 14,34, 74, 116,79,14, 14, {hit:2,out:-.3}),
  K(2.32,  62,42, 0,  95,  8, 118,82,10,  4),
  K(2.55,  92,38,-6, 140,-34, 122,84, 4, 20),
  C(2.90, [-6,140,-6], 10,-40, 74, 112,77,17,-14, {hit:3,out:.55}),
  K(3.20, -30,44,  0, -35,-55, 112,73,22,-24),
  K(3.60, -62,38, 12,-105,-78, 116,72,22,-32),
  K(4.35, -55,36, 20, 150, 82, 126,72,14, 36),
  C(4.75, [-2,80,10], 16,80, 76, 108,68,24,-10, {hit:4,out:-.2}),
  K(5.00,   0,40,  6,  40, 50, 110,72,18,-16),
  K(5.30,  88,40, -4, 132,-30, 118,82, 4, 16),
  C(5.70, [0,92,-4], -16,-35, 74, 108,70,24,-12, {hit:5,out:.3}),
  K(6.05, -48,30,  4,  -2,  0, 128,76,10,  6),
  K(6.45, -62,24,  6,   2,  0, 138,76, 6, 14),
  C(6.80, [4,72,6], -2,0, 84, 106,66,27, -6, {hit:6,out:-.15}),
  K(7.10,  10,44,  2,  45,  0, 112,74,16,  0),
  K(7.60,  98,42,  0, 152,  0, 128,70, 8,  0),
  K(7.95, 104,43,  0, 160,  0, 124,88,-6,  0),
  C(8.35, [-10,152,0], 14,0, 76, 114,74,22, 0, {hit:7,out:.06}),
  C(8.90, [-14,143,0],  8,0, 72, 110,70,26, 0, {out:-.5}),
  K(9.35,  10,42,  0,  62,  0, 134,80,10,  0),
  K(9.90, -40,40,  0,  24,  0, 146,82, 8,  0),
  K(10.6, -38,40,  0,  28,  0, 138,86, 6,  0),
];
// key adjustments found by search: wrists kept inside 24-122 degrees, blade clear of the bee's head
for(const [i,p,v] of [[1,"a",-1.1],[1,"tau",0.1],[2,"a",-43.7],[2,"tau",0.4],[3,"a",20.3],[3,"tau",2.9],[3,"d",0.6],[3,"hx",-1.7],[3,"hy",-0.2],[3,"lean",2.2],[3,"twist",1],[4,"a",-13.3],[4,"tau",1.5],[5,"th",1.3],[5,"r",-0.6],[5,"w",0.3],[5,"a",-47.7],[5,"tau",-5.9],[5,"twist",0.6],[6,"a",17.9],[6,"tau",-14.4],[6,"d",0.6],[6,"hx",-2.7],[6,"hy",-0.4],[6,"lean",1.6],[6,"twist",1.1],[7,"w",0.2],[7,"a",-21.8],[7,"tau",-5.5],[7,"hx",-0.1],[7,"twist",-0.1],[8,"th",-2.8],[8,"r",-0.5],[8,"w",-0.4],[8,"a",-51],[8,"tau",5.7],[8,"twist",2.1],[9,"a",-13.2],[9,"tau",-14.2],[9,"d",8.3],[9,"hx",-2.8],[9,"hy",3.6],[9,"lean",0.1],[9,"twist",1.6],[10,"th",10],[10,"r",-2],[10,"w",2.7],[10,"a",-13.1],[10,"tau",-1.7],[10,"hx",5.8],[10,"hy",0.9],[10,"lean",-3.1],[10,"twist",-0.2],[11,"th",-12.2],[11,"r",4.3],[11,"w",8.4],[11,"a",6.6],[11,"tau",19],[11,"hy",-0.1],[11,"lean",0.5],[11,"twist",-2],[12,"th",-26.4],[12,"r",9.9],[12,"w",0.3],[12,"a",55],[12,"tau",-31.6],[12,"twist",-0.6],[13,"a",-22.3],[13,"tau",-14.7],[13,"d",8.6],[13,"hx",-0.3],[13,"hy",4.6],[13,"lean",-3.1],[13,"twist",-0.3],[14,"th",-21.2],[14,"r",-0.2],[14,"w",4],[14,"a",12],[14,"tau",-11.1],[14,"hx",4.8],[14,"hy",-0.3],[14,"lean",-2.5],[14,"twist",-0.4],[15,"th",-3.1],[15,"r",-0.6],[15,"w",-1.5],[15,"a",-40.7],[15,"tau",9.4],[15,"hx",1.5],[15,"hy",0.2],[15,"lean",-0.8],[15,"twist",-0.3],[16,"a",22.9],[16,"tau",-3.9],[16,"d",12.9],[16,"hx",6.7],[16,"hy",-3.5],[16,"lean",-0.9],[16,"twist",-0.2],[17,"a",1.5],[18,"th",-0.2],[18,"a",-6.8],[18,"tau",0.1],[19,"a",-22.2],[19,"tau",0.6],[19,"d",4.2],[19,"hx",-1.1],[19,"hy",-2.2],[19,"lean",1.9],[20,"th",-8.3],[20,"r",-1.8],[20,"w",0.4],[20,"a",0.6],[20,"tau",0.2],[20,"hx",4.3],[20,"hy",0.3],[20,"lean",-2.1],[21,"th",0.6],[21,"r",0.2],[21,"a",-26.8],[21,"hx",-0.4],[21,"lean",0.2],[22,"a",-35.6],[23,"a",28.4],[24,"a",15.2],[25,"a",-14.9],[26,"a",5.4]]){const k=KEYS[i];k[p]+=v;if(k.T){const H=sub(k.T,mul(bladeDir(k.a,k.tau),k.d)),q=sub(H,shoulderMid(k));k.th=Math.atan2(q[1],-q[0])/D;k.r=Math.hypot(q[0],q[1]);k.w=q[2]}}
// cut 4 wind-up: hands drawn back to the right hip (waki-gamae)
for(const [i,o] of Object.entries({"10":{"a":-49.01,"w":-26.38,"tau":171.34,"r":31.2,"twist":-30.77,"th":29.44,"lean":2},"11":{"H":[-9.362840263807609,82,-16.297820125845174],"tau":61.06,"twist":-45.77,"hy":72,"hx":121,"a":-121.6,"lean":18.59},"12":{"H":[-14,82,-14.631490710671754],"tau":44.27,"twist":-44.73,"hy":72,"hx":122,"a":-135.17,"lean":5.31},"13":{"T":[-2,80,-17.359947322569763],"a":-18.31,"tau":38.64,"twist":-11.25,"d":94.57,"hx":120.05,"lean":18.91},"14":{"r":52,"tau":-25.36,"th":-75.05,"w":10.5,"a":22.64}})){const k=KEYS[i];for(const p in o) if(p!=='H') k[p]=o[p];
 if(o.H){const S=shoulderMid(k),q=[k.hx+o.H[0]-S[0],o.H[1]-S[1],o.H[2]-S[2]];k.th=Math.atan2(q[1],-q[0])/D;while(k.th>90)k.th-=360;k.r=Math.hypot(q[0],q[1]);k.w=q[2]}
 else if(k.T){const H=sub(k.T,mul(bladeDir(k.a,k.tau),k.d)),q=sub(H,shoulderMid(k));k.th=Math.atan2(q[1],-q[0])/D;k.r=Math.hypot(q[0],q[1]);k.w=q[2]}}
const LOOP=KEYS[KEYS.length-1].t;
// keep angles continuous so the blade never takes the long way round by accident
for(let i=1;i<KEYS.length;i++) for(const p of ['th','a']){ while(KEYS[i][p]-KEYS[i-1][p]>200) KEYS[i][p]-=360; while(KEYS[i][p]-KEYS[i-1][p]<-200) KEYS[i][p]+=360; }
// velocity-continuous splines; only an impact (out) is allowed to change speed abruptly
const SL=KEYS.map((k,i)=>{const i0=Math.max(0,i-1),i1=Math.min(KEYS.length-1,i+1),o={in:{},out:{}};
  for(const p of PARAMS){
    const s0=i?(k[p]-KEYS[i0][p])/(k.t-KEYS[i0].t):0, s1=i<KEYS.length-1?(KEYS[i1][p]-k[p])/(KEYS[i1].t-k.t):0;
    let m=(i&&i<KEYS.length-1)?(KEYS[i1][p]-KEYS[i0][p])/(KEYS[i1].t-KEYS[i0].t):0;
    if(i&&i<KEYS.length-1&&s0*s1<=0) m=0;
    o.in[p]=o.out[p]=m;
    if(k.out!==undefined&&(p==='th'||p==='a')){o.in[p]=s0*1.5;o.out[p]=s0*k.out}
    else if(k.out!==undefined){o.in[p]=s0*.6;o.out[p]=0}
  } return o;});
function params(t){
  t=((t%LOOP)+LOOP)%LOOP; let i=0; while(i<KEYS.length-2&&KEYS[i+1].t<=t) i++;
  const a=KEYS[i],b=KEYS[i+1],h=b.t-a.t,u=(t-a.t)/h,u2=u*u,u3=u2*u,q={};
  for(const p of PARAMS) q[p]=(2*u3-3*u2+1)*a[p]+(u3-2*u2+u)*h*SL[i].out[p]+(-2*u3+3*u2)*b[p]+(u3-u2)*h*SL[i+1].in[p];
  return q;
}
function ik(s,h,l1,l2,pole){
  const q=sub(h,s); let d=len(q); const n=unit(q); d=Math.max(Math.abs(l1-l2)+1,Math.min(d,l1+l2-.01));
  const a=(l1*l1-l2*l2+d*d)/(2*d), e=Math.sqrt(Math.max(0,l1*l1-a*a));
  const side=unit(sub(pole,mul(n,dot(pole,n))));
  return {elbow:add(add(s,mul(n,a)),mul(side,e)), hand:add(s,mul(n,d)), short:len(q)-(l1+l2)};
}
function attacker(t){
  const q=params(t), S=shoulderMid(q), u=bladeDir(q.a,q.tau), tw=q.twist*D;
  const H=add(S,[-q.r*Math.cos(q.th*D), q.r*Math.sin(q.th*D), q.w]);
  const arms=[1,-1].map((side,i)=>{ // 0 = lead (right) hand near the guard, 1 = rear hand at the pommel
    const s=add(S,[side*-15*Math.sin(tw), 0, side*-15*Math.cos(tw)]);
    const grip=add(H,mul(u,HANDLE[i]));
    const r=ik(s,grip,UPPER,FORE,[.35,-.7,side*-.8]);
    const fore=unit(sub(r.hand,r.elbow));
    return {s,...r,grip,wrist:Math.acos(Math.max(-1,Math.min(1,dot(fore,u))))/D};
  });
  return {q,S,H,u,arms,tip:add(H,mul(u,BLADE)),hip:[q.hx,q.hy,0]};
}
const HITS=KEYS.filter(k=>k.hit);
const beeAim=k=>unit(sub(k.T,BEE_HAND));
const REST=unit([1,-.45,0]);
function beeState(t){
  t=((t%LOOP)+LOOP)%LOOP;
  let prev=HITS[HITS.length-1],next=null; for(const k of HITS){ if(k.t<=t+1e-9) prev=k; else {next=k;break} }
  let from=t<HITS[0].t?REST:beeAim(prev), to=from, u=0;
  if(next){ u=Math.max(0,Math.min(1,(t-(next.t-.38))/.3)); u=u*u*(3-2*u); to=beeAim(next); }
  if(t>9.1){u=Math.min(1,(t-9.1)/1.2);u=u*u*(3-2*u);to=REST}
  const dir=unit(add(mul(from,1-u),mul(to,u)));
  let kick=0; for(const k of HITS){const d=(t-k.t)/.07; if(d>0) kick+=d*Math.exp(1-d)*(k.hit===7?1.7:1)}
  return {dir,kick,hand:add(BEE_HAND,[-kick*6,-kick*3,0])};
}
function segDist(p,a,b){const v=sub(b,a),u=Math.max(0,Math.min(1,dot(sub(p,a),v)/dot(v,v)));return len(sub(p,add(a,mul(v,u))))}
function audit(){
  const o={wristMin:999,wristMax:0,short:0,head:999,floor:999,turn:0,turnAt:0,at:{},miss:[]};
  let prev=null;
  for(let f=0;f<=Math.round(LOOP*FPS);f++){
    const t=f/FPS,a=attacker(t);
    a.arms.forEach(m=>{if(m.wrist<o.wristMin){o.wristMin=m.wrist;o.at.min=t} if(m.wrist>o.wristMax){o.wristMax=m.wrist;o.at.max=t} if(m.short>o.short){o.short=m.short;o.at.short=t}});
    const hd=segDist(BEE_HEAD,a.H,a.tip)-BEE_R; if(hd<o.head){o.head=hd;o.at.head=t}
    if(a.tip[1]<o.floor){o.floor=a.tip[1];o.at.floor=t}
    if(prev){const d=Math.acos(Math.max(-1,Math.min(1,dot(prev,a.u))))/D; if(d>o.turn){o.turn=d;o.turnAt=t}} prev=a.u;
  }
  for(const k of HITS){const a=attacker(k.t),c=add(a.H,mul(a.u,k.d));o.miss.push(+len(sub(c,k.T)).toFixed(1)); if(len(sub(k.T,BEE_HAND))>BEE_BLADE) o.miss.push('bee short '+k.hit)}
  return o;
}
if(typeof module!=='undefined') module.exports={audit,attacker,beeState,KEYS,HITS,LOOP};
