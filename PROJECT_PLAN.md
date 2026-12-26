# 6G-ISAC-Lab 科研总体规划

## 研究定位

面向智能交通，研究一套 OFDM 发送波形如何同时支持数据传输和目标距离、径向速度估计，以及带宽、子载波间隔、观测时长和信道条件如何影响两类性能。以单路侧基站、单天线、单通信接收端、单感知目标为首个场景，逐步验证到多径、多目标与高速移动。基线使用 NumPy、SciPy 和 Matplotlib。

工程研究重点是通信和感知参数、指标与适用条件之间的联系。在简化基线基础上，通过可复现的参数对照寻找失效机制，例如高速移动何时使忽略载波间干扰的近似失效，以及相干杂波对低速目标检出的影响。实验结论应限定在实际验证的模型及参数范围内。

原本科培养计划以信号与系统及 DSP 基础为起点，逐步学习 NumPy、噪声方差、能量归一化、BER、循环前缀、信道均衡及距离–多普勒处理，服务于北京交通大学本部工程硕博申请。个人掌握情况以实际完成的独立研究记录为准，参见[贡献与证据说明](docs/CONTRIBUTIONS.md)。

## 当前状态（2026-12-26 更新）

Phase 0–7 已完成原定软件与参考 RTL 工程验收。Phase 7D 的验收覆盖软件位真模型、RTL 参考实现和参考器件内部时序，持续端到端吞吐、外存控制器、系统调度和上板实测仍待验证。当前工作停留在已完成的 Phase 0–7 成果整理与复现维护，后续研究另行确定。原 Phase 0–7 路线和实验规划作为历史依据保留。

## 6–12 个月原始路线（Phase 0–7）

| 阶段与建议时间 | 依赖与主要任务 | 交付与进入下一阶段的条件 |
| --- | --- | --- |
| Phase 0 · 第 1 周 | CPU Notebook、科学计算、Git、资料索引 | 在全新 Jupyter 或 Colab CPU 内核复现两组 FFT，核对数值、图轴和 Git 差异，并完成来源可追溯的文献笔记 |
| Phase 1 · 第 1–2 月 | 通过 Phase 0。BPSK、QPSK、16QAM、IQ、AWGN、瑞利与多径入门、BER/SER 蒙特卡洛仿真 | 星座图与 BER 曲线，包括归一化和噪声方差说明。仿真与理论的一致性按样本量和统计波动验证 |
| Phase 2 · 第 2–3 月 | 通过 Phase 1。IFFT/FFT、CP、多径、导频与估计、ZF/MMSE、频偏与多普勒 | 完整 OFDM 收发实验，理想条件正确恢复比特，满足 CP 和同步假设时验证均衡，比较 CP 和估计方案 |
| Phase 3 · 第 3–4 月 | 基线整合安排在 Phase 2 之后。回波、匹配滤波、距离与多普勒处理、窗函数与补零，逐步扩展到多目标和 CFAR | 距离–多普勒谱和可手算单目标测试，记录估计误差、FFT 栅格宽度及无模糊范围 |
| Phase 4 · 第 4–6 月 | 通信与感知基线均通过验证。同一波形连接两个接收分支 | 通过下列 MVP 验收，再研究带宽、子载波间隔、符号数、调制、SNR 和资源分配。按定义报告 BER/SER/EVM、频谱效率及感知 RMSE、检测率和虚警率，吞吐率按适用条件记录 |
| Phase 5 · 第 6–8 月 | 通过 Phase 4。高速移动、多目标、时变、多径、NLOS、遮挡和杂波 | 简化模型与复杂场景的对照结果。按需求选用 Sionna、射线追踪、公开数据或 3GPP 模型，启用前核对官方版本和兼容性 |
| Phase 6 · 第 8–12 月 | 根据已复现结果和导师方向收敛到一个研究问题 | 复现至少一篇相关论文或公开基准，统一对照条件，记录适用时的消融、泛化、复杂度与负结果 |
| Phase 7 · 可选 | 理论、仿真、时间和设备条件成熟 | 按选题验证 SDR/GNU Radio、FPGA 实时 FFT 或定点误差 |

