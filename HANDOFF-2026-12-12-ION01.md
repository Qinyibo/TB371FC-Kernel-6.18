[[TB371FC-M3-REPORT]] 8b224300f 与 06d76199a 验证双 ABI 原生 memfd 和 8 GiB RAM，664414567 源码替换 first stage 旧 QSEECom。ION01 + SVC03，boot_a 40935424 字节回读 f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493，vendor 未写。实机系统堆经 DMA 分配成功，普通 ION 被正确拒绝。A 启动成功，早挂载 4 ms。RAM 候选 KMI 不匹配禁刷。剩余相机与 Widevine 重启，策略及 C2 硬解待验。仅本地提交。
本地提交 66441456766d5389df211e6eb7d7dfa716866e39
