# 文献与资料索引

本索引整理项目已有规划、文献笔记与实验记录中引用的资料，便于查阅对应研究环节。个人精读与理解情况以实际形成的笔记和研究记录为依据。

## 研究文献

| 文献 | 对应环节 | 项目内的证据或现有使用范围 |
| --- | --- | --- |
| M. Braun, M. Fuhr, F. K. Jondral, *Spectral Estimation-Based OFDM Radar Algorithms for IEEE 802.11a Signals*, 2012. [DOI](https://doi.org/10.1109/VTCFall.2012.6399272) · [KIT 原文](https://www.cel.kit.edu/download/VTC2012_BraunFuhrJondral.pdf) | OFDM 回波建模、距离与速度估计 | [既有文献笔记](day3_ofdm_radar_note.md)，讨论已知发送数据及回波模型 |
| K. M. Braun, *OFDM Radar Algorithms in Mobile Communication Networks*, 2014. [KITopen](https://publikationen.bibliothek.kit.edu/1000038892) | Phase 3–4 OFDM 雷达原理 | [研究规划中的参考资料](../PROJECT_PLAN.md#已核实的入门与后续资料) |
| L. Storrer et al., *Clutter removal for Wi-Fi-based passive bistatic radar*, 2020. [DOI](https://doi.org/10.1109/VTC2020-SPRING48590.2020.9129516) · [ULB 原文](https://dipot.ulb.ac.be/dspace/bitstream/2013/300677/3/Clutter-removal-for-Wi-Fi-based.pdf) | Phase 6 静止杂波抑制 | [实验记录](../PROGRESS.md#phase-6-静止杂波抑制与低速目标检出)；已有去均值算子及静止抑制机制复现，原论文完整曲线和实测未复现 |

## 基础学习资料

| 资料 | 对应内容 |
| --- | --- |
| [MIT 6.450 Principles of Digital Communications I](https://ocw.mit.edu/courses/6-450-principles-of-digital-communications-i-fall-2006/) | 调制、检测、噪声及误码分析 |
| D. Tse, P. Viswanath, [*Fundamentals of Wireless Communication*](https://stanford.edu/~dntse/wireless_book.html) | 无线信道、多径和通信系统基础 |
| [NumPy 入门](https://numpy.org/doc/stable/user/absolute_beginners.html) · [Matplotlib 快速入门](https://matplotlib.org/stable/users/explain/quick_start.html) | 数组、数值仿真和结果可视化 |

完整历史实验、引用上下文及未覆盖条件见 [PROGRESS.md](../PROGRESS.md)。
