<p align="center">
  <img src="./assets/readme/hero.ko.svg" width="100%" alt="TB371FC 커널 6.18 — Lenovo Xiaoxin Pad Pro 12.7용 Android 17 + Linux 6.18 이식 기반: 오픈 HDR10+ 전 구간, JamesDSP 네이티브 음향, 24색 컬러차트 캘리브레이션 오픈 카메라, SELinux 강제 모드, 접착제 레이어 없음">
</p>

<p align="center">
  <a href="README.md">简体中文</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md"><b>한국어</b></a> ·
  <a href="README.ru.md">Русский</a>
  <br>
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest">최신 릴리스 다운로드</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md">문서와 기록</a> ·
  <a href="KNOWN-ISSUES.md">알려진 문제</a> ·
  <a href="BRANCHES.md">브랜치</a>
</p>

## 이 프로젝트는 무엇을 하나요?

**한 줄 요약: 오픈소스 생태계를 최대한 활용해 Lenovo Xiaoxin Pad Pro 12.7(2023년형)의 하드웨어 한계까지 끌어내는 Android 17 + Linux 6.18 이식 기반입니다 — 바로 쓸 수 있는 완성 커스텀 ROM도, “부팅되고 화면만 켜지면 된다”는 최소 데모도 아닌, 깨끗하게 계속 하드웨어의 상한을 밀어붙이는 토대입니다.**

이 태블릿의 공식 소프트웨어는 더 이상 새 Android 버전으로 갱신되지 않습니다. 이 프로젝트의 **초심**은 오픈소스 생태계 — Linux 6.18 커널, AOSP, Mesa Turnip / freedreno, JamesDSP, `v4l2_codec2`, 공개된 드라이버 소스 — 를 최대한 활용해 이 화면, 네 개의 스피커, Adreno 650 GPU, 두 카메라가 정말 할 수 있는 일을 전부 끌어내는 것입니다. 144 Hz HDR10+, 네이티브 AIDL 음향 효과, 오픈 GPU와 64비트 미디어 경로, 24색 컬러차트 캘리브레이션 오픈 카메라를 실제 기기에서 하나씩 확인하고, 수정은 담당 네이티브 구성 요소 안에서 하며, 각 단계마다 검증 가능한 증거를 남깁니다.

세 가지를 가장 중요하게 생각합니다:

- **전 구간 연결(하드웨어 상한을 실제로 끌어냄)**: 화면·터치·소리부터 Wi‑Fi·키보드·스타일러스·커버·카메라까지 모든 단계가 실제 기기에서 동작합니다. 목표는 “되면 된다”에서 멈추지 않고 하드웨어와 오픈 스택의 진짜 한계까지 밀어붙이는 것입니다.
- **보안 기능이 실제로 켜짐(SELinux)**: 성능을 짜내려고 보안을 잠시 끄는 식으로 넘기지 않습니다. 권한을 하나씩 채워 부팅·재부팅·잠자기에서 깨어나기까지 강제 모드를 유지합니다.
- **“풀칠” 없이(접착제 레이어 없음)**: 문제는 담당 네이티브 구성 요소 안에서 직접 고치고, 불필요한 상주 프로그램·래퍼·정체불명의 블랙박스 패치는 쓰지 않습니다. 하드웨어 능력은 겉으로 덧댄 풀칠이 아니라 네이티브 오픈 스택에서 나와야 합니다.

> 그래서 “사서 바로 일상용 주력기로 쓰는 완성 ROM”을 원한다면 이 프로젝트는 현재 그것을 목표로 하지 않습니다. 이 하드웨어의 오픈소스 잠재력을 더 파고들거나 이식·연구·2차 개발을 원한다면 여기에는 깨끗한 출발점, 재사용 가능한 패치, 검증 가능한 증거가 있습니다.

## 핵심 하이라이트: 우리가 해낸 것

