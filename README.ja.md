<p align="center">
  <img src="./assets/readme/hero.ja.svg" width="100%" alt="TB371FC カーネル 6.18 — Lenovo Xiaoxin Pad Pro 12.7 向け Android 17 + Linux 6.18 移植：SELinux 強制モード、144 Hz HDR10+ ディスプレイ、4 スピーカーと JamesDSP、キーボード・ペン・カバー対応">
</p>

<p align="center">
  <a href="README.md">简体中文</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md"><b>日本語</b></a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.ru.md">Русский</a>
  <br>
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest">最新リリースをダウンロード</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md">ドキュメントと記録</a> ·
  <a href="KNOWN-ISSUES.md">既知の問題</a> ·
  <a href="BRANCHES.md">ブランチ</a>
</p>

## このプロジェクトは何をしているの？

**ひと言でいうと：Lenovo Xiaoxin Pad Pro 12.7（2023 年モデル）に最新の Android 17 と Linux 6.18 カーネルを載せ、買ったときのように快適に使えるようにするプロジェクトです。**

このタブレットの公式ソフトウェアは、もう新しい Android に更新されません。このプロジェクトの**初心**は、まだ十分使えるタブレットをソフトウェアの更新停止だけで見捨てないことです。公開された清潔で確認できる方法で新しいシステムとカーネルを移植し、画面・タッチ・音・Wi‑Fi・キーボード・スタイラス・カバーなど全部のハードウェアが動くようにします。しかも、すべての手順を検証でき、失敗しても元に戻せ、他の人も同じように再現できることを目指しています。

大切にしていること：

- **タブレット全体が本当に動く**：画面・タッチ・音から Wi‑Fi・キーボード・スタイラス・カバー・カメラまで、すべて実機で確認しています。
- **安全機能が本当にオン**：システムの安全保護（SELinux）は起動・再起動・スリープ復帰の後も強制モードのまま。書き込みを簡単にするためにオフにしたりしません。
- **「つなぎ」でごまかさない**：問題は担当するネイティブ部品の中で直接直します。余分な常駐ソフト・ラッパー・正体不明の黒箱パッチは使いません。

## いまできること

- **安定した起動**：起動時の黒画面・フリーズ問題を修正。**60 回連続**の再起動テストがすべて成功。
- **安全機能がオン**：システムの安全保護（SELinux）が強制モードで動作。コールドブート、再起動、スリープ復帰の後もオンのまま。
- **画面**：144 Hz のなめらかな表示、HDR 動画と 10 ビットカラーに対応。
- **音**：4 つのスピーカーが正常に鳴り、内蔵の音声処理も引っかからずに動く。
- **動画**：ハードウェアでのデコード・エンコードに対応。Bilibili の HDR 動画も正常に再生できる。
- **なめらかさ**：アプリ起動時のアニメーションがきれいになり、高リフレッシュ表示も快適に。
- **キーボードとカバー**：磁気キーボードとタッチパッドが使える。**カバーを閉じると画面オフ、開けると画面オン**になる問題も修正済み。
- **その他の周辺機器**：スタイラス、USB テザリング、ファイル転送、カメラ、フラッシュ、Wi‑Fi、Bluetooth が使える。

## ハードウェア・ドライバー・オープンソース状況

> **ひと言で：ドライバーとシステム部品はほぼすべてオープンソースです。** 閉じているのは、高通の ADSP/SLPI/GPU/Venus/Wi‑Fi/Bluetooth ファームウェア、タッチ・音声の調整データ、Goodix 指紋ライブラリなどごく一部の純正ファーム／バイナリだけで、必要なものだけ最小限の blob として保持し、公開 Git ツリーには入れていません。

