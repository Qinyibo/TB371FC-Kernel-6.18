<div align="center">

# TB371FC Kernel 6.18

**Lenovo Xiaoxin Pad Pro 12.7 (2023) · SM8250-AC `kona` · Linux 6.18 / ACK 6.18.65 · Android 17 QPR2**

[![Android](https://img.shields.io/badge/Android-17%20QPR2-3DDC84?logo=android&logoColor=white)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/tree/android-17)
[![Kernel](https://img.shields.io/badge/Kernel-ACK%206.18.65-0B5FFF?logo=linux&logoColor=white)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/tree/android-17)
[![SELinux](https://img.shields.io/badge/SELinux-Enforcing-success)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)
[![Release](https://img.shields.io/github/v/release/Qinyibo/TB371FC-Kernel-6.18?label=release&color=blue)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)
[![License](https://img.shields.io/badge/License-GPL--2.0-yellow)](COPYING)

[简体中文](README.md) · [English](README.en.md) · [**日本語**](README.ja.md)

[⬇️ 最新リリース](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest) · [📚 アーカイブ](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) · [🧾 既知の問題](KNOWN-ISSUES.md) · [🌿 ブランチ](BRANCHES.md)

</div>

---

> **現在の状態（2026-12-22 実装）**：`W16-ENFORCE` + `V25-ENFORCE` + `S04-SHADE47` · **SELinux Enforcing** · コールドブート `42.5 秒` / 2 回目再起動 `28.4 秒` / スリープ復帰 合格 · 新規 tombstone ゼロ

## ✨ ハイライト

| 分野 | 現在の実装 |
| --- | --- |
| 🚀 **起動の信頼性** | W10-FINAL が起動時の黒画面ハング / DRAM スループット崩壊を解消：**ACK→ACK 再起動 60/60 回連続合格** |
| 🛡️ **セキュリティ** | **SELinux Enforcing**（W16-ENFORCE + V25-ENFORCE）、`/dev` は tmpfs、`KDEVTMPFS_AVC=0` |
| 🖥️ **ディスプレイ / HDR** | 144 Hz · AB30 10-bit 合成 · HDR10 / HLG / HDR10+（`[2,3,4]`、420.0 / 0.323 nits）· EGL 10-bit |
| 🎵 **オーディオ** | 4× TFA9894 スピーカー + **JamesDSP** ネイティブ AIDL マウント（Effect ID 19） |
| 🎬 **メディア** | Venus V4L2 HDR10+ · HEVC Main ハードウェアエンコード V11（HEVC 16/16 + AVC 10/10）· V18 CSD 修正 |
| ⚡ **性能 / 快適性** | PowerHAL V7 + ADPF · Mesa 26.3.3 / Vulkan 1.3.363（190 拡張）· W11 GPU devfreq · V22 起動ブラー無効化 |
| ⌨️ **周辺機器** | POGO キーボード / タッチパッド（W12-POGOFIX）· **ホールセンサー付きカバー開閉（V23-HALL 修正済み）** · USB テザリング / MTP / PTP · カメラ / フラッシュ / スタイラス |
| 🧰 **書き込みツール** | ワンクリック `flash-tb371fc.ps1` / `.sh` を最新ベースラインに同期。既定 `enforce`、`permissive` ロールバック可、DryRun / ロールバック演習合格 |

## 🚀 最新リリース

**[`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)** — *TB371FC 6.18 + Android 17 QPR2 — W16-ENFORCE / V25-ENFORCE / S04-SHADE47（2026-12-22）*

- **現行ベースライン**：`boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **ロールバック用イメージ**：`boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img`（S03）
- **その他**：`dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- 以前のリリース：[`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)（初回プレビュー：QMP01 / PNO01 / MEDIA32）

## 📦 現行実装ベースライン（2026-12-22）

| パーティション | バージョン | サイズ（Bytes） | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **検証済み**：初回コールドブート `42.5 秒`、2 回目の実再起動 `28.4 秒`、スリープ / 復帰の前後とも `Enforcing`、`BOOT_COMPLETED=1`、サービス約 303 件、新規 tombstone ゼロ（`64 → 64`）。
- **ロールバック経路**：`boot` W16 → W12-v2（`140878e0…`）→ W12 → W11 → W10 → W02 → W01 → K2；`vendor` V25 → V24（`b93a3fde…`）→ V23-HALL → V22 → V21 → V20 → V19 → V18；`system` S04 → S03（`28978187…`）。

## 🛠️ カーネル / システムの進捗（2026-12-18 → 2026-12-22）

| マイルストーン | 変更内容 | 検証 |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` 初回 MDSS enable 時に bootloader 由来のデュアル DSI continuous splash を停止し、起動黒画面ハング / DRAM スループット崩壊を解消 | **ACK→ACK 再起動 60/60 回合格** |
| **W11-DEVFREQ** | `0013` GPU devfreq：`polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 再起動 10/10 合格、`power_v2_probe` 失敗 0 |
| **W12-POGOFIX** | `0014` POGO キーボードのオフライン誤報告 / 起動時マウスカーソル / キーボード誤認識を修正。`device_release_driver/attach` で完全再バインド | 2 ラウンド合格、実機キーボード自動再バインド `status=0x03 online=1` |
| **W16-ENFORCE** | `DEVTMPFS=y`、`DEVTMPFS_MOUNT=n`、`NET_SCH_INGRESS=y`、`NET_CLS_BPF=y` + netfilter 7 項目を整合。V24/V25 最小 sepolicy | コールドブート + 再起動 + スリープ復帰すべて **Enforcing**。非アプリ拒否 8 件は V26 待ち |
| **V23-HALL** | native sensors multihal が `/dev/uinput` で `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`）を作成、`bu52053nvx` から駆動。sepolicy +1 行 | 2 ラウンド合格、Pass 2 で **SLEEP/WAKE 6 連続**を捕捉。新規デーモンなし / root なし |
| **V19 → V22** | PowerHAL V7 + ADPF · Mesa 26.3.3 · V22 で起動時の全画面ブラーを無効化（`config_enableAppLaunchBlur=false`） | 起動 jank `1.78% → 0.33%/0.56%`、`SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS マウントに標準 `check` を追加（`c5756ff`） | モジュール ID 121/121 一致、過去の再発ウィンドウを通過 |

> 詳細なパッチ・証跡・再現スクリプト：[`docs/a17-20261222-w10-final/`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) と [`docs/a17-20261222-p2p3/`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md)。W13–W16 の経緯はプライベート開発リポジトリと引き継ぎ文書 `HANDOFF-20261222.md` にあります。

## 📚 ドキュメント / アーカイブ

| 内容 | 入口 |
| --- | --- |
| 12-18 → 12-22 総合アーカイブ（状態 / 引き継ぎ / キュー / パッチ / 証跡） | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL 起動修正 再現キット | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 増分（W11/W12、V19–V23、V23-HALL） | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| 最新の既知問題と状態 | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 49 ブランチの系譜 | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

## 🌿 ブランチ

| ブランチ | 内容 |
| --- | --- |
| `linux-6.18` | Linux 6.18 メインラインカーネルのハードウェア bring-up（ディスプレイ、タッチ、Adreno 650、PCIe/WLAN、UFS など） |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 ネイティブ UFS 起動とハードウェア対応 |
| `android-17` | **現行の開発 / 検証ライン**：AOSP 17 QPR2 + ACK 6.18.65、W16-ENFORCE + V25-ENFORCE + S04-SHADE47、今回の全アーカイブを含む |
| `main` | リポジトリ案内、最新状態の要約、既知の問題、公開メモ |

## ⚠️ 確認待ち

- `#HALL`：V23-HALL は修正済み・2 ラウンド検証済み。**オーナーによる日常の開閉感覚**と**長時間 s2idle 深休眠後の開蓋復帰**は未確認。
- `#47`：実キャストミラーリング前 / 中 / 後の 3 段階手動確認（端末内通知シェードの引き下げは合格済み）。
- `#08D`：ケーブルを抜いた長時間スリープ（>10–60 分）3 ラウンドの無線 ADB と消費電力（短時間スリープ W02+V12 は合格）。
- `#10C`：PPS / SMB1396 は `enable=N` を維持（オーナー要望で一時停止）。
- SELinux V26 で非アプリ `permissive=0` 拒否 8 件の最小ルールを追加予定。`#24` Widevine / 4K120 などは P2 で凍結。

<details>
<summary>📜 過去のプレビュー基準（v0.1.0-preview-20261217）</summary>

- `boot_a` / QMP01：31,657,984 B、`3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01：110,534,656 B、`a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32：1,330,266,112 B、`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 検証点：`sys.boot_completed=1`、64 bit `mediaserver64` サイレント H.264 デコード、USB / 無線 ADB 同時起動、`/data` F2FS `CP: Good`

</details>

---

<div align="center">

**ライセンス**：[GPL-2.0](COPYING)（カーネルおよびカーネルパッチ）· ドキュメント / スクリプトは本プロジェクトの説明と再現用  
**免責**：本プロジェクトは Lenovo、Qualcomm、Google、vivo とは無関係です。書き込みには文鎮化やデータ損失のリスクがあります。  
書き込み可能なイメージ / 生ログ / 鍵 / プライベート blob は Release 添付でのみ公開し、公開 Git ツリーには入れません。

[⬆️ トップへ](#tb371fc-kernel-618) · [简体中文](README.md) · [English](README.en.md)

</div>