- **오픈소스 HDR10+ 전 구간**: HDR 아이콘만 띄운 게 아닙니다 — Venus V4L2 디코딩, SurfaceFlinger 합성부터 HWC04/DPU 출력까지 HDR10 / HLG / HDR10+ 메타데이터, 10비트 AB30, DSPP GC/Gamma, 8bpc 디더링이 전부 오픈 스택으로 흐릅니다. 내장 화면에서 `[2,3,4]`, 420.0 / 0.323 nits 실측, Bilibili HDR 트루컬러 정상 재생, 닫힌 Dolby / QTI HDR 스택 불필요.
- **네이티브 AIDL JamesDSP 음향 효과**: 4× TFA9894 스피커 전용 연결, `Effect ID 19`(POST_PROC, Volume::NONE), 유휴 convBench 스레드 제거; 재생 대기 평균 1.10 ms, 최대 4.44 ms, 언더런 0 — 4스피커 효과가 네이티브 AIDL 오디오 프레임워크 안에서 실제로 동작합니다.
- **현대적 오픈 GPU 스택**: Mesa 26.3.3 Turnip / freedreno로 닫힌 Adreno 사용자 공간 대체 — Vulkan 1.3.363(확장 190개), 10비트 RGBA_1010102 포함 EGL 구성 60개; V22에서 전체 화면 실행 블러를 끈 뒤 시작 jank가 1.78%에서 0.33% / 0.56%로 감소.
- **네이티브 64비트 미디어 + HEVC Main 하드웨어 인코딩**: 64비트 `mediaserver64` + AOSP `v4l2_codec2`, HEVC Main 16/16, AVC 10/10 프레임 인코딩→디코딩 통과(최대 오차 1); Venus V17/V18이 CSD/flush로 생기던 128×128 가짜 해상도를 수정, Bilibili HDR 트루컬러 4K 재생 정상 시작; 닫힌 QTI OMX 구성 요소 없음.
- **네이티브 PowerHAL V7 + ADPF 스케줄링**: 자체 AIDL PowerHAL + `powerhint.json`, 6가지 모드, CPU/GPU ADPF 세션 힌트, 스레드 단위 uclamp, W11 GPU devfreq 20 ms / 45 / 12 — 성능과 절전 스케줄링이 네이티브 구성 요소로 동작.
- **SELinux 실제 강제 모드**: 콜드 부팅, 두 번째 재부팅, 잠자기 후 깨우기까지 Enforcing 유지, `KDEVTMPFS_AVC=0`, 신규 tombstone 0; 남은 비앱 거부 8건은 V26 최소 보완 대기, 임시 permissive로 넘기지 않음.
- **접착제 레이어 없음 + 부팅 안정성**: W10-FINAL로 시작 검은 화면과 DRAM 처리량 붕괴 해결, **60/60회** ACK→ACK 재부팅 통과; W12로 POGO 키보드 오프라인 오보고와 유령 커서 수정; V23 홀 커버 연속 SLEEP/WAKE 6회 실측; 드라이버와 사용자 공간은 거의 전부 오픈소스 — 상주 데몬·래퍼·블랙박스 패치 없음.
- **오픈소스 듀얼 카메라 + 24색 컬러차트 캘리브레이션**: 전·후면 카메라 모두 전 오픈 구현(AOSP 17 네이티브 듀얼 카메라 AIDL V4 Camera Provider + 프로젝트 소스)으로, S5K4H7 후면과 HI1339 전면 모두 RAW10에서 직접 이미지를 만듭니다. **24색 컬러차트**(후면 중성 패치 4개 / 전면 중성 영역 6개) 통계 피팅으로 화이트 밸런스 + 3×3 CCM + 하이라이트 롤오프 + sRGB LUT를 적용하고, 사진과 동영상이 같은 소프트웨어 ISP를 공유합니다. 닫힌 QTI 카메라 스택에 의존하지 않으며, 보정 스크립트와 통계 결과를 모두 공개해 재현할 수 있습니다.
- **주변기기 전 구간 사용 가능**: 터치 + 액티브 스타일러스, 자석 키보드/터치패드, 홀 커버 열고 닫기, USB 테더링 / MTP / PTP, 네이티브 듀얼 카메라 AIDL + 플래시, Wi‑Fi / 블루투스 등 모두 동작.

## 하드웨어·드라이버·오픈소스 현황

