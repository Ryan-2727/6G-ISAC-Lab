# 6G-ISAC-Lab

面向智能交通的 OFDM 通信感知一体化（ISAC）仿真研究。从共享通信波形出发，探索多径、高速移动和相干杂波对通信误码率、目标检测及距离–速度估计的影响，并研究接收端杂波抑制算法的定点实现。

目前研究重点是动态相干杂波中的低速目标检测，主要方法为因果对称性门控相位斜率补偿（`ASYM_F99`）。现有研究以单站、单天线合成回波为基础。

## 主要结果

### 低速目标检测与杂波抑制

在 Phase 6 的完全相干杂波、跨帧走动场景中，`ASYM_F99` 相比无对称性门控的相位补偿提高了确认检出率，同时降低目标误吸收与空场局部虚警。

| 方法 | 确认检出率 | 目标误吸收率（> 1 dB） | 空场局部虚警数 |
| --- | ---: | ---: | ---: |
| 单参考在线配准 | 61.91% | 0.00% | 2,838 |
| 原历史保护（OLD） | 30.42% | 28.47% | 60 |
| 无对称性门控的相位补偿（NEW） | 42.70% | 19.58% | 980 |
| ASYM_F99 | **54.74%** | **8.64%** | **60** |

试验采用 28 GHz 载频、512 个子载波、120 kHz 子载波间隔、256 个 OFDM 符号。每种方法统计 86,016 帧目标评估及 609,280 个独立空场局部待检测单元（CUT），来自 8 个随机组，组内帧与 CUT 存在相关性。单参考的检出率更高，后续还需在独立随机组和可比实测虚警率下评价算法收益。

![低速目标检测、误吸收和虚警对照](phase6/isac_symmetry_gated_guard_comparison.png)

[算法实现](phase6/ofdm_isac_symmetry_gated_guard.py) · [原始统计](phase6/isac_symmetry_gated_guard_summary.csv) · [泛化与复杂度实验](phase6/ofdm_isac_phase6_generalization_complexity.py)

### 定点与 FPGA 参考实现

- 混合精度方案 `ema_template20` 在 96 个汇总配置与 768 个逐随机组配置上通过规定误差指标。
- 整数 RD 前端验证覆盖 704 条轨迹的 84,480 帧，最大 RMSE 为 0.00020013，最大分量误差为 1 LSB，原场景无饱和。闭环复查发现 4 次新增漏检，均位于已知 F99 临界轨迹。
- ECP5-85F 上六通道 RD 与 ASYM_F99 自适应顶层的布线 Fmax 分别为 108.73 MHz 和 104.69 MHz。100 MHz 下 RD 的无停顿及压力延迟分别为 2.880 ms 和 3.587 ms，压力场景超过 3.1 ms 帧间隔。持续端到端吞吐、外存调度和板级实测仍待验证。

[定点性能汇总](phase7/phase7b/mixed_precision_summary.csv) · [位真整数链路](phase7/phase7c/) · [FPGA 参考实现与复现](phase7/phase7d/README.md)

## 运行实验

基础实验使用 Python、NumPy、SciPy、Matplotlib 和 Jupyter Notebook。以下命令以 Windows PowerShell、Python 3.11 为例，在仓库根目录执行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name isac-lab --display-name "Python (ISAC Lab)"
```

使用支持 Jupyter 的编辑器打开 [共享帧 OFDM-ISAC Notebook](phase4/ofdm_isac_mvp.ipynb)，选择上述内核并运行各单元。可先从 [FFT 实验](phase0/day1_sine_fft_starter.ipynb) 或 [OFDM 收发](phase2/ofdm_minimal.ipynb) 熟悉信号处理链路。

复跑数字通信基线及其理论对照。脚本检查原始计数、理论值和保存的图表，瑞利衰落的实测噪声方差浮点容限为 $10^{-12}$：

```powershell
.\.venv\Scripts\python.exe phase1/verify_baselines.py
```

运行全仓回归测试（2026-12-26 实测 49 项全部通过，Phase 7C 整数参考核需要 Windows .NET Framework 64 位 C# 编译器）：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Phase 6 大规模配对实验及 Phase 7 硬件验证的参数、历史运行环境和命令见 [实验记录](PROGRESS.md) 与 [Phase 7D 复现说明](phase7/phase7d/README.md)。历史参考环境为 Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2。完整硬件实验另需 C#、Numba、Icarus Verilog、Yosys 和 nextpnr-ecp5。

## 实验索引

| 阶段 | 主题 | 代表入口或结果 |
| --- | --- | --- |
| [0](phase0/) | FFT 与频点验证 | [Notebook](phase0/day1_sine_fft_starter.ipynb) |
| [1](phase1/) | BPSK、QPSK、16QAM、AWGN 与衰落信道 | [AWGN BER](phase1/bpsk_awgn_ber.png) · [16QAM BER/SER](phase1/qam16_awgn_ber_ser.png) |
| [2](phase2/) | OFDM 收发、信道估计、ZF/MMSE 与频偏 | [OFDM Notebook](phase2/ofdm_minimal.ipynb) · [频偏与多普勒](phase2/ofdm_cfo_doppler.ipynb) |
| [3](phase3/) | 单站感知、距离–多普勒处理与 CA-CFAR | [感知 Notebook](phase3/ofdm_sensing_baseline.ipynb) · [RD 谱](phase3/sensing_rd_maps.png) |
| [4](phase4/) | 共享波形与资源、带宽及观测时长对照 | [ISAC Notebook](phase4/ofdm_isac_mvp.ipynb) · [RD 谱](phase4/isac_range_doppler.png) |
| [5](phase5/) | 高动态、多径、多目标及遮挡 | [高速 ICI](phase5/ofdm_isac_high_mobility.py) · [遮挡与杂波](phase5/ofdm_isac_blockage_clutter.py) |
| [6](phase6/) | 杂波建模、配准、目标保护及 ASYM_F99 | [机制诊断](phase6/ofdm_isac_mismatch_diagnosis.py) · [门控算法](phase6/ofdm_isac_symmetry_gated_guard.py) |
| [7](phase7/) | 定点分析、混合精度、位真整数链路与 RTL | [精度扫描](phase7/ofdm_isac_fixed_point.py) · [FPGA 参考实现](phase7/phase7d/README.md) |

`tests/` 保存自动化回归测试，`notes/` 保存文献研读记录。各阶段目录同时保存相应仿真脚本、图表和统计 CSV。

## 研究进展与局限

截至 2026-12-26，Phase 0–7 已完成原定软件与参考 RTL 验证，现进入 Phase 8A。2027 年上半年计划重点开展 F99 统计门限的经验检验、外部算法公平对照、独立随机组验证和新场景泛化，形成论文初稿。Phase 8 实验及独立学习任务尚未完成。

[研究计划](PROJECT_PLAN.md) · [实验日志与复现记录](PROGRESS.md) · [Phase 8 研究设计及独立训练安排](PROJECT_PLAN.md#phase-8-asym_f99-论文级验证与独立科研训练)
