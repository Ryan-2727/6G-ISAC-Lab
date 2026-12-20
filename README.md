# 6G-ISAC-Lab

## 项目背景

6G-ISAC-Lab 是一个面向智能交通的长期本科生科研项目。在智能交通场景中，通信承担信息传输，感知用于估计目标状态。项目研究基于正交频分复用（OFDM）的 6G 通信感知一体化（ISAC）系统，关注通信和感知如何共享波形及资源，以及共享条件下的性能权衡。

## 研究目标

- 建立适用于所选智能交通场景的 OFDM 通感一体化仿真模型，理解关键假设及其物理意义。
- 通过可复现的对照实验评估通信与感知性能，结合理论分析解释性能变化，验证总体规划中确定的优化方案。
- 训练独立开展文献研读、建模、仿真验证和科研表达的能力，为冲刺北京交通大学本部工程硕博做准备。

## 当前进度

Phase 0、Phase 1、Phase 2 和 Phase 3 工程验收均已通过，已满足进入 Phase 4（首版通感一体 MVP）的入口条件。Phase 2 已完成最小 OFDM 链路、导频 LS、同样本 ZF/MMSE 对照及公共 CFO 与时变多普勒验证；Phase 3 已完成面向智能交通的单站 OFDM 回波、距离–多普勒处理、窗函数与补零对照、双目标/带宽分辨、多目标场景与 2D CA-CFAR 虚警率/检测率验收。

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
- [自动化验收测试](tests/)：`test_phase0_fft.py` · `test_phase2_cfo_doppler.py` · `test_phase3_sensing.py`

- [AGENTS.md](AGENTS.md) · 日常执行与科研规范
- [PROJECT_PLAN.md](PROJECT_PLAN.md) · 科研总体规划
- [PROGRESS.md](PROGRESS.md) · 当前阶段与进度记录