月份是建议窗口。第 6 个月的目标是打通可复现的通感基线，后续复杂场景与论文复现按实际进度安排。

## 原 Phase 0–1 启动计划（历史记录）

2026-12-19 起，Phase 0 采用科研工程验收。由协作者完成运行、修改、核验和记录。

| 时间 | 核心任务 | 实现与核验 | 可检验的结果 |
| --- | --- | --- | --- |
| 第 1 天 · 35–45 分钟 | 在 CPU Notebook 对比输入为 64 Hz 和 128 Hz 的正弦与 FFT | 比较理论频点与实测峰值，标注坐标轴 | 从全新内核运行，频谱峰分别出现在 64 Hz 和 128 Hz |
| 第 2 天 · 25–35 分钟 | 核对已有仓库历史和本次实验变更 | 查看工作区和暂存差异，记录本地提交 | 用 `git log -1` 和 `git show --stat HEAD` 复核提交和文件 |
| 第 3 天 · 25–35 分钟 | 读一篇 OFDM 雷达论文的摘要，记录研究问题、模型假设或设置、一个待验证问题 | 核对出处和正文对应章节 | 一条可追溯的文献笔记、一份可重跑 Notebook、一次可查询提交 |
| 第 4–7 天 · 机动 | 从全新内核复跑 Notebook，解释峰值移动和频率间隔 | 比对两次记录并执行数值自检 | 两次均得到相同峰值和 8 Hz 间隔，记录通过条件与运行环境 |
| 第 8–14 天 | 通过 Phase 0 后，手算 4 个比特的 BPSK 映射和判决，复跑有噪声版本 | 提供最小 BPSK Notebook、无噪声测试和 AWGN 推导 | 4 个手算判决与代码一致，无噪声 BER 为 0 |
| 第 15–21 天 | 解释判错条件、噪声方差、$E_b/N_0$ 与 BER，修改一个仿真参数 | 构建理论曲线、固定种子、输出误码数和统计区间 | 有可复现的理论与仿真对照，能指出误差最多来自哪里 |
| 第 22–30 天 | 重跑参考实验并写实验结论，时间允许时比较 QPSK 或 16QAM 星座 | 复核图表、实验日志和重跑步骤，检查能量归一化 | 一份可重跑的 BPSK 基线、图和实验记录，扩展任务随完成情况记入进度 |

第一天的自检用 128 个采样点，采样率 1024 Hz，频率间隔为 8 Hz。以下为 64 Hz 基准代码。两组输入、图轴及结果分析见 [FFT 验证 Notebook](phase0/day1_sine_fft_starter.ipynb)。

```python
import numpy as np
import matplotlib.pyplot as plt

sample_rate_hz, count, frequency_hz = 1024, 128, 64
time_s = np.arange(count) / sample_rate_hz
samples = np.sin(2 * np.pi * frequency_hz * time_s)
frequencies_hz = np.fft.rfftfreq(count, d=1 / sample_rate_hz)
magnitude = np.abs(np.fft.rfft(samples))
print("Peak (Hz):", frequencies_hz[np.argmax(magnitude)])
_, axes = plt.subplots(1, 2, figsize=(9, 3))
axes[0].plot(time_s, samples)
axes[1].plot(frequencies_hz, magnitude)
plt.show()
```

第 2 天核对远端跟踪分支和本地历史，用 `git status --short`、`git diff --cached` 审查实验变更，提交后用 `git show --stat HEAD` 核对范围。

首个通信实验在 Phase 1 进行。采用实值基带、无编码、每个符号 1 比特的 BPSK，映射 $x=1-2b$，将 $E_b$ 归一化为 1。接收模型为 $y=x+n$，其中 $n$ 为零均值实高斯噪声、方差 $N_0/2$，按零门限判决，理论 BER 为 $Q(\sqrt{2E_b/N_0})$。先跑无噪声小例子，再增加样本量、记录每个信噪比下的比特数和误码数，结合统计区间解释曲线差异。

