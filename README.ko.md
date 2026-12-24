<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="TB371FC Kernel 6.18 — Linux 6.18 / ACK 6.18.65 on Android 17 QPR2: 60/60 reboots, SELinux Enforcing, 6/6 Hall SLEEP/WAKE cycles, latest release v0.2.0">
</p>

<p align="center">
  <a href="README.md">简体中文</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md"><b>한국어</b></a> ·
  <a href="README.ru.md">Русский</a>
  <br>
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest">최신 릴리스</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md">아카이브</a> ·
  <a href="KNOWN-ISSUES.md">알려진 문제</a> ·
  <a href="BRANCHES.md">브랜치</a>
</p>

**Lenovo Xiaoxin Pad Pro 12.7(2023 / TB371FC / SM8250-AC)용 Linux 6.18 & ACK 6.18.65 포팅 프로젝트입니다.** Android 17 QPR2를 이 태블릿의 모든 하드웨어에서 네이티브로 실행하는 것을 목표로 하며, 재현 가능하고 롤백 가능한 최소 패치와 각 단계의 커널/시스템 검증 증거를 공개합니다.

> **현재 설치 상태(2026-12-22)**: `W16-ENFORCE` + `V25-ENFORCE` + `S04-SHADE47` · **SELinux Enforcing** · 콜드 부팅 `42.5초` / 2차 재부팅 `28.4초` / 슬립-웨이크 통과 · 새 tombstone 없음

## 빠른 시작

1. **이미지 다운로드**: 최신 릴리스 [`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)에서 현재 베이스라인 또는 롤백용 이미지를 받습니다.
2. **무결성 확인**: 릴리스에 포함된 `SHA256SUMS.txt`와 대조합니다(예: `sha256sum -c SHA256SUMS.txt`, Windows에서는 `Get-FileHash`).
3. **플래싱/롤백 절차 확인**: TB371FC 전용(슬롯 A, `vendor_boot`/`init_boot` 없음)입니다. 플래싱 전에 부팅 가능한 롤백 세트를 보관하세요. 베이스라인·파티션·롤백 경로는 아래 아카이브를 참고하세요. 플래싱은 벽돌 및 데이터 손실 위험이 있습니다.

최신 릴리스 자산:

- **현재 베이스라인**: `boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **롤백 이미지**: `boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img`(S03)
- **기타**: `dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- 이전 릴리스: [`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)

## 현재 베이스라인(2026-12-22)

| 파티션 | 버전 | 크기(Bytes) | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

**검증됨**: 첫 플래시 콜드 부팅 `42.5초`, 2차 실제 재부팅 `28.4초`, 슬립/웨이크 전후 모두 `Enforcing`, `BOOT_COMPLETED=1`, 서비스 약 303개, 새 tombstone 없음(`64 → 64`), `/dev`는 `tmpfs`.