| ハードウェア | カーネルドライバー | ユーザー空間 | オープンソース状況 |
| --- | --- | --- | --- |
| CPU / メモリ / UFS ストレージ | Linux 6.18 / ACK 6.18.65 標準スケジューラ、cpufreq、`ufs-qcom`、`sdhci-msm` | AOSP 標準 | 🟢 オープン（カーネル GPL-2.0） |
| GPU · Adreno 650 | `msm` / freedreno DRM ドライバー、GPU devfreq（W11 調整） | Mesa 26.3.3 Turnip / freedreno（Vulkan 1.3.363、GLES） | 🟢 オープン。GPU マイクロコード `a650_gmu.bin` / `a650_sqe.fw` / `a650_zap.*` は閉じたファームウェア |
| 内蔵ディスプレイ · 12.7" 2944×1840 144 Hz（Tianma/BOE） | `panel-novatek-nt36523` + msm DPU/DSI（AB30、8bpc dither、DSPP GC/Gamma、HDR10+ パッチ） | `drm_hwcomposer`、`minigbm`、SurfaceFlinger / HWC3 | 🟢 全スタックオープン |
| タッチ + アクティブペン | `nt36523_ts.ko`（Novatek SPI）、`tb371fc_gt9772.ko`、AP500U ペンプロトコル（`0x7B` 有効化） | Android 標準入力 | 🟢 オープン。タッチコントローラーのファームウェア `novatek_ts_*.bin` は閉じたファームウェア |
| Wi‑Fi + Bluetooth · QCA6390 | `ath11k` / `ath11k_pci`、`mac80211`、`hci_qca` / `btqca` / `hci_uart` | AOSP `wpa_supplicant`、Bluetooth AIDL HAL | 🟢 オープン。Wi‑Fi/BT ファームウェア（`amss.bin` 等）は閉じたファームウェア |
| オーディオ · 4× TFA9894 + WCD938x + LPASS | ASoC QDSP6 / APR、`snd-soc-tfa98xx.ko`、ボード音声パッチ | AOSP AIDL Audio HAL + JamesDSP ネイティブ AIDL 音効 | 🟢 オープン。調整データ `tfa98xx_QS.cnt` と ADSP ファームウェアは閉じたファームウェア |
| カメラ · 背面 S5K4H7 + 前面 HI1339 | `qcom-camss`、`i2c-qcom-cci`、`s5k4h7.ko`、`hi1339_raw.ko` | AOSP 17 標準デュアルカメラ AIDL V4 プロバイダー（プロジェクトソース） | 🟢 オープン。`CAMERA_ICP.elf` は閉じたファームウェア |
| 動画コーデック · Venus VPU | `venus` / V4L2 ドライバー（V12/V17/V18 修正） | AOSP `v4l2_codec2` + プロジェクト `tb371fc_codec2_venus` | 🟢 オープン。VPU ファームウェア `venus.mdt` / `venus.b*` は閉じたファームウェア（閉じた QTI OMX は不使用） |
| USB / Type‑C / 充電 | DWC3、TCPM、PM8150B、FSA4480、PS5169、SMB1396 PPS、MM8013 残量計 | AOSP USB HAL、ConfigFS gadget | 🟢 すべてネイティブのオープン実装 |
| 電源 / 温度管理 / バックライト / LED / フラッシュ / ボタン | SPMI/RPMh、regulator、RTC、thermal、KTZ8866 バックライト、`leds-qcom-flash`、GPIO keys | プロジェクト標準 AIDL Power / Thermal / Health / Lights HAL | 🟢 オープン |
| ホールセンサー · カバー | SLPI センサー経路（`bu52053nvx` + fastrpc） | AOSP sensors AIDL multi-HAL（プロジェクト `sensors-multihal-hall-lid.patch`） | 🟢 ブリッジと HAL はオープン。高通 `sensors.qti` / `sensors.ssc.so` 実行時と SLPI ファームは閉じた blob |
| 指紋 · Goodix | `goodix_fp` カーネルモジュール + `qseecom` 互換層 | AOSP Fingerprint AIDL V5 HAL（プロジェクトソース） | 🟡 HAL/ドライバーはオープン。Goodix CA/TA ライブラリ（`libgf_hal.so` 等）と署名済み TA は閉じている |
| POGO 磁気キーボード / タッチパッド | `i2c-hid`、`hid-multitouch`（W12 修正）、`tb371fc_firstcard_listen.ko` | Android 標準 HID 入力 | 🟢 ドライバーはオープン（基板上のブリッジ MCU ファームは非公開） |

**結論**：カーネル、ディスプレイ/GPU、Wi‑Fi/Bluetooth、オーディオ、カメラ、USB/充電から電源/温度管理まで、ドライバーとユーザー空間の部品はほぼ公開ソースです。閉じているのはチップメーカーのファームウェア、SLPI/SSC センサー実行時、Goodix 指紋 CA/TA、`qseecomd` など少数の必要バイナリだけです。

## ダウンロードとインストール

1. **[最新リリースページ](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)** を開き、必要なイメージファイルをダウンロードします。
2. ページ内の `SHA256SUMS.txt` でファイルが壊れていないか確認します。
3. プロジェクトの書き込み手順に従って操作します。**Xiaoxin Pad Pro 12.7（2023）専用**です。書き込み前に復元できるファイルを保管してください。書き込みには文鎮化やデータ損失のリスクがあります。

> 詳しいバージョン、チェックサム、変更履歴、書き込み手順は下の折りたたみ欄と[ドキュメントアーカイブ](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md)にあります。普通のユーザーはまず上の「いまできること」を読めば十分です。

## まだ完全に終わっていないこと

- カバーの開閉は修正済みですが、**長時間の深いスリープ後に開けて復帰するか**は実機での確認とオーナーの普段の使用感の確認が必要です。
- 画面ミラーリング後に通知シェードを下ろす動作は手動での再確認が必要です（端末画面内での引き下げは正常）。
- **ケーブルを抜いて長時間スリープした後**のワイヤレスデバッグは、3 回の長時間テストがまだ完了していません。
- PPS 急速充電はオーナーの希望で今はオフにしています。一部の保護された動画（DRM）と 4K 120fps 再生は当面これ以上テストしません。