> **한 줄 요약: 드라이버와 시스템 구성 요소는 거의 전부 오픈소스입니다.** 닫혀 있는 것은 퀄컴 ADSP/SLPI/GPU/Venus/Wi‑Fi/블루투스 펌웨어, 터치·오디오 튜닝 데이터, Goodix 지문 라이브러리 등 아주 일부의 제조사 펌웨어/바이너리뿐이며, 필요한 최소 blob으로만 보관하고 공개 Git 트리에는 넣지 않습니다.

| 하드웨어 | 커널 드라이버 | 사용자 공간 구성 요소 | 오픈소스 현황 |
| --- | --- | --- | --- |
| CPU / 메모리 / UFS 저장장치 | Linux 6.18 / ACK 6.18.65 기본 스케줄러, cpufreq, `ufs-qcom`, `sdhci-msm` | AOSP 기본 | 🟢 오픈소스(커널 GPL-2.0) |
| GPU · Adreno 650 | `msm` / freedreno DRM 드라이버, GPU devfreq(W11 튜닝) | Mesa 26.3.3 Turnip / freedreno(Vulkan 1.3.363, GLES) | 🟢 오픈소스; GPU 마이크로코드 `a650_gmu.bin` / `a650_sqe.fw` / `a650_zap.*`는 닫힌 펌웨어 |
| 내장 화면 · 12.7" 2944×1840 144 Hz(티안마/BOE) | `panel-novatek-nt36523` + msm DPU/DSI(AB30, 8bpc dither, DSPP GC/Gamma, HDR10+ 패치) | `drm_hwcomposer`, `minigbm`, SurfaceFlinger / HWC3 | 🟢 전체 스택 오픈소스 |
| 터치 + 액티브 스타일러스 | `nt36523_ts.ko`(Novatek SPI), `tb371fc_gt9772.ko`, AP500U 펜 프로토콜(`0x7B` 활성화) | Android 기본 입력 | 🟢 오픈소스; 터치 컨트롤러 펌웨어 `novatek_ts_*.bin`은 닫힌 펌웨어 |
| Wi‑Fi + 블루투스 · QCA6390 | `ath11k` / `ath11k_pci`, `mac80211`, `hci_qca` / `btqca` / `hci_uart` | AOSP `wpa_supplicant`, 블루투스 AIDL HAL | 🟢 오픈소스; Wi‑Fi/BT 펌웨어(`amss.bin` 등)는 닫힌 펌웨어 |
| 오디오 · 4× TFA9894 + WCD938x + LPASS | ASoC QDSP6 / APR, `snd-soc-tfa98xx.ko`, 보드 오디오 패치 | AOSP AIDL Audio HAL + JamesDSP 네이티브 AIDL 효과음 | 🟢 오픈소스; 튜닝 데이터 `tfa98xx_QS.cnt`와 ADSP 펌웨어는 닫힌 펌웨어 |
| 카메라 · 후면 S5K4H7 + 전면 HI1339 | `qcom-camss`, `i2c-qcom-cci`, `s5k4h7.ko`, `hi1339_raw.ko` | AOSP 17 네이티브 듀얼 카메라 AIDL V4 프로바이더(프로젝트 소스, RAW10 + 24색 컬러차트 캘리브레이션 소프트웨어 ISP) | 🟢 오픈소스; `CAMERA_ICP.elf`는 닫힌 펌웨어 |
| 동영상 코덱 · Venus VPU | `venus` / V4L2 드라이버(V12/V17/V18 수정) | AOSP `v4l2_codec2` + 프로젝트 `tb371fc_codec2_venus` | 🟢 오픈소스; VPU 펌웨어 `venus.mdt` / `venus.b*`는 닫힌 펌웨어(닫힌 QTI OMX 없음) |
| USB / Type‑C / 충전 | DWC3, TCPM, PM8150B, FSA4480, PS5169, SMB1396 PPS, MM8013 전력계 | AOSP USB HAL, ConfigFS gadget | 🟢 전부 네이티브 오픈소스 |
| 전원 / 온도 관리 / 백라이트 / LED / 플래시 / 버튼 | SPMI/RPMh, regulator, RTC, thermal, KTZ8866 백라이트, `leds-qcom-flash`, GPIO keys | 프로젝트 네이티브 AIDL Power / Thermal / Health / Lights HAL | 🟢 오픈소스 |
| 홀 센서 · 커버 | SLPI 센서 경로(`bu52053nvx` + fastrpc) | AOSP sensors AIDL multi-HAL(프로젝트 `sensors-multihal-hall-lid.patch`) | 🟢 브리지와 HAL은 오픈소스; 퀄컴 `sensors.qti` / `sensors.ssc.so` 런타임과 SLPI 펌웨어는 닫힌 blob |
| 지문 · Goodix | `goodix_fp` 커널 모듈 + `qseecom` 호환 계층 | AOSP Fingerprint AIDL V5 HAL(프로젝트 소스) | 🟡 HAL/드라이버는 오픈소스; Goodix CA/TA 라이브러리와 서명된 TA는 닫힘 |
| POGO 자석 키보드 / 터치패드 | `i2c-hid`, `hid-multitouch`(W12 수정), `tb371fc_firstcard_listen.ko` | Android 기본 HID 입력 | 🟢 드라이버 오픈소스(보드의 브리지 MCU 펌웨어는 비공개) |

