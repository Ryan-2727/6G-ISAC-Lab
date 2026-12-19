# 第 3 天 · OFDM 雷达文献笔记

Martin Braun、Manuel Fuhr、Friedrich K. Jondral，*Spectral Estimation-Based OFDM Radar Algorithms for IEEE 802.11a Signals*，IEEE VTC Fall 2012，DOI `10.1109/VTCFall.2012.6399272`。[KIT 论文原文](https://www.cel.kit.edu/download/VTC2012_BraunFuhrJondral.pdf)

## 研究问题

作者考察能否复用常见的 IEEE 802.11a OFDM 通信信号，通过谱估计从回波中获取目标距离和相对速度（摘要、§I）。

## 模型假设或设置

系统在接收端使用已知的发送数据，仿真将目标回波建模为延时、多普勒频移和衰减后的副本并叠加 AWGN（§II–III）。

## 一个待验证问题

进入感知仿真阶段后，在相同信噪比和回波模型下，改变有效带宽对同速双目标的最小可分辨间距有多大影响？
