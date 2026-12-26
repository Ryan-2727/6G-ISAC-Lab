# 6G-ISAC-Lab

## 项目背景

6G-ISAC-Lab 是一个面向智能交通的长期本科生科研项目。在智能交通场景中，通信承担信息传输，感知用于估计目标状态。项目研究基于正交频分复用（OFDM）的 6G 通信感知一体化（ISAC）系统，关注通信和感知如何共享波形及资源，以及共享条件下的性能权衡。

## 研究目标

- 建立适用于所选智能交通场景的 OFDM 通感一体化仿真模型，理解关键假设及其物理意义。
- 通过可复现的对照实验评估通信与感知性能，结合理论分析解释性能变化，验证总体规划中确定的优化方案。
- 训练独立开展文献研读、建模、仿真验证和科研表达的能力，为冲刺北京交通大学本部工程硕博做准备。

## 当前进度

Phase 0–4 工程验收通过。Phase 4 完成共享帧通感 MVP，以及带宽、观测时长、子载波间隔、调制和资源分配对照。[Phase 4 阶段验收](PROGRESS.md#phase-4-阶段验收与-phase-5-入口)

Phase 5 工程验收通过。共享帧对照覆盖高速 ICI、帧内距离走动、时变两径、同速与差速双目标、LOS/NLOS、时变遮挡及静止杂波，具备 Phase 6 入口条件。[Phase 5 阶段验收](PROGRESS.md#phase-5-阶段验收与-phase-6-入口)

Phase 6 工程验收通过。完成慢时间去均值与背景归一化复现、杂波展宽/漂移/相干混叠/跨帧走动全链路压测、静态与动态真值门 2×2 分解、杂波锁定与配准失配微观诊断，提出因果 $F(30,30)$ 对称门控相位斜率补偿并完成全量 64 组配对验证、消融、三轴泛化与复杂度统计，具备进入可选 Phase 7 的入口条件。[Phase 6 阶段验收](PROGRESS.md#phase-6-阶段验收与-phase-7-入口)

Phase 7A 工程验收通过。完成 ASYM_F99 自适应链路的 12/16/20 位定点存储精度扫描，逐条复现 Phase 6 浮点归档，16 与 20 位通过全部 96 个汇总配置，推荐 16 位作为已测试范围内的最低可用位宽。[Phase 7A 定点存储精度扫描](PROGRESS.md#phase-7a-定点存储精度扫描asym_f99)

Phase 7B 工程验收通过。完成配准敏感环节消融与全量混合精度验证，推荐 `ema_template20`（两组 EMA 及路径模板为 20 位，其余存储级为 16 位）。96 个汇总及 768 个逐随机组配置全部通过，最坏逐组配准 RMSE 0.018626 格。[Phase 7B 配准稳定性诊断与混合精度优化](PROGRESS.md#phase-7b-配准稳定性诊断与混合精度优化asym_f99)

Phase 7C 工程验收通过。完成 `ema_template20` 的位真整数历史 FFT、配准与 CA-CFAR 链路，标称累加器零溢出、原场景存储零饱和，96 个汇总及 768 个逐随机组配置相对两套基准全部通过。704 个 RD 前端 FFT 代表探针的局部标记一致，352 个有目标探针的检测判决一致。[Phase 7C 位真整数处理链](PROGRESS.md#phase-7c-位真定点-fft配准与-ca-cfarasym_f99)

Phase 7D 完成全量数值与参考 RTL 验收。84,480/84,480 帧、704 条轨迹完整；RD 最大 RMSE 0.00020013、最大 1 LSB、零饱和，开环检测 21,079/21,079 无翻转。闭环 4 次检出及 4 次局部标记变化均集中于已知 F99 临界轨迹。6 通道 RD 和自适应 RTL 夹具全部零失配，ECP5-85F 布线 Fmax 分别为 108.73/104.69 MHz，六通道 100 MHz 约束通过。100 MHz RD 理想/压力延迟分别 2.880/3.587 ms，后者超 3.1 ms；六通道与自适应同片 DSP 预算为 162/156。49/49 项测试通过。外存控制器、系统调度及上板实测仍待验证。[Phase 7D 验收与复现](phase7/phase7d/README.md)

- [Phase 0 正弦与 FFT 实验](phase0/day1_sine_fft_starter.ipynb)
- [Phase 1 BPSK 无噪声基线](phase1/bpsk_noiseless.ipynb)
- [Phase 1 BPSK AWGN 实验](phase1/bpsk_awgn.ipynb) · [BER 曲线](phase1/bpsk_awgn_ber.png) · [误码统计](phase1/bpsk_awgn_ber.csv)
- [Phase 1 Gray QPSK AWGN 实验](phase1/qpsk_awgn.ipynb) · [星座图](phase1/qpsk_awgn_constellation.png) · [BER 对照曲线](phase1/qpsk_awgn_ber.png) · [误码统计](phase1/qpsk_awgn_ber.csv)
- [Phase 1 Gray 16QAM AWGN 实验](phase1/qam16_awgn.ipynb) · [星座图](phase1/qam16_awgn_constellation.png) · [BER/SER 对照图](phase1/qam16_awgn_ber_ser.png) · [误码统计](phase1/qam16_awgn_stats.csv)
- [Phase 1 相干 BPSK 平坦瑞利实验](phase1/bpsk_rayleigh.ipynb) · [BER 对照图](phase1/bpsk_rayleigh_ber.png) · [误码统计](phase1/bpsk_rayleigh_ber.csv)
- [Phase 1 BPSK 两径衰落实验](phase1/bpsk_two_path.ipynb) · [冲激与频率响应](phase1/bpsk_two_path_impulse_response.png) · [BER 对照图](phase1/bpsk_two_path_ber.png) · [误码统计](phase1/bpsk_two_path_ber.csv)
- [Phase 1 基线复核脚本](phase1/verify_baselines.py)
- [Phase 2 OFDM 与 ZF 实验](phase2/ofdm_minimal.ipynb) · [最小链路验收](phase2/ofdm_minimal_checks.csv) · [ZF 对照结果](phase2/ofdm_zf_checks.csv)
- [导频 LS 频响对照](phase2/ofdm_pilot_response.png) · [复频响 CSV](phase2/ofdm_pilot_response.csv) · [误码及 EVM](phase2/ofdm_pilot_ber.csv)
- [导频 LS-ZF AWGN 曲线](phase2/ofdm_pilot_awgn_curves.png) · [NMSE、BER、EVM 统计](phase2/ofdm_pilot_awgn_stats.csv)
- [ZF/MMSE 全带对照](phase2/ofdm_zf_mmse_curves.png) · [近深衰落频点](phase2/ofdm_zf_mmse_near_null.png) · [统计 CSV](phase2/ofdm_zf_mmse_stats.csv)
- [Phase 2 CFO 与多普勒实验](phase2/ofdm_cfo_doppler.ipynb) · [CFO 统计](phase2/ofdm_cfo_checks.csv) · [多普勒统计](phase2/ofdm_doppler_checks.csv) · [CFO 效应图](phase2/ofdm_cfo_effects.png) · [多普勒效应图](phase2/ofdm_doppler_effects.png)
- [Phase 3 单站 OFDM 感知基线与 CFAR](phase3/ofdm_sensing_baseline.ipynb) · [距离–多普勒图](phase3/sensing_rd_maps.png) · [窗函数与分辨图](phase3/sensing_window_resolution.png) · [CFAR 性能图](phase3/sensing_cfar_performance.png) · [单目标 CSV](phase3/sensing_single_target_checks.csv) · [双目标与带宽 CSV](phase3/sensing_two_target_resolution.csv) · [多目标与 CFAR CSV](phase3/sensing_multi_target_cfar.csv)
- [Phase 4 共享帧通感 MVP](phase4/ofdm_isac_mvp.ipynb) · [距离–多普勒图](phase4/isac_range_doppler.png) · [无噪声验收 CSV](phase4/isac_noiseless_checks.csv) · [带噪联合指标 CSV](phase4/isac_joint_metrics.csv) · [纯噪声虚警 CSV](phase4/isac_noise_only_cfar.csv) · [带宽/时长/间隔/调制/资源分配脚本](phase4/)
- [Phase 5 高动态、多径与遮挡对照](phase5/)：[高速 ICI](phase5/ofdm_isac_high_mobility.py)（[图](phase5/isac_velocity_comparison.png)） · [帧内距离走动](phase5/ofdm_isac_range_walk.py)（[图](phase5/isac_range_walk_comparison.png)） · [时变两径](phase5/ofdm_isac_two_path.py)（[图](phase5/isac_two_path_comparison.png)） · [双目标同速](phase5/ofdm_isac_multi_target.py)（[图](phase5/isac_multi_target_comparison.png)） · [双目标差速](phase5/ofdm_isac_relative_velocity.py)（[图](phase5/isac_relative_velocity_comparison.png)） · [弱目标 LOS/NLOS 遮挡](phase5/ofdm_isac_los_nlos.py)（[图](phase5/isac_los_nlos_comparison.png)） · [遮挡与静止杂波](phase5/ofdm_isac_blockage_clutter.py)（[图](phase5/isac_blockage_clutter_comparison.png)）
- [Phase 6 抗杂波专题深化、消融与泛化](phase6/)（26 脚本 / 68 CSV / 23 图）：[去均值与背景归一化](phase6/ofdm_isac_average_removal.py) · [分路径配准与斜率补偿](phase6/ofdm_isac_phase_slope_guard.py) · [跨帧距离走动](phase6/ofdm_isac_interframe_range_walk.py) · [静态/动态门 2×2 分解](phase6/ofdm_isac_gate_decomposition.py)（[图](phase6/isac_gate_decomposition_comparison.png)） · [杂波锁定与失配诊断](phase6/ofdm_isac_mismatch_diagnosis.py)（[图](phase6/isac_mismatch_diagnosis_comparison.png)） · [因果 $F(30,30)$ 对称门控改进](phase6/ofdm_isac_symmetry_gated_guard.py)（[图](phase6/isac_symmetry_gated_guard_comparison.png)） · [泛化与复杂度基准](phase6/ofdm_isac_phase6_generalization_complexity.py)（[图](phase6/isac_phase6_generalization_complexity.png)）
- [Phase 7A 定点存储精度扫描](phase7/)：[扫描脚本](phase7/ofdm_isac_fixed_point.py) · [性能汇总](phase7/isac_fixed_point_summary.csv) · [数值误差](phase7/isac_fixed_point_numeric_summary.csv) · [位宽验收表](phase7/isac_fixed_point_decision.csv) · [对照图](phase7/isac_fixed_point_comparison.png)
- [Phase 7B 配准稳定性诊断与混合精度优化](phase7/phase7b/)：[消融统计](phase7/phase7b/mixed_precision_diagnosis_ranking.csv) · [门限诊断](phase7/phase7b/mixed_precision_gate_probe.csv) · [位宽决策表](phase7/phase7b/mixed_precision_decision.csv) · [全量对照图](phase7/phase7b/mixed_precision_comparison.png)
- [Phase 7C 位真整数链路](phase7/phase7c/)：[整数核](phase7/phase7c/bittrue_kernel.cs) · [累加器宽度](phase7/phase7c/bittrue_accumulator_summary.csv) · [门限敏感性](phase7/phase7c/bittrue_threshold_summary.csv) · [决策表](phase7/phase7c/bittrue_decision.csv) · [对照图](phase7/phase7c/bittrue_comparison.png)
- [Phase 7D RD 与 FPGA 参考实现](phase7/phase7d/README.md) · [逐帧汇总](phase7/phase7d/rd_frame_summary.csv) · [闭环汇总](phase7/phase7d/closed_loop_summary.csv) · [六通道布线](phase7/phase7d/evidence/rd_frame_parallel_pnr.json) · [集成顶层布线](phase7/phase7d/evidence/asym_f99_top_release_tw40_pnr.json)
- [自动化验收测试](tests/)（13 模块 / 49 测试全通过）：`test_phase0_fft.py` · `test_phase2_cfo_doppler.py` · `test_phase3_sensing.py` · `test_phase4_isac_mvp.py` · `test_phase5_mobility_multipath.py` · `test_phase6_motion_scoring.py` · `test_phase6_gate_decomposition.py` · `test_phase6_mismatch_diagnosis.py` · `test_phase6_symmetry_gated_guard.py` · `test_phase7_fixed_point.py` · `test_phase7_mixed_precision.py` · `test_phase7_bittrue.py` · `test_phase7_rd_rtl.py`

- [AGENTS.md](AGENTS.md) · 日常执行与科研规范
- [PROJECT_PLAN.md](PROJECT_PLAN.md) · 科研总体规划
- [PROGRESS.md](PROGRESS.md) · 当前阶段与进度记录
