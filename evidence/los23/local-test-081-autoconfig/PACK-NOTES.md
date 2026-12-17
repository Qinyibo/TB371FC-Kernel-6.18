# test-081 pack evidence (2026-11-30, Asia/Shanghai)

Packed recovery (Windows candidate):
`<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-081-autoconfig\tb371fc-android16-firststage.img`

- bytes: 80596992
- SHA-256: `2a1dde7c31f250c043e6cb1d953004d3bd2c05221551f697079445a5429fe507`

Vendor:
`<HOST-HOME>\Documents\Codex\deepseek-bridge\workspaces\tb371fc-graphics-vendor\images\vendor-graphics-v2.raw`

- bytes: 537067520
- SHA-256: `621a5f3ed935d25d75a5e76c816de0ed1b1adaef8fcb9350469080f6372f069c`

image-list vendor line (name, gz size, raw sha256):

```
vendor 399337849 621a5f3ed935d25d75a5e76c816de0ed1b1adaef8fcb9350469080f6372f069c
```

The first column is `vendor` (077 convention). Stage-2 `init` remaps that name to the TF file `$sd_payload/vendor-graphics-v2.raw` (two occurrences: SD sample verify and `losetup -r /dev/loop1`). v1 references in this init: 0.

Kernel Image, board.dtb, and cmdline are byte-identical to local-test-077-graphics-vendor. Pack script: `_run-081-pack.sh` in this directory (uses existing `los23-pack-local.sh`; does not use the unsafe `los23-test-081-pack.sh` filename mapping). Autoconfig sources: `stage-081/`.

This commit does not include the recovery or vendor image blobs.
