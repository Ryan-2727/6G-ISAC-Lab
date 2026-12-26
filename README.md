# 6G-ISAC-Lab

[![Research regression](https://github.com/Ryan-2727/6G-ISAC-Lab/actions/workflows/regression.yml/badge.svg)](https://github.com/Ryan-2727/6G-ISAC-Lab/actions/workflows/regression.yml)

面向智能交通的 OFDM 通信感知一体化（ISAC）仿真研究。从共享通信波形出发，探索多径、高速移动和相干杂波对通信误码率、目标检测及距离–速度估计的影响，并研究接收端杂波抑制算法的定点实现。

目前研究重点是动态相干杂波中的低速目标检测，候选方法为因果对称性门控相位斜率补偿（`ASYM_F99`）。现有研究以单站、单天线合成回波为基础，主要性能结论仍待独立数据与文献方法对照验证。

## 主要结果

### 共享帧距离–多普勒感知

![共享 OFDM 帧在无噪及带噪条件下的单目标距离–多普勒谱](phase4/isac_range_doppler.png)

Phase 4 原始实验图，比较无噪条件与感知输入 SNR −34 dB 下的一次代表性合成回波。标记给出目标真值及估计峰值。

### 低速目标检测与杂波抑制

在 Phase 6 的完全相干杂波、跨帧走动场景中，`ASYM_F99` 相比无对称性门控的相位补偿提高了确认检出率，同时降低目标误吸收与空场局部虚警。

![完全相干杂波跨帧走动场景的七方法检出、误吸收及局部标记率对照](docs/figures/phase6_archived_comparison.png)

图中全部指标由既有归档 CSV 的计数与分母直接绘制，涵盖相同场景下的七种方法。[图表生成脚本](phase6/plot_archived_comparison.py)

| 方法 | 确认检出率 | 误吸收率（> 1 dB） | 空场局部虚警数 | 移除当前目标后局部标记数 |
| --- | ---: | ---: | ---: | ---: |
| 单参考在线配准 | 61.91% | 0.00% | 2,838 | 33,994 |
| 未保护分路径配准 | 30.45% | 28.47% | 60 | 894 |
| 原历史保护（OLD） | 30.42% | 28.47% | 60 | 894 |
| 无对称性门控的相位补偿（NEW） | 42.70% | 19.58% | 980 | 16,386 |
| ASYM_F99 | 54.74% | 8.64% | 60 | 2,163 |
| F995 门限消融 | 54.69% | 8.79% | 60 | 1,983 |
| TRI_MED 消融 | 22.73% | 12.83% | 63 | 668 |

试验采用 28 GHz 载频、512 个子载波、120 kHz 子载波间隔、256 个 OFDM 符号、3.1 ms 跨帧间隔。数据为既有 8 个随机组的四种初相偏移、第 65–120 帧的汇总。前两项率的分母为每种方法 86,016 帧评估；空场虚警及移除当前目标后局部标记的分母分别是 609,280 和 7,311,360 个局部待检测单元（CUT）。组内帧与 CUT 存在相关性。

确认检出定义为在真值关联范围内有目标时检出、移除当前目标且保持接收器历史时不出现同位置检出的帧。误吸收率统计目标功率受历史背景更新衰减超过 1 dB 的帧。空场虚警与移除当前目标后局部标记分别反映空场流和含目标历史的反事实评价。

单参考的检出率最高，ASYM_F99 与 OLD 的空场虚警数相同，但移除当前目标后局部标记更多。F99 使用指数加权有效样本数对应的近似 F 分布门限，实际门控率待检验。当前结果来自开发用合成场景，仍需独立随机组和可比实测虚警率下的评价。

[四种保护/消融方法的组间中位数与最小–最大范围图](phase6/isac_symmetry_gated_guard_comparison.png) · [算法实现](phase6/ofdm_isac_symmetry_gated_guard.py) · [汇总数据](phase6/isac_symmetry_gated_guard_summary.csv) · [逐组数据](phase6/isac_symmetry_gated_guard_groups.csv) · [泛化与复杂度实验](phase6/ofdm_isac_phase6_generalization_complexity.py)

### 定点与 FPGA 参考实现

- 混合精度方案 `ema_template20` 在 96 个汇总配置与 768 个逐随机组配置上通过规定误差指标。
- 整数 RD 前端验证覆盖 704 条代表轨迹的 84,480 帧，匹配网格由已有 RD 域数据逆变换重构，最大 RMSE 为 0.00020013（归一化幅度），最大分量误差为 1 LSB（Q18 F11），原场景无饱和。闭环复查发现 4 次新增漏检，均位于已知 F99 临界轨迹。
- ECP5-85F 上六通道 RD 与 ASYM_F99 自适应顶层的布线 Fmax 分别为 108.73 MHz 和 104.69 MHz。100 MHz 下 RD 的无停顿及压力延迟分别为 2.880 ms 和 3.587 ms，压力场景超过 3.1 ms 帧间隔；两模块合计 DSP 为 162/156。外部增益参数的完整供给、持续端到端吞吐、外存调度和板级实测仍待验证。

[定点性能汇总](phase7/phase7b/mixed_precision_summary.csv) · [位真整数链路](phase7/phase7c/) · [FPGA 参考实现与复现](phase7/phase7d/README.md)

## 运行实验

基础实验使用 Python、NumPy、SciPy、Matplotlib 和 Jupyter Notebook。以下命令以 Windows PowerShell、Python 3.11 为例，在仓库根目录执行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows-py311.txt
.\.venv\Scripts\python.exe -m pip check
```

使用支持 Jupyter 的编辑器打开 [共享帧 OFDM-ISAC Notebook](phase4/ofdm_isac_mvp.ipynb)，选择项目虚拟环境并运行各单元。共享模型可以直接从 [phase4/isac_model.py](phase4/isac_model.py) 导入。

复跑数字通信基线及其理论对照，脚本自动使用当前 Python 解释器运行独立 Notebook 内核。跨绘图环境可使用 `--numeric-only`，核对数值并检查 PNG 可读性。

```powershell
.\.venv\Scripts\python.exe phase1/verify_baselines.py
```

运行全仓回归测试。2026-12-26 在全新 Windows 环境验证 51/51 项通过。Phase 7C 整数参考核需要 Windows .NET Framework 64 位 C# 编译器，其他平台跳过此编译测试。归档检查与完整实验重跑的区别见[复现指南](docs/REPRODUCE.md)。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

历史参考环境为 Python 3.11.8，已固定 Python 直接依赖及 Windows x64 完整依赖清单。完整硬件实验另需 C#、Numba、Icarus Verilog、Yosys 和 nextpnr-ecp5。

[Windows / Linux 复现指南](docs/REPRODUCE.md) · [回归工作流](.github/workflows/regression.yml) · [Phase 7D 硬件复现](phase7/phase7d/README.md)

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

截至 2026-12-26，Phase 0–7 已完成原定软件与参考 RTL 验证。当前项目状态为既有成果整理、归档与复现维护，新增研究暂未安排。现有成果包含协作和 AI 辅助工作，个人独立研究及外部评审证据仍待积累。

[研究计划](PROJECT_PLAN.md) · [实验日志与复现记录](PROGRESS.md) · [文献与资料索引](notes/README.md) · [贡献与证据说明](docs/CONTRIBUTIONS.md)

## 许可与引用

项目自有软件及关联文档采用 [MIT License](LICENSE)。外部论文、第三方依赖与工具仍遵循各自的授权条款。

如在研究中使用本项目，建议引用 [CITATION.cff](CITATION.cff) 中的软件项目元数据并记录所使用的 Git 提交，以便结果追溯。