**결론**: 커널, 디스플레이/GPU, Wi‑Fi/블루투스, 오디오, 카메라, USB/충전부터 전원/온도 관리까지 드라이버와 사용자 공간 구성 요소는 거의 모두 공개 소스입니다. 닫힌 부분은 칩 제조사 펌웨어, SLPI/SSC 센서 런타임, Goodix 지문 CA/TA, `qseecomd` 등 소수의 필수 바이너리뿐입니다.

## 다운로드와 설치

1. **[최신 릴리스 페이지](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)** 를 열고 필요한 이미지 파일을 내려받습니다.
2. 페이지의 `SHA256SUMS.txt`와 대조해 다운로드가 완전한지 확인합니다.
3. 프로젝트의 플래싱 안내에 따라 진행합니다. **Xiaoxin Pad Pro 12.7(2023) 전용**입니다. 플래싱 전에 복구할 수 있는 파일을 보관하세요. 플래싱에는 벽돌 및 데이터 손실 위험이 있습니다.

> 자세한 버전, 체크섬, 변경 기록, 플래싱 안내는 아래 접기 영역과 [문서 아카이브](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md)에 있습니다. 일반 사용자는 위의 “핵심 하이라이트”만 먼저 보면 됩니다.

## 아직 완전히 끝나지 않은 것

- 커버 열기/닫기는 수정되었지만 **오랜 깊은 잠자기 후 커버를 열었을 때 깨우기**는 실기기 확인과 사용자의 일상 사용감 확인이 더 필요합니다.
- 화면 미러링 후 알림창을 내리는 동작은 수동 재확인이 필요합니다(기기 화면 안에서 내리기는 정상).
- **케이블을 빼고 오래 잠든 뒤**의 무선 디버깅은 3회 장시간 테스트가 아직 끝나지 않았습니다.
- PPS 고속 충전은 사용자 요청으로 현재 꺼져 있으며, 일부 보호된 영상(DRM)과 4K 120fps 재생은 당분간 추가 테스트하지 않습니다.

<details>
<summary>기술 세부 사항과 개발자 진입점(버전, 체크섬, 패치, 브랜치, 변경 기록)</summary>

### 현재 설치 베이스라인(2026-12-22)

