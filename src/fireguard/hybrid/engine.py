"""Avtomatik fusion: faqat tasvir, fon piksellari va model natijalari."""

import time
import cv2
import numpy as np
from .evidence import evidence,crop_map,gray
from .models import iou,nms
from ..config import VerificationConfig


def summary(box,ev):
    mask=ev['mask']
    count,labels,stats,_=cv2.connectedComponentsWithStats(mask)
    crop=crop_map(labels,box,ev)
    fraction=float((crop>0).mean()) if crop.size else 0.0
    share=max([float((crop==i).sum())/float(stats[i,cv2.CC_STAT_AREA]) for i in np.unique(crop) if i>0],default=0.)
    return dict(support_fraction=fraction,component_share=share)


def appearance(box,ev):
    patch=crop_map(ev['small'],box,ev)
    if not patch.size:return dict(neutral_fraction=0.,textured_fraction=0.)
    hsv=cv2.cvtColor(patch,cv2.COLOR_BGR2HSV)
    g=gray(patch).astype(np.float32)
    mean=cv2.blur(g,(15,15))
    std=np.sqrt(np.maximum(cv2.blur(g*g,(15,15))-mean*mean,0))
    return dict(neutral_fraction=float((hsv[:,:,1]<135).mean()),textured_fraction=float((std>8).mean()))


def decide(box,all_candidates,ev,settings=None):
    settings = settings or VerificationConfig()
    if box['class_name']=='FIRE':
        warm=crop_map(ev['warm'],box['xyxy'],ev)
        changed=crop_map(ev['changed_warm'],box['xyxy'],ev)
        count=int(warm.sum());fraction=count/max(1,warm.size)
        minimum=max(2,round(8*ev['mask'].size/(960*540)))
        changed_count=int(changed.sum())
        ok=bool(box['confidence']>=settings.fire_confidence and count>=minimum and fraction>=.02 and
                (not ev['references'] or changed_count>=minimum or box['confidence']>=.65))
        return ok,dict(warm_pixels=count,warm_fraction=fraction,changed_warm_pixels=changed_count), 'Flame-color support and model score.'
    support=summary(box['xyxy'],ev)
    if ev['references']:
        ok=bool(box['confidence']>=settings.smoke_confidence and support['support_fraction']>=.18 and support['component_share']>=.5)
        return ok,support,'Aligned background/veil support; color loss is not required.'
    looks=appearance(box['xyxy'],ev)
    def supported_pair(candidate):
        if candidate['source']==box['source'] or candidate['class_name']!='SMOKE':return False
        a,b=np.asarray(box['xyxy'],float),np.asarray(candidate['xyxy'],float)
        intersection=np.maximum(np.minimum(a[2:],b[2:])-np.maximum(a[:2],b[:2]),0).prod()
        area_a=float(np.prod(a[2:]-a[:2]));area_b=float(np.prod(b[2:]-b[:2]))
        scores=(box['confidence'],candidate['confidence'])
        return bool(max(scores)>=settings.smoke_pair_strong and min(scores)>=settings.smoke_pair_weak and intersection/max(1,min(area_a,area_b))>=.6
                    and iou(a,b)>=.08 and area_a<=1.5*area_b)
    other=any(supported_pair(candidate) for candidate in all_candidates)
    ok=bool(other and looks['neutral_fraction']>.35 and looks['textured_fraction']>.35)
    return ok,dict(**looks,second_model_agreement=other),'No matched background: conservative model agreement and appearance only.'


class Engine:
    def __init__(self,model_runner,settings=None):
        self.model_runner=model_runner
        self.settings=settings or VerificationConfig()

    def analyze(self,image,references=()):
        if image is None or not image.size or image.ndim!=3 or image.shape[2]!=3:raise ValueError('Expected a nonempty decoded BGR image.')
        start=time.monotonic()
        ev=evidence(image,references)
        raw=self.model_runner.predict(image)
        audit=[];accepted=[]
        for box in nms(raw):
            ok,support,reason=decide(box,raw,ev,self.settings)
            audited=dict(box,accepted=ok,support=support,reason=reason)
            audit.append(audited)
            if ok:accepted.append(audited)
        fallback=[dict(region,accepted=True) for region in ev['regions'] if not any(
            box['class_name']=='SMOKE' and iou(region['xyxy'],box['xyxy'])>.15 for box in accepted)]
        payload=dict(detections=accepted+fallback,model_candidates=audit,opencv_regions=ev['regions'],
            references=ev['references'],warnings=ev['warnings'],width=image.shape[1],height=image.shape[0],
            seconds=round(time.monotonic()-start,4),reference_available=bool(ev['references']),
            confidence_policy='Model scores are unchanged. OpenCV regions have no confidence score.')
        return payload,ev


def annotate(image,detections):
    # Qizil FIRE va ko'k SMOKE; model bo'lmasa sun'iy ball yozilmaydi.
    canvas=cv2.copyMakeBorder(image,56,0,0,0,cv2.BORDER_CONSTANT,value=(24,27,32))
    cv2.putText(canvas,'Hybrid FIRE / SMOKE',(12,32),cv2.FONT_HERSHEY_SIMPLEX,.7,(255,255,255),2)
    font=max(.45,min(.9,image.shape[1]/2200))
    for box in detections:
        x1,y1,x2,y2=map(round,box['xyxy'])
        color=(0,0,255) if box['class_name']=='FIRE' else (255,0,0)
        label=box['class_name']+(f" {box['confidence']:.3f}" if box.get('confidence') is not None else '')
        cv2.rectangle(canvas,(x1,y1+56),(x2,y2+56),color,3)
        (tw,th),_=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,font,2)
        x=max(0,min(x1,image.shape[1]-tw-10));y=max(th+7,y1+50)
        cv2.rectangle(canvas,(x,y-th-6),(x+tw+8,y+4),color,-1)
        cv2.putText(canvas,label,(x+4,y),cv2.FONT_HERSHEY_SIMPLEX,font,(255,255,255),2)
    return canvas
