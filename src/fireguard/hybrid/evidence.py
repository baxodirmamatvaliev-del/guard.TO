"""Faqat piksel dalillari: fayl nomi yoki qo'lda belgilangan hudud yo'q."""

import cv2
import numpy as np

cv2.setNumThreads(2)
cv2.ocl.setUseOpenCL(False)


def shrink(image, limit=960):
    h, w = image.shape[:2]
    scale = min(1.0, limit / max(h, w))
    return cv2.resize(image, (max(1, round(w*scale)), max(1, round(h*scale))))


def gray(image):
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def align(target, references):
    orb = cv2.ORB_create(nfeatures=5000)
    kp, desc = orb.detectAndCompute(gray(target), None)
    matches = []
    if desc is None:
        return matches
    h, w = target.shape[:2]
    for index, source in enumerate(references):
        if source is None or not source.size or source.ndim!=3 or source.shape[2]!=3:
            continue
        ref = shrink(source)
        if ref.shape == target.shape and np.array_equal(ref, target):
            continue  # Bir xil piksel fon dalili hisoblanmaydi.
        rk, rd = orb.detectAndCompute(gray(ref), None)
        if rd is None:
            continue
        pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(rd, desc, k=2)
        good = [a for pair in pairs if len(pair)==2 for a,b in [pair] if a.distance < .75*b.distance]
        if len(good) < 35:
            continue
        src = np.float32([rk[m.queryIdx].pt for m in good])
        dst = np.float32([kp[m.trainIdx].pt for m in good])
        cv2.setRNGSeed(42)
        matrix, selected = cv2.findHomography(src, dst, cv2.RANSAC, 3)
        if matrix is None or int(selected.sum()) < 35:
            continue
        keep = selected.ravel().astype(bool)
        coverage = cv2.contourArea(cv2.convexHull(dst[keep]))/(h*w)
        projected = cv2.perspectiveTransform(src[:, None], matrix)[:, 0]
        error = float(np.median(np.linalg.norm(projected[keep]-dst[keep], axis=1)))
        rh, rw = ref.shape[:2]
        corners = np.float32([[0,0],[rw,0],[rw,rh],[0,rh]])[:,None]
        area = cv2.contourArea(cv2.perspectiveTransform(corners,matrix))/(h*w)
        if coverage < .10 or error > 3 or not .35 < area < 2.5:
            continue
        warped = cv2.warpPerspective(ref,matrix,(w,h))
        valid = cv2.warpPerspective(np.full((rh,rw),255,np.uint8),matrix,(w,h))
        valid = cv2.erode(valid,np.ones((9,9),np.uint8)) > 250
        info = dict(reference_index=index,inliers=int(selected.sum()),reprojection_px=error,
                    feature_coverage=coverage,valid_fraction=float(valid.mean()))
        matches.append((info,warped,valid))
    matches.sort(key=lambda item:-item[0]['inliers']/(1+item[0]['reprojection_px']))
    return matches[:2]


def maps(image, reference, valid):
    current = cv2.GaussianBlur(gray(image),(3,3),0).astype(np.float32)
    ref = cv2.GaussianBlur(gray(reference),(3,3),0).astype(np.float32)
    hsv = cv2.cvtColor(image,cv2.COLOR_BGR2HSV).astype(np.float32)
    rhsv = cv2.cvtColor(reference,cv2.COLOR_BGR2HSV).astype(np.float32)
    saturation_drop = rhsv[:,:,1]-hsv[:,:,1]
    stable = valid & (np.abs(current-ref)<18) & (np.abs(saturation_drop)<12)
    shift = float(np.clip(np.median((current-ref)[stable]),-12,12)) if stable.sum()>300 else 0
    ref = np.clip(ref+shift,0,255)
    mean = lambda pixels:cv2.blur(pixels,(25,25))
    cm, rm = mean(current),mean(ref)
    cs = np.sqrt(np.maximum(mean(current*current)-cm*cm,0))
    rs = np.sqrt(np.maximum(mean(ref*ref)-rm*rm,0))
    covariance = mean(current*ref)-cm*rm
    correlation = covariance/(cs*rs+1)
    gain = covariance/(rs*rs+1)
    intercept = cm-gain*rm
    ratio = cs/(rs+1)
    difference = mean(np.abs(current-ref))
    neutral = (hsv[:,:,1]<135)|(mean(saturation_drop)>12)
    glare = (hsv[:,:,2]>250)&(cs<2)
    # Kulrang tutun uchun rangsizlanish majburiy emas: tekstura va veil modeli tekshiriladi.
    smoke = valid & neutral & ~glare & (rs>7) & (ratio<.78) & (correlation>.55)
    smoke &= (difference>12)&(gain>.05)&(gain<.78)&(intercept>12)
    h,s,v = cv2.split(hsv)
    b,g,r = cv2.split(image)
    warm = (h<40)&(s>105)&(v>205)&(r>210)&(g>100)&(b<170)
    return dict(smoke=smoke,warm=warm,changed_warm=warm&(difference>12)&valid,
                ratio=ratio,difference=difference,correlation=correlation,gain=gain,
                intercept=intercept,saturation_drop=mean(saturation_drop),valid=valid)