| 파티션 | 버전 | 크기(Bytes) | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **검증**: 첫 플래시 콜드 부팅 `42.5초`, 2차 실제 재부팅 `28.4초`, 슬립/웨이크 전후 모두 `SELinux Enforcing`, `BOOT_COMPLETED=1`, 서비스 약 303개, 새 tombstone 없음(`64 → 64`), `/dev`는 `tmpfs`, `KDEVTMPFS_AVC=0`.
- **롤백 경로**: `boot` W16 → W12-v2(`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2; `vendor` V25 → V24(`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18; `system` S04 → S03(`28978187…`).

### 최신 릴리스 `v0.2.0-enforce-20261222`

- 링크: [`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)
- **현재 베이스라인**: `boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **롤백 이미지**: `boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img`(S03)
- **기타**: `dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- 이전 릴리스: [`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)

### 최근 기술 마일스톤(2026-12-18 → 12-22)

| 마일스톤 | 변경 내용 | 검증 |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` 첫 MDSS enable 시 부트로더가 남긴 듀얼 DSI continuous splash를 정지해 부팅 검은 화면 멈춤 / DRAM 붕괴 수정 | **ACK→ACK 재부팅 60/60회 통과** |
| **W11-DEVFREQ** | `0013` GPU devfreq: `polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 재부팅 10/10 통과 |
| **W12-POGOFIX** | `0014` POGO 키보드 오프라인 오보고로 인한 마우스 커서 / 키보드 오인식 수정. `device_release_driver/attach`로 완전 재바인딩 | 2라운드 통과, 실제 키보드 자동 재바인딩 |
| **W16-ENFORCE** | `DEVTMPFS=y`, `DEVTMPFS_MOUNT=n`, 네트워크/BPF 설정 정렬 + V24/V25 최소 sepolicy. `androidboot.selinux=permissive` 제거 | 콜드 부팅 + 재부팅 + 슬립-웨이크 **Enforcing**. 비앱 거부 8건은 V26 대기 |
| **V23-HALL** | 네이티브 sensors multihal이 `/dev/uinput`으로 `TB371FC Hall Lid Switch`(`EV_SW/SW_LID`)를 만들고 `bu52053nvx`가 구동; sepolicy +1 | 2라운드 통과, **SLEEP/WAKE 6회 연속** 포착. 새 데몬 없음 / root 없음 |
| **V19 → V22** | PowerHAL V7 + ADPF, Mesa 26.3.3, V22에서 실행 시 전체 화면 블러 비활성화(`config_enableAppLaunchBlur=false`) | 실행 jank `1.78% → 0.33%/0.56%`, `SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS 마운트에 표준 `check` 추가(`c5756ff`) | 모듈 ID 121/121 일치 |

### 문서 / 아카이브

| 내용 | 진입점 |
| --- | --- |
| 12-18 → 12-22 통합 아카이브 | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL 부팅 수정 재현 키트 | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 증분(W11/W12, V19–V23, V23-HALL) | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| 최신 알려진 문제 및 상태 | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 49개 브랜치 계보 | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

### 브랜치

| 브랜치 | 내용 |
| --- | --- |
| `linux-6.18` | Linux 6.18 메인라인 커널 하드웨어 bring-up |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 네이티브 UFS 부팅 및 하드웨어 적응 |
| `android-17` | **현재 개발/검증 라인**: AOSP 17 QPR2 + ACK 6.18.65, W16-ENFORCE + V25-ENFORCE + S04-SHADE47, 이번 전체 아카이브 포함 |
| `main` | 저장소 안내, 최신 상태 요약, 알려진 문제 및 공개 메모 |

### 과거 프리뷰 기준(v0.1.0-preview-20261217)

- `boot_a` / QMP01: 31,657,984 B, `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01: 110,534,656 B, `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32: 1,330,266,112 B, `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 검증: `sys.boot_completed=1`, 64비트 `mediaserver64` 무음 H.264 디코딩, USB/무선 ADB 동시 기동, `/data` F2FS `CP: Good`

</details>

---

<p align="center">
  <sub><b>라이선스</b>: 프로젝트 자체 문서·스크립트·증거는 <a href="LICENSE">MIT + NO CLAUDE(MITNC-1.0)</a>(자유롭게 사용 가능하나 Anthropic / Claude 및 계열사는 사용·학습·평가 금지); Linux 커널 및 커널 패치는 <a href="COPYING">GPL-2.0</a>; 제3자 콘텐츠는 각 권리자에게 귀속됩니다.<br>
  <b>면책</b>: Lenovo, Qualcomm, Google, vivo와 무관합니다. 플래싱은 벽돌 및 데이터 손실 위험이 있습니다.<br>
  플래시 가능한 이미지 / 원본 로그 / 키 / 비공개 blobs는 Release 자산으로만 공개하며 공개 Git 트리에 포함하지 않습니다.<br>
  <a href="#tb371fc-kernel-618">맨 위로</a></sub>
</p>
