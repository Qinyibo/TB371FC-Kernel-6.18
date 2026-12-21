from pathlib import Path
D=Path(__file__).resolve().parent
c=D.parent/'cam26'
src=(c/'packvendor.sh').read_text()
old='95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76'
h='ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4'
before='f7bb3ce730693a2d6cfe6077b513b21189a381f8c312c7bf3966dcf82cde80be'
src=src.replace('C="$Q/cam26"','C="$Q/photo26"').replace('f="$P/images/vendor-ug35.img"','f="$Q/cam26/vendor-CAM26-95b8b7ed.img"')
src=src.replace('ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5',old).replace('110538752','110542848')
src=src.replace(before,h).replace('0864845154b796e6375289798dfdddb73c54f70e649facf00e4fb8302d7a3686',before)
src=src.replace('8a72c258d300786a032ccca1c27c9a5c22eb871510552c211225ac05b834211c','17e49bc48a9c4425fc7d3b3e9cf4908f7a3c36f307b96cd4096e521c1b47d8b2')
src=src.replace('13d2425dfd76e871639eff301ad87a0e9294cceceeb178b4dd30c68da8521088','66f16a8107b7a6d7bfad7bf0f761934babd6ef19ff98b0b741aafc4a26e4da2a')
i=src.index('printf ',src.index('cat "$C/provider.bin"'));j=src.index('for p in "$svc"',i)
src=src[:i]+'''sha256sum "repl/$svc" | tee "$C/vendor-files.sha"
'''+src[j:]
src=src.replace('"$svc" "$ue" "$pol"','"$svc"').replace('target=$C/vendor-CAM26-','target=$C/vendor-PHOTO25-')
(D/'packvendor.sh').write_bytes(src.encode())
a=(c/'abi.py').read_text()
a=a.replace('try02/service.stripped','focus2/service.stripped').replace('try01/service.stripped','focus1/service.stripped').replace(before,h).replace("('CamssSensor.cpp','CamssSensor.h','main.cpp','Android.bp')","('main.cpp','Android.bp')").replace("Path('patched')","Path('joined')")
(D/'abi.py').write_bytes(a.encode())
