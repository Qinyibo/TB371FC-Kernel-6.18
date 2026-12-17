# test-081-r2 pack evidence (2026-11-30 ~23:24 Asia/Shanghai)

## Fixes in this rebuild
1. `tb371fc-autoconfig.sh` line 85: `echo <unset>` -> `echo '<unset>'` (shell syntax).
2. PDB fixture: `apply_pdb` / `verify_pdb` only accept an existing FRP symlink when it resolves to `/dev/block/loopN` whose `loop/backing_file` matches `/data/local/tmp/tb371fc-pdb.*/pdb-test.raw`. Pre-existing FRP links onto real UFS are replaced, not reused.

Host source: `deepseek-bridge/workspaces/tb371fc-graphics-vendor/scripts/stage-081/tb371fc-autoconfig.sh`
Packed into vendor and verified `cmp` identical.

## New vendor
- `...\images\vendor-graphics-v2r2.raw` (also currently at `vendor-graphics-v2.raw` after rebuild overwrite)
- bytes: 537067520
- SHA-256: `3c51c02dfe12adeef339173f2b76138c5fd0a76966b5dbb09908fd60b8ad1bc5`
- Do NOT use previous unfixed SHA `621a5f3ed935d25d75a5e76c816de0ed1b1adaef8fcb9350469080f6372f069c`.

## New recovery
- `...\outputs\tb371fc-linux618-android16\local-test-081-autoconfig-r2\tb371fc-android16-firststage.img`
- bytes: 80596992
- SHA-256: `9224a76c89721ccb9c5b02703058858d365475afd24e1f0f4569ddc54123fef9`
- Do NOT use previous unfixed SHA `2a1dde7c31f250c043e6cb1d953004d3bd2c05221551f697079445a5429fe507`.

## image-list
```
data 158011760 67bb43eeee88ce85f06e042accc80486666cc74f7973325c6794da5bf4235707
system 1334271980 6bcc3cc42f832a844d00f5204535e09346fd314635df784a42f8d7d227ef7567
vendor 399337714 3c51c02dfe12adeef339173f2b76138c5fd0a76966b5dbb09908fd60b8ad1bc5
```
Stage-2 init still remaps logical `vendor` to TF `$sd_payload/vendor-graphics-v2.raw`.
Image/DTB/cmdline unchanged vs prior 081/077.
