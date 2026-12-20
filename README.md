# 6G-ISAC-Lab

## 项目背景

6G-ISAC-Lab 是一个面向智能交通的长期本科生科研项目。在智能交通场景中，通信承担信息传输，感知用于估计目标状态。项目研究基于正交频分复用（OFDM）的 6G 通信感知一体化（ISAC）系统，关注通信和感知如何共享波形及资源，以及共享条件下的性能权衡。

## 研究目标

- 建立适用于所选智能交通场景的 OFDM 通感一体化仿真模型，理解关键假设及其物理意义。
- 通过可复现的对照实验评估通信与感知性能，结合理论分析解释性能变化，验证总体规划中确定的优化方案。
- 训练独立开展文献研读、建模、仿真验证和科研表达的能力，为冲刺北京交通大学本部工程硕博做准备。

## 当前进度

Phase 0–4 工程验收通过。Phase 4 完成共享帧通感 MVP，以及带宽、观测时长、子载波间隔、调制和资源分配对照。[Phase 4 阶段验收](PROGRESS.md#phase-4-阶段验收与-phase-5-入口)

Phase 5 进行中：已完成共享帧高速移动 ICI、帧内距离走动、时变两径多径、双目标同速与差速对照以及弱目标直达径全帧遮挡（LOS/NLOS）六轮对照实验，下一步推进时变遮挡与杂波研究。[Phase 5 实验记录](PROGRESS.md#phase-5-共享帧高速移动与-ici-对照)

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
- [Phase 5 高动态、多径与遮挡对照](phase5/)：[高速 ICI](phase5/ofdm_isac_high_mobility.py)（[图](phase5/isac_velocity_comparison.png)） · [帧内距离走动](phase5/ofdm_isac_range_walk.py)（[图](phase5/isac_range_walk_comparison.png)） · [时变两径](phase5/ofdm_isac_two_path.py)（[图](phase5/isac_two_path_comparison.png)） · [双目标同速](phase5/ofdm_isac_multi_target.py)（[图](phase5/isac_multi_target_comparison.png)） · [双目标差速](phase5/ofdm_isac_relative_velocity.py)（[图](phase5/isac_relative_velocity_comparison.png)） · [弱目标 LOS/NLOS 遮挡](phase5/ofdm_isac_los_nlos.py)（[图](phase5/isac_los_nlos_comparison.png)）
- [自动化验收测试](tests/)：`test_phase0_fft.py` · `test_phase2_cfo_doppler.py` · `test_phase3_sensing.py` · `test_phase4_isac_mvp.py` · `test_phase5_mobility_multipath.py`

- [AGENTS.md](AGENTS.md) · 日常执行与科研规范
- [PROJECT_PLAN.md](PROJECT_PLAN.md) · 科研总体规划
- [PROGRESS.md](PROGRESS.md) · 当前阶段与进度记录
