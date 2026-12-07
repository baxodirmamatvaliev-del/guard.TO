"""Kamera siljishi va umumiy yorug'lik o'zgarishi mahalliy harakatdan ajratiladi."""

import cv2
import numpy as np

from .evidence import gray, shrink


class SceneMotion:
    def __init__(self):
        self.previous = self.anchor = self.timestamp = None
        self.transform = np.eye(3)

    def reset(self):
        self.__init__()

    def update(self, frame, boxes, timestamp):
        small = shrink(frame, 480)
        current = gray(small)
        h, w = current.shape
        empty = np.zeros((h, w), np.float32)
        result = dict(gray=current, flow=np.dstack((empty, empty)), delta=empty,
                      attenuation=empty, veil=empty, aligned=False, cut=False, matrix=np.eye(2, 3),
                      stable_camera=False,
                      scale_x=frame.shape[1]/w, scale_y=frame.shape[0]/h)
        if self.previous is None or self.previous.shape != current.shape:
            self.previous, self.anchor, self.timestamp = current, current.copy(), timestamp
            return result

        mask = np.full((h, w), 255, np.uint8)
        for box in boxes:
            x1, y1, x2, y2 = scaled_box(box['xyxy'], result)
            mask[y1:y2, x1:x2] = 0
        points = cv2.goodFeaturesToTrack(self.previous, 250, .02, 8, mask=mask)
        matrix = np.eye(2, 3)
        if points is not None and len(points) >= 16:
            following, status, _ = cv2.calcOpticalFlowPyrLK(self.previous, current, points, None)
            if following is not None:
                keep = status.ravel() == 1
                a, b = points[keep], following[keep]
                if len(a) >= 16:
                    estimate, inliers = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC,
                        ransacReprojThreshold=1.5)
                    if estimate is not None and inliers is not None:
                        stable = a[inliers.ravel() == 1]
                        coverage = cv2.contourArea(cv2.convexHull(stable))/max(1, h*w) if len(stable) >= 3 else 0
                        if inliers.mean() >= .65 and coverage >= .12:
                            matrix = estimate
                            result['aligned'] = True

        scale = np.hypot(matrix[0, 0], matrix[1, 0])
        angle = abs(np.degrees(np.arctan2(matrix[1, 0], matrix[0, 0])))
        prior = cv2.warpAffine(self.previous, matrix, (w, h), borderMode=cv2.BORDER_REFLECT)
        background = mask > 0
        if background.sum() < .1*current.size:
            background = np.ones(current.shape, bool)
        before, after = prior[background].astype(float), current[background].astype(float)
        low, high = np.percentile(before, [15, 85])
        nlow, nhigh = np.percentile(after, [15, 85])
        gain = np.clip((nhigh-nlow)/max(10, high-low), .7, 1.4)
        offset = np.median(after-gain*before)
        corrected = np.clip((current.astype(float)-offset)/gain, 0, 255).astype(np.uint8)
        delta = np.abs(corrected.astype(float)-prior.astype(float))
        cut = (np.linalg.norm(matrix[:, 2]) > .15*max(h, w) or angle > 8
               or not .85 < scale < 1.15 or np.mean(delta[background] > 45) > .65)
        if cut:
            self.reset()
            self.previous, self.anchor, self.timestamp = current, current.copy(), timestamp
            result['cut'] = True
            return result

        self.transform = np.vstack((matrix, [0, 0, 1])) @ self.transform
        anchor = cv2.warpPerspective(self.anchor, self.transform, (w, h), borderMode=cv2.BORDER_REFLECT)
        # Boshlang'ich fon toza deb hisoblanmaydi; bu faqat tekstura kuzatuvi.
        variance = lambda image: np.maximum(cv2.blur(image*image, (15, 15))-cv2.blur(image, (15, 15))**2, 0)
        af, cf = anchor.astype(np.float32), corrected.astype(np.float32)
        anchor_std = np.sqrt(variance(af))
        current_std = np.sqrt(variance(cf))
        am, cm = cv2.blur(af, (15, 15)), cv2.blur(cf, (15, 15))
        covariance = cv2.blur(af*cf, (15, 15))-am*cm
        correlation = covariance/(anchor_std*current_std+1)
        texture_gain = covariance/(anchor_std**2+1)
        attenuation = np.clip(1-current_std/(anchor_std+1), 0, 1)
        attenuation[anchor_std < 8] = 0
        veil = ((anchor_std > 8) & (correlation > .55) & (texture_gain > .1)
                & (texture_gain < .9) & (cm-texture_gain*am > 8)
                & (current_std/(anchor_std+1) < .9))
        flow = cv2.calcOpticalFlowFarneback(prior, corrected, None, .5, 3, 15, 3, 5, 1.2, 0)
        result.update(gray=corrected, flow=flow, delta=delta/255,
                      attenuation=attenuation, veil=veil.astype(float), matrix=matrix)
        dt = max(.04, timestamp-self.timestamp)
        camera_speed = np.linalg.norm(matrix[:, 2])/(max(h, w)*dt)
        result['stable_camera'] = bool(result['aligned'] and camera_speed < .02
                                       and np.median(delta[background])/255 < .04)
        self.previous, self.timestamp = current, timestamp
        return result


def scaled_box(box, evidence):
    h, w = evidence['gray'].shape
    x1, y1, x2, y2 = box
    sx, sy = evidence['scale_x'], evidence['scale_y']
    return max(0, int(x1/sx)), max(0, int(y1/sy)), min(w, int(np.ceil(x2/sx))), min(h, int(np.ceil(y2/sy)))