def evidence(image, references=()):
    small = shrink(image)
    h,w = small.shape[:2]
    matches = align(small,references)
    hsv = cv2.cvtColor(small,cv2.COLOR_BGR2HSV)
    b,g,r = cv2.split(small)
    warm = (hsv[:,:,0]<40)&(hsv[:,:,1]>105)&(hsv[:,:,2]>205)&(r>210)&(g>100)&(b<170)
    result = dict(small=small,scale_x=image.shape[1]/w,scale_y=image.shape[0]/h,
                  references=[info for info,_,_ in matches],warnings=[],warm=warm,
                  changed_warm=warm,mask=np.zeros((h,w),np.uint8),regions=[])
    if not matches:
        result['warnings'].append('No geometrically matched clear reference. Background-change smoke evidence is unavailable.')
        return result
    features = [maps(small,ref,valid) for _,ref,valid in matches]
    support = np.logical_and.reduce([f['smoke'] for f in features])
    changed_warm = np.logical_and.reduce([f['changed_warm'] for f in features])
    mask = cv2.morphologyEx(support.astype(np.uint8)*255,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    mask = cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    count,labels,stats,_ = cv2.connectedComponentsWithStats(mask)
    kept = np.zeros_like(mask)
    first = features[0]
    regions = []
    for i in range(1,count):
        x,y,bw,bh,area = map(int,stats[i])
        active = labels==i
        if area < .004*h*w or min(bw,bh)<max(8,.015*min(h,w)):
            continue
        ratio = float(np.median(first['ratio'][active]))
        change = float(np.median(first['difference'][active]))
        corr = float(np.median(first['correlation'][active]))
        drop = float(np.median(first['saturation_drop'][active]))
        occupied = 0
        for row in range(3):
            for col in range(3):
                cell = active[y+row*bh//3:y+(row+1)*bh//3,x+col*bw//3:x+(col+1)*bw//3]
                occupied += bool(cell.size and cell.mean()>.08)
        diffuse = area>=.03*h*w and .5<=bw/bh<=3 and ratio<.60 and change>18 and corr>.65 and occupied>=5
        plume = area>=.012*h*w and ratio<.50 and change>30 and corr>.65
        kept[active]=255
        if diffuse or plume:
            sx,sy = result['scale_x'],result['scale_y']
            regions.append(dict(class_name='SMOKE',xyxy=[round(x*sx),round(y*sy),round((x+bw)*sx),round((y+bh)*sy)],
                confidence=None,source='OpenCV veil evidence',supporting_pixels=round(area*sx*sy),
                evidence=dict(contrast_ratio=ratio,background_change=change,texture_correlation=corr,
                              saturation_drop=drop,occupied_cells=occupied,area_fraction=area/(h*w)),
                reason='Aligned background, correlated contrast attenuation and spatially distributed veil support.'))
    result.update(mask=kept,regions=regions,changed_warm=changed_warm,features=first,
                  aligned_reference=matches[0][1],labels=cv2.connectedComponentsWithStats(kept)[1])
    return result


def crop_map(field, box, evidence_result):
    sx,sy = evidence_result['scale_x'],evidence_result['scale_y']
    h,w = field.shape[:2]
    x1,y1,x2,y2 = box
    return field[max(0,int(y1/sy)):min(h,int(np.ceil(y2/sy))),
                 max(0,int(x1/sx)):min(w,int(np.ceil(x2/sx)))]