## Phase 4 首版通感 MVP

路侧基站发送一帧 OFDM 符号，单个通信终端通过单位增益 AWGN 信道恢复数据，基站用同一发送帧的已知符号估计单个点目标。采用基带、完美同步、单站往返时延落在 CP 内、小多普勒下忽略符号内载波间干扰的假设，忽略自干扰、遮挡和杂波。

设第 $m$ 个 OFDM 符号的第 $k$ 个子载波数据为 $X[k,m]$，单目标回波的频域近似为

$$
Y_{\mathrm{s}}[k,m] =
\alpha X[k,m]\exp(-j2\pi k\Delta f\tau)
\exp(j2\pi mT_{\mathrm{sym}}f_D) + W[k,m].
$$

其中 $\tau=2R/c$ 为秒，$f_D=2v/\lambda$ 为 Hz，约定 $v>0$ 表示接近。$R$ 为距离（m），$v$ 为径向速度（m/s），$c$ 为传播速度（m/s），$\lambda$ 为波长（m），$\Delta f$ 为子载波间隔（Hz），$T_{\mathrm{sym}}$ 为含 CP 的符号周期（s），$\alpha$ 为复反射系数，$W[k,m]$ 为噪声。首个基线使用连续子载波、非零发送符号和矩形窗。用 $Y_{\mathrm{s}}[k,m]$ 除以同一位置的 $X[k,m]$，沿子载波维做 IFFT、沿慢时间维做 FFT。

验收使用同一发送帧。无噪声通信 BER 为 0，无噪声栅格内单目标落在预期的距离和速度索引。在无噪声、无模糊的栅格外单目标案例中，分别检查距离与速度误差是否在各自半个 FFT 栅格内，浮点容限随实现记录。带噪声测试记录 BER、估计误差与全部参数，提供至少一张距离–多普勒图和可重跑命令。建议先用固定结构及已验证的参数做基线，再分别改变带宽和观测时长。模型与参数在进入该阶段前复核。

## 风险与复现

- 时间风险。按阶段验收，考试周随课程调整。设计参数扫描前先验证一个可手算输入。
- 技术风险。优先检查 FFT 轴号、归一化、信噪比单位、往返系数和速度符号。记录 CP 和小多普勒假设在哪些测试条件下成立。
- 科研风险。理论预期、实际结果和模型局限分别标明。比较方案前固定对照条件，记录随机种子、软件版本、执行命令及代码版本，保留负结果。重复仿真时记录样本量和统计波动。

## 已核实的入门与后续资料

- Phase 0 实操，依次练代码单元、数组和画图。[Google Colab](https://developers.google.com/colab) · [NumPy 入门](https://numpy.org/doc/stable/user/absolute_beginners.html) · [Matplotlib 快速入门](https://matplotlib.org/stable/users/explain/quick_start.html)
- Phase 1–2，挑星座图、信号检测、AWGN 和无线信道相关章节。[MIT 6.450 Principles of Digital Communications I](https://ocw.mit.edu/courses/6-450-principles-of-digital-communications-i-fall-2006/) · [Tse 与 Viswanath《Fundamentals of Wireless Communication》](https://stanford.edu/~dntse/wireless_book.html)
- 三天准备期先读摘要。Phase 3–4 再读系统和回波建模。Martin Braun、Manuel Fuhr、Friedrich K. Jondral，IEEE VTC Fall 2012，DOI 10.1109/VTCFall.2012.6399272。[论文原文](https://www.cel.kit.edu/download/VTC2012_BraunFuhrJondral.pdf)
- Phase 3–4 参考 Klaus Martin Braun 的 KIT 博士论文 *OFDM Radar Algorithms in Mobile Communication Networks*，2014，DOI 10.5445/IR/1000038892。[KITopen](https://publikationen.bibliothek.kit.edu/1000038892)
- Phase 5 备查信道模型和射线追踪的工具。[NVIDIA Sionna 官方仓库](https://github.com/NVlabs/sionna)

日常进度和实验记录见 [PROGRESS.md](PROGRESS.md)。

