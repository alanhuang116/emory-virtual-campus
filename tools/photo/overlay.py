"""Outlines (roof height per corner, and ground) over a calibrated photo.  ovl.py <pose> out x0 y0 x1 y1 k"""
import json, sys, numpy as np, cv2
sys.path.insert(0,"tools/photo"); from campose import Pose
name,out=sys.argv[1:3]; x0,y0,x1,y1,k=map(float,sys.argv[3:8]); p=Pose(name); im=p.image()[int(y0):int(y1),int(x0):int(x1)]; im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC)
B=json.load(open("data/geo/buildings.json",encoding="utf8")); B=B["buildings"] if isinstance(B,dict) else B
R=np.load(".cache/geo/roof_half.npz"); print({a:R[a].shape for a in R.files}) if len(sys.argv)>8 else None
def ring(P,z,c,t):
    q,d=p.project(np.c_[np.array(P,float)[:,:2],np.broadcast_to(z,len(P))]); 
    if (d<10).any(): return
    q=((q-[x0,y0])*k).astype(int)
    if q[:,0].max()<0 or q[:,1].max()<0 or q[:,0].min()>im.shape[1] or q[:,1].min()>im.shape[0]: return
    cv2.polylines(im,[q],True,c,t,cv2.LINE_AA)
for b in B:
    r=b.get("roof") or {}; g=(b.get("ground") or {}).get("mean",0); z=r.get("p50") or g+8; P=b["footprint"]; ring(P,z,(0,0,255),1); ring(P,g,(0,255,0),1)
cv2.imencode(".jpg",im,[1,90])[1].tofile(out); print(im.shape)
