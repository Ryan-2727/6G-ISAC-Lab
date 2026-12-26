# Phase 7D RD 逐帧验证与 FPGA 参考实现

2026-12-25。Phase 7D 完成整数前端全量证据复核、配准闭环复查、流水线 FFT/RD 及 ASYM_F99 自适应处理参考 RTL 的实现、回归和器件布局布线评估。验收范围为软件位真模型、模块接口仿真及参考器件内部时序。

**验收结论：** 全量数值及 RTL 仿真验收通过，5 个自适应模块（含集成顶层）均达到 100 MHz。六通道 RD 完成实际布线，Fmax 108.73 MHz，100 MHz 约束通过。无停顿与压力夹具在实际布线 Fmax 下分别为 2.64885 ms、3.29912 ms，分别满足、超过 3.1 ms。按 100 MHz 工作时，无停顿 2.88012 ms，压力 3.58717 ms。全仓 49/49 项测试通过。系统端到端持续实时性及实际板级性能仍属待验证工程边界。

## 范围与数值约定

- 将 Phase 7C 原 704 条代表探针轨迹的第 64 帧探针扩展至每条 120 帧。8 个随机组、22 个配置、4 种漂移，依据奇偶规则选择空场或 0° 走动回波，共 84,480 帧，各 42,240 帧。根随机种子为 `20261219`，原场景参数与噪声标准差沿用 [Phase 7C](../../PROGRESS.md#phase-7c-位真定点-fft配准与-ca-cfarasym_f99) 的配置和 [整数参考](../phase7c/ofdm_isac_bittrue.py)。原共享帧研究在 RD 域构造观测，匹配网格由逆变换重构。
- 匹配输入为有符号 22 位 F16（按噪声标准差归一化），FFT 内部 36 位 F19，旋转因子 F26。蝶形复乘进行整数乘加、ties-to-even 舍入。基 2 DIT 每偶数级缩放 1/2，512 点距离 IFFT 最终再乘 Q26 的 $1/\sqrt{2}$，256 点 Doppler FFT 输出做 `fftshift`，两轴均为酉归一化。最后舍入饱和至 18 位 F11，1 LSB 为 $2^{-11}$（约 0.00048828125）。
- 开环采用参考历史配准索引，用 [Phase 7C 的整数评分](../phase7c/bittrue_runtime.py) 比较直接 RD 定点与重构前端输出。闭环将前端 24 个参考单元输入原 C# 处理核，重新取得历史、门控和配准索引；对变化的 63 帧计算每个局部标记、目标检出及吸收差异。未变化帧的配准闭环输出等同开环。

## 逐帧数值与闭环验收

[逐帧 CSV](rd_frame_validation.csv) · [汇总 CSV](rd_frame_summary.csv) · [闭环汇总](closed_loop_summary.csv) · [闭环变化帧](closed_loop_changed_frames.csv)

| 指标 | 全部 | 空场 | 走动 |
| --- | ---: | ---: | ---: |
| 完整帧数 / 计划 | 84,480 / 84,480 | 42,240 / 42,240 | 42,240 / 42,240 |
| 轨迹 | 704 | 352 | 352 |
| RD 平均 RMSE | 0.00019947153 | 0.00019947594 | 0.00019946713 |
| RD 最大 RMSE | 0.00020012954 | 0.00020012954 | 0.00020008906 |
| 最大复误差 | 0.00036879938 | 0.00036833598 | 0.00036879938 |
| 最大分量编码差 | 1 LSB | 1 LSB | 1 LSB |
| 输入 / 输出饱和 | 0 / 0 | 0 / 0 | 0 / 0 |
| 开环目标检出（直接 / 前端） | 21,079 / 21,079 | 0 / 0 | 21,079 / 21,079 |
| 开环检测翻转 | 0 | 0 | 0 |
| 开环局部标记（直接 / 前端） | 28,525 / 28,524 | 904 / 904 | 27,621 / 27,620 |
| 配准索引变化数 / 门控变化数 | 64 / 3 | 28 / 0 | 36 / 3 |
| 闭环变化帧 / 受影响轨迹 | 63 / 46 | 28 / 26 | 35 / 20 |
| 配准 RMSE（格） | 0.005688995 | 0.000371618 | 0.008036867 |
| 最大配准变化（格） | 1.175 | 0.025 | 1.175 |
| 变化帧闭环检出翻转 / 逐格局部标记 XOR | 4 / 4 | 0 / 0 | 4 / 4 |

未缩放蝶形与旋转乘积最大观测分别 11,557,718 和 428,348,229,087,468（含符号需 25 和 50 位）。16 帧同时与 C# 整数核逐单元比较完全相同。全量实虚分量 22,145,925,120 个，其中 182,845,861 个编码改变，最大 1 LSB。开环仅有 rep=6/config=10/middle_reversed/walk/frame=1 的局部标记计数从 2 降至 1，配准索引、门控和检出均未改变。

闭环中，全部 4 次目标漏检发生于 rep=6/config=9/gap_0250/walk 的帧 87、88、89、92，4 次逐格局部标记翻转发生于帧 87、89、92、94。其余 703 条轨迹无配准闭环引起的检测或逐格局部标记翻转。该轨迹在第 86 帧出现 F99 门控变化，第 87 帧第一路径索引由参考 65 降至 18（47 步，1.175 格），导致后续增益误差。最大真值门功率加权衰减差为 −2.02257 dB（帧 87），绝对衰减差超过 1 dB 的 7 帧也集中于此轨迹的帧 87–95。全量检测按开环 21,079 减去闭环新增 4 次漏检，得到 21,075。闭环 CSV 中相对直接参考的局部计数差仅汇总变化帧，另需计入上述开环独立的 −1 个标记，所以全量计数推算为 28,520（直接参考 28,525）。

这一结果表明，低 RD 量化误差可以与极少数门限附近的非线性类别变化同时存在。保留临界轨迹、吸收差和配准索引差作为后续鲁棒性对照。

## RTL 算法、分拍与位真回归

- `mul36x28_pipe.sv` 将有符号宽乘法分解为 4 个 DSP 部分积，在三拍内拼接精确 64 位结果。`fft_vector.sv` 使用双 bank 向量缓存，每拍处理一个基 2 蝶形（II=1）；`rd_frame_parallel.sv` 调度 6 个 FFT lane，以独立读/写请求在外部帧缓存进行两轴变换。蝶形及末级缩放、舍入与整数参考一致。
- `path_registration.sv` 将 $d/\sqrt{n}$ 的比较转为同符号情形下 $|d|^2 n_b$ 与 $|d_b|^2 n$ 的 144 位精确整数比较。三段 48 位比较结果先寄存再作胜者判决，平局保留原候选。
- `history_ema_gate.sv` 保留 24 个参考单元的因果 48 帧环形历史和 256 点历史 FFT。在 F99 开门时按相干性与相位预测更新历史功率/剖面 EMA。以 $c$ 表示历史样本数，$p$ 为预测幅度平方编码，$P$ 为 38 位滚动功率，原相干判据使用 $c(c-1)p$ 与 $\max(P-cp,0)$。本轮将计数乘积、32 位功率的两段 DSP 乘积、拼接进位与滚动功率减法逐拍寄存，同时分离除法余数、舍入、符号/饱和、共享平方器输入和 FFT 峰值功率排序。所有量化规则、阈值和严格不等号保留。
- `gain_scorer.sv` 以 46 位分母累加残差与三路径核乘积，近零多普勒倒数使用 $g=\mathrm{RNE}(2^{58}/D)$，再饱和至 Q21 F20；分母拼接/累加、比较/舍入/饱和分拍。全图评分用 $\mathrm{RNE}[(r^2+i^2)g/2^{22}]$。分母范围沿用 Phase 7C 标定参数。
- `ca_cfar_2d.sv` 从 11×11 外窗减去 5×5 内窗得到 96 个训练单元的 42 位和 $S$，以 $(\mathrm{CUT}\ll24)>1689368S$ 判决，5×5 局部极大及 Top-2 同分时保留较小 raster 索引。水平滑窗增量、累加、训练和差及阈值部分积严格分拍，可维持 II=1。
- `asym_f99_top.sv` 联接配准与历史更新、倒数/评分和 CFAR；近零多普勒增益的三路径核/残差及全图逐格增益由接口提供。测试台按各端口提供精确参考夹具，验证各级输出及部分集成行为。

| RD 仿真（每帧 131,072 个复数输出） | 周期 | 读 / 写 | 失配 | overflow / saturation | 100 MHz 理想换算 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [六通道脉冲](evidence/sim_parallel_impulse.log) | 288,012 | 262,144 / 262,144 | 0 | 0 / 0 | 2.88012 ms |
| [六通道噪声](evidence/sim_parallel_noise.log) | 288,012 | 262,144 / 262,144 | 0 | 0 / 0 | 2.88012 ms |
| [六通道四拍读延时、随机停顿](evidence/sim_parallel_stall.log) | 358,717 | 262,144 / 262,144 | 0 | 0 / 0 | 3.58717 ms |
| [六通道满量程](evidence/sim_parallel_fullscale.log) | 288,012 | 262,144 / 262,144 | 0 | 0 / 1（预期） | 2.88012 ms |
| [四通道噪声](evidence/sim_parallel_lanes4.log) | 428,304 | 262,144 / 262,144 | 0 | 0 / 0 | 4.28304 ms |
| [五通道噪声](evidence/sim_parallel_lanes5.log) | 344,757 | 262,144 / 262,144 | 0 | 0 / 0 | 3.44757 ms |

脉冲、噪声夹具种子 `20261219`，停顿 LFSR 种子 `0x20261225`，满量程为固定匹配网格（无随机数），每个实虚分量为 −$2^{21}$。满量程最终输出饱和精确命中 C# 参考，内部无溢出。原有六通道 RTL 和四份已验收仿真复用，新增实际四/五通道仿真及综合。

最终 [自适应顶层 Icarus 日志](evidence/sim_asym_f99_release.log) 记录：

- 120 帧配准、F99 门控及应用掩码与 C# 整数期望全部一致，err_h/err_open/err_app/hist_sat 全 0，最大配准与历史耗时为 77,149 与 47,569 周期。
- 5,632 个近零多普勒增益完整对照，err_ng=0，共 197,120 周期，即每格 35 周期。相对原 30 周期增加 5 拍，用于分母累加、舍入、饱和隔离。
- 512×256 全图评分，CFAR 有效 CUT 502×246=123,492 个，CFAR、5×5 局部极大与 Top-2 全 0 失配；总 131,088 周期（包含测试台 16 拍排空）。
- 夹具采用 `generate_adaptive_vectors.py` 的 rep=1/config=0/middle_reversed/walk，120 帧历史及第 90 帧完整评分图；随机流沿用 Phase 7C。
- 120 帧是在接口夹具上进行的逐帧历史验证，完整 CFAR 比较使用该代表帧。

## 实际器件布局布线与延迟

参考器件 Lattice ECP5 LFE5U-85F、CABGA381、speed grade 8，100 MHz 内部时钟约束，seed 42，router1，自动分配 I/O。资源为 nextpnr 实际布线使用量，器件容量 83,640 TRELLIS_COMB/FF、156 MULT18X18D、208 DP16KD、365 I/O。Fmax 为布线后寄存器到寄存器分析结果，实际板级 I/O 约束与 DDR 控制器尚待验证。

| 模块与实际布线 JSON | COMB | FF | DSP | EBR | I/O | Fmax (MHz) | 100 MHz | 仿真延迟 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| [原串行 RD（历史对照）](evidence/rd_pnr.json) | 3,064 | 678 | 17 | 4 | 172 | 62.06 | 未达 | 7,144,960 周期 / 71.44960 ms（100 MHz 换算） |
| [RD parallel，LANES=6](evidence/rd_frame_parallel_pnr.json) | 15,993 | 15,917 | 96 | 60 | 190 | 108.73 | 通过 | 288,012 / 358,717 周期（无停顿 / 压力） |
| [path_registration](evidence/path_registration_final_complete_pnr.json) | 2,055 | 1,024 | 8 | 3 | 53 | 105.80 | 通过 | 最大 77,149 周期 / 0.77149 ms |
| [history_ema_gate](evidence/history_ema_gate_converged_pnr.json) | 5,854 | 5,433 | 45 | 16 | 125 | 111.77 | 通过 | 最大 47,569 周期 / 0.47569 ms |
| [gain_scorer](evidence/gain_scorer_release_pnr.json) | 799 | 887 | 10 | 0 | 314 | 128.58 | 通过 | 35 周期/近零格，5,632 格共 197,120 周期；逐格评分 5 拍、II=1 |
| [ca_cfar_2d](evidence/ca_cfar_2d_final_complete_pnr.json) | 3,557 | 4,354 | 3 | 13 | 182 | 108.44 | 通过 | 9 拍输出流水线、II=1 |
| [asym_f99_top（集成）](evidence/asym_f99_top_release_tw40_pnr.json) | 12,070 | 11,684 | 66 | 32 | 326 | 104.69 | 通过 | 配准+历史+近零增益+全图评分/CFAR 串行周期和 452,926 |

建议以以下最终综合 / 布线日志与上述 JSON 配对核验。

- RD：[综合](evidence/yosys_rd_frame_parallel.log) · [router1](evidence/nextpnr_rd_frame_parallel_router1.log)。
- 配准：[综合](evidence/yosys_path_registration_final_complete.log) · [router1](evidence/nextpnr_path_registration_final_complete.log)。
- 历史：[综合](evidence/yosys_history_ema_gate_converged.log) · [router1](evidence/nextpnr_history_ema_gate_converged.log)。
- 增益：[综合](evidence/yosys_gain_scorer_release.log) · [router1](evidence/nextpnr_gain_scorer_release.log)。
- CFAR：[综合](evidence/yosys_ca_cfar_2d_final_complete.log) · [router1](evidence/nextpnr_ca_cfar_2d_final_complete.log)。
- 集成顶层：[综合](evidence/yosys_asym_f99_top_release.log) · [router1，时序权重 40](evidence/nextpnr_asym_f99_top_release_tw40.log)。

收敛过程保留原始及中间报告。历史核从 61.42 MHz 提升至 111.77 MHz，配准从 88.43 提升至 105.80 MHz，CFAR 从 84.62 提升至 108.44 MHz。集成顶层初始 60.60 MHz，最终网表默认权重 97.88 MHz，使用相同 seed 42 与 router1、将 heap 时序权重设为 40 后达到 104.69 MHz。权重 20 的 87.99 MHz 结果亦保留用于记录。另一次实验性 timing-driven ripup 在权重 40 已达标后主动停止；此前 RD 两次未完成的布线尝试也保留原日志。这些中间记录不作为最终时序验收证据。

最终关键路径已有明确的物理定位。RD 为 lane 0 的旋转因子 ROM 到 s2_wi 寄存器（9.197 ns），CFAR 为 cs11_ram 到 col11_s2（9.222 ns）；集成顶层为历史 EMA new_tot_r 到 sat_flag（9.552 ns）。三个路径均小于 100 MHz 对应的 10 ns 周期。

延迟来自 Icarus 的实际时钟周期统计，表中时间按 100 MHz 换算。串行 RD 的 62.06 MHz 为此前历史结果；当前 RD 采用六通道架构。六通道 router1 路由阶段实际用时 1819.56 s，最终报告退出码 0。

### 单片资源与 RD 缓存

| 并行度 | RD DSP（实际综合） | 与 66 DSP 自适应链路合计 | 100 MHz 无停顿延迟 | 满足 3.1 ms 所需 Fmax |
| --- | ---: | ---: | ---: | ---: |
| 4 | [64](evidence/yosys_rd_lanes4.log) | 130/156 | 4.28304 ms | 138.16 MHz |
| 5 | [80](evidence/yosys_rd_lanes5.log) | 146/156 | 3.44757 ms | 111.21 MHz |
| 6 | 96 | 162/156（超 6） | 2.88012 ms | 92.91 MHz |

6 lane 单片直接资源相加已超 DSP 容量。4/5 lane 实际综合资源满足 DSP 预算，均在 100 MHz 下超时，尚未进行合封布局布线。DSP 以外资源还需在真实合封实现中重新测量。

六通道布线 Fmax 108.73111 MHz，对应理想/压力延迟 2.64885/3.29912 ms。100 MHz 每帧预算 310,000 周期，理想余量 21,988 周期，压力超限 48,717 周期；压力夹具若保持 358,717 周期则至少需 115.72 MHz。针对外部存储，72 位复数缓存 131,072 项，占 9,437,184 bit（1.125 MiB），两轴每帧累计 262,144 次读及 262,144 次写，共 4,718,592 B（4.5 MiB）。3.1 ms 下有效吞吐至少 1.522 GB/s，两个端口各 0.761 GB/s。100 MHz、每拍独立读写一词时理论峰值合计 1.8 GB/s，需要约 84.6% 双向有效使用率。片上 208 EBR 不足以容纳全帧 72 位缓存，DDR/外部 SRAM、地址访问局部性及转置调度必须进入真实控制器验证。

### 双片部署与端到端预算

六通道 RD 使用 96 DSP，自适应顶层使用 66 DSP，分布在两颗同型号 ECP5-85F 时各自满足 DSP、EBR、COMB、FF 与 I/O 预算。输出 18+18 bit 定点复数若紧凑传输，每帧 589,824 B，3.1 ms 至少 190.27 MB/s 净荷，另需协议、同步和缓冲余量。

在 100 MHz 下，配准 0.77149 ms、历史 0.47569 ms、近零增益 1.97120 ms、评分和 CFAR 1.31088 ms。串行调度周期和 452,926（4.52926 ms），加上理想 RD 共 7.40938 ms。双片流水化可降低持续帧间隔；在预先取得必要参考样本、配准后历史/增益/逐格评分充分重叠的乐观下界中，自适应处理为 77,149+max(47,569, 197,120, 131,088)=274,269 周期（2.74269 ms）。该数值为计算下界，尚未验证跨模块供数和调度能够实现它。近零增益每行 11 格 ×35=385 周期，而无气泡的评分每行仅 256 周期，需要缓存或允许评分输入停顿。真实多帧端到端吞吐还依赖配准索引到增益参数的供给、历史因果状态、跨芯片链路与外存控制器，当前双片为参考部署方案。

## 复现与环境

Windows kernel build 22631、Intel64 Family 6 Model 183、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3，Numba 0.68.1、llvmlite 0.50.0（工作目录便携安装）；沿用原 Phase 7C C# 编译核。Icarus Verilog 12.0（WSL Ubuntu 26.04.1，便携解包）、Yosys 0.72 `fef57373c`、nextpnr-ecp5 0.11.1。原实验工作树基于 Git `3e849a9`，最终源码、ROM 与 CSV 的原始字节 SHA-256 见 [证据清单](evidence/source_sha256.csv)。中间网表、便携工具、夹具及 176 个配置检查点保留于 `work/`（Git 忽略）。Phase 7 的 Git 属性保留源码、ROM、CSV 与报告日志的原始字节，以避免跨平台换行转换改变 SHA-256。

从项目根目录运行。完整逐帧和闭环归档已通过核验，本次收尾未重跑长实验。以下命令会生成或覆盖历史 CSV、ROM、网表与证据日志，建议在独立仓库副本内运行。先按照[环境说明](../../docs/REPRODUCE.md)安装基础 Python 依赖，并准备 Windows C# 编译器和下文的额外依赖。

~~~powershell
python -u phase7/phase7d/verify_frames.py --workers 2
python phase7/phase7d/summarize_frames.py
python phase7/phase7d/verify_closed_loop.py
python phase7/phase7d/generate_rtl_vectors.py
python phase7/phase7d/generate_adaptive_vectors.py
~~~

在运行上述整数实验和生成夹具之前，如缺少便携依赖，从仓库根目录执行 `python -m pip install --target phase7/phase7d/work/fast --no-deps numba==0.68.1 llvmlite==0.50.0` 和 `python -m pip install --target phase7/phase7d/work/tools yowasp-yosys==0.72.0.0.post1310 yowasp-nextpnr-ecp5==0.11.1.0.post826`。Icarus 使用 Ubuntu 官方软件源的 `iverilog_12.0-3_amd64.deb`；进入 Phase 7D 目录后执行 `dpkg-deb -x /path/to/iverilog_12.0-3_amd64.deb work/iverilog`，其中软件包路径替换为实际下载位置。

从根目录进入 Phase 7D，使用携带的 Yosys/nextpnr 运行最终参考实现。先综合 RD 及四/五通道对照，再运行实际 router1 布线。中间网表和配置文件留在 `work/rtl/`。

~~~powershell
Set-Location phase7/phase7d
New-Item -ItemType Directory -Force work/rtl | Out-Null
$env:PYTHONPATH=(Resolve-Path work/tools).Path
$env:YOWASP_CACHE_DIR=(Join-Path (Get-Location) 'work/yowasp-cache')
$yosys='work/tools/bin/yowasp-yosys.exe'
$nextpnr='work/tools/bin/yowasp-nextpnr-ecp5.exe'
$rdsrc='mul36x28_pipe.sv fft_vector.sv rd_frame_parallel.sv'
& $yosys -Q -T -l evidence/yosys_rd_frame_parallel.log -p "read_verilog -sv $rdsrc; synth_ecp5 -top rd_frame_parallel -json work/rtl/rd_frame_parallel.json; stat"
& $nextpnr --85k --package CABGA381 --speed 8 --json work/rtl/rd_frame_parallel.json --textcfg work/rtl/rd_frame_parallel.config --freq 100 --lpf-allow-unconstrained --timing-allow-fail --report evidence/rd_frame_parallel_pnr.json --seed 42 --router router1 *> evidence/nextpnr_rd_frame_parallel_router1.log
foreach($n in 4,5) {
  & $yosys -Q -T -l "evidence/yosys_rd_lanes$n.log" -p "read_verilog -sv $rdsrc; chparam -set LANES $n rd_frame_parallel; synth_ecp5 -top rd_frame_parallel -json work/rtl/rd_lanes$n.json; stat"
}
$src='mul36x28_pipe.sv fft_vector.sv path_registration.sv history_ema_gate.sv gain_scorer.sv ca_cfar_2d.sv asym_f99_top.sv'
$jobs=@(
  @{top='path_registration'; net='path_registration_final'; tag='path_registration_final_complete'},
  @{top='ca_cfar_2d'; net='ca_cfar_2d_final'; tag='ca_cfar_2d_final_complete'},
  @{top='history_ema_gate'; net='history_ema_gate_converged'; tag='history_ema_gate_converged'},
  @{top='gain_scorer'; net='gain_scorer_release'; tag='gain_scorer_release'},
  @{top='asym_f99_top'; net='asym_f99_top_release'; tag='asym_f99_top_release'}
)
foreach($job in $jobs) {
  $top=$job.top; $net=$job.net; $tag=$job.tag
  & $yosys -Q -T -l "evidence/yosys_$tag.log" -p "read_verilog -sv $src; synth_ecp5 -top $top -json work/rtl/$net.json; stat"
  & $nextpnr --85k --package CABGA381 --speed 8 --json "work/rtl/$net.json" --textcfg "work/rtl/$net.config" --freq 100 --lpf-allow-unconstrained --timing-allow-fail --report "evidence/${tag}_pnr.json" --seed 42 --router router1 *> "evidence/nextpnr_$tag.log"
}
$tag='asym_f99_top_release_tw40'
& $nextpnr --85k --package CABGA381 --speed 8 --json work/rtl/asym_f99_top_release.json --textcfg "work/rtl/$tag.config" --freq 100 --lpf-allow-unconstrained --timing-allow-fail --report "evidence/${tag}_pnr.json" --seed 42 --router router1 --placer-heap-timingweight 40 *> "evidence/nextpnr_$tag.log"
~~~


在 WSL Ubuntu 中进入自己的仓库根目录后执行以下仿真命令，位真夹具输入和期望输出由前述两个生成脚本产生。

~~~bash
cd phase7/phase7d
IV=./work/iverilog/usr/bin/iverilog
VVP=./work/iverilog/usr/bin/vvp
IVL=work/iverilog/usr/lib/x86_64-linux-gnu/ivl
$IV -B "$IVL" -g2012 -s tb_rd_frame_parallel -o work/rtl/rd_parallel.vvp \
    mul36x28_pipe.sv fft_vector.sv rd_frame_parallel.sv tb_rd_frame_parallel.sv
for name in impulse noise; do
    $VVP work/rtl/rd_parallel.vvp +input=work/rtl/${name}_in.hex +output=work/rtl/${name}_out.hex > evidence/sim_parallel_${name}.log 2>&1
done
$VVP work/rtl/rd_parallel.vvp +input=work/rtl/noise_in.hex +output=work/rtl/noise_out.hex +read_lat=4 +stall=1 > evidence/sim_parallel_stall.log 2>&1
$VVP work/rtl/rd_parallel.vvp +input=work/rtl/fullscale_in.hex +output=work/rtl/fullscale_out.hex +expect_sat=1 > evidence/sim_parallel_fullscale.log 2>&1
for n in 4 5; do
    $IV -B "$IVL" -g2012 -s tb_rd_frame_parallel -P tb_rd_frame_parallel.LANES=$n \
      -o work/rtl/rd_lanes${n}.vvp mul36x28_pipe.sv fft_vector.sv rd_frame_parallel.sv tb_rd_frame_parallel.sv
    $VVP work/rtl/rd_lanes${n}.vvp +input=work/rtl/noise_in.hex +output=work/rtl/noise_out.hex > evidence/sim_parallel_lanes${n}.log 2>&1
done
$IV -B "$IVL" -g2012 -s tb_asym_f99 -o work/rtl/asym_f99_release.vvp \
    mul36x28_pipe.sv fft_vector.sv path_registration.sv history_ema_gate.sv gain_scorer.sv ca_cfar_2d.sv asym_f99_top.sv tb_asym_f99.sv
$VVP work/rtl/asym_f99_release.vvp > evidence/sim_asym_f99_release.log 2>&1
~~~

最终自动化验收脚本 [test_phase7_rd_rtl.py](../../tests/test_phase7_rd_rtl.py) 核对归档 CSV、关键轨迹、仿真日志以及综合/实际布线 JSON 一致性。全仓测试在项目根目录执行：

~~~powershell
python -m unittest discover -s tests -v
~~~

实际执行退出码 0，49/49 项测试通过（22.168 s）。完整日志见 [unit_tests_final.log](evidence/unit_tests_final.log)。

## 发布前内部交叉复核（2026-12-26）

本节为内部执行中的独立程序复算与重新仿真记录。外部导师或同行评审尚无记录，历史复核日志完整保留。

独立重算所有 84,480 帧的汇总字段，确认 176 个检查点与最终 CSV 逐字段一致、704 个第 64 帧探针完整复现 Phase 7C；63 个闭环变化帧逐条与开环记录连接并重算全部闭环汇总。30 个源码/ROM/CSV SHA-256 均匹配，23 个归档 PNR JSON 与各自完成的路由日志一致，6 个最终报告与原综合网表、资源、关键路径和验收表一致。

重新综合六通道 RD 与集成自适应顶层，生成的 JSON 网表与原网表逐字节相同。以当前 RTL 重新编译并执行 6 项 RD 仿真和 1 项完整自适应回归，退出码均为 0，所有新日志与原验收日志逐字节一致。重新运行全仓测试，49/49 项通过（27.385 s）。本次复核直接比较现存路由证据，未重跑耗时的逐帧数值实验或布局布线。

修正根 README 的 Phase 7D 测试/成果索引，增加 Phase 7 原始字节 Git 属性及工作目录忽略规则，使发布后的源码及证据哈希跨平台保持一致。此前验收的 F99 临界轨迹、压力超时和硬件部署边界照实保留。[独立复核日志](evidence/independent_review.log) · [全仓复测日志](evidence/unit_tests_recheck.log)。

## 局限与下一步

完整 Phase 7C 其它初相、固定回波、移除目标反事实轨迹扩展重放以及真实射频采样仍未覆盖。F99 临界轨迹为实际观测的非零损失，需要保留。接口级位真测试已经覆盖全部指定夹具；单片/双片整机调度、外部存储控制器、板级时钟/引脚约束、跨芯片传输、系统持续吞吐、功耗与上板实测尚待实施。本阶段的后续研究应以这些约束为工程入口。
