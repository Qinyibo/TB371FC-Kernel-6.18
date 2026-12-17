# TB371FC LineageOS / 4.19 离线参考

归档日期为 2026 年 11 月 28 日。三个目录都是浅克隆，保存了下表提交的完整 Git 树。

| 目录 | GitHub 来源 | 分支或标签 | 提交 |
| --- | --- | --- | --- |
| android_device_lenovo_TB371FC | Xpsoted/android_device_lenovo_TB371FC | lineage-20.0 | 659652b590557d01107372537110b4ac3032d708 |
| linux_kernel_lenovo_tb371fc | bampudding/linux_kernel_lenovo_tb371fc | main | b1d4656796d72d75b0daf716d15e8ecfd671c3e0 |
| linux_kernel_lenovo_tb371fc | bampudding/linux_kernel_lenovo_tb371fc | tb371fc-final-20261010 | 4416aa085a4d2889d08e80059af7b93dff8aa3fd |
| LineageOS_TB371FC_gsi | Sparxikle/LineageOS_TB371FC_gsi | 15 | 1647e3ed51d744ad08f30cec61f8c7ec749d83d0 |

三份克隆均通过 Git 对象完整性检查。设备树和内核仓库中部分路径仅大小写有别。macOS 工作树每组只检出其中一个路径，完整文件仍保存在 Git 树中，可从提交用 git archive 导出到区分大小写的 SSH 服务器工作区。

从对应标签的 [GitHub Release](https://github.com/bampudding/linux_kernel_lenovo_tb371fc/releases/tag/tb371fc-final-20261010) 取得 vendor 资产和发布方校验清单。vendor-b-final-erofs.img 为 485,056,512 字节，已按上游 SHA256SUMS.txt 核验，SHA-256 为 fc52e85c6259cc0e634a6f481a07e48daf459ca0abc9ca4ebfe913c60a57303f。