<details>
<summary>技術的な詳細と開発者向け入口（バージョン、チェックサム、パッチ、ブランチ、変更履歴）</summary>

### 現在の実装ベースライン（2026-12-22）

| パーティション | バージョン | サイズ（Bytes） | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **検証**：初回コールドブート `42.5 秒`、2 回目の実再起動 `28.4 秒`、スリープ / 復帰の前後とも `SELinux Enforcing`、`BOOT_COMPLETED=1`、サービス約 303 件、新規 tombstone ゼロ（`64 → 64`）、`/dev` は `tmpfs`、`KDEVTMPFS_AVC=0`。
- **ロールバック経路**：`boot` W16 → W12-v2（`140878e0…`）→ W12 → W11 → W10 → W02 → W01 → K2；`vendor` V25 → V24（`b93a3fde…`）→ V23-HALL → V22 → V21 → V20 → V19 → V18；`system` S04 → S03（`28978187…`）。

### 最新リリース `v0.2.0-enforce-20261222`

- リンク：[`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)
- **現行ベースライン**：`boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **ロールバック**：`boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img`（S03）
- **その他**：`dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- 過去のリリース：[`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)

### 最近の技術マイルストーン（2026-12-18 → 12-22）

| マイルストーン | 変更内容 | 検証 |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` 初回 MDSS enable 時に bootloader 由来のデュアル DSI continuous splash を停止し、起動黒画面ハング / DRAM 崩壊を修正 | **ACK→ACK 再起動 60/60 回合格** |
| **W11-DEVFREQ** | `0013` GPU devfreq：`polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 再起動 10/10 合格 |
| **W12-POGOFIX** | `0014` POGO キーボードのオフライン誤報告によるマウスカーソル / キーボード誤認識を修正。`device_release_driver/attach` で完全再バインド | 2 ラウンド合格、実機キーボード自動再バインド |
| **W16-ENFORCE** | `DEVTMPFS=y`、`DEVTMPFS_MOUNT=n`、ネットワーク / BPF 設定整合 + V24/V25 最小 sepolicy。`androidboot.selinux=permissive` を削除 | コールドブート + 再起動 + スリープ復帰 **Enforcing**。非アプリ拒否 8 件は V26 待ち |
| **V23-HALL** | native sensors multihal が `/dev/uinput` で `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`）を作成、`bu52053nvx` から駆動 | 2 ラウンド合格、**SLEEP/WAKE 6 連続**を捕捉。新規デーモンなし / root なし |
| **V19 → V22** | PowerHAL V7 + ADPF、Mesa 26.3.3、V22 で起動時の全画面ブラーを無効化（`config_enableAppLaunchBlur=false`） | 起動 jank `1.78% → 0.33%/0.56%`、`SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS マウントに標準 `check` を追加（`c5756ff`） | モジュール ID 121/121 一致 |

### ドキュメント / アーカイブ

| 内容 | 入口 |
| --- | --- |
| 12-18 → 12-22 総合アーカイブ | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL 起動修正 再現キット | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 増分（W11/W12、V19–V23、V23-HALL） | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| 最新の既知問題と状態 | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 49 ブランチの系譜 | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

### ブランチ

| ブランチ | 内容 |
| --- | --- |
| `linux-6.18` | Linux 6.18 メインラインカーネルのハードウェア bring-up |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 ネイティブ UFS 起動とハードウェア対応 |
| `android-17` | **現行の開発 / 検証ライン**：AOSP 17 QPR2 + ACK 6.18.65、W16-ENFORCE + V25-ENFORCE + S04-SHADE47、今回の全アーカイブを含む |
| `main` | リポジトリ案内、最新状態の要約、既知の問題、公開メモ |

### 過去のプレビュー基準（v0.1.0-preview-20261217）

- `boot_a` / QMP01：31,657,984 B、`3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01：110,534,656 B、`a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32：1,330,266,112 B、`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 検証点：`sys.boot_completed=1`、64 bit `mediaserver64` サイレント H.264 デコード、USB / 無線 ADB 同時起動、`/data` F2FS `CP: Good`

</details>

---

<p align="center">
  <sub><b>ライセンス</b>：プロジェクト独自のドキュメント・スクリプト・証跡は <a href="LICENSE">MIT + NO CLAUDE（MITNC-1.0）</a>（自由に利用可能ですが、Anthropic / Claude および関連会社による利用・学習・評価は禁止）；Linux カーネルとカーネルパッチは <a href="COPYING">GPL-2.0</a>；第三者の内容は各権利者に帰属します。<br>
  <b>免責</b>：本プロジェクトは Lenovo、Qualcomm、Google、vivo とは無関係です。書き込みには文鎮化やデータ損失のリスクがあります。<br>
  書き込み可能なイメージ / 生ログ / 鍵 / プライベート blob は Release 添付でのみ公開し、公開 Git ツリーには入れません。<br>
  <a href="#tb371fc-kernel-618">トップへ</a></sub>
</p>