**롤백 경로**: `boot` W16 → W12-v2(`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2; `vendor` V25 → V24(`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18; `system` S04 → S03(`28978187…`).

## 핵심 기능

- **부팅 신뢰성**: W10-FINAL이 부팅 검은 화면 멈춤 / DRAM 처리량 붕괴를 해결 — **ACK→ACK 재부팅 60/60회 통과**.
- **보안**: **SELinux Enforcing**(W16-ENFORCE + V25-ENFORCE), 최소 네이티브 정책으로 마무리.
- **디스플레이 / HDR**: 144 Hz, AB30 10비트 합성, HDR10 / HLG / HDR10+(`[2,3,4]`, 420.0 / 0.323 nits), EGL 10비트.
- **오디오 / 미디어**: 4× TFA9894 + JamesDSP 네이티브 AIDL 마운트, Venus V4L2 HDR10+, HEVC Main 하드웨어 인코딩 V11, V18 CSD 수정.
- **성능**: PowerHAL V7 + ADPF, Mesa 26.3.3 / Vulkan 1.3.363, W11 GPU devfreq, V22 실행 시 블러 비활성화.
- **주변기기**: POGO 키보드/터치패드(W12-POGOFIX), **홀 센서 커버 덮개(V23-HALL 수정 완료)**, USB 테더링 / MTP / PTP, 카메라 / 플래시 / 스타일러스.

## 최근 마일스톤(2026-12-18 → 12-22)

| 마일스톤 | 변경 내용 | 검증 |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` 첫 MDSS enable 시 부트로더가 남긴 듀얼 DSI continuous splash를 정지해 부팅 검은 화면 멈춤 / DRAM 붕괴 수정 | **ACK→ACK 재부팅 60/60회 통과** |
| **W11-DEVFREQ** | `0013` GPU devfreq: `polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 재부팅 10/10 통과 |
| **W12-POGOFIX** | `0014` POGO 키보드 오프라인 오보고로 인한 마우스 커서 / 키보드 오인식 수정. `device_release_driver/attach`로 완전 재바인딩 | 2라운드 통과, 실제 키보드 자동 재바인딩 |
| **W16-ENFORCE** | `DEVTMPFS=y`, `DEVTMPFS_MOUNT=n`, 네트워크/BPF 설정 정렬 + V24/V25 최소 sepolicy. `androidboot.selinux=permissive` 제거 | 콜드 부팅 + 재부팅 + 슬립-웨이크 **Enforcing**. 비앱 거부 8건은 V26 대기 |
| **V23-HALL** | 네이티브 sensors multihal이 `/dev/uinput`으로 `TB371FC Hall Lid Switch`(`EV_SW/SW_LID`)를 만들고 `bu52053nvx`가 구동 | 2라운드 통과, **SLEEP/WAKE 6회 연속** 포착. 새 데몬 없음 / root 없음 |
| **V19 → V22** | PowerHAL V7 + ADPF, Mesa 26.3.3, V22에서 실행 시 전체 화면 블러 비활성화 | 실행 jank `1.78% → 0.33%/0.56%`, `SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS 마운트에 표준 `check` 추가(`c5756ff`) | 모듈 ID 121/121 일치, 과거 재발 구간 통과 |

## 문서 / 아카이브

| 내용 | 진입점 |
| --- | --- |
| 12-18 → 12-22 통합 아카이브(상태 / 인수인계 / 큐 / 패치 / 증거) | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL 부팅 수정 재현 키트 | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 증분(W11/W12, V19–V23, V23-HALL) | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| 최신 알려진 문제 및 상태 | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 49개 브랜치 계보 | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

## 브랜치

| 브랜치 | 내용 |
| --- | --- |
| `linux-6.18` | Linux 6.18 메인라인 커널 하드웨어 bring-up(디스플레이, 터치, Adreno 650, PCIe/WLAN, UFS 등) |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 네이티브 UFS 부팅 및 하드웨어 적응 |
| `android-17` | **현재 개발/검증 라인**: AOSP 17 QPR2 + ACK 6.18.65, W16-ENFORCE + V25-ENFORCE + S04-SHADE47, 이번 전체 아카이브 포함 |
| `main` | 저장소 안내, 최신 상태 요약, 알려진 문제 및 공개 메모 |

## 확인 대기

- `#HALL`: V23-HALL 수정 및 2라운드 검증 완료. **사용자의 일상적 덮개 개폐 감각**과 **장시간 s2idle 깊은 잠금 후 덮개 열기 깨우기**는 미확인.
- `#47`: 실제 캐스트 미러링 전/중/후 3단계 수동 확인(내 화면 알림창 당기기는 통과).
- `#08D`: 케이블 분리 장시간 슬립(>10–60분) 3라운드 무선 ADB 및 소비전력(짧은 슬립 W02+V12 통과).
- `#10C`: PPS / SMB1396 `enable=N` 유지(사용자 요청으로 일시 중지). `#24` Widevine / 4K120 등은 P2에서 동결.

<details>
<summary>과거 프리뷰 기준(v0.1.0-preview-20261217)</summary>

- `boot_a` / QMP01: 31,657,984 B, `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01: 110,534,656 B, `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32: 1,330,266,112 B, `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 검증: `sys.boot_completed=1`, 64비트 `mediaserver64` 무음 H.264 디코딩, USB/무선 ADB 동시 기동, `/data` F2FS `CP: Good`

</details>

---

<p align="center">
  <sub><b>라이선스</b>: <a href="COPYING">GPL-2.0</a>(커널 및 커널 패치) · 문서/스크립트는 프로젝트 설명 및 재현용<br>
  <b>면책</b>: Lenovo, Qualcomm, Google, vivo와 무관합니다. 플래싱은 벽돌 및 데이터 손실 위험이 있습니다.<br>
  플래시 가능한 이미지 / 원본 로그 / 키 / 비공개 blobs는 Release 자산으로만 공개하며 공개 Git 트리에 포함하지 않습니다.<br>
  <a href="#tb371fc-kernel-618">맨 위로</a></sub>
</p>
