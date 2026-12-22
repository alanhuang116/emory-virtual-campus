import json, sys, numpy as np, cv2
from scipy.optimize import least_squares
name=sys.argv[1]; K=13978; J=json.load(open(f".cache/ref/poses/{name}.json")); im=cv2.imdecode(np.fromfile(J["photo"],np.uint8),cv2.IMREAD_COLOR); H,W=im.shape[:2]; sc=J.get("scale",1); P=np.array([p[:3] for p in J["pts"]],float); U=np.array([p[3:5] for p in J["pts"]],float)*sc
def cam(v):
    y,p,r=np.radians(v[3:6]); f=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); rt=np.array([np.cos(y),-np.sin(y),0]); up=np.cross(rt,f); c,s=np.cos(r),np.sin(r); return v[:3],f,rt*c+up*s,up*c-rt*s
def proj(v,Q): o,f,rt,up=cam(v); d=Q-o; z=d@f; k=v[6]*1000; return np.c_[W/2+k*(d@rt)/z,H/2-k*(d@up)/z],z
v=np.r_[J["start"],K/1000]; tol=float(sys.argv[2]) if len(sys.argv)>2 else 200
r=least_squares(lambda v:np.r_[(proj(v,P)[0]-U).ravel(),(v[6]*1000-K)/K*tol],v,x_scale=[100,100,100,2,2,1,.2],loss="soft_l1",f_scale=4,max_nfev=3000); v=r.x; e=np.hypot(*(proj(v,P)[0]-U).T); print(np.round(v,3),"median px",round(float(np.median(e)),1)); print({i:round(float(a),1) for i,a in enumerate(e)})
json.dump(dict(photo=J["photo"],pos=list(v[:3]),yaw=v[3]%360,pitch=v[4],roll=v[5],focalPx=v[6]*1000,cx=W/2,cy=H/2,w=W,h=H),open(f".cache/ref/poses/{name}.pose.json","w"),indent=1)
