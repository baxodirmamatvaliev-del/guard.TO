# FireGuard AI V1.0 데모 검증 기록 — 2026-12-07

## 실제 확인 결과

- 기존 자동 단위 테스트 43개 통과. 감지 코드 및 설정 원본의 SHA-256 해시는 대시보드 작업 전 기록과 일치합니다.
- 브라우저 대시보드 검사 57개와 추가 검사 16개 통과: 한국어 기본값, 영어 전환, 5개 화면, 카메라 등록·검색·필터·삭제, 알림음, 이벤트·스냅샷, 모바일/태블릿/데스크톱 표시.
- MacBook 카메라 연결 시험과 실제 프레임 처리 확인. 테스트 후 모니터링 중지.
- 공개 보관 영상의 두 독립 스트림을 동시에 처리. 실제 FIRE와 SMOKE 감지 상자가 화면에 표시됨. 이벤트가 저장되고 JPEG 스냅샷을 읽을 수 있음.
- ONVIF Profile S/T 로딩은 로컬 SOAP 시험 장치에서 확인. 인증 정보가 API 응답에 노출되지 않는 것을 확인. 물리적 ONVIF 장치와 RTSP/DVR/NVR 장치는 이번 데모 시험 대상이 아니었습니다.
- `docs/DETECTION_QUALITY.md`에는 공개 정상/화재/연기 영상의 기존 검출 성능과 놓친 검출 사례가 따로 기록되어 있습니다. 이 릴리스 준비 중 검출 로직은 수정하지 않았습니다.

## 라이선스 및 배포 확인

두 `.pt` 파일은 원본의 바이트 복사본입니다. 릴리스의 `model_hashes.json`에 SHA-256이 기록됩니다. 체크포인트의 `license` 메타데이터는 아래 파일에 별도 기록됩니다. Ultralytics YOLO 코드와 기본 모델은 [AGPL-3.0 또는 Enterprise 라이선스](https://www.ultralytics.com/license)에 따라 제공됩니다. 이 ZIP을 제3자에게 전달하거나 상업용으로 사용할 경우 적용 의무와 모델의 실제 사용 권한을 확인해야 합니다. 원본 산업용 모델의 학습 데이터·가중치에 대한 별도 권리 문서는 발견되지 않았습니다. 이 사실은 라이선스 허가로 간주하지 마세요.

PyTorch는 [BSD-3-Clause](https://github.com/pytorch/pytorch/blob/main/LICENSE), OpenCV는 [Apache-2.0](https://opencv.org/license/)을 사용합니다. Manrope 글꼴의 OFL 원문은 `src/fireguard/web/Manrope-OFL.txt`에 포함했습니다. `requirements-yolo.txt`로 설치되는 나머지 패키지의 라이선스도 해당 설치 버전에서 확인해야 합니다.

## 제한 사항

실제 산업용 CCTV 영상에서 최종 현장 검증은 남아 있습니다. 검출 지연, 누락 및 오탐이 발생할 수 있습니다. 카메라별 코덱·접속 인증·네트워크 환경은 장비마다 다릅니다. Raspberry Pi와 Linux에서의 실측 성능은 확인하지 않았습니다. 데모 ZIP에는 Python과 pip 패키지가 포함되지 않으므로 설치 시 인터넷이 필요합니다. 이 시스템을 유일한 화재 경보 수단으로 사용하지 마세요.
