# 音频候选

`oem-audio-facts.dtsi` 把原厂基址和 compatible 收成一棵禁用的树，方便 dtc 核对数字没有抄错。

它不是补丁，不能拷进 ACK 板级 DTS。上游 `sm8250` 声卡还要时钟、供电和 pinctrl，这些在 DTBO 反编译里是未解析 phandle。

TFA9894 不在这个文件里。

状态：静态检查通过。编译通过：否。真机待验收：清点脚本。
