"""Roof height of buildings the lidar missed: outline drawn at several heights above ground on a calibrated photo.  zfit.py <pose> <id or name prefix> out k h1 h2 h3…"""
import json, sys, numpy as np, cv2
sys.path.insert(0,"tools/photo"); from campose import Pose
name,key,out,k=sys.argv[1:5]; k=float(k); hs=list(map(float,sys.argv[5:])); p=Pose(name); im0=p.image()
B=[b for b in json.load(open("data/geo/buildings.json",encoding="utf8")) if b["id"]==key or (b["name"] or "").startswith(key)]
b=B[0]; g=b["ground"]["mean"]; P=np.array(b["footprint"]); print(b["id"],b["name"],b["ground"],b["roof"],"area",b["area"],b["tags"])
Q=np.concatenate([p.project(np.c_[P,np.full(len(P),g+h)])[0] for h in [0]+hs]); x0,y0=(Q.min(0)-25).astype(int); x1,y1=(Q.max(0)+25).astype(int); x0,y0=max(0,x0),max(0,y0); im=cv2.resize(im0[y0:y1,x0:x1],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)
C=[(0,255,0),(0,0,255),(0,255,255),(255,0,255),(255,255,0),(0,140,255)]
for i,h in enumerate([0]+hs):
    q=((p.project(np.c_[P,np.full(len(P),g+h)])[0]-[x0,y0])*k).astype(int); cv2.polylines(im,[q],True,C[i%6],1,cv2.LINE_AA); cv2.putText(im,f"{h:g} m",(8,18+16*i),0,.5,C[i%6],1)
cv2.imencode(".jpg",im,[1,90])[1].tofile(out); print(im.shape)
