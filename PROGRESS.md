# 6G-ISAC-Lab 科研进度

## 研究记录索引

| 阶段 | 主要记录 |
| --- | --- |
| Phase 0–1 | [FFT 与入门实验](#实验结果与验证) · [通信基线复核](#phase-1-工程复核) |
| Phase 2–3 | [OFDM 收发](#phase-2-最小-ofdm-收发验证) · [单站感知与 CA-CFAR](#phase-3-单站-ofdm-感知基线与-2d-ca-cfar-验收) |
| Phase 4–5 | [共享波形与参数对照](#phase-4-阶段验收与-phase-5-入口) · [高动态、多径及遮挡](#phase-5-阶段验收与-phase-6-入口) |
| Phase 6 | [去均值论文复现](#phase-6-静止杂波抑制与低速目标检出) · [ASYM_F99 与消融](#phase-6-对称性门控相位斜率补偿与消融验证) · [阶段总结](#phase-6-阶段验收与-phase-7-入口) |
| Phase 7 | [定点扫描](#phase-7a-定点存储精度扫描asym_f99) · [位真整数与 RTL](#phase-7d-rd-前端逐帧验证及-fpga-rtl-验收) |

[复现指南](docs/REPRODUCE.md) · [文献与资料索引](notes/README.md) · [贡献与证据说明](docs/CONTRIBUTIONS.md) · [已知问题](#待解决问题)

## 当前阶段

2026-12-26，完成 Phase 0–7 科研与工程成果总体评估。当前阶段为 Phase 7 的已完成成果整理、复现维护和归档；新增研究暂未安排。

2026-12-26，整理研究概要、结果索引与运行指南，补全 Notebook 依赖。Phase 1 基线复跑发现单线程 BLAS 的两个瑞利噪声方差字段存在最多 $3.67\times10^{-15}$ 的浮点差异，比较容限调整为绝对 $10^{-12}$，其他 CSV 字段、输出文本及 PNG 保持严格比较。单线程运行 `python phase1/verify_baselines.py` 完成 6 个 Notebook、35 行扫参结果和全部保存图表的复核；容限内偏差通过，$2\times10^{-12}$ 偏差及误码数改变被拒绝。`python -m unittest discover -s tests -q` 通过 49/49 项（21.510 s）。原实验数据、算法与 RTL 保留。现有虚拟环境的 `pip check` 另提示 TensorFlow 2.12.0 与 NumPy 2.3.2 版本不兼容，TensorFlow 未列入项目依赖，本次未调整其安装。此次未重复长时间数值实验及布局布线。

2026-12-26，第二轮工程整理基于已发布提交 `25e703c`。重组 README 的七方法对照与指标解释，补充贡献说明和复现指南；保留 Phase 0–7 原始记录及其历史源码哈希。将已验证的 Phase 4 Notebook 定义抽取为 `phase4/isac_model.py`，29 个既有批量入口改用独立模块参数空间，原编译入口仍可用于已有扫参接口。Phase 1 基线运行改用当前解释器的临时 Jupyter 内核，增加可读性图像核验模式。固定 Python 直接依赖，以及独立安装后导出的 Windows x64 / Python 3.11.8 完整依赖清单，并配置 Windows/Ubuntu GitHub Actions 回归。

本次实测：原环境单线程 `python phase1/verify_baselines.py` 通过六个 Notebook、35 行扫描与 13 份保存产物比较；全新 Windows 环境 `python -m pip check` 无依赖冲突，`python phase1/verify_baselines.py --numeric-only` 通过同样的数值核验及图像可读取性检查，`python -m unittest discover -s tests -q` 通过 51/51（21.788 s），其中新增共享模型定义/配置隔离回归及 Phase 6 的 56 条汇总、112 个计数与比率组合重算测试。38 个 Phase 4–6 Python 模块全部导入成功。独立工作目录复跑 `python phase4/ofdm_isac_modulation.py`，4 份 CSV 文本完全一致，1 张 PNG 逐字节一致。Git 追踪的历史 Notebook、数据、图像、RTL、ROM、JSON 及日志均无修改。未重新运行耗时的 Phase 6/7 全量仿真或布局布线。GitHub Actions 尚待发布后实际执行。

历史记录中“独立复核”指内部程序复算和交叉验证；无外部同行或导师评审记录。原科研记录中的 F99 门限依据为有效样本数下的 F 分布近似，独立样本统计校验和共同实测虚警率下的算法比较尚未完成。工程整理涉及的源码以本次改动和 `25e703c` 的差异解释，原 Phase 6/7 实验版本仍可通过 `3e849a9`、`7615c96` 及历史哈希定位。

2026-12-26，首次 GitHub Actions 运行中，`ubuntu-latest` 已使用 Ubuntu 26.04，Python 3.11.8 在该镜像上不可用，任务在环境安装阶段失败。回归工作流调整为 Ubuntu 24.04 并使用 Python 3.11 系列可用补丁版本，依赖锁定和所有科研代码保持原样。

2026-12-26，提交 `76ef60a` 的 GitHub Actions 已结束：[运行日志](https://github.com/Ryan-2727/6G-ISAC-Lab/actions/runs/51886914986)中 Windows 完成 51 项回归，Ubuntu 24.04 完成 50 项并按预期跳过 1 项 Windows 专用 C# 编译测试。两条任务均成功。

2026-12-26，进一步整理仓库展示与复现入口。README 增加原始共享帧距离–多普勒图和根据 Phase 6 归档 CSV 的 28 个计数/比率生成的七方法对照图；新增绘图脚本、文献资料索引，以及 MIT 许可证和软件项目引用文件（本地待审核）。保留历史实验、科研贡献说明和版本记录。Phase 4 带宽/观测时长及子载波间隔扫参改用共享模型工厂，同时保留历史编译定义调用。原 Windows 环境单线程运行 `python -m unittest discover -s tests -q`，51/51 项通过（21.722 s）。在独立临时目录复跑 `python phase4/ofdm_isac_sweeps.py` 和 `python phase4/ofdm_isac_spacing.py`，共 4 份 CSV 文本一致、2 张 PNG 逐字节一致；未写入原实验目录。通过 CFF 1.2.0 官方 JSON Schema 校验 `CITATION.cff`。本次仅进行历史结果复核及文档绘图，未开展新增科研实验。

### 历史阶段纪要

<details>
<summary>2026-12-19 至 2026-12-26 的逐项进展</summary>

2026-12-19，Phase 0 工程验收通过，进入 Phase 1。BPSK 和 Gray QPSK 的无噪声回环及 AWGN 误码率对照均已验证。

2026-12-20，完成 Gray 16QAM AWGN 基线，BER 和 SER 均通过验收。

2026-12-20，完成接收端已知信道的相干 BPSK 平坦瑞利衰落基线，七个扫描点通过 BER 验收。

完成 BPSK 两径频率选择性衰落基线。手算卷积、ISI 和七点 BER 对照均已验证。

2026-12-20，Phase 1 工程复核通过，进入 Phase 2。最小 OFDM 收发链路已通过 IFFT/FFT、循环前缀和无噪声回环验证。

已完成已知两径频响下的逐子载波 ZF，4 采样 CP 下两组无噪声实验均为零误码。

已在同一链路验证导频 LS、有限时延 DFT 插值和逐子载波 ZF。两组信道的导频 LS-ZF 均为 0/12 数据误码。

已完成同一导频布局下的 AWGN 扫描，实测 NMSE、BER 和 EVM 及已知信道对照已保存。

已完成已知信道及导频 LS 下的同样本 ZF/MMSE 对照，近深衰落频点的噪声功率增益已独立核验。

2026-12-20，完成 Phase 2 公共载波频偏（CFO）与两径时变抽头多普勒验证，Phase 2 全阶段工程验收通过，进入 Phase 3。

2026-12-20，完成 Phase 3 单站 OFDM 感知基线、窗函数与补零对照、相近双目标及带宽分辨验证、多目标场景与 2D CA-CFAR 虚警率/检测率验收，Phase 3 验收通过，已具备进入 Phase 4 通感一体 MVP 的入口条件。

2026-12-20，Phase 4 首版共享帧通感 MVP 验收通过，作为通感参数对照的共同基线。

2026-12-20，完成 Phase 4 带宽和观测时长两组单变量对照，中心配置复现共享帧 MVP，记录了通信理论对照、感知误锁定和 2D CA-CFAR 统计。

2026-12-20，完成 Phase 4 子载波间隔对照，验证固定帧结构时带宽、观测时长和两轴栅格的联动，保留通信与感知指标。

2026-12-20，完成 Phase 4 Gray QPSK 与 Gray 16QAM 同平均符号能量对照，验证逐子载波相除的条件噪声方差、距离–多普勒图的平均噪声功率和匹配滤波的感知表现。

2026-12-20，完成 Phase 4 频域资源分配对照，验证满载导频密度对通信估计的影响，以及等空洞比例的三种布局对感知旁瓣、检出和虚警的影响。

2026-12-20，Phase 4 阶段验收通过，进入 Phase 5。已完成共享帧单径高速移动对照，量化了忽略符号内 ICI 对通信和感知指标的影响。

2026-12-20，完成同一共享帧的帧内距离走动对照。两套时域模型在全部 18 个速度点使用相同发送数据与噪声，记录了额外通信误差以及感知峰值、检出格和估计误差的变化。

2026-12-20，完成同一样本及帧平均接收 SNR 下的时变两径对照。单径组逐点复现距离走动基线，已量化通信误差、主径感知误差和副径检出。

2026-12-20，完成共享帧时变两径下的单目标与双目标对照。已记录主弱目标检出、关联后的距离和速度误差，以及同噪声移除副径后得到验证的误锁。

2026-12-20，完成共享帧时变两径双目标的差速扫描。全部 18 个主速度均纳入仿真，比较了七个速度差下的主弱目标检出、条件定位误差和副径误锁。

2026-12-20，完成差速双目标的 LOS/NLOS 配对。弱目标直达径全帧置零，保留主目标两径和弱目标副径的原增益，量化了真值检出、条件定位误差和经移除副径确认的误锁。

2026-12-21，完成弱目标帧内遮挡及静止杂波的配对实验，已验证等能量遮挡、两档杂波功率及联合场景的指标。

2026-12-21，Phase 5 工程验收通过。七个实验入口、21 份结果文件和全仓 20 项测试已核验，具备 Phase 6 入口条件。

2026-12-22，启动 Phase 6，完成慢时间去均值的论文方法复现和首轮配对抗杂波验证。已量化强静止杂波下的检出恢复、低速损失及纯噪声虚警率。

2026-12-22，完成 Phase 6 杂波 Doppler 展宽配对扫描。已核验去均值检出下降的起点、相对原 CA-CFAR 的收益收窄、低速检出及杂波距离格的局部虚警。

2026-12-22，完成 Phase 6 独立空场标定的背景功率归一化对照。在六个重点展宽下验证了低速检出提升及局部虚警下降。

2026-12-22，完成 Phase 6 低速目标与杂波距离间隔扫描。两个低速场景在距最强杂波由半格缩至四分之一格时，背景归一化由领先转为落后，共格时无确认检出。

2026-12-22，完成 Phase 6 固定标定后的杂波距离漂移扫描。量化了邻格目标的方向相关检出边界，以及包含杂波邻行时的局部虚警交叉点。

2026-12-22，完成 Phase 6 因果在线背景图配准对照。核验了局部虚警恢复、低速检出的方向差异和目标对背景更新的影响。

2026-12-22，完成 Phase 6 三条杂波独立距离漂移对照。记录了单参考配准的邻格检出优势丢失点、局部虚警持平点和目标吸收复查。

2026-12-22，完成 Phase 6 分路径在线配准对照。已量化局部虚警恢复、方向相关的低速检出收益及分路径拟合的目标误吸收。

2026-12-22，完成 Phase 6 历史目标保护复测。已量化目标诱发衰减的下降、邻格和共格确认检出的部分恢复，以及局部虚警的保持情况。

2026-12-22，完成 Phase 6 跨帧相位复测。3.1 ms 帧起点间隔下，历史保护的低速检出收益消失，超过 1 dB 的误吸收仅少 3 帧，分路径配准的局部虚警优势保持。连续帧对照复现了帧率混叠下的保护收益。

2026-12-22，完成 Phase 6 历史相位斜率补偿对照。3.1 ms 下误吸收从 1,009 帧降至 220 帧，确认检出从 677 帧恢复至 886 帧，分路径的局部虚警水平保持。

2026-12-23，完成 Phase 6 非零多普勒杂波相干性扫描。相位估计在 0.05 档开始锁到杂波，0.35 档出现多数锁定。相位补偿的误吸收与检出优势分别在 0.50 和 0.70 档反转，全相干时局部虚警高于单参考。

2026-12-23，完成 Phase 6 目标与杂波帧间斜率间隔扫描。0.20–0.70 相干功率内，汇总多数锁定与误吸收失效档位未因斜率接近而提前，接近和混叠的汇总检出均保留改善；混叠时斜率匹配无法区分目标与杂波。

2026-12-23，完成 Phase 6 完全混叠下的目标与杂波初相扫描。两种速度汇总的检出和误吸收在 18 个测试角度均改善。2.008 m/s 检出的反转边界位于 40–50° 与 270–280°，独立无目标局部虚警优势保持。

2026-12-23，完成 Phase 6 独立噪声与杂波抖动下的初相边界复测。8 组新序列中，40–50° 与 270–280° 的原方向分别复现 0、1 组。多数新组的四端点误吸收增加，局部虚警仍低于单参考。

2026-12-23，完成 Phase 6 八组既有随机序列的 2.008 m/s 全周初相复测。17 个测点均无八组同向的检出或误吸收改善，检出支持最高为 150°、180°、210° 的 5/8 组，独立局部虚警仍低于单参考。

2026-12-24，完成 Phase 6 完全混叠下的 0.70 与 1.00 相干功率整周配对。完全相干使 7/8 组的相位补偿检出差进一步变差，独立局部虚警从 21 增至 267 次，八组仍均低于单参考。

2026-12-24，完成 Phase 6 固定距离与走动回波上的静态/动态真值门 2×2 因子分解。确认检出与误吸收优势反转均由物理距离走动回波主导（检出 Shapley 占比 93.19%/81.70%，误吸收占比 107.29%/105.58%）；静态门在完全相干档放大 `removed_gate` 歧义，动态门对误吸收优势反为负贡献，两种局部虚警对真值门严格不变且 0.925→1.00 上升方向在 32/32 配对保持。

2026-12-24，完成 Phase 6 杂波锁定、路径配准失配与局部虚警暴增的微观机制诊断。量化证实原相位补偿在 `±1` Doppler 96.7%/93.7%/77.1% 锁定相干杂波，将 `min(-1,+1)` 杂波剖面打塌至 5.5%–13.6%，致三路配准误差飙升（99.8%–99.9% 局部虚警发生在失配 $\ge 0.25$ 格帧，94.8%–96.5% 集中于 `±1` Doppler、75.4%–82.1% 集中于路径 0 及其重叠行）；同时查明走动回波离格后双径 Dirichlet-sinc 距离旁瓣同时污染 `-1/+1` 击穿 `profile.min(axis=1)`，是原历史保护在走动下扰动增至约 3 倍并触发优势反转的物理根源。

2026-12-24，完成 Phase 6 因果 $F(30,30)$ 对称性门控相位斜率补偿（`ASYM_F99`）全量 64 组配对验证、消融（`F995` 与 `TRI_MED`）、三轴泛化测试（相干度 0.00–1.00、目标速度 0.5/1.0/1.5 Δv、路径间独立杂波初相）与 9 方法复杂度统计。**Phase 6 全阶段工程验收通过**（26 份脚本、68 份 CSV、23 张图与全仓 29 项单元测试全部通过），具备进入可选 Phase 7 的入口条件。

2026-12-24，完成 **Phase 7A ASYM_F99 自适应链路定点存储精度扫描**。12/16/20 位均零饱和，16 与 20 位通过全部 96 个汇总验收配置，12 位因配准 RMSE 超限未通过 54 个配置。推荐 16 位作为已测试三档中的最低可用位宽，保留 20 位精度裕量对照。全量浮点归档逐条复现，全仓 32 项单元测试通过。

2026-12-24，完成 **Phase 7B 配准误差敏感性诊断与混合精度优化**。定位拟合剖面 EMA、路径模板及 F99 功率比近门限翻转两类敏感机制，536 个序列复现 Phase 7A 的 18 个已知超限配置，完成 15 种混合精度消融和 4 种代表性配置的全量评分。推荐 `ema_template20`（两组 EMA 与路径模板 20 位，其余存储级 16 位），全部 96 个汇总与 768 个逐随机组配置通过，最坏逐组配准 RMSE 0.018626 格，历史及 EMA 紧凑存储 4,728 B。全仓 37 项单元测试通过。

2026-12-25，完成 **Phase 7C ASYM_F99 位真整数处理链验证**。以 `ema_template20` 字长为基础实现 256 点历史 FFT、整数 EMA/F99、精确整数配准比较、固定增益计算与 CA-CFAR，复用全量 16,832 个配对评分窗，并单独复核 704 个 512×256 RD 前端 FFT 探针。相对浮点和混合代理的 96 个汇总及 768 个逐组配置均通过，标称累加器零溢出、原场景存储零饱和。全仓 42 项单元测试通过。

2026-12-25，Phase 7D 完成全量数值与参考 RTL 验收。84,480/84,480 帧、704 条轨迹完整；RD 最大 RMSE 0.00020013、最大 1 LSB、零饱和，开环检测 21,079/21,079 无翻转。闭环 4 次检出及 4 次局部标记变化均集中于已知 F99 临界轨迹。6 通道 RD 和自适应 RTL 夹具全部零失配，ECP5-85F 布线 Fmax 分别为 108.73/104.69 MHz，六通道 100 MHz 约束通过。100 MHz RD 理想/压力延迟分别 2.880/3.587 ms，后者超 3.1 ms；六通道与自适应同片 DSP 预算为 162/156。49/49 项测试通过。外存控制器、系统调度及上板实测仍待验证。[Phase 7D 验收与复现](phase7/phase7d/README.md)

2026-12-26，Phase 7D 发布前独立复核通过。全量 84,480 帧、176 个原始检查点、704 个 Phase 7C 探针、30 个来源文件哈希及 23 份 PNR 报告一致；重复综合两套顶层网表和七项 RTL 仿真均逐字节复现原证据，全仓 49/49 测试通过。[独立复核日志](phase7/phase7d/evidence/independent_review.log)。

</details>

## 已完成任务

- 建立研究和复现规范，整理 [科研规划](PROJECT_PLAN.md)，细化前 30 天安排、阶段验收和 Phase 4 最小通感模型。
- 核对 Colab、NumPy、Matplotlib 官方教程和数字通信、OFDM 雷达参考资料，链接已录入规划。
- 确认本机 Python 科学计算库及 Git 可用，完成第 1 天示例的本地自检。
- 2026-12-02，添加 [.gitignore](.gitignore)、[requirements.txt](requirements.txt)、[第 1 天 Colab 起步 Notebook](phase0/day1_sine_fft_starter.ipynb)、[第 3 天文献笔记模板](notes/day3_ofdm_radar_note.md)和 [Phase 0 自检脚本](tests/test_phase0_fft.py)。Notebook 使用规划中的 64 Hz 基准代码，练习填写区均为空。
- 2026-12-19，将 [FFT Notebook](phase0/day1_sine_fft_starter.ipynb) 完成为双频对照，保存实测输出和带单位的时域、频域图。完成 [OFDM 雷达文献笔记](notes/day3_ofdm_radar_note.md)，并按工程验收方式更新规划。
- 审查 Phase 0 暂存差异，`git diff --cached --check` 通过。用 `git show --stat --oneline HEAD` 核对本地验收提交 `306b2e0` 和五个文件。
- 建立并运行 [Phase 1 BPSK 无噪声 Notebook](phase1/bpsk_noiseless.ipynb)，记录映射、归一化、零门限判决和误码率。
- 在 [BPSK AWGN Notebook](phase1/bpsk_awgn.ipynb) 中复跑四比特无噪声回环，并完成固定种子的带噪扫描，保存 [BER 曲线](phase1/bpsk_awgn_ber.png) 和 [误码统计 CSV](phase1/bpsk_awgn_ber.csv)。
- 完成 [Gray QPSK AWGN Notebook](phase1/qpsk_awgn.ipynb)，保存 [4 dB 星座图](phase1/qpsk_awgn_constellation.png)、[QPSK/BPSK BER 曲线](phase1/qpsk_awgn_ber.png) 和 [逐点误码统计 CSV](phase1/qpsk_awgn_ber.csv)。BPSK 对照读取提交 `7cdadcf` 中的 [实测 CSV](phase1/bpsk_awgn_ber.csv)。
- 2026-12-20，完成 Phase 2 剩余项：复核 [最小 OFDM Notebook](phase2/ofdm_minimal.ipynb) 及 6 份既有 CSV；新建并验收 [CFO 与多普勒 Notebook](phase2/ofdm_cfo_doppler.ipynb)，保存 [CFO 统计 CSV](phase2/ofdm_cfo_checks.csv)、[多普勒统计 CSV](phase2/ofdm_doppler_checks.csv)、[CFO 效应图](phase2/ofdm_cfo_effects.png) 与 [多普勒效应图](phase2/ofdm_doppler_effects.png)，并补充 [Phase 2 自动化测试](tests/test_phase2_cfo_doppler.py)。Phase 2 全阶段验收通过。
- 2026-12-20，完成 Phase 3 感知基线：新建并验收 [单站 OFDM 感知 Notebook](phase3/ofdm_sensing_baseline.ipynb)，保存 [单目标检验 CSV](phase3/sensing_single_target_checks.csv)、[双目标与带宽分辨 CSV](phase3/sensing_two_target_resolution.csv)、[多目标与 CFAR CSV](phase3/sensing_multi_target_cfar.csv)、[距离–多普勒图](phase3/sensing_rd_maps.png)、[窗函数与分辨图](phase3/sensing_window_resolution.png) 及 [CFAR 性能图](phase3/sensing_cfar_performance.png)，并补充 [Phase 3 自动化测试](tests/test_phase3_sensing.py)。Phase 3 验收通过。

## 实验结果与验证

- 环境自检于 2026-11-30 在项目根目录执行。Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、Git 2.54.0.windows.1。此时项目尚无 Git 提交，代码版本为规划文档中的第 1 天示例。
- 用 `python -` 执行从规划提取的示例，并将 Matplotlib 设置为 Agg 后端。采样率 1024 Hz、128 个采样点，输入频率依次为 64 Hz 和 128 Hz。两次峰值分别为 64.0 Hz 和 128.0 Hz，频率栅格间隔均为 8 Hz，绘图通过。该自检为确定性运算，随机种子不适用。
- 2026-11-30 的 Python 环境未检出 `ipykernel`，当时未运行 Notebook 内核。
- 2026-12-02，在项目根目录运行 `python tests/test_phase0_fft.py -v`，用 Matplotlib `Agg` 后端直接执行 Notebook 的 64 Hz 代码单元。采样率为 1024 Hz，采样点数为 128，峰值为 64.0 Hz，各相邻频点间隔为 8.0 Hz。绝对容限为 `1e-12 Hz`，相对容限为 `0`，1 项测试通过。`plt.show()` 提示后端无法交互显示，脚本正常退出。实验为确定性运算，随机种子不适用。
- 本次验证环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2 和 Git 2.54.0.windows.1。自检对应的 Notebook Git blob 为 `a1d1505818f38d2148f08f2b964850083fe1f077`。`python -m json.tool phase0/day1_sine_fft_starter.ipynb` 和 `python -c "import nbformat; nbformat.validate(nbformat.read('phase0/day1_sine_fft_starter.ipynb', as_version=4))"` 均通过，格式检查使用 `nbformat` 5.11.1。另核对了代码与规划逐行一致、四个实验栏和三个文献栏为空。
- `python -m pip install --dry-run --no-index -r requirements.txt` 通过，三项依赖均已由当前环境满足。
- 2026-12-19，采用 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、`ipykernel` 7.4.0、`nbclient` 0.11.0 和 `nbformat` 5.11.1。以 `python -m venv --system-site-packages .venv` 创建本地环境，并用 `.venv\Scripts\python.exe -m pip --disable-pip-version-check install ipykernel` 补齐 Notebook 内核。用 `nbclient.NotebookClient(..., kernel_name="python3").execute()` 启动两个独立的 Jupyter CPU 内核，逐次从头执行。可在同一环境运行 `.venv\Scripts\python.exe -X utf8 -c "from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase0/day1_sine_fft_starter.ipynb` 复现。命令已在 Notebook 副本上验证，文本和图形输出与提交版一致。本机的 NbClient 命令行需要 `-X utf8` 才能读取含中文的 Notebook。
- 两次执行均采用 1024 Hz 采样率、128 点、单位幅度和零初相，分别得到峰值 64.0 Hz（频点 8）和 128.0 Hz（频点 16），频点间隔均为 8.0 Hz。文本输出和四联图的 PNG 字节两次一致，最后一次结果保存在 Notebook 中。`python tests/test_phase0_fft.py -v` 检查峰值、全部频点间隔和四幅图的轴标签，绝对容限为 `1e-12 Hz`，相对容限为 `0`，1 项测试通过。随机种子不适用。
- Colab 云端未执行。本机未配置 Ubuntu WSL 发行版，工程验收采用本地 Jupyter CPU 全新内核。文献出处及正文 §§I–III 已对照 KIT 原文。
- Phase 1 基线复现命令为 `.venv\Scripts\python.exe -X utf8 -c "from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase1/bpsk_noiseless.ipynb`。使用同一环境。输入 `[0, 1, 1, 0]` 映射为 `[+1, -1, -1, +1]`，采用单位增益、零噪声、完美同步和零门限。实测比特能量为 1.0，判决与手算完全一致，误码数为 0/4，BER 为 0.0。映射、判决、能量和 BER 均做精确断言，随机种子不适用。
- BPSK AWGN 实验采用未编码实值基带、等概比特、单位增益、完美同步、零门限和归一化 $E_b=1$。扫描 $E_b/N_0$ 为 −2、0、2、4、6、8、10 dB，各点独立生成 500 万比特及相应的实高斯噪声，合计 3500 万比特。使用 NumPy `default_rng`（PCG64），种子 `20261219`。噪声理论方差为 $N_0/2=1/(2\gamma_b)$，其中 $\gamma_b=10^{(E_b/N_0)_{\mathrm{dB}}/10}$，理论 BER 为 $Q(\sqrt{2\gamma_b})$。
- 运行 `.venv\Scripts\python.exe -X utf8 -c "from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase1/bpsk_awgn.ipynb`。运行环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、`ipykernel` 7.4.0 和 `nbclient` 0.11.0。用全新内核执行副本，导出的 CSV 和 PNG 与首次运行逐字节一致。
- 七点的误码数均通过 Bonferroni 校正后的 99% 二项同时接受区间检查，理论 BER 也均落入逐点 95% Clopper–Pearson 区间。噪声样本方差最大相对偏差为 0.09284%，低于预设的 0.31623%。10 dB 实测误码 24/500 万，BER 为 $4.800\times10^{-6}$，理论值为 $3.872\times10^{-6}$，逐点 95% 区间为 $[3.075,\,7.142]\times10^{-6}$。该点的理论期望误码数仅为 19.36，有限样本造成的相对波动更明显。逐点数据见 CSV。`python -m unittest discover -s tests -v` 通过，Notebook 中的四比特无噪声回归断言及 AWGN 数值检查均通过。
- Gray QPSK 采用单位增益、完美同步和 I/Q 零门限判决。第一位决定 I 路符号，第二位决定 Q 路符号，相邻星座点标签的汉明距离均为 1。无噪声回环为 0/8 误码。每个符号携带 2 比特，归一化 $E_s=2$、$E_b=1$，两路噪声方差各为 $N_0/2=1/(2\gamma_b)$。相同 $E_b/N_0$ 下两种调制的理论 BER 均为 $Q(\sqrt{2\gamma_b})$。
- QPSK 准确沿用 BPSK 的 −2、0、2、4、6、8、10 dB 扫描，每点 500 万比特，即 250 万 QPSK 符号。根种子 `20261219` 经 NumPy `SeedSequence.spawn(2)` 派生比特与噪声的 PCG64 子流。星座图取 4 dB 点前 2,000 个接收符号。
- 运行 `.venv\Scripts\python.exe -X utf8 -c "from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase1/qpsk_awgn.ipynb`。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、`ipykernel` 7.4.0 和 `nbclient` 0.11.0。全新内核复跑的 CSV 和两张 PNG 均与首次运行逐字节一致。`python -m unittest discover -s tests -v` 通过。
- QPSK 七点均通过预设的 99% 二项同时接受区间，I/Q 样本方差最大相对偏差为 0.19232%，低于 0.44721% 的容限。QPSK 与 BPSK 对比的双侧 Fisher 精确检验经 Bonferroni 校正后，七个 $p$ 值均高于 0.01。8 dB 实测 861 个误码，理论期望为 954.54 个，理论 BER $1.9091\times10^{-4}$ 高于该点的 95% 区间 $[1.6089,\,1.8410]\times10^{-4}$。实测误码数仍在预设的全扫描接受区间 $[858,1055]$ 内。10 dB 的 QPSK、BPSK 实测分别为 21、24 个误码，理论期望为 19.36 个。逐点置信区间、误码数量与接受区间保存在 CSV 中。

### Gray 16QAM 验收记录

- 2026-12-20，在单位增益、完美同步和独立复基带 AWGN 下验证 Gray 16QAM。每轴按 00、01、11、10 映射至 $\sqrt{0.4}[-3,-1,1,3]$，最近电平判决。平均 $E_s=4$、$E_b=1$，每轴噪声方差为 $N_0/2$。16 个星座点无噪声回环为 0/64 比特错误、0/16 符号错误，能量核对绝对容限为 $10^{-14}$。
- 沿用 −2、0、2、4、6、8、10 dB 和每点 500 万比特，对应每点 125 万个 16QAM 符号。根种子 20261219 的 PCG64 子流索引 2 和 3 分别用于比特和噪声。对照读取 BPSK 提交 7cdadcf 和 QPSK 提交 a1f2465 的实测 CSV。
- 用闭式高斯尾概率计算精确 BER 和 SER，并用高斯判决区间转移矩阵和汉明权重独立复核，绝对容限为 $10^{-14}$。每轴判错一位、两位和符号错误的 21 项二项计数全部通过 99% 同时接受区间。七点的理论 BER 和 SER 均落在各自逐点 95% 区间内。噪声方差最大相对偏差 0.31036%，低于 0.63246% 容限。
- 10 dB 时，16QAM 记录 8,888 个比特错误和 8,872 个符号错误。实测 BER/SER 分别为 0.0017776 和 0.0070976，理论值分别为 0.001754151 和 0.007004294。相同 $E_b/N_0$ 下，已有 BPSK、QPSK 的实测 BER 分别为 $4.8\times10^{-6}$、$4.2\times10^{-6}$。
- 在 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0、nbclient 0.11.0 和 nbformat 5.11.1 下运行。全新 CPU 内核复跑后，CSV 和两张 PNG 均逐字节一致。既有 unittest 回归通过。
- 实验代码和输出见 [Notebook](phase1/qam16_awgn.ipynb)、[10 dB 星座图](phase1/qam16_awgn_constellation.png)、[BER/SER 对照图](phase1/qam16_awgn_ber_ser.png) 和 [误码统计](phase1/qam16_awgn_stats.csv)。星座图展示该扫描点的前 3,000 个接收符号。

在仓库根目录运行以下命令可复现。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase1/qam16_awgn.ipynb
python -m unittest discover -s tests -v
~~~

### 相干 BPSK 平坦瑞利验收记录

- 沿用等概比特和 $x=1-2b$，取 $E_b=1$。每符号独立生成 $h\sim\mathcal{CN}(0,1)$，I/Q 方差各为 $1/2$，平均功率增益 $\mathbb E|h|^2=1$。复噪声 I/Q 方差各为 $N_0/2$，其中 $N_0=1/\bar\gamma_b$，$\bar\gamma_b$ 为平均线性 $E_b/N_0$。在完美同步且接收端已知 $h$ 时，对 $\operatorname{Re}(h^*y)$ 作零门限判决。四个指定信道的无噪声回环为 0/4 错误，单位增益判决与 AWGN 规则一致。
- 沿用 −2、0、2、4、6、8、10 dB 和每点 500 万比特。根种子 20261219 的 PCG64 子流索引 4、5、6 分别生成比特、信道和噪声，每批 50 万个符号。AWGN 对照读取提交 7cdadcf 的实测 CSV。
- 对指数分布的 $|h|^2$ 独立数值积分，复核闭式 BER $\frac12(1-\sqrt{\bar\gamma_b/(1+\bar\gamma_b)})$，绝对容限为 $10^{-11}$。信道平均功率最大相对偏差 0.090058%，低于 0.22361% 的容限。I/Q 噪声方差最大相对偏差 0.200908%，低于 0.31623% 的容限。$|h|^2<0.1$ 的频率与指数分布的理论概率最大绝对差为 0.000266582，七点均通过该归一化核验。
- 七个误码数均通过预设的 99% 同时二项接受区间。10 dB 实测 115,436 个误码，BER 0.0230872，理论值 0.0232687 高于该点的逐点 95% 区间 [0.02295574, 0.02321921]。误码数位于该点的同时接受范围 [115,270, 117,420] 内。已有 AWGN 实测 BER 为 $4.8\times10^{-6}$。
- 环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0 和 nbclient 0.11.0。全新 Jupyter CPU 内核复跑后，CSV 和 PNG 与首轮逐字节一致。见 [实验 Notebook](phase1/bpsk_rayleigh.ipynb)、[BER 曲线](phase1/bpsk_rayleigh_ber.png) 和 [统计 CSV](phase1/bpsk_rayleigh_ber.csv)。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase1/bpsk_rayleigh.ipynb
python -m unittest discover -s tests -v
~~~

### BPSK 两径频率选择性衰落验收

- 手算使用输入 $[1,-1,1]$ 和两抽头 $[0.5,1]$，零填充后的完整卷积为 $[0.5,0.5,-0.5,1]$。向量化模型、NumPy 卷积和手算逐样本一致。延迟径单独产生一符号平移，主径判决在此无噪声例子中错 2/3 位。
- 蒙特卡洛模型为 $y[k]=h_0x[k]+h_1x[k-1]+w[k]$。等概未编码 BPSK 的 $E_b=1$。两径延时为 $0,T_s$，独立复高斯抽头的平均功率为 0.8 和 0.2，总平均功率为 1。AWGN I/Q 方差各为 $N_0/2$。接收端完美同步且已知抽头，用 $\operatorname{Re}(h_0^*y[k])$ 作零门限判决，延迟径作为 ISI 保留。
- 沿用 −2、0、2、4、6、8、10 dB、每点 500 万个数据比特和根种子 20261219。每点 50,000 个独立块，每块 100 个计数数据符号及一个前置随机 BPSK 符号。PCG64 子流索引 7、8、9 对应比特、抽头和噪声。AWGN 和平坦瑞利对照分别读取提交 7cdadcf 和 073d0cc 的实测 CSV。
- 用有效平均信干噪比 $0.8/(0.2+N_0)$ 计算当前判决器的理论 BER，并用数值积分独立核对，绝对容限为 $10^{-11}$。按独立块的误码率构造近似逐点 95% t 区间及 Bonferroni 校正后的近似 99% 同时区间，七点均通过。抽头功率最大相对偏差 0.696272%，噪声 I/Q 均方最大相对偏差 0.147444%，分别低于 2.23607% 和 0.31623% 的容限。
- 10 dB 实测两径共 365,568 个误码，BER 为 0.0731136，理论值为 0.07359857。同点的平坦瑞利、AWGN 实测 BER 分别为 0.0230872 和 $4.8\times10^{-6}$。在当前主径判决模型下，未消除的 ISI 对应约 0.0527864 的理论高信噪比 BER 极限。
- 在 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0、nbclient 0.11.0 下运行。全新 CPU 内核复跑的 CSV 和两张 PNG 均与首轮逐字节一致。见 [实验 Notebook](phase1/bpsk_two_path.ipynb)、[首块冲激和频率响应](phase1/bpsk_two_path_impulse_response.png)、[BER 对照曲线](phase1/bpsk_two_path_ber.png) 和 [统计 CSV](phase1/bpsk_two_path_ber.csv)。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase1/bpsk_two_path.ipynb
python -m unittest discover -s tests -v
~~~

### Phase 1 工程复核

- 以提交 5713403 为验收基线，在独立的 Jupyter CPU 内核中复跑了 BPSK 无噪声回环，BPSK、QPSK、16QAM AWGN，以及 BPSK 平坦瑞利和两径衰落共六份 Notebook。断言和保存的文本输出一致。五份 CSV 的内容和八张 PNG 的二进制内容均与基线相同。
- 五组扫描共复核 35 行，每组七点、每点 500 万个计数比特。独立检查误码数与 BER、16QAM 的误符号数与 SER、基线 CSV 对照值及各模型理论值。理论数值的绝对复核容限为 $10^{-12}$。原有同时验收条件均通过。QPSK 8 dB 和平坦瑞利 10 dB 的逐点 95% 区间偏差继续保留在本文件的实验记录中。
- 验收命令为 .\.venv\Scripts\python.exe -X utf8 phase1/verify_baselines.py 与 python -m unittest discover -s tests -v，两者通过。使用 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0、nbclient 0.11.0 和 nbformat 5.11.1。随机扫描沿用其 Notebook 内记录的根种子与子流。

### Phase 2 最小 OFDM 收发验证

- [最小 OFDM Notebook](phase2/ofdm_minimal.ipynb) 使用 16 点酉归一化 IFFT/FFT、8 个激活子载波和每符号 4 个 CP 采样。三个 OFDM 符号各承载 8 个固定 BPSK 比特。时延以采样间隔为单位。理想回环采用单位增益、无噪声和完美定时，随机种子不适用。
- 频点 4 的单音与手算复指数逐样本一致，正反变换最大误差均为 0。能量差和 CP 复制误差均为 0，理想回环频域最大误差为 $1.388\times10^{-16}$，恢复 24 个比特且误码数为 0。
- 用固定两径 $h[0]=1,\ h[3]=0.35+0.2j$ 对连续时域流作线性卷积。CP 覆盖最大时延 3 个采样时，去前缀后的时域循环卷积误差为 $2.220\times10^{-16}$，$Y-HX$ 的最大模值为 $4.475\times10^{-16}$，均低于 $10^{-12}$。同一信道无 CP 对照的最大频域误差为 0.269137。此项对照检验卷积等价性，零误码回环对应单位增益理想信道。
- [OFDM 验收 CSV](phase2/ofdm_minimal_checks.csv) 记录 12 项判据。使用上述环境从全新 CPU 内核复跑，CSV 逐字节一致。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase1/verify_baselines.py
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase2/ofdm_minimal.ipynb
python -m unittest discover -s tests -v
~~~

### Phase 2 已知多径信道下的 ZF

- 在 [原 OFDM Notebook](phase2/ofdm_minimal.ipynb) 增加 ZF，沿用 16 点 FFT、8 个激活子载波、三个 OFDM 符号和 24 个固定 BPSK 比特。采用无噪声、完美定时、接收端已知信道，每组比较 4 个采样 CP 与无 CP，及直接判决与 ZF。均衡仅对数值非零的激活频点计算 $\hat X[k]=Y[k]/H[k]$，随机种子不适用。
- 原信道为 $h[0]=1,\ h[3]=0.35+0.2j$，最小激活 $|H[k]|=0.602255$。近深衰落信道为 $h[0]=1,\ h[3]=-1.05j$，在 $k=-4$ 有 $H[k]=-0.05$。4 个采样的 CP 均覆盖 3 个采样的最大时延。两组加 CP 后 ZF 的误码均为 0/24，最大符号误差分别为 $4.576\times10^{-16}$ 和 $4.578\times10^{-15}$，低于 $10^{-12}$。近深衰落组有 CP 时直接判决为 3/24 误码。
- 无 CP 时，原信道 ZF 后仍为 0/24 误码，RMS EVM 为 14.73%。近深衰落组的 ZF 将误码数由 3/24 降为 1/24，同时 RMS EVM 从 101.08% 升至 166.65%。在该频点，较小的 $|H[k]|$ 放大了残余符号间和子载波间干扰。
- [ZF 验收 CSV](phase2/ofdm_zf_checks.csv) 保存 8 组对照。用显式 DFT 求和和时域延迟叠加独立复核全部结果，EVM、最大符号误差和最小激活频响的绝对容限为 $10^{-12}$。原最小闭环的 12 项检查通过，原始 CSV 无差异。全新 CPU 内核复跑，两份 CSV 均逐字节一致。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、ipykernel 7.4.0、nbclient 0.11.0 和 nbformat 5.11.1。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase2/ofdm_minimal.ipynb
python -m unittest discover -s tests -v
~~~

### Phase 2 导频 LS 信道估计与 ZF

- 沿用 [OFDM Notebook](phase2/ofdm_minimal.ipynb) 的 16 点 FFT、4 采样 CP、三个 OFDM 符号的固定 BPSK 输入和两组已验证的两径信道。实验采用无噪声和完美定时，最大时延为 3 个采样。每个 OFDM 符号的导频位于 $k=-3,-1,2,4$，已知值为 $[+1,-1,+1,-1]$。数据频点为 $k=-4,-2,1,3$，只对 12 个数据比特统计 BER。随机种子不适用。
- 在导频处用 $Y_p/X_p$ 作 LS 估计。对时延索引 0–3 的四个未知抽头做满秩 DFT 最小二乘拟合，再在全部激活频点求频响。导频矩阵秩为 4，二范数条件数为 7.81649。接收端根据已知时延上界重建，实际抽头系数仅用于模拟信道和生成已知频响的 ZF 参照。
- 两组的导频频响最大误差均为 $2.289\times10^{-16}$。原两径、近深衰落的数据频响最大误差分别为 $4.022\times10^{-15}$ 和 $3.227\times10^{-15}$。导频 LS-ZF 和已知信道 ZF 在每组均为 0/12 误码，导频 LS-ZF 的最大符号误差不超过 $3.305\times10^{-14}$，低于 $10^{-12}$。独立用复多项式插值复核 48 条频响记录。
- 保存 [频响幅度对照](phase2/ofdm_pilot_response.png)、[逐符号复频响 CSV](phase2/ofdm_pilot_response.csv) 和 [误码及 EVM CSV](phase2/ofdm_pilot_ber.csv)。全新 CPU 内核复跑后，全部四份 CSV 和频响图均与首轮逐字节一致。原最小链路与 ZF 两份 CSV 和既有提交一致。使用 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、Matplotlib 3.11.2、ipykernel 7.4.0、nbclient 0.11.0 和 nbformat 5.11.1。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase2/ofdm_minimal.ipynb
python -m unittest discover -s tests -v
~~~

### Phase 2 导频 LS-ZF 的 AWGN 验收

- 沿用 16 点酉归一化 OFDM、4 个采样的 CP、导频 $k=-3,-1,2,4$ 和数据频点 $k=-4,-2,1,3$，比较原两径与近深衰落两组信道。扫描发射端 $E_b/N_0$ 从 −2 至 14 dB，间隔 2 dB。每种信道每点 10 万个 OFDM 符号、40 万个数据比特。根种子 20261219 的 PCG64 子流索引 10、11 用于数据和噪声。每个条件只构造一次带噪接收网格，两种 ZF 共用其数据频点。
- 每个有用段的数据能量为 4、导频能量为 4。CP 中数据的期望能量为 1，固定导频的尾部能量为 1.43949221，因此名义发射端 $E_b=(8+1+1.43949221)/4=2.60987305$，实测为 2.60983401。已穷举 16 种数据组合独立复核平均能量。设 $N_0=E_b/10^{(E_b/N_0)_{\mathrm{dB}}/10}$，有效时域段的复噪声 I/Q 方差各为 $N_0/2$，两组原有抽头尺度沿用。
- NMSE 用数据频点上累计误差能量除以真实频响能量，已知信道 NMSE 为 0。18 组实测 NMSE 和已知信道 EVM² 均落在各自理论值的 5 倍抽样标准误内。72 个已知信道逐载波误码计数通过 Bonferroni 校正后的 99% 同时二项区间。独立用 Lagrange 插值复算噪声传播系数并复核理论 BER、NMSE 和 EVM。每点配对误码计数也与两种接收器的误码数差一致。
- 14 dB 时，原两径的 LS NMSE 为 0.167607，LS-ZF 与已知信道 ZF 的 BER 分别为 0.005385、0.0018425，RMS EVM 分别为 0.937666、0.413274。近深衰落的对应值为 NMSE 0.103961、BER 0.148940 和 0.113545、RMS EVM 1.54472 和 3.25300。近深衰落处的真实小频响放大了已知信道 ZF 的噪声，此处有限样本的 LS-ZF EVM 较小，误码数依旧较多。LS-ZF 保留原始除法，未裁切估计频响。
- 保存 [NMSE、BER 和 EVM 曲线](phase2/ofdm_pilot_awgn_curves.png) 和 [18 组统计 CSV](phase2/ofdm_pilot_awgn_stats.csv)。使用 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0 和 nbclient 0.11.0。全新 CPU 内核复跑的五份 CSV 和两张 PNG 均逐字节一致，既有四份 CSV 和无噪声频响图与提交 7476729 一致。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase2/ofdm_minimal.ipynb
python -m unittest discover -s tests -v
~~~

### Phase 2 同样本 ZF 与 MMSE

- 沿用两组固定两径信道、16 点酉归一化 OFDM、4 采样 CP、导频 −3、−1、2、4、数据频点 −4、−2、1、3。扫描发射端 $E_b/N_0$ 为 −2 至 14 dB，步长 2 dB。每信道每点 10 万个 OFDM 符号与 40 万数据比特，根种子 20261219。四种接收分支共用现有 AWGN 循环生成的接收网格，原 ZF 统计逐项相同。
- 发射端 $E_b=2.60987305$ 已含 CP 与导频能量，用于换算 $N_0$。酉 FFT 下每个复频点噪声方差为 $N_0$，实部和虚部各为 $N_0/2$。MMSE 权重为 $G^*/(|G|^2+N_0/E_s)$，其中数据 BPSK 的 $E_s=1$，$G$ 为真实或导频 LS 频响。EVM 直接比较均衡输出与发送符号，包含 MMSE 的幅度收缩。
- 相同 $G$ 下，MMSE 与 ZF 只差一个正实增益，36 组对照的硬 BPSK 判决逐位相同。36 组的全数据频点 RMS EVM 与指定频点噪声功率增益均因 MMSE 下降。72 个输出噪声功率在理论值的 5 倍条件抽样标准误内。已知信道 EVM² 也通过解析均方误差的 5 倍标准误检查。独立复核了 $k=-4$ 的已知频响增益、全频点 EVM 理论、原有 ZF 统计及各配对误码数。
- 在近深衰落组 14 dB、$k=-4$ 处，已知信道的 ZF/MMSE 噪声功率增益分别为 400 和 0.2208255，RMS EVM 为 6.451538 和 0.9883662，BER 均为 0.4152。导频 LS 的对应增益为 26.10535 和 1.60171，RMS EVM 为 2.088571 和 1.077897，BER 均为 0.4940。全数据频点的已知信道 BER 为 0.113545，导频 LS BER 为 0.148940，均与均衡器选择无关。
- 保存 [全带 BER/EVM 图](phase2/ofdm_zf_mmse_curves.png)、[近深衰落频点图](phase2/ofdm_zf_mmse_near_null.png) 和 [72 组统计 CSV](phase2/ofdm_zf_mmse_stats.csv)。Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0 和 nbclient 0.11.0。全新 CPU 内核复跑的六份 CSV、四张 PNG 逐字节一致。既有 AWGN 数据和其他回归输出与提交 ec6d22e 一致。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase2/ofdm_minimal.ipynb
python -m unittest discover -s tests -v
~~~

### Phase 2 频偏、多普勒验证与阶段验收

- **基线复跑核对**：在提交 `cf2e73a` 上于全新 Jupyter CPU 内核复跑 [phase2/ofdm_minimal.ipynb](phase2/ofdm_minimal.ipynb)，既有 6 份 CSV 与 4 张 PNG 全部与基线逐字节一致。
- **模型与参数约定**：[phase2/ofdm_cfo_doppler.ipynb](phase2/ofdm_cfo_doppler.ipynb) 完全沿用 `ofdm_minimal.ipynb` 的 16 点酉归一化 OFDM、4 采样 CP（单符号总长 $N_{\rm sym}=20$ 采样）、激活子载波 $k\in\{-4,-3,-2,-1,1,2,3,4\}$、8 个零子载波、导频 $k\in\{-3,-1,2,4\}$（$[+1,-1,+1,-1]$）、数据 $k\in\{-4,-2,1,3\}$、基准两径抽头 $a_0=1\ (\ell_0=0),\ a_1=0.35+0.2j\ (\ell_1=3)$，以及含 CP 与导频开销的发射端 $E_{b,\rm tx}=2.6098730532169334$（已与 `ofdm_pilot_awgn_stats.csv` 核对，误差容限 $10^{-12}$）。采用根种子 `20261219` 下的 PCG64 子流索引 12–15（与既有实验无重叠）。
- **公共载波频偏（CFO）验证**：定义归一化频偏 $\varepsilon = f_{\rm CFO}/\Delta f$，在全局采样点 $n_{\rm global}$ 注入 $e^{j2\pi\varepsilon n_{\rm global}/N}$，扫描 $\varepsilon\in\{0, 0.01, 0.02, 0.05, 0.10, 0.20, 0.35\}$。无噪声段（64 符号 / 256 数据比特）验证时域注入与解析 ICI 耦合矩阵 $C_{k,q}=S(q-k;\varepsilon)$ 的最大误差不超过 $2.15\times10^{-14}$（容限 $10^{-12}$）。零频偏回归（$\varepsilon=0$）无噪零子载波泄漏 $9.60\times10^{-33}$、数据 ICI 为 $1.98\times10^{-32}$，AWGN 10 dB（50,000 符号 / 200,000 数据比特）未补偿与补偿逐位一致（已知信道 ZF BER 0.02290，理论 0.02278；导频 LS-ZF BER 0.06214，LS NMSE 0.4212 vs 理论 0.4222）。未补偿下，静态已知信道 ZF 因跨符号相位累积在 $\varepsilon\ge 0.01$ 即退化至 BER $\approx 0.50$；逐符号导频 LS-ZF 可自动吸收公共相位旋转，但仍受符号内 ICI 影响，10 dB BER 由 0.06214（$\varepsilon=0$）升至 0.06606（0.05）、0.07986（0.10）、0.13165（0.20）与 0.24045（0.35），同时无噪零子载波泄漏由 0 升至 6.92%（数据 ICI 达 21.85%）。施加时域共轭已知频偏补偿 $e^{-j2\pi\varepsilon n_{\rm global}/N}$ 后，全部 7 个频偏点的无噪泄漏恢复至 $\le 1.75\times10^{-32}$、无噪 BER 为 0、EVM $\le 3.90\times10^{-16}$，10 dB AWGN 下的已知信道 ZF BER/EVM²、导频 LS NMSE 与零子载波噪声功率全部通过 5 倍标准误及 Bonferroni 99% 同时二项检查。
- **时变抽头多普勒与忽略符号内干扰适用条件**：构建两径线性时变（LTV）信道 $h_{\ell_p}[n]=a_p e^{j2\pi\nu_p n/N}$（$\nu_p=f_{D,p}/\Delta f$）。交叉检验公共多普勒（$\nu_0=\nu_1=0.07$）与公共 CFO（$\varepsilon=0.07$）最大样本差 $3.51\times10^{-16}\le10^{-12}$。差分多普勒（$\nu_0=+\nu_D,\ \nu_1=-\nu_D$，无法用单标量频偏消除）扫描 $\nu_D\in\{0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.10, 0.20, 0.30\}$：验证时域 LTV 卷积与精确频域耦合矩阵误差 $\le 2.52\times10^{-14}$，相邻符号抽头相位增量严格等于 $\pm 2\pi\nu_D(N_{\rm sym}/N)$（容限 $10^{-12}$），单符号有用段相位跨度为 $2\pi\nu_D(N-1)/N$。对比静态 $t_0$ ZF、逐符号中点冻结准静态 ZF 与逐符号导频 LS-ZF（10 dB AWGN，每点 20,000 符号 / 80,000 数据比特）：
  - **强小多普勒区间（$|\nu_D|\le 0.02$）**：无噪数据 ICI $\le -30.1\text{ dB}$，准静态相对 RMS 误差 $\le 3.55\%$，符号内相位跨度 $\le 0.118\text{ rad}$，10 dB 中点 ZF BER（0.0101–0.0112）与零 ICI 准静态理论（0.0107）一致。
  - **工程适用边界（$|\nu_D|\le 0.05$）**：数据 ICI $=-22.5\text{ dB}$（功率占比 $<1\%$），准静态误差 8.74%，符号内相位跨度 $0.295\text{ rad}$，10 dB 中点 ZF BER 仅轻度上升至 0.0117（导频 LS-ZF 为 0.0522）。
  - **符号内 ICI 失效区（$|\nu_D|\ge 0.10$）**：$\nu_D=0.10/0.20/0.30$ 时数据 ICI 升至 $-16.3/-10.6/-7.3\text{ dB}$，中点 ZF BER 恶化至 0.0155 / 0.0309 / 0.0718（显著偏离零 ICI 理论 0.0107；注：$\nu_D=0.20$ 因 $2\nu_D N_{\rm sym}/N=0.5$ 出现频闪相位交替，理论均值为 0.0093），导频 LS-ZF BER 升至 0.0620 / 0.0924 / 0.1833。另即使在 $\nu_D=0.002$，不跟踪时变的静态 $t_0$ ZF 在长帧下因跨符号相位累积亦失效（BER 0.5007），清晰区分了跨符号相干时间限制与符号内 ICI 限制。
- **未验证项**：盲/导频辅助频偏估计器、定时偏移与采样时钟偏移（SFO）、以及 ICI 矩阵消除均衡尚未实现，按规划留待后续阶段。
- **Phase 2 验收结论**：IFFT/FFT 与 CP 等价性、无噪及带噪多径 ZF/MMSE、导频 LS 估计、公共 CFO 注入与补偿、以及时变抽头多普勒与忽略 ICI 边界均已完成实测并有代码、CSV、图与测试佐证。全新内核复跑 [phase2/ofdm_cfo_doppler.ipynb](phase2/ofdm_cfo_doppler.ipynb)，4 份新产物逐字节一致。**Phase 2 验收通过，正式进入 Phase 3。**
- **交付与环境**：见 [phase2/ofdm_cfo_doppler.ipynb](phase2/ofdm_cfo_doppler.ipynb)、[ofdm_cfo_checks.csv](phase2/ofdm_cfo_checks.csv)、[ofdm_doppler_checks.csv](phase2/ofdm_doppler_checks.csv)、[ofdm_cfo_effects.png](phase2/ofdm_cfo_effects.png)、[ofdm_doppler_effects.png](phase2/ofdm_doppler_effects.png) 与 [tests/test_phase2_cfo_doppler.py](tests/test_phase2_cfo_doppler.py)。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0、nbclient 0.11.0、nbformat 5.11.1。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase2/ofdm_cfo_doppler.ipynb
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

### Phase 3 单站 OFDM 感知基线与 2D CA-CFAR 验收

- **系统参数与符号约定**（[phase3/ofdm_sensing_baseline.ipynb](phase3/ofdm_sensing_baseline.ipynb)）：采用 6G FR2 智能交通基线，光速 $c=299\,792\,458\text{ m/s}$，载频 $f_c=28\text{ GHz}$（$\lambda=10.7069\text{ mm}$），子载波间隔 $\Delta f=120\text{ kHz}$（$T_u=8.3333\ \mu\text{s}$），循环前缀 $T_{\rm cp}=T_u/4=2.0833\ \mu\text{s}$，含 CP 符号周期 $T_{\rm sym}=10.4167\ \mu\text{s}$，连续子载波数 $N_c=512$（有效带宽 $B=61.44\text{ MHz}$），相干观测符号数 $M=256$（观测时长 $T_{\rm obs}=2.6667\text{ ms}$）。物理瑞利分辨率为 $\Delta R_{\rm phys}=c/(2B)=2.4397\text{ m}$、$\Delta v_{\rm phys}=\lambda/(2T_{\rm obs})=2.0075\text{ m/s}$（$\Delta f_D=375.0\text{ Hz}$）；CP 保护距离 $R_{\rm cp}=312.28\text{ m}$，无模糊距离 $R_{\rm unamb}=1249.14\text{ m}$，无模糊速度 $v_{\rm unamb}=\pm 256.96\text{ m/s}$。$v=30\text{ m/s}$ 时 $\nu=f_D/\Delta f=0.0467<0.05$，满足 Phase 2 确认的小多普勒近似条件。约定往返时延 $\tau=2R/c>0$ 进入 $\exp(-j2\pi k\Delta f\tau)$，径向速度 $v>0$ 表示接近（$f_D=+2v/\lambda>0$，进入 $\exp(+j2\pi m T_{\rm sym}f_D)$），$v<0$ 表示远离。发送符号 $X[k,m]$ 为单位模 QPSK（$|X|=1$），采用噪声方差守恒归一化（$\mathbb{E}[|\text{RD}_{\rm noise}|^2]=\sigma_w^2$，矩形窗理论处理增益 $G_p=N_c M=131\,072\approx 51.18\text{ dB}$）。随机子流采用根种子 `20261219` 下的 PCG64 索引 16–23。
- **可手算无噪声单目标断言**：
  - 接近目标（索引 $\ell_0=25,\ p_0=+12$，偏移索引 140，$R=60.9929\text{ m},\ v=+24.0905\text{ m/s}$）：实测峰值精确落于 `(25, 140)`，距离与速度误差为 `0.0`，峰值增益 51.175 dB，其余 131,071 个栅格最大旁瓣 $9.49\times10^{-13}\le 10^{-11}$。
  - 远离目标（索引 $\ell_0=40,\ p_0=-10$，偏移索引 118，$R=97.5887\text{ m},\ v=-20.0754\text{ m/s}$）：实测峰值精确落于 `(40, 118)`，误差 `0.0`，确认速度正负符号与 `fftshift` 轴向无误。
- **栅格外目标、加噪、窗函数与补零对照**：目标设于 $R=62.15\text{ m},\ v=+25.00\text{ m/s}$（近半栅格偏置）。
  - 无噪声下，Rect 与 Hann 在 `ZP=1` 时的误差均为 $(1.157\text{ m},\ 0.910\text{ m/s})$，满足 $\le\Delta R/2\ (1.220\text{ m})$ 与 $\le\Delta v/2\ (1.004\text{ m/s})$；`ZP=4` 将 FFT 栅格间隔缩为 $(0.610\text{ m},\ 0.502\text{ m/s})$，单目标估计误差降至 $(0.063\text{ m},\ 0.094\text{ m/s})$，但 **3 dB 主瓣物理宽度不变**（Rect 恒为 $2.15\text{ m} / 1.77\text{ m/s}$，PSL $-13.27\text{ dB}$；Hann 恒为 $3.51\text{ m} / 2.89\text{ m/s}$，PSL $-31.47\text{ dB}$，二维处理增益损失 3.52 dB）。
  - 加噪对照（每配置 50 次配对蒙特卡洛）：输入 $\text{SNR}_{\rm in}=-20\text{ dB}$（高 RD SNR $\sim 31\text{ dB}$）时全部 4 组 RMSE 均保持在各自半栅格内；在低信噪比 $\text{SNR}_{\rm in}=-38\text{ dB}$（RD SNR $\sim 13\text{ dB}$ 且叠加栅格跨越损失）时出现全局离群噪声峰，全部 4 组 RMSE 退化至 218–676 m / 37–141 m/s（`half_grid_pass=False`，保留该阈值效应失败记录）。
- **相近双目标、动态范围遮蔽与文献笔记带宽验证**（采用频带中心正交相对相位 $\Delta\phi_{\rm center}=\pi/2$，严格等价于非相干功率叠加；谷深判据 $\ge 3\text{ dB}$）：
  - 同速等幅双目标（$B=61.44\text{ MHz},\ \Delta R_{\rm phys}=2.44\text{ m}$）：间距 $1.50\text{ m}\ (0.61\,\Delta R)$ 与 $2.44\text{ m}\ (1.00\,\Delta R)$ 时，即使 `ZP=4` 亦全部**分辨失败**（1.50 m 合并单峰；2.44 m Rect 谷深仅 0.7 dB $<3\text{ dB}$、Hann 0.0 dB），验证补零不能突破带宽物理分辨率；间距 $3.50\text{ m}\ (1.43\,\Delta R)$ 时，`Rect ZP=4` 成功分辨（谷深 6.1 dB），而 `Rect ZP=1`（粗栅格漏谷）与 `Hann ZP=4`（主瓣展宽，谷深 0.2 dB）均**分辨失败**；间距 $5.50\text{ m}\ (2.25\,\Delta R)$ 时全部成功（Rect 16.0 dB、Hann 4.7 dB）。`-15 dB` 带噪复跑得到一致结论。
  - 20 dB 动态范围双目标（$0\text{ dB}$ 强目标 $60.0\text{ m}$ + $-20\text{ dB}$ 弱目标 $68.5\text{ m}$）：`Rect ZP=4` 因 $-13.3\text{ dB}$ 旁瓣掩盖弱目标而**分辨失败**（误锁定 63.43 m 旁瓣）；`Hann ZP=4` 凭 $-31.5\text{ dB}$ 低旁瓣成功检出弱目标（误差 0.19 m）。
  - **第 3 天文献笔记待验证问题闭环**：固定 $\Delta f=120\text{ kHz},\ M=256,\ \text{SNR}_{\rm in}=-15\text{ dB}$，扫描 $B\in\{15.36, 30.72, 61.44, 122.88\}\text{ MHz}$（$N_c\in\{128, 256, 512, 1024\}$），实测 `Rect ZP=4` 最小可分辨间距依次为 $12.20,\ 6.10,\ 3.05,\ 1.52\text{ m}$（严格等于 $1.25\times c/(2B)$），`Hann ZP=4` 依次为 $20.49,\ 10.25,\ 5.12,\ 2.50\text{ m}$（约 $2.05\text{–}2.10\times c/(2B)$），定量证实有效带宽加倍时同速双目标最小可分辨间距严格减半。
- **多目标智能交通场景与 2D CA-CFAR 验收**：采用保护半宽 `(2, 2)`、训练外半宽 `(5, 5)`（$N_{\rm train}=96$）的平方律 2D CA-CFAR（`Rect ZP=1`）。
  - 4 目标 ITS 场景（$-20\text{ dB}$：接近轿车 45 m/+22 m/s、远离卡车 88.5 m/−18.5 m/s、接近 SUV 132 m/+10.5 m/s、弱骑行者 165 m/−6 m/s，$-12\text{ dB}$）：4/4 目标全部检出（距离误差 0.26–1.09 m，速度误差 0.02–0.46 m/s），在 ROI $[0,200]\text{ m}\times[-45,45]\text{ m/s}$ 内为 0 虚警；全图 123,492 个内点共 10 个背景虚警，与 $P_{\rm fa}=10^{-4}$ 下的理论期望 12.3 个一致。
  - **独立噪声虚警率 $P_{\rm fa}$ 核验**：100,000 次严格独立同分布试验在设计 $P_{\rm fa}=10^{-3}$ 与 $10^{-4}$ 下实测 $9.30\times10^{-4}$（99% 接受区间 $[7.30,12.90]\times10^{-4}$）与 $1.10\times10^{-4}$（接受区间 $[0.20,2.00]\times10^{-4}$），全部通过；80 帧完整 $512\times256$ 纯噪声 OFDM 经完整收发处理流水线（9,879,360 个内点 CUT）实测 $9.931\times10^{-4}$ 与 $9.677\times10^{-5}$，与设计值偏差分别仅 0.7% 与 3.2%。
  - **带目标检测率 $P_d$ 与误差验收**（$P_{\rm fa}=10^{-4},\ \alpha_{\rm CFAR}=9.6666$，每点 150 次试验，扫描 $\text{SNR}_{\rm in}=-44\text{ 至 }-20\text{ dB}$，对应 RD SNR $7.2\text{ 至 }31.2\text{ dB}$）：栅格内单目标实测 $P_d$（0.160 / 0.640 / 0.967 / 1.000 / 1.000 / 1.000 / 1.000）全部落入 Swerling-0 CA-CFAR 精确解析理论（0.158 / 0.609 / 0.922 / 0.998 / 1.000 / 1.000 / 1.000）的二项验收区间内，条件 RMSE 为 `0.0`；栅格外目标因约 3–4 dB 栅格跨越损失，$P_d$ 在 RD SNR 17.2 dB 达 0.900、21.2 dB 达 1.000，检出条件下的距离/速度 RMSE 约 1.17–1.28 m / 0.91–0.99 m/s。
  - **保留的 CA-CFAR 遮蔽失败案例**：在 $\text{SNR}_{\rm in}=-34\text{ dB}$（弱目标单独 $P_d\approx 1.000$）条件下，将 $+15\text{ dB}$ 强干扰目标置于 4 个距离栅格（9.76 m，落入训练环 3–5 栅格）处，实测弱目标 $P_d$ 暴跌至 `0.000`（`passed=False`，已保留在 CSV 与图表中，作为后续 OS-CFAR / GO-CFAR 改进动机）。
- **未验证项**：非恒模调制（如 16QAM）下倒数滤波 $Y_{\rm s}/X$ 的噪声放大与匹配滤波对比、子载波非连续/导频空洞引起的旁瓣、长 CPI 距离走动（RCM）、自干扰与地物杂波、以及 OS-CFAR 抗遮蔽方案尚未实现。
- **Phase 3 验收结论与 Phase 4 入口条件**：单站 OFDM 感知模型、手算索引与符号约定、栅格外与窗函数/补零对照、双目标物理分辨与带宽标度律、多目标与 2D CA-CFAR $P_{\rm fa}/P_d$ 均通过验收，且全部负结果/分辨失败/遮蔽失败案例均已完整保留。全新 CPU 内核复跑 [phase3/ofdm_sensing_baseline.ipynb](phase3/ofdm_sensing_baseline.ipynb)，全部 3 份 CSV 与 3 张 PNG 逐字节一致。**Phase 3 验收通过，正式满足 Phase 4 通感一体 MVP 入口条件**：
  1. Phase 2 通信基线（含 CP、导频 LS、ZF/MMSE、CFO 与小多普勒边界 $|\nu|\le 0.05$）已验收；
  2. Phase 3 感知基线（单站频域回波、2D IFFT/FFT 轴向与速度符号、窗函数/补零与 2D CA-CFAR）已验收；
  3. Phase 4 入口时需将通信与感知统一到同一发送帧 $X[k,m]$ 与同一套波形参数（明确连续/导频子载波复用策略、通信调制能量归一化及联合 SNR 定义），验证无噪通信 BER=0、无噪单目标零误差/半栅格误差与带噪联合指标（BER/SER/EVM、频谱效率、感知 RMSE/$P_d$/$P_{\rm fa}$）。
- **交付与环境**：见 [phase3/ofdm_sensing_baseline.ipynb](phase3/ofdm_sensing_baseline.ipynb)、[sensing_single_target_checks.csv](phase3/sensing_single_target_checks.csv)、[sensing_two_target_resolution.csv](phase3/sensing_two_target_resolution.csv)、[sensing_multi_target_cfar.csv](phase3/sensing_multi_target_cfar.csv)、[sensing_rd_maps.png](phase3/sensing_rd_maps.png)、[sensing_window_resolution.png](phase3/sensing_window_resolution.png)、[sensing_cfar_performance.png](phase3/sensing_cfar_performance.png) 与 [tests/test_phase3_sensing.py](tests/test_phase3_sensing.py)。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0、nbclient 0.11.0、nbformat 5.11.1。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase3/ofdm_sensing_baseline.ipynb
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

### Phase 4 共享帧通感 MVP

- **模型与波形**。路侧基站使用单天线发送一帧单位模 Gray QPSK。载频 28 GHz，光速 $299\,792\,458\ \mathrm{m/s}$，子载波间隔 120 kHz，512 个连续数据子载波，256 个 OFDM 符号。名义带宽及复基带采样率均为 61.44 MHz。128 样点 CP 为 2.0833 µs，符号周期 10.4167 µs，观测时长 2.6667 ms。通信端采用单位增益 AWGN、完美同步和已知信道，无导频。感知端采用同一发送网格的单站回波近似，$\alpha=e^{j0.3}$，目标落在 312.284 m 的 CP 保护范围内，测试最大 $|f_D|/\Delta f=0.03892$。采用矩形窗、无补零，距离与速度步长分别为 2.439717 m、2.007539 m/s。距离轴无模糊周期 1249.135 m，速度无模糊区间约 $[-256.965,256.965)\ \mathrm{m/s}$，约定正速为接近。
- **同帧无噪声验收**。`0/262144` 通信比特误码，RMS EVM 为 $2.9943\times10^{-16}$。接近和远离目标分别恢复到有符号索引 `(25, +12)`、`(40, −10)`，距离和速度误差均为 0。栅格外目标设为 62.15 m、+25.00 m/s，绝对误差为 1.157068 m、0.909535 m/s，均在半栅格 1.219859 m、1.003769 m/s 内。酉 FFT 能量守恒、无噪 EVM 和栅格误差的浮点判断采用绝对容限 $10^{-12}$。
- **带噪联合指标**。通信 SNR 为 $E_s/N_{0,c}$，感知 SNR 为 $|\alpha|^2 E_s/\sigma_s^2$，两支路使用独立噪声。每个工作点固定同一共享帧和栅格外目标，重复 120 帧，通信每点累计 31,457,280 比特。含 CP 的名义数据频谱效率为 1.6 bit/s/Hz，未编码原始数据比特率为 98.304 Mbit/s。实测 BER/SER 计数均通过六次比较的 Bonferroni 99% 二项验收，EVM² 均在理论值的五倍标准误内。

| 通信 / 感知 SNR (dB) | BER | SER | RMS EVM | 距离 RMSE (m) | 速度 RMSE (m/s) | $P_d$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 / −40 | 0.158652 | 0.292164 | 0.99986 | 652.039 | 144.528 | 2/120 |
| 6 / −34 | 0.023019 | 0.045519 | 0.50111 | 387.950 | 88.220 | 66/120 |
| 12 / −20 | 0.00003325 | 0.00006650 | 0.25122 | 1.163 | 0.910 | 120/120 |

- **感知判读**。RMSE 使用无距离门限制的全图峰值，计入锁到目标可达范围外的噪声峰。$P_d$ 只检查栅格外目标的最近格是否通过 2D CA-CFAR 门限。保护半宽 `(2, 2)`、训练外半宽 `(5, 5)`，96 个训练单元。纯噪声对照为独立 120 帧，复噪声方差 $10^4$，在 14,819,040 个内区检测单元上记录 1,456 个虚警，$P_{\rm fa}=9.8252\times10^{-5}$，设计值为 $10^{-4}$。偏差在五倍帧间标准误内，单倍标准误为 $2.602\times10^{-6}$。三组联合 SNR 记录独立信道的基线表现，后续参数对照需单独控制波形变量。
- **复现证据**。基线提交 `74e7ae3`，本次 Phase 4 代码位于工作区。Notebook 按顺序以换行连接各代码单元源码并用 UTF-8 编码，SHA-256 为 `ef4ba6d7cc6d4d7615588d54f51a3e7bbf9d0121bbd77ddbeda3448ea11e1224`。根种子 `20261219`，PCG64 子流 24 用于共享帧，25–30 逐工作点用于通信和感知噪声，31 用于纯噪声对照。Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、ipykernel 7.4.0、nbclient 0.11.0、nbformat 5.11.1。两个全新本地 CPU 内核执行通过，3 份 CSV 和 1 张 PNG 逐字节一致。全仓 11 项单测通过。Colab 未运行。
- **交付**。在 Jupyter 中打开 Notebook 并运行全部单元即可重新生成图表。下列命令用于在仓库根目录复跑当前 Windows 环境。另见 [Notebook](phase4/ofdm_isac_mvp.ipynb)、[无噪声验收](phase4/isac_noiseless_checks.csv)、[带噪指标](phase4/isac_joint_metrics.csv)、[纯噪声虚警](phase4/isac_noise_only_cfar.csv)、[距离–多普勒图](phase4/isac_range_doppler.png)和[验收测试](tests/test_phase4_isac_mvp.py)。

~~~powershell
if (-not (Test-Path 'phase4/.ipynb_checkpoints/jupyter/share/jupyter/kernels/python3/kernel.json')) {
    .\.venv\Scripts\python.exe -X utf8 -m ipykernel install --prefix phase4/.ipynb_checkpoints/jupyter --name python3 --display-name 'Python 3 (6G-ISAC-Lab)'
}
$env:JUPYTER_PATH = (Resolve-Path 'phase4/.ipynb_checkpoints/jupyter/share/jupyter').Path
$env:IPYTHONDIR = Join-Path $PWD 'phase4/.ipynb_checkpoints/ipython'
$env:JUPYTER_RUNTIME_DIR = Join-Path $PWD 'phase4/.ipynb_checkpoints/runtime'
.\.venv\Scripts\python.exe -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase4/ofdm_isac_mvp.ipynb
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 4 带宽与观测时长单变量对照

- **目的与控制条件**。以 MVP 的 512 子载波、256 符号为中心。带宽组固定 256 符号，取 $N=256,512,1024$。固定 $\Delta f=120\ \mathrm{kHz}$，所以 $B=N\Delta f$，三组 CP 样点数为 64、128、256，等效 CP 时长始终为 2.0833 µs。时长组固定 512 子载波，取 $M=128,256,512$，按 $T_{\rm obs}=M T_{\rm sym}$ 改变相干观测时间。两组共用一个中心点，共 5 种配置。固定 28 GHz 载频、10.4167 µs 含 CP 符号周期、单位能量 Gray QPSK、单位增益通信 AWGN 和单站目标 $(62.15\ \mathrm{m},+25.00\ \mathrm{m/s})$，反射系数 $e^{j0.3}$。矩形窗、无补零、同一 2D CA-CFAR 训练与保护单元宽度均沿用 MVP。CFAR 以栅格数定义窗口，因此栅格缩放时窗口覆盖的物理范围也变化。
- **样本与指标口径**。每种配置沿用 `(0, −40)`、`(6, −34)`、`(12, −20)` dB 三个工作点，分别为通信 $E_s/N_{0,c}$ 和感知输入 SNR。每点固定同一个发送网格，只刷新两支路独立噪声，重复 120 帧，共 15 个带目标工作点。各点累计 15,728,640 至 62,914,560 数据比特。取全图峰计算 RMSE，目标最近格过 CFAR 门限的比例估计 $P_d$，逐点给出 Wilson 95% 区间。每种配置额外运行 120 个纯噪声帧，感知噪声方差 $10^4$，按全部内区检测单元统计 $P_{\rm fa}$，标准误以独立帧为单位估算。这里维持每个通信数据符号和感知频点的输入 SNR，通过共同发射功率和噪声谱密度折算到真实带宽的链路预算留待后续验证。

| 配置 | 带宽 (MHz) | 观测 (ms) | 距离/速度栅格 (m / m/s) | −20 dB 距离/速度 RMSE (m / m/s) | −40 dB 检出 | −34 dB 检出 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 带宽减半 | 30.72 | 2.667 | 4.879 / 2.008 | 1.283 / 0.911 | 0/120 | 70/120 |
| MVP 中心 | 61.44 | 2.667 | 2.440 / 2.008 | 1.163 / 0.910 | 2/120 | 66/120 |
| 带宽加倍 | 122.88 | 2.667 | 1.220 / 2.008 | 0.063 / 0.910 | 89/120 | 120/120 |
| 时长减半 | 61.44 | 1.333 | 2.440 / 4.015 | 1.165 / 0.910 | 1/120 | 76/120 |
| 时长加倍 | 61.44 | 5.333 | 2.440 / 1.004 | 1.157 / 0.094 | 85/120 | 120/120 |

- **通信结果**。15 个工作点的 BER/SER 共 30 项计数全部进入 Bonferroni 同时覆盖 99% 的二项接受区间，EVM² 全部在理论值的五倍标准误内。按 0/6/12 dB 分组，跨五种配置的 BER 实测范围为 0.158500–0.158723、0.022998–0.023064、$3.325\times10^{-5}$–$3.421\times10^{-5}$，SER 范围为 0.291891–0.292248、0.045464–0.045598、$6.650\times10^{-5}$–$6.841\times10^{-5}$，RMS EVM 范围为 0.999861–1.000046、0.501106–0.501308、0.251172–0.251249。所有配置的名义频谱效率均为 1.6 bit/s/Hz。带宽组的未编码原始数据速率为 49.152、98.304、196.608 Mbit/s；时长组速率均为 98.304 Mbit/s，单帧比特数随符号数按 131,072、262,144、524,288 变化。
- **感知结果**。$\Delta R=c/(2N\Delta f)$ 与 $\Delta v=\lambda/(2MT_{\rm sym})$ 的实测栅格按各自维度缩放，固定维度的栅格保持相同。−20 dB 时全部配置检出 120/120。−40 dB 时，带宽或时长加倍使最近格更常过门限，但全图仍会峰值误锁，两种加倍配置距离 RMSE 分别为 437.21 m 和 443.10 m。五种配置的纯噪声 $P_{\rm fa}$ 为 $9.5154\times10^{-5}$ 至 $1.0132\times10^{-4}$，均在设计值 $10^{-4}$ 的五倍帧间标准误内。
- **物理判读**。固定每格输入 SNR 时，任一维加倍使栅格内理论相干增益增加 3.01 dB。固定物理目标在不同栅格中的小数偏移也会变。设目标距最近栅格为 $\epsilon$ 格，矩形处理长度为 $L$，该轴最近格的幅度因子为 $|\operatorname{sinc}(\epsilon)/\operatorname{sinc}(\epsilon/L)|$，两轴幅度相乘。用无噪声误差除以各轴栅格宽度代入，可算出中心点最近格的总功率损失约 6.65 dB，带宽减半、时长减半时分别约 4.17 dB、4.24 dB，部分抵消了约 3 dB 的增益减少。−34 dB 时三者的 $P_d$ 点估计分别为 0.550、0.583、0.633，Wilson 95% 区间相互重叠，单次点估计排序不作为性能差异结论。可用 CSV 中的无噪声偏移自行推算这个损失，再比较加倍配置的最近格预期输出 SNR。
- **验收与复现**。5 种配置的无噪声通信均为零误码，EVM 与半栅格判断的绝对容限为 $10^{-12}$。中心点的全部带噪及纯噪声整数计数与 MVP CSV 逐项一致，同表浮点量按 `rtol=1e-13, atol=1e-12` 核对。全仓 12 项单测通过。脚本从已验收 Notebook 的 `mvp-definitions` 单元复用收发、回波、2D FFT 和 CFAR，无需重写 MVP。基线 Git 提交 `74e7ae3`，MVP 单元代码版本见上一节，当前扫参脚本 SHA-256 为 `d947fd97abcf272f557c33246a7920cfc57be92405ba6a57c004c84ba45c0b21`。根种子 `20261219`，PCG64 子流 `24–31`、`32–39`、`40–47`、`48–55`、`56–63` 分别对应中心、半带宽、双带宽、半时长、双时长，每组依次用于发射数据、三个工作点各两条噪声支路、纯噪声对照。Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU 执行。Colab 与实际射频链路不在本次验证范围。
- **交付**。两个独立 Python 进程全量执行生成的两份 CSV 逐字节一致。用首轮 CSV 重绘的最终版对照图与全量复跑输出也逐字节一致。在仓库根目录执行以下命令复跑。[运行脚本](phase4/ofdm_isac_sweeps.py) · [15 个工作点的联合指标](phase4/isac_sweep_metrics.csv) · [无噪声及虚警验收](phase4/isac_sweep_checks.csv) · [感知对照图](phase4/isac_sweep_sensing.png)。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase4/ofdm_isac_sweeps.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 4 子载波间隔对照

- **固定参数**。采用 28 GHz 载频、$N=512$ 个连续数据子载波、$M=256$ 个 OFDM 符号、$N_{\rm cp}=128$ 样点（CP 比例 1/4）、单位能量 Gray QPSK、无导频、完美同步、单位增益通信 AWGN 和单站频域回波近似。目标固定为 62.15 m、+25.00 m/s，反射系数 $e^{j0.3}$。矩形窗、无补零、全图峰估计、同一 2D CA-CFAR 栅格参数及设计虚警率 $10^{-4}$ 均沿用 MVP。三种间隔使用同一个发送网格、逐帧相同的通信噪声和逐帧相同的感知噪声；通信与感知的噪声子流相互独立。固定的输入 SNR 口径为通信 $E_s/N_{0,c}$ 和感知 $|\alpha|^2E_s/\sigma_s^2$。三个 SNR 对 `(0, −40)`、`(6, −34)`、`(12, −20)` dB 各运行 120 帧，每点有 31,457,280 个通信数据比特。
- **联动关系**。占用带宽和采样率 $B=N\Delta f$，实际 CP 时长 $T_{\rm cp}=N_{\rm cp}/B$，含 CP 符号周期 $T_{\rm sym}=(N+N_{\rm cp})/B=1.25/\Delta f$，观测时长 $T_{\rm obs}=M T_{\rm sym}$。因此增大 $\Delta f$ 会扩大带宽、缩短 CP 和观测时长，$B T_{\rm obs}=163\,840$ 保持不变。由 $\Delta R=c/(2B)$ 与 $\Delta v=\lambda/(2T_{\rm obs})$，距离栅格与 $\Delta f$ 成反比，速度栅格与 $\Delta f$ 成正比。固定 CP **样点数**及比例的设定适用于本轮。固定物理 CP 时长或固定物理带宽属于不同对照。

| 子载波间隔 (kHz) | 带宽 (MHz) | 含 CP 符号周期 (µs) | 观测时长 (ms) | 距离 / 速度栅格 (m / m/s) | 未编码原始数据速率 (Mbit/s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 96 | 49.152 | 13.021 | 3.333 | 3.050 / 1.606 | 78.6432 |
| 120（MVP） | 61.440 | 10.417 | 2.667 | 2.440 / 2.008 | 98.3040 |
| 240 | 122.880 | 5.208 | 1.333 | 1.220 / 4.015 | 196.6080 |

- **模型适用性**。按 96、120、240 kHz 顺序，CP 时长为 2.604、2.083、1.042 µs，CP 保护距离为 390.355、312.284、156.142 m。无模糊距离周期为 1561.419、1249.135、624.568 m，速度无模糊半宽为 205.572、256.965、513.930 m/s。固定目标的归一化多普勒 $|f_D|/\Delta f$ 为 0.04864、0.03892、0.01946，均满足项目的 0.05 近似检查。若取 60 kHz，该目标的归一化多普勒为 0.07783，因此本组低端选 96 kHz。频域近似忽略符号内 ICI，本轮结果的 SNR 保持每格固定，工程链路预算仍需另外给定发射功率与噪声谱密度。
- **通信结果**。在相同 SNR 和配对噪声下，三种间隔的 BER、SER 和 RMS EVM 逐项相同，且均与 QPSK AWGN 理论相容。按通信 SNR 为 0、6、12 dB 的顺序，BER 为 0.158652、0.023019、$3.3251\times10^{-5}$，SER 为 0.292164、0.045519、$6.6503\times10^{-5}$，RMS EVM 为 0.999861、0.501106、0.251219。相同帧携带 262,144 个数据比特，频谱效率均为 1.6 bit/s/Hz。原始数据速率随每帧持续时间的倒数变化。
- **感知结果**。按全图峰估计计算 RMSE，包含误锁定；$P_d$ 为目标最近格通过 CFAR 门限的比例，指标 CSV 含 Wilson 95% 区间。配对纯噪声对照使用相同的噪声图与相同的 CFAR 栅格窗口，因此三种间隔得到同一份统计，120 帧累计 `1,456/14,819,040` 个虚警，$P_{\rm fa}=9.8252\times10^{-5}$，在设计值的五倍帧间标准误内。

| 子载波间隔 (kHz) | −20 dB 距离 / 速度 RMSE (m / m/s) | −40 dB 距离 / 速度 RMSE (m / m/s) | −40 dB 检出 | −34 dB 检出 | −20 dB 检出 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 96 | 1.157 / 0.696 | 787.302 / 113.478 | 14/120 | 107/120 | 120/120 |
| 120 | 1.163 / 0.910 | 652.039 / 144.528 | 2/120 | 66/120 | 120/120 |
| 240 | 0.063 / 0.910 | 239.667 / 232.609 | 80/120 | 120/120 | 120/120 |

- **物理判读**。固定 $N,M$ 后三种间隔的理论栅格内相干增益均为 51.175 dB。用无噪声误差和上一节的矩形窗幅度公式计算，固定目标在三组栅格上的最近格功率损失分别为 5.04、6.65、0.78 dB。这个目标在 240 kHz 下落得更接近栅格中心，因而检出改善，同时速度栅格变粗。−40 dB 时 240 kHz 组仍存在全图峰误锁，速度 RMSE 反而从 144.528 增至 232.609 m/s；全图速度搜索范围也随间隔扩大。给定目标的 RMSE 包含栅格对齐的影响，距离和速度的栅格变化可直接由公式推广到同一控制条件。
- **验收与复现**。三个配置无噪声零误码，距离与速度误差均通过半栅格判断，绝对容限 $10^{-12}$。中心配置整数计数逐项复现 MVP，浮点量按 `rtol=1e-13, atol=1e-12` 核对。BER/SER 沿用上一轮更保守的 30 次比较 Bonferroni 校正，EVM² 在理论值五倍标准误内。带宽与时长旧扫参已回归运行，两份 CSV 与图逐字节一致。全仓 13 项单测通过。根种子 `20261219`，PCG64 子流 24–31 与 MVP 一致，三种间隔重复使用该组子流。使用本地 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1。子载波间隔脚本 SHA-256 为 `badd62310581a71560f183d21bb8529c462f81c4b72c383929f6fc89496bb271`，复用扫参引擎为 `f371209e5eb50ebdea3ecf18f8e911a59a792c28b748d7545bc8cb94a88ecf86`。
- **交付**。独立 Python 进程复跑的两份 CSV 逐字节一致，最终版图与从已有 CSV 单独重绘的版本逐字节一致。[运行脚本](phase4/ofdm_isac_spacing.py) · [9 个工作点的联合指标](phase4/isac_spacing_metrics.csv) · [参数联动与无噪声/虚警验收](phase4/isac_spacing_checks.csv) · [感知对照图](phase4/isac_spacing_sensing.png)。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase4/ofdm_isac_spacing.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 4 QPSK 与 16QAM 调制及感知滤波对照

- **固定条件**。沿用 MVP 的 28 GHz 载频、120 kHz 子载波间隔、512 个连续数据子载波、256 个 OFDM 符号和 128 个 CP 样点。带宽 61.44 MHz，含 CP 符号周期 10.4167 µs，观测时长 2.6667 ms，距离与速度栅格为 2.439717 m、2.007539 m/s。通信端为已知单位信道、AWGN 和完美同步，全部栅格承载数据。感知端为同帧单站回波模型，带噪目标固定在 62.15 m、+25.00 m/s，另用栅格内 `(25, +12)` 目标校验相干峰值和旁瓣，反射系数均为 $e^{j0.3}$。保留矩形窗、无补零、全图峰值估计和 MVP 的 96 训练单元 CA-CFAR。两种滤波处理每一试验帧完全相同的带噪回波；两种调制复用相同的噪声序列，通信噪声与感知噪声相互独立。
- **归一化与 SNR**。QPSK 复用原 MVP 的 $(\pm1\pm j)/\sqrt{2}$ 发送帧，逐格能量为 1。16QAM 沿用 Phase 1 的 Gray 轴标记 `00, 01, 11, 10`，每轴电平取 $[-3,-1,1,3]/\sqrt{10}$。在一帧内随机排列等量的 16 个星座点，使逐格能量 $0.2,1,1.8$ 的比例精确为 $1/4,1/2,1/4$，每帧平均符号能量 $E_s=1$。通信输入 SNR 为 $E_s/N_{0,c}$，感知输入 SNR 为 $|\alpha|^2 E_s/\sigma_s^2$，对应的 $N_{0,c}$ 和 $\sigma_s^2$ 是复噪声方差。通信 $E_b/N_{0,c}$ 若按有效数据比特定义，分别比通信 $E_s/N_{0,c}$ 低 3.0103 dB 和 6.0206 dB。若计入 CP，则名义 $E_{b,\rm tx}=1.25E_s/b$，$b=2$ 或 4，实际帧平均比特能量分别为 0.625627 和 0.312218。三个通信/感知 SNR 对 `(0, −40)`、`(6, −34)`、`(12, −20)` dB 各重复 120 帧。每点每种调制发送 15,728,640 个数据符号，QPSK 和 16QAM 分别累计 31,457,280 与 62,914,560 个数据比特。
- **噪声推导与实测**。设 $Y=XH+W$，$e=|X|^2$。相除输出 $H+W/X$，给定 $X$ 的噪声方差为 $\sigma_s^2/e$。匹配滤波输出 $YX^*/E_s=(e/E_s)H+WX^*/E_s$，噪声方差为 $\sigma_s^2e/E_s^2$。在另 120 帧纯噪声实验中，以感知输入复噪声方差 $10^4$ 为参考，16QAM 三档相除的实测倍数为 5.00254、1.00076、0.55541，理论为 5、1、$5/9$。匹配滤波实测为 0.20010、1.00076、1.79954，理论为 0.2、1、1.8。酉 2D FFT 保持总能量，故图上平均噪声功率系数理论上分别为 $\mathbb{E}[1/e]=17/9$ 和 $\mathbb{E}[e]/E_s^2=1$，实测 1.88987 和 1.00029，匹配滤波的平均噪声低约 2.76 dB。QPSK 的两种滤波等价，实测系数皆约 1.00044。加权的 2D FFT 输出可能出现栅格间噪声相关，虚警率用独立帧统计。
- **无噪声与旁瓣**。两个调制的通信均零误码，两个感知滤波均命中无噪声栅格内目标，峰值功率为 131,072。栅格外目标的距离与速度误差均为 1.157068 m、0.909535 m/s，符合半栅格验收。16QAM 相除去除了发射幅度权重，栅格内目标的最大旁瓣落在浮点残差量级。匹配滤波保留 $e/E_s$ 的随机权重，所选 16QAM 帧的峰值旁瓣为 −45.00 dBc，旁瓣能量之和约为峰值功率的 0.32 倍，等于 $\operatorname{Var}(e/E_s)$。这一权衡在该单点目标的带噪检出以外也应单独记录。

| 调制 | 0 / 6 / 12 dB 实测 BER | 0 / 6 / 12 dB 实测 SER | RMS EVM（0 / 6 / 12 dB） | 频谱效率 (bit/s/Hz) | 未编码原始数据速率 (Mbit/s) |
| --- | --- | --- | --- | ---: | ---: |
| QPSK | 0.158652 / 0.023019 / 0.00003325 | 0.292164 / 0.045519 / 0.00006650 | 0.999861 / 0.501106 / 0.251219 | 1.6 | 98.304 |
| 16QAM | 0.287291 / 0.141371 / 0.028146 | 0.740938 / 0.480210 / 0.109414 | 0.999861 / 0.501106 / 0.251219 | 3.2 | 196.608 |

| 调制与感知滤波 | −40 / −34 / −20 dB 检出 | −34 dB 距离 / 速度 RMSE (m / m/s) | 纯噪声 $P_{\rm fa}$ |
| --- | --- | ---: | ---: |
| QPSK，两种滤波 | 2 / 66 / 120（各 120 帧） | 387.950 / 88.220 | $9.82520\times10^{-5}$ |
| 16QAM，相除 | 1 / 25 / 120（各 120 帧） | 574.982 / 140.979 | $9.98715\times10^{-5}$ |
| 16QAM，匹配滤波 | 4 / 71 / 120（各 120 帧） | 383.972 / 92.380 | $9.73747\times10^{-5}$ |

- **感知判读**。$P_d$ 统计真实目标最近格过门限的比例，RMSE 使用全图峰并包含误锁定。感知 −34 dB 的 120 个配对 16QAM 试验中，48 帧只有匹配滤波检出，2 帧只有相除检出。−40 dB 时检出均较少且全局峰误锁频繁，匹配滤波的距离 RMSE 从 607.659 m 增至 639.350 m。纯噪声对照中每个分支有 14,819,040 个有效检测单元，四组实测 $P_{\rm fa}$ 均在设计值 $10^{-4}$ 的五倍帧间标准误内。多目标情况下的旁瓣遮蔽和真值分辨需在相应场景再测。
- **验收与复现**。QPSK 相除逐项复现 MVP 的带噪指标和纯噪声虚警，QPSK 匹配滤波产生相同检出判决与峰值 RMSE。无噪声位置容限为 $10^{-12}$，栅格内相干峰值相对容限为 $10^{-12}$。通信 BER/SER 计数按固定星座组成的条件方差核对，EVM² 和噪声倍数按各自理论方差核对，均在五倍标准误内。16QAM 理论由 Gray 4-PAM 门限转移矩阵计算，并独立用闭式公式复核。全仓 15 项单测通过。根种子 `20261219`，PCG64 子流 24 用于 QPSK 数据，64 用于平衡 16QAM 帧，25–30 用于三组带噪工作点的两支路，31 用于纯噪声对照。Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU 仿真。脚本 SHA-256 为 `22dcfb7afc8a737b9271e96782d3811a6ce1576f053156d71340b9c9f6266f92`，共享引擎版本见上一节。
- **交付**。两个独立 Python 进程生成的四份 CSV 和一张 PNG 逐字节一致。[运行脚本](phase4/ofdm_isac_modulation.py) · [通信指标](phase4/isac_modulation_comm.csv) · [感知指标](phase4/isac_modulation_sensing.csv) · [分能量档噪声验证](phase4/isac_modulation_noise.csv) · [无噪声与纯噪声验收](phase4/isac_modulation_checks.csv) · [对照图](phase4/isac_modulation_comparison.png)。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase4/ofdm_isac_modulation.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 4 导频密度与子载波空洞布局对照

- **实验矩阵**。满载组保留 512 个活跃子载波，导频占活跃载波的 1/16、1/8、1/4，分别为 32、64、128 个导频。空洞组固定 384 个活跃载波、48 个导频和 336 个数据载波，比较中间索引 `192–319` 的连续空洞、满足 $k\bmod 4=2$ 的周期空洞，以及从 `1–510` 无放回抽取的 128 个固定随机空洞。索引按 MVP 的连续 $k=0,\ldots,511$ 定义。每个 OFDM 符号使用同一分配，导频从升序活跃载波起每隔 `stride` 个选取，固定空洞组的选取规则和数量，实际导频频率位置随占用掩码联动。通信接收端仅利用标成导频的发送符号；满载组只重标导频角色，发送的 QPSK 样本保持一致。精确位置见 [分配清单](phase4/isac_resource_layouts.csv)。
- **固定条件与能量口径**。采用 MVP 的 28 GHz 载频、512 点酉 OFDM、120 kHz 子载波间隔、256 个符号、128 样点 CP、61.44 MHz 名义带宽、2.6667 ms 观测时间和 Gray QPSK。感知保持单站目标 62.15 m、+25.00 m/s、$\alpha=e^{j0.3}$，矩形窗、无补零 RD 检出、同一 96 训练单元 CA-CFAR。通信端为完美同步、同一个静态两径 AWGN 信道，延迟索引 0、3，抽头 $(1,\,0.35+0.20j)/\sqrt{1.1625}$，全频平均 $|H[k]|^2=1$，每个符号独立估计信道。每符号的有效段发射能量固定为 512，故满载和有空洞两组的活跃格能量分别为 1 和 $4/3$，CP 能量按实际发射帧另外统计。以总有效能量除以 512 得到参考能量 $E_{\rm ref}=1$，通信参考 SNR 为 $E_{\rm ref}/N_{0,c}$，感知参考 SNR 为 $|\alpha|^2 E_{\rm ref}/\sigma_s^2$。空洞组的每活跃格输入 SNR 上升 1.2494 dB，通信数据格接收 SNR 还乘以该格的 $|H[k]|^2$。
- **通信估计与验收**。沿用 Phase 2 的导频 LS 与有限时延 DFT 插值。用 $Y_p/X_p$ 形成导频信道观测，从 $F_P[k,\ell]=e^{-j2\pi k\ell/512}$ 解 4 个时延抽头，$\ell=0,1,2,3$，再用 $F_D$ 重建数据格信道并做 ZF。理想 CSI 的 ZF 分支处理同一组接收数据。数据格 NMSE 理论值为 $(N_{0,c}/E_{\rm active})\|F_DF_P^+\|_F^2/\|H_D\|^2$。每个通信/感知 SNR 对 `(0, −40)`、`(6, −34)`、`(12, −20)` dB 各跑 120 帧，合计 18 个工作点，每点按分配累计 20,643,840 至 29,491,200 个数据比特。六种配置的无噪声估计矩阵均满秩，全部零误码；数据格信道估计最大绝对误差 $2.32\times10^{-14}$，通过 $10^{-12}$ 容限。实际用串行时域两径卷积加去 CP/FFT 校验频域信道，蒙特卡洛使用等价的酉 FFT 频域 AWGN。带噪 NMSE 距理论值最大 1.88 倍标准误，18 点的理想 CSI BER/SER 计数均在五倍理论标准误内。

| 配置 | 导频 / 数据格 | 6 dB 数据格 NMSE | 6 dB LS-ZF BER | 6 dB 理想 CSI BER | 名义数据频谱效率 (bit/s/Hz) | 原始比特率 (Mbit/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 满载 1/16 | 32 / 480 | 0.031470 | 0.050404 | 0.044292 | 1.50 | 92.160 |
| 满载 1/8 | 64 / 448 | 0.015754 | 0.047282 | 0.044269 | 1.40 | 86.016 |
| 满载 1/4 | 128 / 384 | 0.007862 | 0.045756 | 0.044284 | 1.20 | 73.728 |
| 连续空洞 1/8 | 48 / 336 | 0.014907 | 0.027912 | 0.025638 | 1.05 | 64.512 |
| 周期空洞 1/8 | 48 / 336 | 0.015697 | 0.031412 | 0.028556 | 1.05 | 64.512 |
| 随机空洞 1/8 | 48 / 336 | 0.015696 | 0.030625 | 0.027789 | 1.05 | 64.512 |

- **通信判读**。满载组导频每翻倍，数据格 NMSE 约降一半，LS-ZF 同步接近各自的理想 CSI 对照，代价是数据格减少。三种空洞布局在共同的参考 SNR 下有不同的活跃数据频率和导频位置。相对满载的 BER 降低应结合活跃格的功率集中和数据格信道增益分布解释。连续空洞的导频矩阵条件数 2.193，高于周期和随机布局的 1.000、1.091；本实验只在已发送的数据格评估 NMSE，连续空洞的 NMSE 仍略低。
- **感知方法与旁瓣验收**。匹配滤波 $YX^*$ 使用所有已知的活跃数据和导频，空洞以零填入原 512 点网格。栅格内目标的归一化距离点扩散函数是占用掩码的 IFFT 幅度平方，以 DC 峰值归一化。六种配置的栅格内峰值功率均为 131,072，实测原生距离响应与掩码推导一致，归一化容限为 `rtol=1e-12, atol=1e-12`。栅格外目标无噪声误差均为 1.157068 m 和 0.909535 m/s，符合半栅格验收。旁瓣同时记录原生栅格和 16 倍插值后的曲线，插值旁瓣按距峰值至少 1 个原始距离栅格的统一范围计算，带噪探测仍用原始 FFT 网格。周期空洞的等幅复制峰出现在有符号偏移 ±128 格和半周期 256 格，理论峰值功率比为 $1/9$，即 −9.54 dBc，最近复制峰约偏移 312.28 m。

| 配置 | 原生峰值旁瓣 (dBc) | 插值后固定主瓣区外峰值 (dBc) | −34 dB 距离 / 速度 RMSE (m / m/s) | −34 dB 最近格检出 | 纯噪声 $P_{\rm fa}$ |
| --- | ---: | ---: | ---: | ---: | ---: |
| 满载三档导频 | 浮点残差量级 | −13.26 | 387.950 / 88.220 | 66/120 | $9.8252\times10^{-5}$ |
| 连续空洞 | −10.45 | −5.08 | 480.616 / 103.939 | 44/120 | $1.0621\times10^{-4}$ |
| 周期空洞 | −9.54 | −9.54 | 366.615 / 82.978 | 76/120 | $9.7240\times10^{-5}$ |
| 随机空洞 | −24.45 | −11.89 | 457.805 / 107.596 | 63/120 | $1.0075\times10^{-4}$ |

- **感知判读**。满载三档导频的波形一致，三组 RD 指标和纯噪声虚警完全复现 MVP。对空洞组，连续缺口抬高近距旁瓣，形成的栅格外峰值损失为 8.10 dB，满载、周期和随机分别为 6.65、6.65、6.88 dB。固定随机图把规则复制峰分散成较低的原生栅格旁瓣，近主瓣仍有 −11.89 dBc 峰值。周期布局在该单目标和 −34 dB 工作点的检出点估计较高，和满载、随机布局的 Wilson 95% 区间重叠。检出按真值最近格过门限判定，全图峰 RMSE 单独保留误锁定。所有布局在 −20 dB 均检出 120/120，−40 dB 均存在频繁误锁。纯噪声另跑每配置 120 帧，共 14,819,040 个有效 CUT，所有配置用同一按 $P_{\rm fa}=10^{-4}$ 设计的门限倍率，不同掩码的实测虚警率分别报告。固定门限下的点估计用于当前单目标对照，周期复制峰对多目标的混淆仍待验证。
- **复现与交付**。Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。根种子 `20261219`，PCG64 子流 24 用于共用帧，25–30 用于带噪工作点两支路，31 用于纯噪声对照，65 用于固定随机空洞。跨配置使用相同的原始噪声序列。全仓 16 项单测通过，两个独立 Python 进程生成的三份 CSV 和一张 PNG 逐字节一致。脚本 SHA-256 为 `6ae9cbbfc7906ab319bf8c6fa9ab317706512e570b1c256bb683f112f5ac7b3a`。[运行脚本](phase4/ofdm_isac_resources.py) · [两支路指标](phase4/isac_resource_metrics.csv) · [验收与虚警统计](phase4/isac_resource_checks.csv) · [分配清单](phase4/isac_resource_layouts.csv) · [对照图](phase4/isac_resource_comparison.png)。

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase4/ofdm_isac_resources.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 4 阶段验收与 Phase 5 入口

**验收结论**。Phase 4 通过，满足 [PROJECT_PLAN.md](PROJECT_PLAN.md) 对 Phase 5 的入口条件。共享波形连接两条支路，无噪声索引和半栅格判据通过。带噪 SNR 对照和五类波形、资源参数对照均有实测指标、反例及可复跑产物。以下范围构成 Phase 5 启动时的简化对照基线。

**共同基线**。单路侧基站、单天线、单通信终端、单站感知点目标，28 GHz 载频，512 个连续子载波、120 kHz 间隔、256 个符号、128 样点 CP，带宽 61.44 MHz，观测时长 2.6667 ms。满载 Gray QPSK 单位符号能量，默认通信为单位增益 AWGN，感知使用已知发送符号；资源组另用固定的 CP 内两径信道。带噪工作点的通信与感知参考 SNR 分别取 `(0, −40)`、`(6, −34)`、`(12, −20)` dB，每点 120 帧。两支路噪声独立，跨配置的配对方式沿用各节的种子和能量日志。原始数据速率与频谱效率按实际数据格、名义带宽和含 CP 符号周期核算。

| 验收项 | 核对结果 | 主要证据 |
| --- | --- | --- |
| 共享帧 MVP 与 SNR | 无噪声 `0/262144` 比特误码，接近与远离目标精确命中 `(25,+12)`、`(40,−10)`。栅格外误差 1.157068 m、0.909535 m/s，分别低于半格 1.219859 m、1.003769 m/s。三个工作点的 BER/SER/EVM 通过理论核对，最近格检出为 2/66/120，每点 120 帧。 | [无噪声验收](phase4/isac_noiseless_checks.csv) · [带噪指标](phase4/isac_joint_metrics.csv) · [RD 图](phase4/isac_range_doppler.png) |
| 带宽 | 固定 256 符号、120 kHz 间隔及 CP 比例，比较 30.72/61.44/122.88 MHz。带宽从 61.44 加倍到 122.88 MHz，距离栅格由 2.440 减至 1.220 m，−20 dB 的距离 RMSE 由 1.163 降至 0.063 m；速度栅格保持 2.008 m/s。 | [联合指标](phase4/isac_sweep_metrics.csv) · [栅格与虚警](phase4/isac_sweep_checks.csv) |
| 观测时长 | 固定 61.44 MHz，比较 1.333/2.667/5.333 ms。时长从 2.667 加倍到 5.333 ms，速度栅格由 2.008 减至 1.004 m/s，−20 dB 的速度 RMSE 由 0.910 降至 0.094 m/s；距离栅格保持 2.440 m。带宽与时长两组的 15 个工作点均通过通信理论核对，名义频谱效率均为 1.6 bit/s/Hz。 | [联合指标](phase4/isac_sweep_metrics.csv) · [对照图](phase4/isac_sweep_sensing.png) |
| 子载波间隔 | 固定 512 子载波、256 符号、128 CP 样点，比较 96/120/240 kHz。120→240 kHz 时带宽加倍、观测和 CP 时长减半，距离栅格减半、速度栅格加倍。通信计数与 EVM 在配对噪声下相同。−40 dB 时 240 kHz 最近格检出更多，但全图速度 RMSE 由 144.528 升至 232.609 m/s。 | [联动与无噪声](phase4/isac_spacing_checks.csv) · [联合指标](phase4/isac_spacing_metrics.csv) |
| 调制与感知滤波 | 固定平均符号能量、每格 SNR 与帧结构。16QAM 使名义频谱效率由 1.6 升至 3.2 bit/s/Hz，12 dB 通信 BER 由 $3.325\times10^{-5}$ 升至 0.028146。相除对 16QAM 最低能量档的噪声放大约 5 倍；匹配滤波使 RD 图平均噪声功率低约 2.76 dB，−34 dB 检出由 25/120 升至 71/120，同时保留约 −45 dBc 的栅格内峰值旁瓣。 | [通信](phase4/isac_modulation_comm.csv) · [感知](phase4/isac_modulation_sensing.csv) · [噪声](phase4/isac_modulation_noise.csv) |
| 导频与空洞资源 | 固定有效段总发射能量。满载导频 1/16→1/4，6 dB 数据格 NMSE 由 0.031470 降至 0.007862，LS-ZF BER 由 0.050404 降至 0.045756，感知复现 MVP。25% 空洞组每活跃格 SNR 高 1.2494 dB。连续空洞固定主瓣区外峰值为 −5.08 dBc，周期空洞在偏移 ±128 等格产生 −9.54 dBc 复制峰。−34 dB 时连续、周期及随机空洞检出分别为 44/76/63，各 120 帧。 | [联合指标](phase4/isac_resource_metrics.csv) · [布局](phase4/isac_resource_layouts.csv) · [旁瓣与虚警](phase4/isac_resource_checks.csv) |

**适用边界与保留结果**

- 固定带噪目标往返时延 0.414620 µs，低于扫参最短 CP 的 1.041667 µs。7 个不同的波形几何配置中，最大 $|f_D|/\Delta f=0.048645$，出现在 96 kHz；60 kHz 对同一目标为 0.077832，超出本轮采用的 0.05 近似检查。最长观测为 5.333 ms，运动引起的距离变化上界估计为 0.1333 m，所有配置的帧内运动距离与本配置距离栅格之比不超过 0.05466。该计算仅核对固定距离近似的尺度，Phase 4 回波仿真使用符号内无 ICI 模型。
- 基线 CP 保护距离 312.284 m，距离无模糊周期 1249.135 m，速度无模糊半宽 256.965 m/s。全图峰 RMSE 保留低 SNR 误锁，可能落入 CP 保护区之外；$P_d$ 统计真值最近格通过 CFAR 门限。19 条存档虚警记录含配对或重复基线，实测值介于 $9.5154\times10^{-5}$ 与 $1.0621\times10^{-4}$，均在设计值 $10^{-4}$ 的五倍帧间标准误内。掩码和幅度权重可以改变噪声栅格间相关性，布局比较使用同一门限倍率及各自实测虚警率。
- 结论覆盖已测试的同步、单目标、固定反射系数、独立支路 SNR 和固定星座帧或掩码。资源组的 LS 给定正确的 4 个候选时延抽头，理想 CSI 只作参照。共享发射功率链路预算、时变多径、高速 ICI、多目标遮蔽与复制峰混淆、NLOS、遮挡、杂波及自干扰尚待扩展。名义数据速率用于仿真参数对照，高层协议吞吐率和射频性能未测。

**复现证据**。2026-12-20，在独立目录仅复制 Phase 4 Notebook 和四个脚本，使用全新 CPU Jupyter 内核重跑 MVP，再用新生成的 MVP 表作为四个脚本的参照。五个入口均正常退出，14 份 CSV、5 张 PNG 与交付档逐字节一致；隔离目录中全仓 16 项测试通过。另以独立公式核对 MVP 的 AWGN 理论、7 种几何参数、QPSK 跨实验计数及 RMSE、16QAM 闭式 BER/SER 和噪声系数、周期空洞复制峰及资源分配的能量核算。Notebook 源码指纹及四个 Python 文件指纹与各节记录的最新版本吻合，其中通用扫参脚本以子载波间隔一节的指纹为准。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1、nbclient 0.11.0、ipykernel 7.4.0。本地 Git HEAD 为 Phase 3 的 `74e7ae3`，Phase 4 验收基于上述已核对指纹的本地工作区。

以下 PowerShell 命令可以从仓库根目录重做隔离复现，保留原交付档用于比较。

~~~powershell
$repo = (Get-Location).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$audit = Join-Path $repo ('phase4\.ipynb_checkpoints\stage-acceptance-' + [guid]::NewGuid().ToString('N'))
$snapshot = Join-Path $audit 'phase4'
New-Item -ItemType Directory -Path $snapshot -Force | Out-Null
Get-ChildItem 'phase4/ofdm_isac_mvp.ipynb','phase4/ofdm_isac_*.py' -File | Copy-Item -Destination $snapshot
foreach ($name in 'phase0','phase2','phase3','tests') {
    $destination = Join-Path $audit $name
    New-Item -ItemType Directory -Path $destination -Force | Out-Null
    Get-ChildItem -LiteralPath $name -File | Copy-Item -Destination $destination
}
Push-Location $audit
try {
    & $python -X utf8 -m ipykernel install --prefix (Join-Path $PWD 'kernel') --name python3 --display-name 'Phase 4 acceptance CPU'
    if ($LASTEXITCODE -ne 0) { throw 'Kernel installation failed' }
    $env:JUPYTER_PATH = Join-Path $PWD 'kernel\share\jupyter'
    $env:IPYTHONDIR = Join-Path $PWD 'ipython'
    $env:JUPYTER_RUNTIME_DIR = Join-Path $PWD 'runtime'
    & $python -X utf8 -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from nbclient.cli import main; main()" --inplace --kernel_name=python3 phase4/ofdm_isac_mvp.ipynb
    if ($LASTEXITCODE -ne 0) { throw 'MVP replay failed' }
    foreach ($name in 'sweeps','spacing','modulation','resources') {
        & $python -X utf8 "phase4/ofdm_isac_$name.py"
        if ($LASTEXITCODE -ne 0) { throw "Replay failed for $name" }
    }
    & $python -X utf8 -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Regression tests failed' }
    $expected = Get-ChildItem "$repo/phase4/*.csv","$repo/phase4/*.png" -File
    $actual = Get-ChildItem 'phase4/*.csv','phase4/*.png' -File
    if ($expected.Count -ne 19 -or $actual.Count -ne 19 -or (Compare-Object $expected.Name $actual.Name)) {
        throw 'Unexpected artifact list'
    }
    foreach ($file in $expected) {
        $saved = (Get-FileHash -LiteralPath $file.FullName).Hash
        $replayed = (Get-FileHash -LiteralPath (Join-Path $snapshot $file.Name)).Hash
        if ($saved -ne $replayed) { throw "Artifact changed: $($file.Name)" }
    }
} finally {
    Pop-Location
}
~~~

### Phase 5 共享帧高速移动与 ICI 对照

**固定条件与速度扫描。** 复用 Phase 4 验收通过的满载 Gray QPSK 帧及通信判决、RD 处理和 2D CA-CFAR。载频 28 GHz、连续子载波 512 个、间隔 120 kHz、256 个符号、128 样点 CP、采样率和名义带宽 61.44 MHz、含 CP 符号周期 10.416667 µs、观测时长 2.666667 ms、平均符号能量 1，名义频谱效率 1.6 bit/s/Hz。通信路径完美同步、单位增益、单程多普勒、固定零时延。单站感知为 62.15 m 单点目标，往返时延 0.414620 µs 落在 2.083333 µs CP 内，反射系数 $\alpha=e^{j0.3}$。正速度表示接近，两支路采用相同的有符号径向速度。固定通信 $E_s/N_0=12$ dB、感知每格输入 SNR 为 −34 dB。18 个速度点使用 17 个原生速度格 `[-120, 0, 5, 17, 18, 21, 22, 23, 24, 35, 36, 50, 59, 60, 75, 100, 120]` 和 MVP 的栅格外 +25 m/s。格宽为 2.007539 m/s，扫描端点为 ±240.905 m/s，均在 ±256.965 m/s 无模糊边界和 CFAR 有效区内。每速度、每模型在同一数据帧上配对运行 120 次独立噪声试验，统计 31,457,280 个比特和 15,728,640 个 QPSK 符号。

**原理与实现。** 令 $X[k,m]$ 为第 $m$ 个符号、第 $k$ 个子载波的发送值，$\lambda=c/f_c$，单程多普勒为 $v/\lambda$，单站感知多普勒为 $2v/\lambda$，单位为 Hz。频域近似沿用 MVP，在每个符号内使用常量相位 $e^{j2\pi f_D mT_{\rm sym}}$。感知用 $e^{-j2\pi k\Delta f\tau}$ 表示 CP 保护下的分数循环时延。时域模型对乘过同一时延频响的符号做酉 IFFT、生成 CP，然后乘上连续的采样相位 $e^{j2\pi f_D(mT_{\rm sym}+n/f_s)}$，其中 $n=0$ 为有效段首样点，$f_s$ 是采样率。去 CP 后做酉 FFT，得到包含 ICI 的接收网格。通信的两个模型都按已知多普勒去除符号起点相位，直接用硬判决和相对发送格的 EVM 评估，保留符号内相位误差及 ICI。感知保持 MVP 的 $Y/X$、距离维 IFFT、速度维 FFT、矩形窗和原生栅格，使用 96 个训练单元的 CA-CFAR，设计 $P_{\rm fa}=10^{-4}$。

令 $\epsilon=f_D/\Delta f$、$N=512$，符号内相位乘法在 FFT 后把每个输入子载波的能量分到多个输出子载波。零偏移系数 $C_0$ 是有效段采样相位的平均值。单位能量单载波的非对角功率比例为 $1-|C_0|^2$，等功率独立 QPSK 的平均比例相同。

$$
C_0(\epsilon)=\frac{1}{N}\sum_{n=0}^{N-1} e^{j2\pi\epsilon n/N}
=e^{j\pi\epsilon(N-1)/N}\frac{\operatorname{sinc}(\epsilon)}{\operatorname{sinc}(\epsilon/N)},
\qquad \operatorname{sinc}(x)=\frac{\sin(\pi x)}{\pi x}.
$$

脚本以无噪声的 $\|Y_{\rm td}-C_0Y_{\rm fd}\|_F^2/\|Y_{\rm fd}\|_F^2$ 测量 ICI 功率比例，两路通信网格均已作符号起点相位校正。以 $C_0$ 的实部可推得相同校正下的理论无噪声通信 EVM² 为 $2(1-\Re C_0)$。通信性能门槛比较带噪 EVM² 的比值，感知性能门槛比较无噪声真值最近格功率的比值。仅保留感知的相干分量时，该格的理论功率比为 $|C_0|^2$。

**近似的实验判据。** 采用 1% ICI 功率、通信 EVM² 上升 1 dB、感知峰值下降 0.5 dB 作为本轮定量容限。表中给出相邻实测速度的跨越区间，理论速度由上述公式求得。

| 判据 | 理论速度 (m/s) | 实测跨越区间 (m/s) | 区间端点实测值 |
| --- | ---: | ---: | --- |
| 感知 ICI 功率达 1% | 35.489 | 34.128–36.136 | 0.930% → 1.042% |
| 通信 ICI 功率达 1% | 70.979 | 70.264–72.271 | 0.985% → 1.042% |
| 通信 EVM² 上升 1 dB | 45.392 | 44.166–46.173 | 0.953 → 1.032 dB |
| 感知最近格无噪声峰值下降 0.5 dB | 119.483 | 118.445–120.452 | 0.490 → 0.507 dB |

**实测性能。** +25 m/s 时，频域近似分别复现已验收 MVP 在 12 dB 的通信结果和 −34 dB 的感知结果。加入 ICI 后该点 BER 从 $3.325\times10^{-5}$ 增至 $6.167\times10^{-5}$，最近格检出为 66/120 和 70/120，Wilson 95% 区间重叠。该点速度位于两原生 Doppler 格之间，栅格失配会降低最近格能量，所以保留它作为 MVP 复现点，同时用原生速度格对照 ICI 的趋势。+240.905 m/s 时，通信与感知 ICI 功率比例分别为 11.10% 和 38.68%。频域近似与时域模型的 BER 分别为 $3.325\times10^{-5}$ 和 0.13435，SER 为 $6.650\times10^{-5}$ 和 0.26853，RMS EVM 为 25.12% 和 70.28%。感知无噪声峰值损失为 2.116 dB，最近格检出由 119/120 变为 106/120，Wilson 95% 区间分别为 95.43%–99.85% 和 81.37%–92.92%。全图峰距离和速度 RMSE 分别由 1.194 m 和 0 m/s 增至 269.409 m 和 100.411 m/s，包含噪声下的误锁定。−240.905 m/s 的时域 BER 为 0.13449，检出为 105/120。

**验收与复现。** +1 个子载波间隔的单音频移、CP 内串行 3 样点延迟、零速频域与时域网格一致及零误码回环均通过，网格绝对容限为 $10^{-12}$。全部速度无噪声 RD 峰命中真值最近格，接收网格能量在 $10^{-12}$ 内守恒，ICI 功率与理论值在 1.5% 相对容限和 $10^{-12}$ 绝对容限内一致。独立核对直接相位求和、计数比率、配对检出差和四个门槛区间。纯噪声复现 MVP 的 1,456/14,819,040 个虚警，实测 $P_{\rm fa}=9.8252\times10^{-5}$。全仓 16 项测试通过。常规运行与独立目录中复制脚本、MVP Notebook、扫参引擎及两份参考 CSV 后的复跑生成了逐字节一致的两份 CSV 和一张图。PCG64 根种子 `20261219`，子流 24 用于共用数据，29 用于通信噪声，28 用于感知噪声，31 用于纯噪声。跨速度和模型固定数据及各支路的噪声样本，两支路噪声独立。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。Git HEAD 为 `74e7ae3`，采用已验收的 Phase 4 本地工作区。MVP Notebook SHA-256 为 `a2e8cf0e8d829eb64fdcbbd0dad63269ce8256b49be2581b27efe3bfce9aba03`，本节脚本 SHA-256 为 `6fe34d6f661a918e043a0c1a595db6102f4a6b615e59302d1cf00f377b3299fa`。

**适用范围。** 本轮将时延固定，以单径窄带多普勒隔离符号内 ICI。最高速度对应帧内位移约 0.642 m，相当于 0.263 个距离格，距离走动和跨子载波的宽带多普勒缩放留待专项验证。速度门槛随载频、子载波间隔、接收机相位校正和所选容限改变。通信端的频偏估计与 ICI 均衡、感知多径与多目标仍待实验。

[运行脚本](phase5/ofdm_isac_high_mobility.py) · [通信与感知指标](phase5/isac_velocity_metrics.csv) · [ICI 与近似门槛](phase5/isac_velocity_checks.csv) · [速度对照图](phase5/isac_velocity_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase5/ofdm_isac_high_mobility.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 5 共享帧帧内距离走动

**配对条件。** 固定时延组直接调用上一轮已验收的含 ICI 时域模型。更新时延组保留相同载波多普勒、接收机和噪声，仅将波形的取样时延改为逐样点变化。沿用 28 GHz 载频、512 个连续子载波、120 kHz 间隔、256 个符号、128 样点 CP、61.44 MHz 采样率和 2.666667 ms 名义帧时长。满载 Gray QPSK 平均符号能量为 1，通信和感知参考 SNR 分别为 12 dB、−34 dB，感知初始距离 62.15 m，反射系数 $\alpha=e^{j0.3}$。速度仍为上一节的 18 个点，含 ±240.905 m/s 和栅格外 +25 m/s。每模型、每速度跑 120 次配对噪声试验，累计 31,457,280 比特、15,728,640 符号。每支路的噪声跨模型和速度复用，通信与感知支路的噪声独立。

**逐样点时延模型。** 以首个有效采样为 $t=0$，令第 $m$ 个符号第 $n$ 个有效采样的时间为 $t_{m,n}=mT_{\rm sym}+n/f_s$。两组都使用载波多普勒 $f_{D,p}=pf_cv/c$，其中 $p=1$ 为单程通信，$p=2$ 为单站往返感知，$v>0$ 表示接近。固定时延组使用 $\tau_p(0)$，更新时延组使用

$$
\tau_p(t)=\tau_p(0)-\frac{pv}{c}t,\qquad
s_m(t_{m,n})=\frac{1}{\sqrt N}\sum_{k=0}^{N-1} X[k,m]\,
  e^{j2\pi k\Delta f\,(n/f_s-\tau_p(t_{m,n}))}.
$$

对 $s_m$ 乘同一载波多普勒相位，再按上一轮做 FFT。感知的 $\tau_2(0)=2R(0)/c$。通信在首个有效采样对齐，$\tau_1(0)=0$ 表示相对参考，随后接收定时固定，仍按已知多普勒去除每符号的载波起点相位。接近时的负相对时延表示波形前移。逐样点计算也纳入了子载波上的额外多普勒 $k\Delta f\,pv/c$，载波相位仍由原模型提供。时延作用在 CP 延拓的周期 OFDM 波形上，全部参与 FFT 的取样位置都在各自符号的 CP 或有效段内。首末有效采样间隔为 2.664567 ms，最高速端点的距离变化幅值为 0.641907 m，即 0.263107 个距离格。对应通信相对时延变化幅值为 0.131553 样点，感知往返时延变化幅值为 0.263107 样点。

**通信和感知的实测变化。** 表中箭头表示固定时延 → 更新时延，两端仍包含符号内 ICI。感知沿用矩形窗、$Y/X$、原生 RD 网格和同一 CA-CFAR。两组均以运动场景的观测中点距离 $R(0)-vt_{\rm last}/2$ 计算中点距离 RMSE，同时保留按起始距离计算的 RMSE。CFAR 分别统计起始最近距离格与中点最近距离格，速度格统一取真值最近格。全图峰 RMSE 保留误锁定。

| 径向速度 (m/s) | 通信 BER | RMS EVM | 中点距离 RMSE (m) | 速度 RMSE (m/s) | 中点格检出（各 120 帧） |
| ---: | ---: | ---: | ---: | ---: | ---: |
| −240.905 | 13.449% → 25.015% | 70.29% → 87.30% | 280.683 → 279.540 | 102.051 → 109.152 | 82 → 111 |
| +25.000 | $6.167\times10^{-5}$ → $8.847\times10^{-5}$ | 26.09% → 26.74% | 394.438 → 371.044 | 90.920 → 86.690 | 70 → 72 |
| +100.377 | 0.306% → 1.144% | 37.73% → 44.27% | 79.900 → 1.065 | 30.096 → 0 | 117 → 118 |
| +240.905 | 13.435% → 25.001% | 70.28% → 87.29% | 269.522 → 178.101 | 100.411 → 55.888 | 106 → 115 |

- **通信。** 正速度扫参中，更新时延带来的额外 EVM² 首次超过 1 dB 的已测点为 +70.264 m/s，前一个已测点 +48.181 m/s 的增量为 0.627 dB。两端 ±240.905 m/s 的额外 EVM² 均约为 1.883 dB，BER 均增加约 11.57 个百分点。该结果对应上一轮的符号起点相位校正及本轮的固定接收定时。
- **感知。** 在 −240.905 m/s，中点距离为 62.471 m，无噪声全图峰由距离格 25 移至 26。起始格功率下降 2.858 dB、检出由 105/120 降至 48/120。中点格功率上升 1.720 dB、检出由 82/120 升至 111/120，配对结果中有 30 帧只在更新时延组检出，1 帧只在固定时延组检出。在 +240.905 m/s，中点距离为 61.829 m，仍使用距离格 25，该格无噪声功率上升 1.419 dB。初始目标接近两距离格的分界，走动后的峰值变化与目标在距离栅格内的位置有关。接近、远离及栅格外 +25 m/s 的结果均受这个目标位置和当前 SNR 约束。

**验收与复现。** 零时延斜率复现固定分数时延，正负速度的高频单音检验了时延方向与子载波多普勒项，零速两模型的无噪声网格在 $10^{-12}$ 绝对容限内一致，带噪误码、峰位置和检出逐项相同。用直接傅里叶求和独立检查两支路、两个速度端点的 24 个波形采样，最大绝对误差 $4.34\times10^{-13}$。固定时延组在 18 个速度点复现上轮存档，整数计数完全相同，浮点量按 `atol=1e-12, rtol=1e-12` 核对。另核对两份表的误差差值和配对检出计数，纯噪声实验复现 1,456/14,819,040 个虚警，实测 $P_{\rm fa}=9.8252\times10^{-5}$。全仓 16 项测试通过，常规运行与独立目录复跑生成的两个 CSV 和一张 PNG 逐字节一致。独立目录使用新旧两个实验脚本、上一轮联合指标 CSV、MVP Notebook 及 Phase 4 扫参引擎。

PCG64 根种子 `20261219`，子流 24 生成同一数据帧，29 和 28 分别用于通信及感知噪声，纯噪声核对用子流 31。环境为本地 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1。Git HEAD 为 `74e7ae3`，沿用 Phase 4 和 Phase 5 的本地工作区。上一轮时域脚本与存档未改，固定时延参考 CSV SHA-256 为 `7bfae41f89ffac86d558e2dd4a45ace2eb203597683b4d0044d486b676a00376`，新实验脚本 SHA-256 为 `9630b7c1f2e904d8798718487e9eb90d5ed5ca7b3a16c1d2f5c7cf6d6275d674`。

**适用范围。** 本轮为恒速单径、固定增益和无距离门控的仿真。全图峰误锁会放大 RMSE，CFAR 最近格通过率和全图峰误差需共同判读。通信定时跟踪、感知距离走动校正及多径叠加仍待检验。

[运行脚本](phase5/ofdm_isac_range_walk.py) · [两模型指标](phase5/isac_range_walk_metrics.csv) · [配对差值与检出计数](phase5/isac_range_walk_deltas.csv) · [对照图](phase5/isac_range_walk_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase5/ofdm_isac_range_walk.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 5 共享帧时变两径对照

**配对条件。** 复用已验证的逐样点时延和载波多普勒模型，两组均保留距离走动与符号内 ICI。共享帧为 28 GHz、512 个连续子载波、120 kHz 间隔、256 个符号、128 样点 CP、61.44 MHz 采样率和 2.666667 ms 名义帧时长的满载 Gray QPSK，平均符号能量 1。主径速度仍用上一节完全相同的 18 个点，范围为 −240.905 至 +240.905 m/s，感知主径初始距离 62.15 m，公共反射系数 $\alpha=e^{j0.3}$。两组沿用 12 dB 通信和 −34 dB 感知参考 SNR。每点、每模型在同一发送数据上进行 120 次配对噪声试验，累计 31,457,280 比特、15,728,640 符号。两支路噪声独立，跨速度和模型使用相同的支路噪声样本。

**两径与接收模型。** 复用 Phase 2 的两个抽头 $a_0=1$、$a_1=0.35+0.20j$ 和 3 样点超额时延，采用该阶段的反向差分多普勒设置。主径径向速度 $u_0=v$，副径有效径向速度 $u_1=-v$，相对抽头功率为 $|a_1/a_0|^2=0.1625$（−7.89 dB）。超额时延 $3/f_s=0.048828125$ µs 给出感知初始表观距离差 7.319 m。两支路各加入一条共享帧的延迟副径，感知副径对应所设定的反射通道。令 $p=1$ 对应单程通信、$p=2$ 对应单站往返感知，第 $i$ 径采用

$$
\tau_{p,i}(t)=\tau_{p,0}(0)+\frac{3i}{f_s}-\frac{p u_i}{c}t,
\qquad f_{D,p,i}=\frac{p u_i}{\lambda},\qquad i\in\{0,1\}.
$$

每径按其时延对 CP 延拓波形做逐样点取值，乘该径的载波相位并相干叠加。两个模型的通信接收端都使用主径的符号起点相位校正和原有硬判决。副径相对主径的慢时间相位在符号起点 $t_m$ 为 $e^{j2\pi(f_{D,1,1}-f_{D,1,0})t_m}$，保留差分多普勒引起的变化。所有用于 FFT 的重采样位置均落在各自符号的 CP 或有效段。感知沿用矩形窗、$Y/X$、原生 RD 栅格和同一个 96 训练单元的 CA-CFAR。

**SNR 对齐。** 两径先以 $\sqrt{|a_0|^2+|a_1|^2}$ 归一化，再在每个速度和支路对整帧乘一个实值增益，使两径无噪声帧平均网格功率与对应单径严格相同，保留同一噪声方差和样本。第二步校正相干叠加带来的微小总功率差，实测增益范围为 0.999263–1.000916。主径和副径仍按原功率比例分配，两模型帧平均接收功率的最大绝对差为 $4.44\times10^{-16}$。每个子载波和每条路径的接收 SNR 可随速度及相干叠加变化。

**实测指标。** 表中箭头表示单径 → 两径。感知距离、速度 RMSE 均以主径观测中点的距离及径向速度为真值，使用全图峰并保留误锁定。主径、副径检出分别统计各自的中点真值最近格。

| 主径速度 (m/s) | 通信 BER | RMS EVM | 主径距离 RMSE (m) | 主径速度 RMSE (m/s) | 主径检出（各 120 帧） |
| ---: | ---: | ---: | ---: | ---: | ---: |
| −240.905 | 25.015% → 26.014% | 87.30% → 92.52% | 279.54 → 393.10 | 109.15 → 150.97 | 111 → 99 |
| 0 | $3.325\times10^{-5}$ → 1.052% | 25.12% → 45.62% | 1.188 → 1.405 | 0 → 0 | 120 → 120 |
| +25.000 | $8.847\times10^{-5}$ → 1.362% | 26.74% → 46.47% | 371.04 → 453.17 | 86.69 → 107.68 | 72 → 55 |
| +100.377 | 1.144% → 6.587% | 44.27% → 57.58% | 1.065 → 145.10 | 0 → 52.72 | 118 → 117 |
| +240.905 | 25.001% → 25.992% | 87.29% → 92.53% | 178.10 → 230.54 | 55.89 → 89.08 | 115 → 114 |

- **通信。** 18 个已测点的两径 BER 和 EVM 均增加。零速时两径仍有频率选择性，当前硬判决的带噪 EVM² 相对单径增加 5.182 dB。最大绝对 BER 增量出现在 +120.452 m/s，为 6.152 个百分点（2.749% → 8.901%），对应 EVM² 增加 1.812 dB。在 ±240.905 m/s，单径基线已受 ICI 和时延变化影响，加入副径后 BER 另增加约 1 个百分点。
- **感知。** +25 m/s 的主径检出降幅最大，减少 17/120，这 17 帧仅单径过门限。主径无噪声最近格功率降低 0.662 dB。−240.905 m/s 的主径减少 12/120，副径检出为 8/120。副径最近格在带主信号的单径对照中 0 次过门限，两径组最高为 +100.377 m/s 的 10/120。全部两径试验的全图峰有 2 次落在副径最近格，分别出现在 −240.905 和 +42.158 m/s。+100.377 m/s 的主径检出计数仅减少 1 帧，全图峰 RMSE 仍明显升高，两个指标应结合查看。副径最近格统计与纯噪声虚警统计采用各自的条件。

**验收与复现。** 零速时两支路都复现 CP 内静态两抽头解析频响。正负速度单音检验了各径的时延方向和差分多普勒相位，副径抽头置零时逐元素复现单径，波形绝对容限为 $10^{-12}$。独立复核零速的通信无噪声 EVM 和感知两个最近格功率。18 个速度点的单径整数计数逐项复现距离走动存档，浮点量用 `atol=1e-12, rtol=1e-12` 核对。根据固定清洁帧的判决裕量计算条件 AWGN BER/SER，36 组计数距理论的最大绝对偏差为 2.27 倍标准差，通过五倍标准差验收。纯噪声复核得到 1,456/14,819,040 个虚警，实测 $P_{\rm fa}=9.8252\times10^{-5}$。全仓 16 项测试通过。独立目录复制 Phase 4 MVP、扫参引擎、Phase 5 三个脚本和距离走动参考 CSV 后复跑，两份 CSV 和一张 PNG 与常规运行逐字节一致。

PCG64 根种子为 `20261219`，子流 24 用于共用 QPSK 帧，29、28 分别用于通信和感知噪声，31 用于纯噪声。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。Git HEAD 为 `74e7ae3`，沿用已验收本地工作区。距离走动参考 CSV SHA-256 为 `2cc65124b28c33168d6bd7c1e1c197554f456bf7904333d91e3d61e7f8fdea06`，新实验脚本 SHA-256 为 `29b5deebede7e691ac111a1b6a4d204b3140ff2d64f81d3b0c5cae70ef0716d7`。

**适用范围。** 本轮衡量一组固定抽头、反向速度投影和既有接收机下的额外误差。通信多径均衡、随机时变衰落和遮挡尚待验证。感知结果随副径强度、相位、距离与速度间隔及 CFAR 设置改变。

[运行脚本](phase5/ofdm_isac_two_path.py) · [单径和两径指标](phase5/isac_two_path_metrics.csv) · [配对差值与检出计数](phase5/isac_two_path_deltas.csv) · [对照图](phase5/isac_two_path_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase5/ofdm_isac_two_path.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 5 共享帧时变两径多目标对照

**固定条件。** 单目标场景直接复现上一节的两径感知结果。两组共用 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 个符号、128 样点 CP 和 61.44 MHz 采样率的发送帧，继续使用原来的 18 个有符号速度点（−240.905 至 +240.905 m/s，含栅格外 +25 m/s）。感知沿用 −34 dB 参考 SNR，在每个速度配对运行 120 帧。通信支路仍采用上一节 12 dB 的链路配置，第二个目标只进入感知支路。主目标初始距离为 62.15 m，弱目标初始距离为 76.788 m，间隔 6 个原生距离格（14.638 m），两目标同速。弱目标的独立回波帧功率定为主目标的 −6 dB，复反射相位沿用主目标的 $0.3$ rad。每个目标均使用上一节的 3 样点超额时延、$0.35+0.20j$ 相对抽头及反向多普勒副径。所有载波相位和分数时延均逐样点处理，保留符号内 ICI 和距离走动。

**SNR 对齐与接收。** 设 $Y_{\rm M}$ 为主目标的两径无噪声网格，$Y_{\rm W}$ 为独立归一到同一帧功率的弱目标两径网格。两个场景分别使用

$$
Y_1=Y_{\rm M}+W,\qquad
Y_2=g(Y_{\rm M}+10^{-6/20}Y_{\rm W})+W,\qquad
g=\sqrt{\frac{\|Y_{\rm M}\|_F^2}{\|Y_{\rm M}+10^{-6/20}Y_{\rm W}\|_F^2}}.
$$

同一速度和试验的 $W$ 在接收网格上逐格相同。两个场景无噪声帧平均功率最大绝对差为 $2.22\times10^{-16}$。双目标组分配给主目标的分量相比单目标降低 0.968–0.978 dB，实测差异包含该功率分配和相干叠加。继续使用矩形窗、`Y/X`、原生 RD 网格及 96 训练单元的 2D CA-CFAR，设计 $P_{\rm fa}=10^{-4}$。在过门限的格中保留 5×5 邻域局部极大值，再按功率输出最强两个候选峰。检测器不使用真值。在评分时，以各条路径的观测中点距离和径向速度为参照，用原生距离、速度格宽归一后的欧氏距离进行关联，门宽为 1，四个关联区互不重叠。

**检出、误差和副径误锁。** 最近格的 CFAR 过门限率与经过选峰、关联后的检出率分别记录。表中 RMSE 按该目标成功关联的帧计算，同帧重复关联只保留较强候选。无成功关联的速度点记为缺失值，不能据条件 RMSE 判断漏检帧的定位表现。另保留全图峰相对于主目标的 RMSE，便于复现上轮并观察误锁的影响。

| 场景与目标 | 检出帧数 / 2,160 | 检出率 | 条件距离 RMSE (m) | 条件速度 RMSE (m/s) |
| --- | ---: | ---: | ---: | ---: |
| 单目标组 · 主目标 | 2,060 | 95.37% | 1.094 | 0.184 |
| 双目标组 · 主目标 | 1,928 | 89.26% | 1.084 | 0.163 |
| 双目标组 · 弱目标 | 59 | 2.73% | 1.259 | 0 |

- **主目标。** 汇总检出下降 6.11 个百分点。最大单点降幅出现在 −240.905 m/s，由 97/120 降至 74/120，全图峰距离和速度 RMSE 由 393.10 m、150.97 m/s 升至 512.17 m、205.38 m/s。条件 RMSE 的小幅下降对应各组不同的命中样本。
- **弱目标。** 两目标同帧检出为 56/2,160（2.59%）。弱目标最近格共 49 帧过门限，按候选关联检出 59 帧。零速点的弱目标最近格 0/120 过门限，附近距离格给出 8/120 检出。+25、+200.754 和 +240.905 m/s 均为 0/120。59 个成功检出帧均来自速度栅格内的速度点，且速度估计命中对应真值格，故条件速度 RMSE 为 0。单目标组弱目标位置选峰为 0/2,160。
- **副径误锁。** 单目标与双目标组分别有 37/2,160（1.71%）和 20/2,160（0.93%）帧的候选落在实际存在的副径位置。双目标组中 19 帧落在主目标副径、1 帧落在弱目标副径，副径占第一候选 3 帧、第二候选 17 帧。对这些试验保留原直达分量增益和同一噪声，只移除副径后重跑同一选峰器。两组记录的 37 个和 20 个副径候选均不再落在原副径关联区。双目标组的这 20 帧均未检出弱目标。汇总统计采用等量速度点试验，跨速度复用噪声，汇总率作为本轮扫参的描述统计。

**验收与复现。** 手工构造功率图验证 5×5 邻域选峰、候选数上限和关联门边界。各速度点关闭弱目标后网格逐元素还原单目标，弱目标独立回波的无噪声全图峰命中其关联区。独立用零速解析两抽头频响复核单目标、弱目标、双目标及其直达分量，最大网格绝对误差 $3.57\times10^{-13}$，通过 $10^{-12}$ 容限。单目标组 18 个速度点均复现上一节的最近格计数、全图峰命中和距离速度 RMSE，浮点绝对、相对容限均为 $10^{-12}$。独立核对表格形状、配对计数恒等式及副径移除计数。纯噪声复核为 1,456/14,819,040 个虚警，$P_{\rm fa}=9.8252\times10^{-5}$。全仓 16 项测试通过，独立目录复跑生成的两份 CSV 和一张 PNG 与常规运行逐字节一致。

PCG64 根种子 `20261219`，子流 24 用于共用帧，28 用于感知噪声，31 用于纯噪声复核。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。Git HEAD 为 `74e7ae3`，沿用已验收本地工作区。上一节参考表 SHA-256 为 `674bbd56b8d7dd1048aaa3fb0855c3f55ba5dca1c2acde3723ce776856df0f2d`，本节脚本 SHA-256 为 `5cd06dc20a61767f300910ac1c467f1507f4083144e8bd72c64b1ee0af23012b`。复现需保留 Phase 4 MVP Notebook、扫参引擎、Phase 5 已有的高速移动、距离走动与两径脚本及参考表。

**适用范围。** 本轮只测试同速、6 距离格间距、−6 dB 回波功率差和每帧最多两个候选的设置。副径消融用于确认同一次噪声试验中的误锁来源。改变目标间距、相对速度、功率分配或 CFAR 设置后，检出和误锁率需重新验证。

[运行脚本](phase5/ofdm_isac_multi_target.py) · [每速度点主弱目标指标](phase5/isac_multi_target_metrics.csv) · [配对差值](phase5/isac_multi_target_deltas.csv) · [对照图](phase5/isac_multi_target_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase5/ofdm_isac_multi_target.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 5 共享帧时变两径双目标差速对照

**配对设置。** 使用上一节同速双目标场景作零差速基线。保留 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 子载波间隔、256 个符号、128 样点 CP、61.44 MHz 采样率、初始距离 62.15 m 和 76.788 m、相同反射相位及 −6 dB 的弱主目标独立回波帧功率差。通信参考 SNR 仍为 12 dB，感知参考 SNR 为 −34 dB。两个目标均带 3 样点超额时延及相对抽头 $0.35+0.20j$ 的副径。主目标仍使用原来的 18 个速度点，包含 ±240.905 m/s 和栅格外 +25 m/s。弱目标速度差取原生速度格宽 $2.007539$ m/s 的 $-6,-2,-0.5,0,+0.5,+2,+6$ 倍，对应 −12.045、−4.015、−1.004、0、+1.004、+4.015、+12.045 m/s。每个组合跑 120 帧，共 126 个速度组合、15,120 次感知评估。同一个速度和试验编号在各差速组共用数据及噪声，跨主速度也复用该噪声序列。

**运动及接收机。** 差速定义为 $\delta v=v_{\rm W}-v_{\rm M}$。两个目标的直达径速度分别为 $v_{\rm M}$ 和 $v_{\rm W}$，副径的有效投影速度沿用各自反号。弱目标相对主目标的直达径载波多普勒差为 $2\delta v/\lambda$，副径对应值反号。按逐采样时延处理距离走动，初始间距保持 14.638 m，后续间距按 $R_{\rm W}(t)-R_{\rm M}(t)=14.6383036\ {\rm m}-\delta v\,t$ 变化。最大差速使首末有效采样间的间距变化约 0.0321 m。保留含 ICI 的时域网格和上一节的总帧功率对齐，保持弱主独立回波功率差。各场景无噪声帧平均接收功率相对同速基线的最大绝对差为 $4.44\times10^{-16}$。利用 RD 变换的线性，在叠加功率检测前先对同一噪声做一次复数 RD 变换，再给各组叠加该噪声。接收端保持矩形窗、原生 RD 网格、96 训练单元的 CA-CFAR、5×5 局部极大值及最多两个候选，沿用按真实中点位置和速度归一化距离不超过一格的事后关联。副径候选在保持相同直达径增益和噪声、移除副径后重新选峰，用对应位置的候选是否消失确认误锁。

**有效区。** 所有弱目标和副径速度都在 ±256.965 m/s 的无模糊范围内。主速度为 ±240.905 m/s 且差速同号为 ±12.045 m/s 时，弱目标及其副径对应的速度格在 CA-CFAR 的有效区之外。这两个组合仍执行仿真，弱目标检出率标为缺失。跨差速汇总统一采用其余 16 个主速度点，即每个差速 1,920 帧，分速度指标保留全部 18 个主速度点。

**实测结果。** 以下各率采用同一个 1,920 帧分母。误锁计数按帧汇总，表中副径候选经移除副径核对后均消失。

| 弱目标相对速度 (m/s) | 主目标检出 | 弱目标检出 | 两目标同帧检出 | 副径误锁 |
| ---: | ---: | ---: | ---: | ---: |
| −12.045 | 1,724（89.79%） | 78（4.06%） | 68 | 19 |
| −4.015 | 1,716（89.38%） | 64（3.33%） | 57 | 21 |
| −1.004 | 1,723（89.74%） | 12（0.63%） | 6 | 21 |
| 0 | 1,754（91.35%） | 57（2.97%） | 55 | 18 |
| +1.004 | 1,722（89.69%） | 15（0.78%） | 9 | 21 |
| +4.015 | 1,723（89.74%） | 72（3.75%） | 65 | 21 |
| +12.045 | 1,727（89.95%） | 79（4.11%） | 71 | 21 |

| 弱目标相对速度 (m/s) | 主目标距离 RMSE (m) | 主目标速度 RMSE (m/s) | 弱目标距离 RMSE (m) | 弱目标速度 RMSE (m/s) |
| ---: | ---: | ---: | ---: | ---: |
| −12.045 | 1.115 | 0.167 | 1.136 | 0 |
| −4.015 | 1.115 | 0.161 | 1.128 | 0.137 |
| −1.004 | 1.114 | 0.164 | 1.236 | 0.713 |
| 0 | 1.096 | 0.171 | 1.268 | 0 |
| +1.004 | 1.115 | 0.165 | 1.187 | 0.780 |
| +4.015 | 1.114 | 0.165 | 1.123 | 0 |
| +12.045 | 1.114 | 0.168 | 1.107 | 0.160 |

RMSE 以目标在观测中点的距离及其径向速度为真值，只在各自成功关联的帧上计算，并按成功帧数合并平方误差。表中的速度 RMSE 为 0 表示检出帧均命中该速度真值的原生格，浮点舍入量级小于 $1.2\times10^{-14}$ m/s。

- **弱目标。** 半格差速在多数原生主速度点使弱目标落在速度栅格之间，合计检出降至 12–15 帧。主速度 +25 m/s 原先偏离原生格，两档半格偏移均使弱目标由 0/120 增至 6/120，对应弱目标速度条件 RMSE 约 0.094 m/s。整格偏移的比较同样受 RD 相干叠加与 CFAR 训练格内功率变化影响。+12.045 m/s 在本轮测点中有最多的弱目标检出，较同速净增 22 帧，其中 77 帧仅差速组检出，55 帧仅同速组检出。
- **主目标与副径。** 各非零差速的主目标检出比同速下降 1.41–1.98 个百分点。副径误锁由同速的 18 帧（0.94%）变为 19–21 帧（0.99%–1.09%），没有随差速幅度单调变化的趋势。零差速和 −1.004 m/s 各有 1 帧关联到弱目标副径，其余记录均关联到主目标副径。

**验收与复现。** 零差速的双目标无噪声网格及直达分量与上轮逐速复现。18 个零差速点的检出、条件 RMSE、功率及误锁统计均与已验收同速表一致。用 $10^{-12}$ 绝对、相对容限核对浮点量。独立检验两端主速度、两端差速的 24 个动态弱目标采样点，正反径的直接傅里叶计算与网格反算最大绝对差 $6.23\times10^{-13}$。另核对初始和中点距离、边界标记、配对计数差及合并 RMSE。纯噪声复核仍为 1,456/14,819,040 个虚警，$P_{\rm fa}=9.8252\times10^{-5}$。全仓 16 项测试通过，独立目录复跑的两份 CSV 和一张 PNG 逐字节一致。

PCG64 根种子 `20261219`，子流 24 用于共用帧，28 用于感知噪声，31 用于纯噪声核对。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。Git HEAD 为 `74e7ae3`，沿用已验收本地工作区。同速参考表 SHA-256 为 `9cc5f5a014a523005efa3d4dcc33800b2c17a8c436f997318c52516d90585f18`，本节脚本 SHA-256 为 `01da9f7f76f421e8ea3ca32db3986f6a1948b2c359c813e360a9591c23ee9cb9`。结论限于本轮初始距离、功率差、固定双抽头以及原生 RD 和 CFAR 设置，跨速度汇总为描述统计。

[运行脚本](phase5/ofdm_isac_relative_velocity.py) · [126 个速度组合与配对计数](phase5/isac_relative_velocity_metrics.csv) · [共同有效速度汇总](phase5/isac_relative_velocity_summary.csv) · [差速对照图](phase5/isac_relative_velocity_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase5/ofdm_isac_relative_velocity.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 5 差速双目标 LOS/NLOS 对照

**配对设置。** LOS 复用上一节差速双目标两径场景，NLOS 组在整个观测帧内将弱目标直达径乘零。共享帧仍为 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 子载波间隔、256 个符号、128 样点 CP、61.44 MHz 采样率。主、弱目标的初始距离分别为 62.15 m、76.788 m，间距 14.638 m。保留 18 个主速度点和 7 个差速点，即 126 个组合。每种条件、每个组合按相同数据和相同噪声样本运行 120 帧，合计 15,120 组配对。两目标均按其原始时变路径生成含 ICI 和距离走动的回波，已保留的副径采用 3 样点超额时延、相对抽头 $0.35+0.20j$ 和对应目标的反向径向速度。

**功率和参考 SNR。** −6 dB 弱主目标功率差按遮挡前的两径独立回波校准，通信和感知参考 SNR 仍为 12 dB 与 −34 dB。令 $Y_{\rm M}$ 为主目标的两径网格，$D_{\rm W}$ 和 $E_{\rm W}$ 为弱目标的直达径与副径网格，且 $D_{\rm W}+E_{\rm W}$ 已按上一节的规则归一到与 $Y_{\rm M}$ 同一帧功率。令 $a=10^{-6/20}$，$g$ 为上一节的 LOS 场景帧功率增益，两个观测为

$$
Y_{\rm LOS}=g(Y_{\rm M}+aD_{\rm W}+aE_{\rm W})+W,\qquad
Y_{\rm NLOS}=g(Y_{\rm M}+aE_{\rm W})+W.
$$

两组共用 $g$ 和同一噪声 $W$，通信支路配置不受这次感知遮挡改变。移除弱目标直达径后，弱目标实际接收功率下降 8.536–8.556 dB，实际弱主比为 −14.556 至 −14.536 dB。整个场景的实际帧 SNR 下降 0.820–0.830 dB，变为 −34.830 至 −34.820 dB。静止场景的弱功率损失可由 $10\log_{10}(|a_1|^2/(1+|a_1|^2))=-8.5454$ dB 直接得到。

**评分口径。** 接收机沿用上一节原生 RD 网格、同一 96 训练单元 CA-CFAR、5×5 局部极大值和最多两个候选。检出按候选落在目标真值关联区统计，各真值取观测中点距离及径向速度。弱副径关联区内的候选单列，若将它当作弱目标定位，按弱目标真实距离和速度计算误差。仍采用各差速共同有效的 16 个主速度点汇总，每个差速和条件 1,920 帧，七个差速合计每组 13,440 帧。全 126 个组合均保存，两个越出 CFAR 有效区的边界组合继续标记弱目标检出率缺失。

**实测结果。** 条件 RMSE 只统计目标成功关联的帧。下表箭头表示直达径保留 → 遮挡。

| 指标 | LOS | 弱目标直达径遮挡 |
| --- | ---: | ---: |
| 主目标检出 | 12,089/13,440（89.95%） | 12,090/13,440（89.96%） |
| 弱目标真值位置检出 | 377/13,440（2.81%） | 0/13,440（0%） |
| 主弱目标同帧检出 | 331/13,440（2.46%） | 0/13,440（0%） |
| 主目标条件距离 RMSE | 1.112 m | 1.115 m |
| 主目标条件速度 RMSE | 0.166 m/s | 0.166 m/s |
| 弱目标条件距离 / 速度 RMSE | 1.153 m / 0.221 m/s | 无成功关联样本 |
| 副径误锁 | 142/13,440（1.06%） | 148/13,440（1.10%） |

| 弱目标相对速度 (m/s) | 主目标检出帧数 | 弱目标真值检出帧数 | 副径误锁帧数 |
| ---: | ---: | ---: | ---: |
| −12.045 | 1,724 → 1,727 | 78 → 0 | 19 → 21 |
| −4.015 | 1,716 → 1,727 | 64 → 0 | 21 → 21 |
| −1.004 | 1,723 → 1,727 | 12 → 0 | 21 → 21 |
| 0 | 1,754 → 1,728 | 57 → 0 | 18 → 22 |
| +1.004 | 1,722 → 1,727 | 15 → 0 | 21 → 21 |
| +4.015 | 1,723 → 1,727 | 72 → 0 | 21 → 21 |
| +12.045 | 1,727 → 1,727 | 79 → 0 | 21 → 21 |

- **主目标。** 汇总多检出 1 帧，其中 51 帧仅 LOS 组检出，52 帧仅遮挡组检出。同速点主目标检出从 1,754/1,920 降到 1,728/1,920，表明汇总值会掩盖配对试验和速度差之间的变化。遮挡过程中主目标波形分量保持完全一致，变化来自观测中的弱直达分量及其对选峰、门限的影响。
- **弱目标和副径。** 七档差速下，遮挡组均无弱目标真值关联，条件 RMSE 无法估计。两组各有 2 帧在同样的速度、试验配对中选中弱目标副径候选。若将这两个候选当成弱目标，其相对真实轨迹的距离、速度 RMSE 分别为 7.602 m、194.412 m/s。总副径误锁净增 6 帧，均来自主目标副径。保留同一样本噪声及该场景直达分量、移除副径后，两组记录的 142 帧和 148 帧误锁均在相应关联区内消失。

**验收与复现。** 126 个 LOS 组合的功率、CFAR 计数、选峰检出、条件 RMSE 及误锁计数均复现上一节的已验收表，浮点量用 $10^{-12}$ 绝对、相对容限核对。用逐采样傅里叶求和独立核对 30 个移除的直达样点和 30 个保留的副径样点，最大绝对误差分别为 $3.16\times10^{-13}$、$5.52\times10^{-14}$。另核对零速功率损失、配对计数差和合并 RMSE。纯噪声复核为 1,456/14,819,040 个虚警，实测 $P_{\rm fa}=9.8252\times10^{-5}$。全仓 16 项测试通过，独立目录复跑生成的两份 CSV 和一张 PNG 逐字节一致。

PCG64 根种子 `20261219`，子流 24 用于共用帧，28 用于感知噪声，31 用于纯噪声。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。Git HEAD 为 `74e7ae3`，沿用已验收工作区。差速参考表 SHA-256 为 `5323979ad3b55fb55422e8b9972c13bc39bbf1a224190c874e2670b4a7c74cce`，新脚本 SHA-256 为 `6a3ce01fa3354fa15d65a83f36bdfbd62a66c911a47c22ba3c5ec4732c062c85`。独立复跑保留了 Phase 4 MVP Notebook、扫参引擎和截至差速实验的 Phase 5 模型脚本、差速参考表及本节脚本。

**适用范围。** 本轮为固定副径下的全帧直达遮挡，汇总为跨速度的描述统计。部分透射、遮挡时变过程、实际街区反射几何和杂波需独立建模验证。

[运行脚本](phase5/ofdm_isac_los_nlos.py) · [逐组合指标与配对计数](phase5/isac_los_nlos_metrics.csv) · [共同有效区汇总](phase5/isac_los_nlos_summary.csv) · [对照图](phase5/isac_los_nlos_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase5/ofdm_isac_los_nlos.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 5 时变遮挡与静止杂波对照

**固定条件。** 复用上一节的含 ICI、距离走动和两径的差速双目标共享帧。沿用 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 个符号、128 点 CP、61.44 MHz 采样率、14.638 m 初始目标间距，以及遮挡前 −6 dB 的弱主回波功率差。通信参考 SNR 为 12 dB，感知参考 SNR 为 −34 dB，通信支路沿用既有配置。选取 −240.905、0、+25、+100.377、+200.754 m/s 五个已验证主速度点，弱目标相对速度取 0 和 +12.045 m/s，十个组合均处于 CA-CFAR 有效区。四档遮挡与三档杂波组成 12 个条件，每条件每组合配对 120 帧，共 14,400 次场景评估。同一试验编号共用发送帧及噪声，汇总为描述统计。

**时变遮挡。** 从既有 LOS 和全遮挡无噪声网格之差提取弱目标直达径 $D=Y_{\rm LOS}-Y_{\rm NLOS}$。在有效段采样时间 $t=mT_{\rm sym}+n/f_s$ 取实值幅度包络 $a(u)$，$u=t/t_{\rm last}$，$t_{\rm last}=2.664567$ ms。帧前、后各四分之一不衰减，中间四分之一完全遮挡，两侧各八分之一使用升余弦渐变。令 $b=\mathrm{clip}((|u-0.5|-0.125)/0.125,0,1)$，则 $a(u)=(1-\cos(\pi b))/2$。

$$
Y=Y_{\rm NLOS}+\mathrm{FFT}_n\!\left[a(u)\,\mathrm{IFFT}_n(D)\right]+Y_{\rm C}+W.
$$

全通和全遮挡分别复用原 LOS 与 NLOS。恒定部分衰减使用 $a_{\rm const}=\|a(u)d\|_F/\|d\|_F$，其中 $d=\mathrm{IFFT}_n(D)$。这样保持两档部分遮挡的有效段弱直达径能量相同，原主目标和副径增益保持固定。动态、恒定两档均保留约 59.406% 的原直达径能量。与等能量的恒定部分衰减相比，帧内时变遮挡导致弱直达径最近格功率额外降低 1.817–4.273 dB。

**杂波及评分。** 采用三个零速度静止散射分量，时延分别为 36、39、43 个样点，对应表观距离约 87.830、95.149、104.908 m。杂波网格为 $Y_{\rm C}[k,m]=X[k,m]\sum_i c_i e^{-j2\pi k\ell_i/N}$。三个抽头的功率份额为 0.60、0.30、0.10，相位为 0.20、−0.80、1.10 rad。杂波总功率取同一速度组合无噪 LOS 双目标回波功率的 −10 dB 或 +3 dB，另设零杂波基准。加杂波后保持目标增益与噪声功率固定。接收机沿用 96 训练单元的 2D CA-CFAR、5×5 邻域极大值及每帧最多两候选。目标与副径按上轮规则在真值关联区评分，杂波误锁按候选峰落在已知杂波格计数，均用同噪声移除相应分量核对。列出的 RMSE 按成功关联帧汇总。

| 遮挡条件 | 无杂波主 / 弱检出 | 无杂波副径误锁 | +3 dB 杂波主 / 弱检出 | +3 dB 杂波误锁 |
| --- | ---: | ---: | ---: | ---: |
| 全通 | 913 / 36 | 12 | 74 / 0 | 1,200 |
| 恒定部分衰减 | 908 / 5 | 13 | 70 / 0 | 1,200 |
| 帧内时变遮挡 | 908 / 2 | 13 | 69 / 0 | 1,200 |
| 全帧遮挡 | 905 / 0 | 14 | 65 / 0 | 1,200 |

每行每杂波档的分母为 1,200 帧。−10 dB 杂波与无杂波的主弱检出计数、条件 RMSE 和副径误锁计数一致，每种遮挡条件有 12 帧在杂波格选峰。+3 dB 杂波时主目标检出仅 5.42%–6.17%，所有帧均有杂波格候选，所有记录的杂波误锁经移除杂波后均消失。该档副径误锁计数为零，候选主要由杂波占据。无杂波主目标条件距离 RMSE 为 1.076–1.080 m，速度 RMSE 为 0.324–0.331 m/s。无杂波的全通、恒定部分衰减、时变遮挡弱目标条件距离 / 速度 RMSE 分别为 1.148 m / 0.238 m/s、1.063 m / 0 m/s、0.993 m / 0 m/s。后两项分别仅 5 帧和 2 帧成功关联，速度误差为零对应这些样本刚好命中原生速度格。

**验证与复现。** 无杂波时，全通及全遮挡的 20 个边界组合逐项复现上一轮的功率、最近格计数、选峰统计、条件 RMSE 和确认误锁计数。直接验证了 36、39、43 样点的串流 CP 内延迟与频域相移一致，杂波谱只在理论的三个格内达到峰值，复数格绝对容限 $10^{-9}$。等能量对照和 LOS/NLOS 浮点项用 $10^{-12}$ 量级容限核对。另以栅格内单冲激独立计算遮挡后的多普勒谱，最大复数差 $7.16\times10^{-13}$。纯噪声复现 1,456/14,819,040 个虚警。两份 CSV 和图在隔离目录复跑逐字节一致。

PCG64 根种子 `20261219`，子流 24 用于共享帧、28 用于感知噪声、31 用于纯噪声核对，杂波相位为固定参数。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，脚本 SHA-256 为 `11bfec958b308395507915821cb93f13e81939b592770ce5fbc845e2dfb4e84a`。结果适用于所选包络、三点静止杂波功率及有限候选 CA-CFAR，实际道路的反射分布和时变遮挡可作为后续研究场景。

[实验脚本](phase5/ofdm_isac_blockage_clutter.py) · [120 组指标](phase5/isac_blockage_clutter_metrics.csv) · [12 个条件汇总](phase5/isac_blockage_clutter_summary.csv) · [对照图](phase5/isac_blockage_clutter_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase5/ofdm_isac_blockage_clutter.py
~~~

### Phase 5 阶段验收与 Phase 6 入口

**验收结论。** [项目规划](PROJECT_PLAN.md) 要求的高速移动、时变、多径、多目标、NLOS、遮挡及杂波均已在共享帧上完成 CPU 基线对照。配对实验保留相应场景的噪声、功率口径和未测边界，模型失败结果已保存，可用于后续研究选题。

| 阶段验收项 | 核对结果 | 复现证据 |
| --- | --- | --- |
| 高速 ICI 与模型边界 | 通过零速、整数频移和 ICI 理论核对。1% ICI 理论边界在感知约 35.49 m/s、通信约 70.98 m/s，实测区间覆盖两处边界。 | [ICI 结果](phase5/isac_velocity_checks.csv) |
| 帧内距离走动 | 样本时延及正负速度方向通过直接傅里叶核验。±240.905 m/s 对应 0.642 m 帧内走动，所用固定接收机的 BER 增加约 11.57 个百分点。 | [距离走动差值](phase5/isac_range_walk_deltas.csv) |
| 时变两径 | 同帧功率、同噪声下复现单径基线。时变两径下最大已测 BER 增量为 6.152 个百分点，主、副径分别计数。 | [时变两径指标](phase5/isac_two_path_metrics.csv) |
| 双目标与差速 | 同速组弱目标检出 59/2,160。差速组在共同有效速度上分别比较半格、两格、六格偏移，标出边界及真值关联口径。 | [同速指标](phase5/isac_multi_target_metrics.csv) · [差速汇总](phase5/isac_relative_velocity_summary.csv) |
| 全帧 LOS/NLOS | 只去除弱直达径，相同参考 SNR 下真值检出由 377/13,440 降至 0/13,440，保留副径位置的误锁。 | [LOS/NLOS 汇总](phase5/isac_los_nlos_summary.csv) |
| 时变遮挡与杂波 | 等能量下时变遮挡使弱目标最近格比恒定衰减多损失 1.817–4.273 dB。+3 dB 静止杂波使全通条件主目标检出由 913/1,200 降至 74/1,200，杂波格误锁为 1,200/1,200。 | [遮挡和杂波汇总](phase5/isac_blockage_clutter_summary.csv) |

**阶段复现。** 在隔离目录复制被跟踪的 Phase 4 MVP、扫参引擎、参考 CSV 与 Phase 5 入口。高速、距离走动、两径及同速双目标顺序复跑。差速与 LOS/NLOS 分别用原存档参考输入复跑，这些参考量也经对应入口复跑验证。新遮挡、杂波实验独立复跑。在 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2 和 nbformat 5.11.1 上，七个入口产出的 14 份 CSV、7 张 PNG 与工作区逐字节一致。全仓 20 项测试通过，包含 Phase 5 的四项算子与存档测试。

从项目根目录可用以下命令在独立目录顺序复现七项实验，保留现有交付文件作为哈希参照。

~~~powershell
$repo = (Get-Location).Path
$python = Join-Path $repo '.venv\Scripts\python.exe'
$audit = Join-Path $repo ('phase5\.ipynb_checkpoints\stage-' + [guid]::NewGuid().ToString('N'))
$p4 = Join-Path $audit 'phase4'
$p5 = Join-Path $audit 'phase5'
New-Item -ItemType Directory -Path $p4,$p5 -Force | Out-Null
Copy-Item -LiteralPath 'phase4/ofdm_isac_mvp.ipynb','phase4/ofdm_isac_sweeps.py','phase4/isac_joint_metrics.csv','phase4/isac_noise_only_cfar.csv' -Destination $p4
Get-ChildItem 'phase5/ofdm_isac_*.py' -File | Copy-Item -Destination $p5
foreach ($name in 'high_mobility','range_walk','two_path','multi_target','relative_velocity','los_nlos','blockage_clutter') {
    & $python -X utf8 (Join-Path $p5 "ofdm_isac_$name.py")
    if ($LASTEXITCODE -ne 0) { throw "Replay failed: $name" }
}
$files = Get-ChildItem "$p5/isac_*.csv","$p5/isac_*.png" -File
if ($files.Count -ne 21) { throw "Unexpected artifact count: $($files.Count)" }
foreach ($file in $files) {
    $saved = Get-FileHash -LiteralPath (Join-Path $repo "phase5/$($file.Name)")
    $replayed = Get-FileHash -LiteralPath $file.FullName
    if ($saved.Hash -ne $replayed.Hash) { throw "Artifact changed: $($file.Name)" }
}
& $python -X utf8 -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Regression tests failed' }
~~~

### Phase 6 静止杂波抑制与低速目标检出

**研究问题。** Phase 5 全通条件下，+3 dB 静止杂波使主目标检出从 913/1,200 降到 74/1,200，且每帧的两个最终候选中至少有一个落在杂波格。保持共享帧、噪声、保护区、训练区和两候选规则，慢时间去均值能恢复多少目标检出？在零速度附近会付出多大的检出代价？

**论文复现。** 采用 Storrer 等人于 2020 年发表的 *Clutter removal for Wi-Fi-based passive bistatic radar*，DOI `10.1109/VTC2020-SPRING48590.2020.9129516`。复现第 IV-B 节的 Average Removal 和第 V-A 节图 2 的静止杂波抑制机制。从距离–慢时间矩阵起算，采用表 I 的 2.3 GHz、160 MHz、512 子载波、15,360 个 4 μs 符号及每 240 符号的相干平均配置，对应 64 个慢时间样本、61.44 ms 观测时长和 1.061481 m/s 速度格宽（按论文格宽使用 $c=3\times10^8$ m/s）。在三个距离格 2、6、12 分别置入单位幅度静止回波，相位为 0.20、−0.80、1.10 rad，叠加相同样本的单位复高斯噪声乘 $10^{-3}$。在 Blackman 窗后的中央七个 Doppler 格上，比较杂波加噪声与相应纯噪声控制的复谱 RMSE。原始谱的差为 1.656，直接将 FFT 后的零 Doppler 格置零仍有 1.086，窗前去均值后最大差为 $2.69\times10^{-16}$。独立的最小二乘常数拟合在 $10^{-12}$ 绝对容限内给出同一复谱。复现范围为论文算子与图 2 的静止抑制机制，采用上述可重跑的合成幅度、距离格和归一化。论文图 2 的绝对 dB 曲线、图 3 的完整检测曲线及 USRP 实测未复现。 [论文原文](https://dipot.ulb.ac.be/dspace/bitstream/2013/300677/3/Clutter-removal-for-Wi-Fi-based.pdf#page=4) · [出处与 DOI](https://difusion.ulb.ac.be/vufind/Record/ULB-DIPOT%3Aoai%3Adipot.ulb.ac.be%3A2013/300677/Details)

**数学与实现。** 设 $H[r,m]$ 为同一共享帧相除并沿子载波 IFFT 所得的复数距离–慢时间矩阵，$r$ 为距离格，$m$ 为符号序号，共 $M$ 个符号。对每个距离格，计算

$$
H_{\rm AR}[r,m]=H[r,m]-\frac{1}{M}\sum_{q=0}^{M-1}H[r,q].
$$

静止杂波在慢时间上的相位固定，因此落在被消除的常数分量中。对于原生矩形窗、无补零的 Phase 5 网格，这与将距离–多普勒复谱的零 Doppler 列清零等价，因此工程对照只改一列功率。若在慢时间使用 Blackman 窗，静止回波会扩散到邻格，必须在加窗前消除。以 $b=v/\Delta v$ 个速度格的恒幅单径为例，投影后的全帧保留能量比例为 $1-[\operatorname{sinc}(b)/\operatorname{sinc}(b/M)]^2$，其中 $\operatorname{sinc}(x)=\sin(\pi x)/(\pi x)$。零速为 0，四分之一格约保留 18.9%，半格约保留 59.5%，非零整格保留全部。做一个小例子时，可用四个符号的相位序列 $[1,j,-1,-j]$ 和常数序列分别手算均值，再与脚本的整格和零格记录核对。

**配对设置。** 复用 Phase 5 全通双目标 LOS 模型，保留 ICI、帧内距离走动、固定双径、14.638 m 初始目标间距和 −6 dB 弱主回波功率差。共享帧为 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 个符号、128 样点 CP、61.44 MHz 采样率。感知输入 SNR 为 −34 dB，以加杂波前的目标帧功率为参考。通信支路的配置沿用 12 dB，本轮评估感知接收机。保留 Phase 5 的三个固定静止散射格（36、39、43 样点延迟，功率份额 0.60、0.30、0.10，相位 0.20、−0.80、1.10 rad），比较无杂波与总杂波功率 +3 dB，目标增益、噪声功率、QPSK 帧及每次试验的复噪声在对照中相同。主速度取 −240.905、0、25、100.377、200.754 m/s，弱目标相对速度取 0 和 +12.045 m/s。另固定相对速度为 +12.045 m/s，扫描主速度 0、0.502、1.004、2.008、4.015 m/s。14 个不同的运动组合每个配对 120 帧。低速扫参与前一组共享零速且有差速的测点，跨速度汇总为描述统计。

**统一检测。** 两方案都用设计虚警率 $10^{-4}$、11×11 外框和 5×5 保护框、5×5 峰值邻域以及每帧最多两个候选。原 CA-CFAR 使用完整的 96 个训练格。去均值方案跳过零 Doppler 列的检测和训练。令 $n$ 为其余有效训练格数，门限为 $(P_{\rm fa}^{-1/n}-1)\sum_i P_i$。受影响的非零列有 85 或 90 个训练格，其余 96 个。目标在真值距离和速度归一后的一个格宽内关联。最近格过门限次数单独统计，便于辨别门限与选峰的影响。条件 RMSE 使用成功关联的样本。

| Phase 5 的十个速度组合，每条件 1,200 帧 | 原 CA-CFAR，无杂波 | 去均值，无杂波 | 原 CA-CFAR，+3 dB | 去均值，+3 dB |
| --- | ---: | ---: | ---: | ---: |
| 主目标检出 | 913 | 686 | 74 | 686 |
| 弱目标检出 | 36 | 33 | 0 | 33 |
| 主弱同帧检出 | 31 | 17 | 0 | 17 |
| 至少一个候选落在杂波格 | 0 | 0 | 1,200 | 0 |
| 至少一个候选关联到副径 | 12 | 9 | 0 | 9 |

原 CA-CFAR 加杂波前后，主目标最近格均有 905 帧过门限，弱目标最近格均有 55 帧过门限。最终候选的检出却大幅下降，表明该组静止杂波主要在选峰和候选限额环节造成漏检。+3 dB 条件下，主目标净增 612 帧，其中 658 帧仅去均值检出，46 帧仅原方案检出。只看主目标确实在运动的 960 帧，原方案检出 28 帧，去均值检出 686 帧，与两方案的无杂波计数均相同。+3 dB 去均值后的主目标条件距离和速度 RMSE 为 1.043 m、0.382 m/s，弱目标为 1.117 m、0.248 m/s。弱目标仍只检出 33/1,200，静止杂波消除后仍有大量漏检。

| 主速度（m/s） | 原 CA-CFAR，无杂波 | 去均值，无杂波 | 原 CA-CFAR，+3 dB | 去均值，+3 dB |
| ---: | ---: | ---: | ---: | ---: |
| 0.000 | 112 | 0 | 19 | 0 |
| 0.502 | 100 | 0 | 7 | 0 |
| 1.004 | 48 | 24 | 0 | 24 |
| 2.008 | 108 | 108 | 6 | 108 |
| 4.015 | 117 | 117 | 10 | 117 |

每格分母为 120 帧。所测条件下，零速和四分之一速度格的主目标已经漏检，半格仍受损。一格和两格处恢复到本组无杂波检出计数。该转折与原生速度格、目标功率及两径模型有关。更宽的杂波 Doppler 谱、收发同步误差和实测交通场景仍待验证。

**验证与复现。** 原 CA-CFAR 的 20 个场景逐项复现 Phase 5 存档的共有指标，浮点量的绝对和相对容限均为 $10^{-12}$。训练格计数与阈值用独立的逐格掩码核对。三点杂波在零速列之外的复谱残差用 $10^{-9}$ 绝对容限核对，去均值后有无杂波的逐帧输出位置完全一致。纯噪声使用同一批 120 帧，在共同非零有效区原方案为 1,443/14,758,800（$9.7772\times10^{-5}$），去均值为 1,437/14,758,800（$9.7366\times10^{-5}$）。零 Doppler 左右五格内的非零 CUT 分别为 51/602,400 和 45/602,400。全局与近零经验虚警率分别用设计值的 20% 和 35% 相对容限核对。全仓 20 项测试通过，独立复跑的四份 CSV 与一张 PNG 的 SHA-256 均一致。

PCG64 根种子 `20261219`，子流 24 为共享帧，28 为感知噪声，31 为纯噪声对照，60 为论文算子复现实验。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，复用 Phase 5 已验收工作区。Phase 6 脚本 SHA-256 为 `d596f5aca08cd45ac4819c0fe21d4d18095727aed22e33774f563a19e6ce799e`，Phase 5 基线 CSV 为 `80b3423b384227ab81614c5ec7359c7caace16d7aafa3796653aec433810c246`。隔离复跑保留 `phase4` 的 MVP Notebook、扫参脚本与纯噪声 CSV，`phase5` 的模型脚本和 `isac_blockage_clutter_metrics.csv`，以及本节脚本，目录关系与仓库一致。

[运行脚本](phase6/ofdm_isac_average_removal.py) · [论文算子复现](phase6/isac_average_removal_paper.csv) · [逐条件配对数据](phase6/isac_average_removal_metrics.csv) · [汇总](phase6/isac_average_removal_summary.csv) · [纯噪声虚警](phase6/isac_average_removal_noise.csv) · [对照图](phase6/isac_average_removal_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_average_removal.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 固定杂波功率的 Doppler 展宽扫描

**问题和判据。** 只改变杂波 Doppler 展宽，判断去均值能维持多少检出收益。以固定 25 m/s 主目标为主判据。相对零展宽时的去均值结果，检出率净下降至少 20 个百分点，且同一帧的新增漏检和新增检出通过单侧精确配对检验（逐点名义 $p<0.05$），定义为明显失效。另记录两方案实际差值、低速主目标检出和无目标时每个 CUT 的虚警率。

**固定条件。** 复用上一轮 28 GHz、512 个满载 QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP 的矩形窗共享帧及含 ICI、距离走动和固定双径的双目标模型。感知参考 SNR 为 −34 dB，初始距离及间距、−6 dB 弱主功率差均沿用上轮。三个固定的主目标速度场景分别为 25、1.004（半格）和 2.008 m/s（一格），弱目标在每个场景都快 +12.045 m/s。三个杂波延迟仍为 36、39、43 样点，分配总功率的 60%、30%、10%。每个固定目标场景在所有宽度下均保持杂波总功率为无噪目标回波帧功率的 +3 dB。无目标有杂波对照保留 25 m/s 场景对应的绝对杂波功率。两套检测器复用原门限口径和最多两个候选的规则。

**展宽模型。** 令 $b$ 为相对零 Doppler 的整数格号，$\sigma_b$ 为连续零均值高斯功率谱的标准差（单位为格）。每个原生 Doppler 格分配的功率份额为

$$
p_b\propto
\Phi\!\left(\frac{b+0.5}{\sigma_b}\right)-
\Phi\!\left(\frac{b-0.5}{\sigma_b}\right),
\qquad \sum_b p_b=1 .
$$

三个距离格分别按 $\sqrt{p_b}$ 赋予复谱幅度。零格沿用固定静止回波相位，非零格相位按帧固定抽样，同一试验编号在所有宽度、检测器和场景复用同一组相位及噪声。$\sigma_b=0$ 时全部功率位于零格。归一化保证每帧三个距离格各自的总功率固定。去均值只消除零格，所以残留功率比例为 $1-p_0$。速度格宽 $\Delta v=2.00754$ m/s，每格对应 375 Hz。以 $\sigma_b\Delta v$ 报告输入谱宽，并单独记录离散功率谱的均方根宽度 $\Delta v\sqrt{\sum_b b^2p_b}$。从 0 到 4 格共测 21 档，在初扫的低谷 0.75–1 格之间加密到 0.05 格。每个宽度、每个固定场景使用同一批 120 个配对试验。

| 输入谱宽 $\sigma_b$（格） | 输入速度标准差（m/s） | 去均值后残留杂波 | 25 m/s 原 CA-CFAR | 25 m/s 去均值 | 1.004 m/s 原 / 去均值 | 2.008 m/s 原 / 去均值 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0% | 0 | 52 | 0 / 24 | 6 / 108 |
| 0.30 | 0.602 | 9.56% | 0 | 52 | 1 / 24 | 10 / 108 |
| 0.40 | 0.803 | 21.13% | 3 | 46 | 4 / 21 | 22 / 108 |
| 0.45 | 0.903 | 26.65% | 4 | 40 | 5 / 21 | 31 / 107 |
| 0.75 | 1.506 | 50.50% | 19 | 30 | 20 / 17 | 71 / 97 |
| 0.90 | 1.807 | 57.85% | 21 | 30 | 26 / 17 | 80 / 98 |
| 0.95 | 1.907 | 59.87% | 25 | 30 | 28 / 17 | 83 / 98 |
| 1.00 | 2.008 | 61.71% | 27 | 30 | 29 / 17 | 86 / 98 |
| 4.00 | 8.030 | 90.05% | 47 | 46 | 46 / 22 | 107 / 107 |

检出分母均为 120 帧，表中仅列代表点，完整结果见 CSV。

- **退化起点与收益收窄。** 25 m/s 目标的去均值检出在 0.30 格及以下始终为 52/120。0.40 格首次出现名义显著下降（46/120，净减 5 个百分点，单侧 $p=0.015625$），0.45 格净减 10 个百分点。0.75–1.00 格的已测点均为 30/120，净减 18.33 个百分点（22 帧仅零展宽检出，$p=2.38\times10^{-7}$），整个扫描未达到预设的 20 个百分点失效判据。相对原 CA-CFAR 的增益在 0.90 格为 9/120（7.50 个百分点），在 0.95 格首次缩至 5/120（4.17 个百分点），此后各测点差距均不超过 5 个百分点。后者是本次扫描观察到的收益收窄区间。
- **漏检的位置。** 25 m/s 主目标的最近格在所有宽度和两方案下均有 37/120 帧过门限。去均值后的最终候选落在某个杂波距离格的帧数由零展宽时的 0 增至 0.95 格时的 116，主目标的检出下降与残余杂波参与候选排序一致。谱进一步展宽后，虽然残余总功率继续增加，功率分摊到更多格，去均值的检出回升，说明本模型的退化并不随展宽单调增加。
- **低速目标。** 半格速度目标在 0.75 格展宽时，去均值只检出 17/120，低于原方案的 20/120。一格速度目标同点为 97/120 与 71/120，到 4 格时均为 107/120。半格目标的去均值最近格为被排除的零 Doppler 格，已关联的候选来自邻格。弱目标在多个宽度依旧只有个位数检出。
- **虚警。** 独立纯噪声在共同非零有效区复现 1,443/14,758,800（原 CA-CFAR）和 1,437/14,758,800（去均值）。无目标且有 +3 dB 杂波时，全区虚警率仍在 $10^{-4}$ 附近。在零 Doppler 左右各五格、且仅看三条杂波距离的 3,600 个检测单元时，去均值于 0.80 和 0.85 格达到 207 次（5.75%），原方案峰值为 0.90 格的 175 次（4.86%）。0.95 格同条件的局部虚警率分别为 4.83%（原方案）和 5.61%（去均值）。全区平均值会掩盖这类局部虚警。

**验证与复现。** 零展宽时，三个场景、两套检测器的主弱目标最近格和最终检出共 24 个计数逐项复现上一轮存档。独立的纯噪声验证复现六行分母和虚警数。每档验证三条路径在每帧的能量、谱的正负对称、$1-p_0$ 与高斯尾积分的一致性，并经过共享帧频域重建和感知前端往返核对，复谱绝对容限 $10^{-10}$、相对容限 $10^{-12}$，归一化总功率和去均值后残余功率用 $10^{-12}$ 绝对容限。另用组合数求和独立复核一侧配对概率和失效判据。全仓 20 项测试通过。隔离复制依赖后复跑，两份 CSV 和一张 PNG 的 SHA-256 与工作区完全一致。结论适用于所设高斯线谱、固定三条杂波路径、选峰规则和三组目标。其他杂波谱形、距离几何和道路实测仍待验证。

PCG64 根种子为 `20261219`，子流 24 为共享帧、28 为配对感知噪声、31 为独立的纯噪声核对、61 为配对杂波相位。运行环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，复用已验收工作区。新入口脚本 SHA-256 为 `3de432d4d75dfa9150c91732ec85297552ac42f6f52fa633ac645d4e1d7551ef`，零展宽对照的 Phase 6 指标 CSV 为 `8649b62a5484afb832b1cb415b5d17c639e61cc776fc0835507c2e704fc3ebeb`。隔离复跑使用 Phase 4 的 MVP Notebook、扫参脚本和纯噪声 CSV，Phase 5 模型脚本，Phase 6 两个入口以及首轮指标和纯噪声 CSV。

[运行脚本](phase6/ofdm_isac_clutter_spread.py) · [逐宽度配对检出](phase6/isac_clutter_spread_metrics.csv) · [全区和局部虚警](phase6/isac_clutter_spread_false_alarms.csv) · [对照图](phase6/isac_clutter_spread_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_clutter_spread.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 背景功率归一化与低速检出

**问题和对照。** 在 0.75–1.00 格的杂波 Doppler 展宽下，用固定背景功率图归一化距离–多普勒功率，再接原 CA-CFAR。逐宽度核对两个原方案的存档计数，并在两种低速场景衡量最终检出和逐帧配对差，在无目标时衡量三条杂波距离格的局部虚警。

**独立标定。** 用 512 帧无目标、含杂波和噪声的独立样本估计每个距离–多普勒格的平均功率 $\widehat B[r,b]$。标定谱宽固定为 0.875 格，绝对杂波功率采用上一轮 25 m/s 场景的 +3 dB 设置。标定相位和噪声分别来自 PCG64 子流 63 和 62，测试阶段两者均使用上一轮的独立子流。整批测试只用一张背景图。以 $P[r,b]=|Z[r,b]|^2$ 为当前帧功率、$\sigma_n^2$ 为输入噪声方差，送给 CA-CFAR 和两候选选峰的分数为

$$
P_{\rm BN}[r,b]=P[r,b]\,\frac{\sigma_n^2}{\widehat B[r,b]} .
$$

对于接近纯噪声的格，乘数接近 1。持续偏强的杂波格在不同帧有不同复相位，但其长期平均功率偏高，因此相应的分数降低。常数倍率可约去，保留它便于比较归一化前后的功率标度。算法在所有距离使用同一公式，零 Doppler 仍为可检测的格。用小例子练习时，若两处原功率都是 10 倍噪声功率，而背景分别为 1 倍和 10 倍噪声功率，则归一化后的分数分别为 10 倍和 1 倍。在本轮六个测试宽度中，杂波分量单独通过该权重后，总分数比原始杂波功率低 8.93–10.28 dB。

**固定测试。** 沿用 28 GHz、512 个满载 QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP 的矩形窗共享帧，以及 −34 dB 感知参考 SNR、−6 dB 弱主回波功率差、14.638 m 初始目标间距和弱目标 +12.045 m/s 的相对速度。主目标固定在 25、1.004 或 2.008 m/s。延迟 36、39、43 样点的杂波功率份额为 60%、30%、10%。总杂波功率仍为各自目标回波帧功率的 +3 dB，无目标对照采用 25 m/s 场景对应的绝对杂波功率。测试展宽为 0.75、0.80、0.85、0.90、0.95、1.00 格的高斯功率谱标准差，约为 1.506–2.008 m/s。每个固定场景每档用相同的 120 帧，相同试验编号的回波、复噪声和杂波相位在三种接收机间完全配对。保留设计虚警率 $10^{-4}$，沿用 11×11 外框、5×5 保护区和局部极大值邻域，以及最多两个候选。背景归一化和原 CA-CFAR 使用完整的 96 个训练格，去均值沿用上一轮排除零 Doppler 的门限。

| 主目标速度 | 原 CA-CFAR 检出 | 去均值检出 | 背景归一化检出 |
| --- | ---: | ---: | ---: |
| 1.004 m/s | 20–29 / 120 | 17 / 120 | 40 / 120 |
| 2.008 m/s | 71–86 / 120 | 97–98 / 120 | 105 / 120 |
| 25 m/s | 19–27 / 120 | 30 / 120 | 50 / 120 |

各列为六档中的范围，单个值表示每档计数一致。1.004 m/s 时，每档分别有 25 帧只被背景归一化检出、2 帧只被去均值检出，净增 23/120（19.17 个百分点）。该目标最近格落在零 Doppler，背景归一化后有 22/120 帧过门限，原 CA-CFAR 为 23/120，去均值排除了该格。2.008 m/s 时，背景归一化方案相对去均值净增 7–8 帧。三个主目标场景的最终候选均未落在三个杂波距离格，基线在每个低速展宽条件至少有 107 帧选中这些距离之一。弱目标在背景归一化后仍仅检出 0、4 和 2 帧（按主速度 1.004、2.008 和 25 m/s）。

**虚警。** 对每档无目标有杂波试验，在三个杂波距离、零 Doppler 两侧各五个非零格的 3,600 个 CUT 内，原 CA-CFAR 为 163–175 次（4.53%–4.86%），去均值为 199–207 次（5.53%–5.75%），背景归一化为 0/3,600。三条杂波距离的零 Doppler 格另外计数，原 CA-CFAR 为 141–182/360，背景归一化为 0/360，去均值无有效 CUT。0 次是本次样本的观测值。背景归一化在共同非零全区有 1,496–1,498/14,758,800 次虚警（约 $1.014\times10^{-4}$），纯噪声为 1,547/14,758,800（约 $1.048\times10^{-4}$）。各宽度使用配对样本，虚警与检出范围按条件报告。

**验证与复现。** 两个基线逐项复现上一轮相同宽度、场景下的 180 个检出和候选计数，以及 40 个有存档的虚警计数及对应分母。独立复算了配对检出的净增量和虚警分母。以 2% 相对容限核对标定中三条杂波距离的行功率和，以 20% 相对容限核对新方案的纯噪声全区经验虚警率。全仓 20 项测试通过，隔离复跑的两份 CSV 和一张 PNG 的 SHA-256 完全一致。场景条件包括可提前采集空场、杂波距离分布在标定后保持稳定，以及低速目标与固定杂波距离分离。目标与杂波共格及背景漂移尚未验证。

PCG64 根种子为 `20261219`，子流 24 为共享帧、28 为感知噪声、31 为纯噪声检查、61 为测试杂波相位，62 和 63 分别为标定噪声与标定杂波相位。运行环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，复用已验收工作区。新入口 SHA-256 为 `4655e528f6a203e26162e91e679138b74d2ba6348cc7a3db87e2a241dc447fd9`。隔离复跑复制 Phase 4 MVP Notebook、扫参脚本及纯噪声 CSV，Phase 5 模型脚本，以及 Phase 6 的三个入口和上一轮展宽扫描的两份 CSV。

[运行脚本](phase6/ofdm_isac_background_normalization.py) · [逐条件配对检出](phase6/isac_background_normalization_metrics.csv) · [全区和局部虚警](phase6/isac_background_normalization_false_alarms.csv) · [对照图](phase6/isac_background_normalization_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_background_normalization.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 低速目标与杂波邻格及共格对照

**固定量和扫描轴。** 复用上一轮的 28 GHz、512 个满载 QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP 共享帧，感知输入 SNR 为 −34 dB。最强杂波固定在距离格 36（87.830 m），另两条固定在 39 和 43，三条功率份额保持 60%、30%、10%。两组主目标分别固定为 1.004 和 2.008 m/s，弱目标相对快 +12.045 m/s，维持原距离、相位和波形。只移动低速主目标直达径及其副径的初始时延，保留 CP 内时变延迟、ICI、三样点副径超额时延和原抽头。以低速目标的观测中点为基准，测原距离参考和相对格 36 的 −4、−3、−2、−1.5、−1、−0.75、−0.5、−0.25、0、+0.5、+1 格。负号表示从较短距离接近。距离格宽为 2.439717 m。两个速度的主目标独立回波功率锁定在各自原距离功率，弱主功率差为 −6 dB，杂波绝对功率锁定在上一轮相对于原距离总回波的 +3 dB。移动后两目标相干叠加引起的总功率差异最大为 0.00174 dB。

**配对和评分。** 展宽为上一轮的 0.75、0.80、0.85、0.90、0.95、1.00 Doppler 格，每个距离、速度和展宽复用同一批 120 帧。三方案使用相同的 QPSK、杂波相位和噪声，归一化复用同一张由 512 帧独立空场、0.875 格展宽得到的背景图。沿用原 CFAR 门限和两候选规则。先按上一轮真值关联区统计原始检出，再在同帧只去掉低速主目标的直达和副径，保留弱目标、噪声、杂波及检测器。移除后仍在原真值区选峰的帧单列为目标移除后的误关联。如原场景有关联且移除后消失，才计为确认检出。这是目标依赖的保守统计。比较同一展宽下归一化的确认检出数与两个基线中的较高值，区分持平和落后。

| 相对最强杂波的距离（格） | 1.004 m/s，原 CA / 去均值 / 归一化 | 2.008 m/s，原 CA / 去均值 / 归一化 |
| ---: | ---: | ---: |
| 原距离（约 −10.53） | 20–29 / 17 / 40 | 71–86 / 97–98 / 105 |
| −4 | 61–70 / 61–68 / 113 | 118–120 / 120 / 120 |
| −2 | 10–28 / 38–42 / 112 | 79–96 / 108–110 / 120 |
| −1 | 9–21 / 25–37 / 111 | 80–88 / 51–52 / 120 |
| −0.75 | 0–1 / 14–15 / 88 | 60–76 / 50–51 / 118 |
| −0.50 | 3–5 / 24–26 / 29 | 48–55 / 34–37 / 87 |
| −0.25 | 4–7 / 26–27 / 2 | 59–70 / 39–40 / 1 |
| 0 | 6–13 / 30–31 / 0 | 4–9 / 38–40 / 0 |
| +0.50 | 7–14 / 23–24 / 30 | 56–63 / 38–39 / 86 |
| +1 | 8–23 / 36–41 / 114 | 76–84 / 52–54 / 120 |

分母为每宽度 120 帧，区间为六个展宽点的实测范围。

- **优势反转。** 在靠近前的 −0.50 格（1.220 m），归一化在六个展宽均仍领先，两个速度分别比最佳基线多 3–5 和 32–39 帧。到 −0.25 格（0.610 m），归一化只确认 2 和 1 帧，在两个速度和全部六个展宽均落后。优势反转落在这两个测点之间，共格时归一化为 0/120。2.008 m/s 在较远的 −4 和 −3 格与去均值同为 120/120，属于检出饱和的持平；到 −2 格恢复领先。跨过杂波距离后，归一化在 +0.50 和 +1 格均重新领先。这是实测测点的区间，未假设连续曲线单调。
- **机制与共格误关联。** 固定标定图对第 36 距离格 $b=0$ 和 $b=+1$ 的功率权重分别为 −14.52 和 −12.06 dB，对第 35、37 格同一 Doppler 区间的权重接近 0 dB。因此目标落入强杂波格时，目标与杂波的分数会同时下降。目标距离从整格变为分数格时，回波还会重新分配到相邻格。共格处，原 CA-CFAR 对 1.004 m/s 目标的原始关联为 116–117/120，移除目标后同区仍有关联的帧为 105–112/120，最终仅确认 6–13/120。
- **局部虚警。** 距离扫描不改变无目标条件。与上一轮一致，三个杂波距离在零 Doppler 两侧各五个非零格内，原 CA-CFAR 每档为 163–175/3,600（4.53%–4.86%），去均值为 199–207/3,600（5.53%–5.75%），归一化为 0/3,600。单查这三个距离的零 Doppler 格，归一化为 0/360，原 CA-CFAR 为 141–182/360，去均值无有效 CUT。低速目标移除后的真值区对照中，归一化在全部测点也未选峰。局部零计数为有限样本观测，共格处仍可出现确认检出为零。

**验证与复现。** 原距离的 36 个原始主目标计数及 72 行无目标虚警计数和分母复现上一轮存档。低速目标原距离的独立复谱用 $10^{-10}$ 绝对和 $10^{-12}$ 相对容限核对，所有距离的独立目标功率在 $10^{-12}$ 绝对容限内保持一致。额外核对两种低速下 −4、−3、−2、−1、0、+1 格的无噪声主目标峰，峰的距离索引均按设定落格。独立审计了 432 行逐条件结果中的原始、歧义和确认计数关系，以及配对计数差。全仓 20 项测试通过。工作区和隔离目录生成的两份 CSV 及一张图的 SHA-256 完全一致。复跑后源码仅清理了一项未使用的导入，已核对无其他源码差异并通过编译检查。结论限于固定三条杂波路径、给定速度和标定背景，距离网格及本轮候选规则共同影响边界。

PCG64 根种子为 `20261219`，复用子流 24（共享帧）、28（感知噪声）、61（测试杂波相位）、62（标定噪声）和 63（标定杂波相位）。运行环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`。新脚本 SHA-256 为 `5e9a827839e17b184648fc8eebf94268d3e0a4e8b36f5f0b378266c994e527ac`。隔离复跑复制 Phase 4 MVP Notebook 和扫参脚本，Phase 5 模型脚本，Phase 6 的四个入口以及上一轮归一化指标和虚警 CSV。

[运行脚本](phase6/ofdm_isac_clutter_range_separation.py) · [逐条件原始及确认检出](phase6/isac_clutter_range_separation_metrics.csv) · [局部和全区虚警](phase6/isac_clutter_range_separation_false_alarms.csv) · [距离扫描图](phase6/isac_clutter_range_separation_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_clutter_range_separation.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 固定标定后的杂波距离漂移

**固定条件和漂移模型。** 沿用上一轮 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP 的共享帧及 −34 dB 感知参考 SNR。主目标固定在 1.004 或 2.008 m/s，位置分别取标定时最强杂波距离格 36 的短距侧邻格 35（85.390 m）和原共格 36（87.830 m）。弱目标和两目标的副径、增益均固定，弱主回波功率差保持 −6 dB。最初三条杂波在 36、39、43 格，功率份额为 60%、30%、10%，绝对总功率沿用上一轮各速度场景的 +3 dB 参考。空场图复用独立的 512 帧和 0.875 Doppler 格标定宽度，标定后保持冻结。

测试时只把三个杂波延迟一起平移 $d$ 个距离格，$d>0$ 表示移向更远距离。每个目标固定，测试中的瞬态间距随杂波的位置而变。漂移在一帧内为常数，保留杂波的 Doppler 谱、复散射相位和功率。以 $p_q[b]$ 表示第 $q$ 条杂波在 Doppler 格 $b$ 的复谱，$i_q$ 为该条杂波的标定距离格，测试时的距离–Doppler 杂波谱为

$$
C_d[r,b]=\sum_q p_q[b]\,D_N(r-i_q-d),\qquad
D_N(x)=\frac{1}{N}\sum_{k=0}^{N-1}e^{j2\pi kx/N}.
$$

式中的分数格延迟等价于对子载波乘单位模线性相位，再做距离 IFFT。它保存路径间的正交性和总功率。单条杂波偏四分之一格时，原行仍占约 81.1% 功率，偏半格时原行和邻行各占约 40.5%。测试使用 0.75、0.85 和 1.00 Doppler 格展宽，覆盖区间两端及上一轮的局部高虚警测点。距离漂移为 0 和正负 0.125、0.25、0.375、0.5、0.75、1 格，共 13 档。每格距离为 2.439717 m。每个固定场景使用 120 个共用试验样本，所有宽度、漂移和接收机复用上一轮对应的发送帧、噪声及杂波复相位。

**评分。** 三方案保留上一轮的 CA-CFAR 门限、5×5 峰值邻域和最多两个候选。低速目标的确认检出沿用同帧移除直达与副径的对照，原真值区仍有候选的帧不计入确认检出。检出优势以确认检出是否高于两个基线中的较好者判定，分别记录持平和落后。局部虚警使用完全无目标的试验。原标定的三条距离行单独留作复核，另计算固定在原行的三行宽窗口和随杂波中心移动的三行宽窗口。两个窗口各含三条杂波对应的 9 个距离行，在零 Doppler 左右各五个非零格统计，每档各 10,800 个 CUT。移动窗口的中心按最近整数格取值，半格并列向较大距离格取。虚警优势以是否仍低于两个基线中的较低者判定。

| 初始邻格场景 | 杂波朝低速目标漂移，归一化首次不再领先 | 杂波远离低速目标漂移，归一化首次不再领先 |
| --- | --- | --- |
| 1.004 m/s | 0.75、0.85 Doppler 格宽时为 −0.375 距离格，1.00 时为 −0.50 格 | 0.75 时 +0.50 格落后，0.85 时 +0.50 格持平、+0.75 格落后，1.00 时 +0.75 格落后 |
| 2.008 m/s | 0.75 Doppler 格宽时为 −0.375 距离格，0.85、1.00 时为 −0.50 格 | 三档均为 +0.75 格落后 |

- **检出先于局部虚警退化。** 初始邻格的归一化检出在零漂移时分别为 111/120 和 120/120。1.004 m/s 时，漂移幅度到 0.25 格（0.610 m）即相对零漂移净降至少 10 个百分点。向目标漂移至 −0.50 格，两速度的归一化确认检出分别为 18–25 和 27–42 帧，较好的去均值基线分别为 67–68 和 92–93 帧。向远端漂移至 +0.50 格，归一化分别为 67–72 和 118–120 帧。向目标漂移时，首次失去领先的测点为 0.375–0.50 距离格（约 0.915–1.220 m），说明方向影响检出边界。
- **初始共格。** 归一化从零漂移起就没有检出优势。在所测漂移内，1.004 m/s 的确认检出始终为 0/120，2.008 m/s 除 1.00 Doppler 格宽、+0.75 距离格时有 1/120 外均为零。目标留在背景图压制的旧距离格，所以即使杂波随后离开，该格的目标分数仍被原权重压低。
- **局部虚警交叉。** 两种三行宽窗口中，归一化的虚警在 $|d|\le 0.125$ 时为 0/10,800，到 0.25 格时出现 2/10,800。移动窗口在半格时归一化为 35–48/10,800，低于原 CA-CFAR 的 55–64/10,800 和去均值的 79–91/10,800。在 0.75 格（1.830 m）时，全部展宽和两个方向的归一化虚警首次高于原 CA-CFAR，归一化为 133–146/10,800（1.23%–1.35%），原 CA-CFAR 为 120–134/10,800（1.11%–1.24%），同时归一化仍低于同条件去均值的 157–167/10,800。固定三行宽窗口的交叉点相同。只查原标定的三条距离行，归一化在所有测试中仍为 0/3,600，邻行虚警会被该口径漏掉。

**验证和复现。** 零漂移时复现上轮的 108 个低速目标计数（原始、移除后关联和确认检出）及 36 行虚警和分母。对所有漂移检查相位基的正交性（绝对容限 $10^{-12}$）、逐帧杂波总功率（绝对 $10^{-9}$、相对 $10^{-12}$）以及独立相位移位的复谱（绝对 $10^{-10}$、相对 $10^{-12}$）。另以有限长 Dirichlet 核核对单径分数格功率，绝对容限 $10^{-12}$。全仓 20 项测试通过。隔离复跑 0.85 Doppler 格宽下涵盖两侧交叉点及零点的 11 档漂移，132 行检出和 198 行虚警与全量运行逐字段一致。结果适用于三条杂波共用同一漂移的模型，测得交叉是相邻实测点构成的区间。路径各自漂移、帧内移动及实测背景仍待验证。

PCG64 根种子 `20261219`，子流 24、28、61、62、63 依次对应共享帧、感知噪声、测试杂波相位、标定噪声和标定杂波相位。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`。本轮脚本 SHA-256 为 `9a058a87c7d2806ca69b785ea0c4fbefb5d51ddd0b05369a473bb7378105cefb`，零漂移所用原指标表和虚警表分别为 `866e7d617b1a6f48582be96943b27c065ddfb796dde214c6b69762b504a8d0be`、`81089bc5cdac5125dd37517e9366d00893a2313bbc4fa2845b26ede97e1984ce`。隔离复跑使用 Phase 4 MVP Notebook 和扫参脚本、Phase 5 模型脚本、Phase 6 实验入口及上一轮距离间隔扫描的两份 CSV。

[运行脚本](phase6/ofdm_isac_clutter_range_drift.py) · [逐漂移配对检出](phase6/isac_clutter_range_drift_metrics.csv) · [固定及移动窗口虚警](phase6/isac_clutter_range_drift_false_alarms.csv) · [漂移对照图](phase6/isac_clutter_range_drift_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_clutter_range_drift.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 在线背景图更新与低速目标吸收检查

**问题和设置。** 在同一批帧内对比原 CA-CFAR、去均值、固定背景功率归一化和在线背景图配准。复用上一轮 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP 的共享帧，以及 −34 dB 感知参考 SNR、−6 dB 弱主回波功率差、固定三条杂波的 +3 dB 功率参考和 512 帧空场背景图。初始邻格和共格场景的主目标仍固定在 85.390 m 或 87.830 m，速度 1.004 或 2.008 m/s，弱目标和副径全部保持原样。三条杂波以整体刚性偏移在第一帧进入新位置，此后在每个试验序列中保持该位置。测试的距离漂移为正负 0.375、0.50、0.75 格，展宽为 0.75、0.85、1.00 Doppler 格，另保留 0.85 Doppler 格下的零漂移对照。每个条件使用上一轮 120 个配对样本的原顺序，当前序列内的目标回波持续存在，未额外引入跨帧轨迹。主结果分别使用第 1–24 帧和第 65–120 帧，期间仍更新；零漂移归档对照另统计第 25–64 帧。不同方法在同一窗口使用相同杂波相位、噪声和波形。

**因果配准。** 从空场图零 Doppler 列的三个最强距离行中选最远一行为参考，本模型为第 43 格。取该行及左右两行的接收功率，减掉归一化噪声底。跟踪剖面实行指数更新 $E_t=(1-\alpha)E_{t-1}+\alpha(P_t/\sigma_n^2-1)$，$\alpha=1/8$，初始剖面来自空场图。用能量归一化的有限长 Dirichlet 功率剖面在 −1 到 +1 格间以 0.025 格搜索，只用 $E_{t-1}$ 估计第 $t$ 帧的漂移 $\widehat d_t$，第 1 帧直接使用原图。设初始归一化背景为 $B_0[r,b]$，从每条标定杂波行提取高出噪声的 $c_i[b]=\max(B_0[r_i,b]-1,0)$，保留剩余背景 $R[r,b]$。更新后的背景为

$$
B_t[r,b]=R[r,b]+\sum_i c_i[b]\,|D_N(r-r_i-\widehat d_t)|^2 .
$$

配准只作用于零 Doppler 及两侧各五格，外部仍为原背景。当前帧用 $P_t/B_t$ 送入原 CA-CFAR 和原两候选选峰。算法只学习共同位移，不用当前帧的每格功率替换标定功率，也不接收目标真值、真实漂移或未来帧。目标移除取评分用的同帧同背景图，两方案外的背景更新对照单独用于诊断目标吸收。

**确认检出。** 沿用同帧移除低速目标后真值区关联消失的判据。下表为 0.85 Doppler 格展宽的代表点，每项为第 65–120 帧中的确认检出数，顺序为原 CA-CFAR / 去均值 / 固定图 / 在线图。

| 主目标起始位置和速度 | −0.75 格 | −0.50 格 | +0.50 格 | +0.75 格 |
| --- | ---: | ---: | ---: | ---: |
| 邻格，1.004 m/s | 1 / 21 / 1 / 0 | 15 / 34 / 10 / 0 | 28 / 35 / 34 / 20 | 14 / 21 / 14 / 34 |
| 邻格，2.008 m/s | 2 / 23 / 2 / 0 | 18 / 42 / 19 / 13 | 51 / 48 / 55 / 52 | 49 / 53 / 48 / 55 |
| 共格，1.004 m/s | 29 / 24 / 0 / 7 | 46 / 29 / 0 / 0 | 16 / 39 / 0 / 0 | 17 / 24 / 0 / 4 |
| 共格，2.008 m/s | 46 / 53 / 0 / 23 | 41 / 49 / 0 / 0 | 19 / 37 / 0 / 0 | 40 / 35 / 0 / 27 |

在线更新的检出收益依赖漂移方向和幅度。对初始邻格目标，+0.75 格时两种速度在三档展宽均同时超过固定图和两个原方案。1.004 m/s 的确认检出由固定图的 9–19/56 提升到 33–34/56，2.008 m/s 由 48–51/56 提升到 55/56。−0.75 格时，三档展宽、两种速度的邻格目标更新后均为 0/56。+0.375 和 +0.50 格处也未提高相对固定图的检出。全 36 个非零漂移邻格条件中，后期有 6 个优于固定图，11 个优于两个原方案中的较好者。初始共格在 36 个条件中有 13 个优于固定图，全部仍低于同条件两个原方案中的较好者。这里的计数按条件描述，共用试验样本且在线状态连续更新，不能当作独立重复。

**局部虚警。** 在随三条杂波移动的三行宽窗口、零 Doppler 两侧各五格内检查无目标序列。18 个展宽和非零漂移组合的后期，在线图均为 0/5,040，固定图为 3–70/5,040。到 ±0.75 格时，固定图为 63–70/5,040，原 CA-CFAR 为 58–63/5,040，去均值为 68–76/5,040。前 24 帧的在线图出现 0–2/2,160 个局部虚警，所有条件的局部计数都低于同条件的三个对照。0 是本次样本中的计数。后期正负漂移均出现低虚警，但不保证低速检出同时恢复。

**目标吸收诊断。** 对每个条件额外独立跟踪一条同杂波、同噪声却移除了低速主目标的序列。比较有目标更新和移除目标更新产生的两张权重图，计算目标单独回波在真值关联区内的加权功率比。以有目标导致额外压低超过 1 dB 为诊断门槛。18 个漂移组合、两种速度、两个目标位置的早期和后期，共 5,760 个评估帧中，额外衰减最大为 0.603 dB，后期最大为 0.484 dB，没有超过 1 dB 的样本。用移除目标后的更新图与固定图对照，−0.75 格的邻格目标即使完全不参与背景更新，也会被新对齐的杂波图额外压低约 10.6–11.9 dB。这解释了为何检出明显下降，同时未观察到超过门槛的目标吸收。在 +0.75 格的初始共格条件，旧目标格因杂波移开而获得约 7.3–7.6 dB 的释放，仍未完全恢复检出。

**验证和复现。** 首帧使用原图，检查从参考剖面跳变到 +0.75 格的合成例子，首个观测只影响后续地图，稳态正确到达预设格。各分数格功率核的列和与原图零位移重建按 $10^{-12}$ 容限核对。零漂移时三个原方案的 24 个检出计数、18 个虚警计数和对应分母均复现上一轮归档。独立审计 624 行检出和 936 行虚警的确认、配对和分母关系。隔离复跑 0.85 Doppler 格下的零漂移、±0.50 和 ±0.75 格，176 行检出和 264 行虚警与全量逐字段一致。全仓 20 项测试通过。结论适用于可追踪的远距离杂波参考、三条杂波的共同漂移和场景内持续存在的两种低速目标。参考行遭目标污染、路径各自漂移及更长目标驻留仍待验证。

PCG64 根种子为 `20261219`，子流 24、28、61、62、63 分别对应共享帧、感知噪声、测试杂波相位、标定噪声和标定杂波相位。本轮没有新增随机子流。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`。新脚本 SHA-256 为 `4de2465477330cd5b6e6cf276d5d561e0c2386fc92ed46970f4f091a5ec972ce`。隔离使用 Phase 4 MVP Notebook 和扫参脚本、Phase 5 模型脚本、Phase 6 前序入口和上一轮漂移的两份 CSV。

[运行脚本](phase6/ofdm_isac_online_background.py) · [分窗口检测和吸收诊断](phase6/isac_online_background_metrics.csv) · [局部和全局虚警](phase6/isac_online_background_false_alarms.csv) · [对照图](phase6/isac_online_background_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_online_background.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 三条杂波独立漂移与单参考配准

**固定条件。** 复用 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP 的共享帧，沿用 −34 dB 感知参考 SNR 和 −6 dB 弱主回波差。1.004 和 2.008 m/s 主目标分别固定在最强杂波标定格 36 的邻格 35 或共格 36，弱目标和副径沿用上一轮。三条杂波的标定距离行 36、39、43 和功率份额 60%、30%、10% 固定。复用 512 帧空场标定图、每条件原 120 帧的杂波相位及噪声顺序、四个接收机、目标移除确认判据和 1 dB 目标吸收诊断门槛。结果分别统计第 1–24 帧和第 65–120 帧，未统计区间仍在线更新。

**独立延迟设置。** 设三条路径各自的位移为 $d_q$，把前式的共同位移改为 $C[r,b]=\sum_q p_q[b]D_N(r-i_q-d_q)$。每条路径在各帧内保持该距离偏移，使用同一复散射系数和 Doppler 线谱。不同位移会使分数延迟后的路径不再严格正交，因此求和后乘一项对三条路径共同的尺度，令逐帧总杂波功率与同一帧的原 +3 dB 参考一致，同时保留各路径独立功率的比值。本轮该校正幅度为 −0.206 至 +0.782 dB。用固定配准算法处理所有场景，仍从第 43 行附近估计单一位移并平移整张杂波图。

在 0.75、0.85、1.00 Doppler 格三个展宽下，固定 $d_{39}=+0.50$、$d_{43}=+0.75$，令最强路径 $d_{36}$ 依次为 +0.75、+0.625、+0.50、+0.375、−0.375、−0.75，产生最强路径与参考的绝对位移差 0、0.125、0.25、0.375、1.125、1.50 距离格。各单路径漂移幅度均在 0.375–0.75 格内，方向以朝远端为正。再在 0.85 Doppler 格加入七组对照 $(d_{36},d_{39},d_{43})$，包括中间路径反向 $(+.75,-.75,+.75)$、参考反向且与最强路径匹配或不匹配 $(-.75,-.5,-.75)$ 和 $(+.75,-.5,-.75)$、整体 $pm0.75$ 格以及两条较强路径均与参考反向的 $(-.75,-.5,+.75)$ 和 $(+.75,+.5,-.75)$。共 25 组展宽与漂移组合。这是可控路径错位测试，未假设各路径漂移的随机分布。检出优势定义为高于原 CA-CFAR、去均值和固定归一化中的最高确认检出，局部虚警优势定义为低于三者中的最低计数。

| 最强路径与参考漂移差（距离格） | 1.004 m/s 邻格在线 / 最佳基线 | 2.008 m/s 邻格在线 / 最佳基线 | 在线局部虚警 |
| ---: | ---: | ---: | ---: |
| 0 | 36–37 / 18–19 | 55 / 52 | 0/5,040 |
| 0.125 | 34–35 / 27–28 | 54–55 / 52–53 | 0/5,040 |
| 0.25 | 35 / 35–37 | 54 / 55–56 | 0/5,040 |
| 0.375 | 34 / 39–41 | 54–55 / 56 | 3/5,040 |
| 1.125 | 28–32 / 31 | 46–48 / 38–43 | 3/5,040 |
| 1.50 | 2–3 / 23 | 5–8 / 22–25 | 57–58/5,040 |

表中为主扫描后期窗口的三档展宽范围，确认检出的每档分母为 56 帧。绝对位移差以每个距离格 2.439717 m 换算。

- **检出优势先失去。** 初始邻格的两种低速在 0.125 格差（0.305 m）均严格领先，到 0.25 格差（0.610 m）均不再领先。1.004 m/s 在 0.75 和 0.85 展宽下持平，在 1.00 展宽下落后，2.008 m/s 在三档均落后。到 1.125 格的异向组合，2.008 m/s 邻格重新领先，说明在线检出还取决于最强杂波移向哪里及它与固定目标的实际间距。0.85 展宽下，参考和最强路径同为负向 0.75 格时两个邻格速度均为 0/56。参考负向而最强路径正向，同样为 0/56，固定图仍有 17 和 51/56。这时背景图被参考带到邻格目标位置，移除目标后独立更新的背景图也会让该目标额外衰减约 11.3–12.5 dB。共格场景并非一直漏检，在主扫描 1.125 格差处，1.004 m/s 在线为 45–51/56、最佳基线为 27–28/56。
- **局部虚警优势较晚消失。** 统计每条杂波移后最近行及上下邻行的并集，在零 Doppler 两侧各五个非零格计数。重叠行只统计一次，主扫描后期每档为 5,040 个 CUT。主扫描从 0.375 格差开始出现 3/5,040，在 1.00 Doppler 格展宽与固定图持平，在其余两档仍领先。1.125 格差处仍为 3/5,040，低于固定图的 5/5,040。到 1.50 格差时，三档均为 57–58/5,040（1.13%–1.15%），与原 CA-CFAR 持平。前 24 帧的 25 组均低于三个对照，后期 21 组严格领先、4 组持平。两条较强路径同时反向的两个补充条件，仍分别为 58/5,040 和 42/4,480，低于同条件的最佳基线 62/5,040 和 66/4,480。局部虚警的比较是按同窗口的观测计数，未把绝对错位当作单调边界。
- **低速目标吸收。** 沿用同噪声、同杂波但移除低速主目标的独立更新，并比较两张背景图对孤立主目标在真值区内的功率权重。23 个非共同漂移组合、两个速度、两种位置和两个窗口共 7,360 个评估帧。前期额外衰减最大 0.514 dB，后期最大 0.612 dB，未出现超过 1 dB 的样本。此次明显漏检可与目标不参与更新时的权重衰减同时发生，单参考向错误位置搬移背景图足以造成低速漏检。

**验证与复现。** 用独立傅里叶移位逐路径复核一列非零 Doppler 复谱，绝对容限 $10^{-10}$、相对容限 $10^{-12}$，逐帧杂波总功率的绝对和相对容限为 $10^{-9}$ 和 $10^{-12}$。另用 Dirichlet 核核对三个单径的独立分数格落点与功率。0.85 Doppler 格的两个整体漂移对照逐项复现上一轮四种方法的原始、确认、目标移除关联及虚警分母与计数，同时复核在线吸收量。全仓 20 项测试通过，独立审计 800 行检出、1,200 行虚警。隔离复跑六个条件，192 行检出和 288 行虚警与交付结果逐字段一致。主扫描和两组后加的双路径反向对照分批运行，按完整脚本的固定次序合并表格并重绘；两个批次的每条件状态均从同一空场图重新初始化。

PCG64 根种子为 `20261219`，沿用子流 24、28、61、62、63 对应共享帧、感知噪声、测试杂波相位、标定噪声及标定杂波相位，独立位移向量为预设值。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`。本轮脚本 SHA-256 为 `29a6b56d67959f55e101f793839cca614d8df32727b734423d863e47512beff6`。隔离复跑复制 Phase 4 MVP Notebook、扫参脚本、Phase 5 模型脚本、Phase 6 实验入口及上一轮在线配准的两份 CSV。

[运行脚本](phase6/ofdm_isac_independent_clutter_drift.py) · [配对检出与吸收](phase6/isac_independent_clutter_drift_metrics.csv) · [局部和全区虚警](phase6/isac_independent_clutter_drift_false_alarms.csv) · [对照图](phase6/isac_independent_clutter_drift_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_independent_clutter_drift.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 分路径在线配准与低速目标误吸收

**固定条件。** 完整复用上一轮 25 组独立漂移及整体漂移对照、三个 Doppler 展宽点（0.75、0.85、1.00 格）和每组原顺序的 120 帧。仍用同一 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP 的共享帧，感知参考 SNR 为 −34 dB。主目标速度为 1.004 或 2.008 m/s，固定在原邻格 35 或共格 36，弱目标和副径不变，弱主功率差为 −6 dB。三条杂波初始为 36、39、43 格，保持独立漂移向量及逐帧 +3 dB 总杂波功率约束。五种方案分别为原 CA-CFAR、去均值、固定背景归一化、单参考在线配准及分路径在线配准。四条基线使用同一数据和分窗的原存档，单参考另对每个条件重算目标检出和虚警计数。各方案复用原 CFAR 门限、两候选规则、目标移除确认判据和移动窗口局部虚警口径。第 1–24 帧为前期，第 65–120 帧为后期，间隔内继续更新。

**分路径在线拟合。** 从原 512 帧空场图的零 Doppler 列保留原有三个最强距离行作为标定锚点。对涵盖三个锚点及边缘各两行的距离区，分别对 $b=-1,+1$ 两列功率除以噪声方差、减去噪声底，并用 $\alpha=1/8$ 逐帧指数平滑。取两列历史平滑剖面的逐行较小值作为拟合剖面 $y$，以降低单侧低速回波对拟合的影响。由原空场图确定三个路径的相对幅度 $a_q$，令

$$
T_{\boldsymbol d}[r]=\sum_q a_q|D_N(r-r_q-d_q)|^2 .
$$

每帧沿三个路径的候选位移分别做两轮坐标搜索，以正相关投影 $\langle y,T_{\boldsymbol d}\rangle/\|T_{\boldsymbol d}\|_2$ 选取位移，范围为 −1 到 +1 距离格、步长 0.025 格。该目标允许观测总幅度变化，并考虑三个分数延迟功率响应重叠。检测帧只使用前序功率剖面拟合出的位移，然后将三条路径各自的整段标定杂波谱分别平移。与单参考一样，更新只作用在零 Doppler 及左右各五格，余下背景不随位移更新。算法只由观测估计位移，不使用真实路径漂移或目标位置。

**检出和局部虚警。** 下表为 0.85 Doppler 格展宽下的后期窗口。检出列依次为原 CA-CFAR / 去均值 / 固定图 / 单参考 / 分路径，每项分母均为 56 帧。

| 漂移组合 | 1.004 m/s 初始邻格 | 2.008 m/s 初始邻格 | 移动窗口虚警，单参考 → 分路径 |
| --- | ---: | ---: | ---: |
| 最强路径与参考差 0.25 格 | 28 / 34 / 35 / 35 / 21 | 50 / 48 / 55 / 54 / 52 | 0 → 0 / 5,040 |
| 差 0.375 格 | 23 / 33 / 40 / 34 / 14 | 46 / 37 / 56 / 55 / 52 | 3 → 0 / 5,040 |
| 差 1.125 格 | 26 / 31 / 26 / 29 / 0 | 35 / 38 / 39 / 47 / 22 | 3 → 0 / 5,040 |
| 差 1.50 格，最强杂波朝目标移动 | 1 / 23 / 1 / 3 / 0 | 4 / 22 / 3 / 6 / 0 | 58 → 0 / 5,040 |
| 两条较强路径移远，参考反向，最大差 1.50 格 | 17 / 19 / 15 / 0 / 41 | 50 / 52 / 50 / 0 / 56 | 42 → 0 / 4,480 |

- **低速检出未普遍恢复。** 在 23 个非共同漂移组合、每种起始位置的 46 个速度与场景条件中，后期初始邻格有 11 个、初始共格有 11 个比分别对应的单参考检出高。相对四个对照中的最高值，严格领先的分别为 11 和 6 个。主扫描的 0.25、0.375 和 1.125 格差处，两种邻格速度在全部三档展宽均低于单参考。最大差 1.50 格时，若最强杂波实际移到目标附近，分路径将背景压制移到实际杂波附近，邻格仍可能全部漏检。若最强杂波移远而参考反向，分路径能撤掉单参考误搬到目标格的压制。对应两个反向参考场景，1.004 和 2.008 m/s 邻格的后期检出均从单参考的 0/56 恢复到 41/56 和 56/56。
- **局部虚警恢复。** 在随实际杂波移动的近期局部窗口，分路径后期全部 25 个组合的本次计数为零。23 个非共同漂移组合中有 13 个严格低于所有四个基线，10 个与最低者持平。主扫描的 1.50 格差三档中，单参考为 57–58/5,040，分路径均为 0/5,040。重叠窗口按 CUT 并集计数，例如参考反向而两条较强路径移远时，分母为 4,480。前 24 帧在非共同漂移组合为 1–3 次局部虚警，不能据后期零计数推断真实虚警概率为零。
- **复查目标误吸收。** 对每个场景用同杂波、同噪声的主目标移除序列独立更新，再比较两张图在主目标真值区的加权功率。23 个非共同漂移组合的后期，额外衰减超过 1 dB 的有 1,132/5,152 个评估帧，邻格为 224/2,576，共格为 908/2,576；最大为 6.354 dB。单参考在同一批条件的后期未超过 1 dB。0.85 展宽、0.375 格差、1.004 m/s 邻格时，最强路径真实漂移为 +0.375 格，有目标时后期平均估计为 +0.060 格，移除目标后为 +0.350 格，最大额外衰减 5.288 dB，确认检出从单参考的 34/56 降到 14/56。低速目标的泄漏同时进入两侧 Doppler 拟合列时，取较小值仍可能让估计被目标拉偏。

**验证和复现。** 合成三路径分别在 −0.75、+0.50、+0.75 格的例子中，稳态误差容限为 0.025 格。更改第 31 帧及之后的观测，第 31 帧及之前的图逐项一致。距离核功率和、零漂移背景图重建，以及真值区局部计算与完整背景图的权重一致性按 $10^{-12}$ 绝对容限核对。全量逐条件重算的单参考检出、候选与虚警计数复现存档，独立核对了 1,000 行检出和 1,500 行虚警的分母、确认与配对关系。隔离复跑 0.85 Doppler 格的五个条件，200 行检出和 300 行虚警逐字段一致。全仓 20 项测试通过。结果适用于预设三路径、有限漂移及当前标定和接收模型。

PCG64 根种子为 `20261219`，子流 24、28、61、62、63 用于共享帧、感知噪声、测试杂波相位、标定噪声和标定杂波相位，未加入新随机子流。运行环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`。本轮脚本 SHA-256 为 `c57d36ad499bedc3702ab2575d2d3bc3a2566a58362d10f948039c9b7b3afee9`。隔离复跑使用 Phase 4 MVP Notebook 和扫参脚本、Phase 5 模型脚本、Phase 6 前序入口及独立漂移的两份 CSV。

[运行脚本](phase6/ofdm_isac_per_path_registration.py) · [配对检出及吸收](phase6/isac_per_path_registration_metrics.csv) · [虚警](phase6/isac_per_path_registration_false_alarms.csv) · [对照图](phase6/isac_per_path_registration_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_per_path_registration.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 分路径配准的历史目标保护

**固定条件。** 复用上轮 25 组展宽与漂移组合、0.75、0.85、1.00 Doppler 格展宽及每组原顺序的 120 帧。23 组独立漂移的最大路径间错位在 0.25–1.50 距离格，另两组为共同漂移对照。保持 28 GHz、512 个满载 Gray QPSK 子载波、120 kHz 间隔、256 符号、128 点 CP、−34 dB 感知参考 SNR、−6 dB 弱主功率差和逐帧 +3 dB 杂波功率。速度 1.004 或 2.008 m/s 的主目标仍固定在原邻格 35 或共格 36，三条杂波标定行仍为 36、39、43。沿用 512 帧空场标定、共享噪声、杂波相位和六种方案的同一检测规则。原 CA-CFAR、去均值、固定图、单参考和未保护的分路径使用逐场景配对存档，未保护分路径另全量重算。第 1–24 帧、第 65–120 帧分别作为前期和后期，未统计区间仍继续更新。

**保护规则。** 对分路径拟合所用的正负一格 Doppler 单元，令 $x=z/\sigma_n$。每帧只读取该单元之前最多 48 帧的复数观测，至少读满 16 帧才启用保护。用历史复均值 $\widehat\mu$ 和历史样本方差 $s^2$ 判断是否存在可持续积累的分量。历史样本数为 $L$ 时，若 $L|\widehat\mu|^2>4s^2$，本帧只在背景拟合输入中改用 $x-\widehat\mu$。否则拟合输入仍为 $x$。保护门限预先确定，未用测试结果调参。门内的相干估计和门外的原值均送到原分路径配准器，指数更新 $\alpha=1/8$、位移网格和 CA-CFAR 保持不变。当前帧的检测使用未扣除相干分量的原始回波和前序帧更新的背景图。保护规则只读历史观测，不读取目标真值或真实漂移。

**评分。** 确认检出沿用同帧同背景图的目标移除对照。误吸收另外使用一条同噪声、同杂波而无主目标的独立更新序列，比较有目标与无主目标更新所得权重在孤立主目标真值区内的加权功率。额外衰减超过 1 dB 即记为一次误吸收事件。无目标虚警仍在随实际杂波移动的三行宽窗口及两侧各五个非零 Doppler 格内核算，重叠区只计一次。

| 0.85 Doppler 格展宽，后期代表点 | 原 CA-CFAR | 去均值 | 固定图 | 单参考 | 未保护分路径 | 历史保护 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.25 格错位，1.004 m/s 共格 | 17 | 37 | 0 | 25 | 0 | 0 |
| 0.375 格错位，1.004 m/s 邻格 | 23 | 33 | 40 | 34 | 14 | 21 |
| 1.125 格错位，1.004 m/s 邻格 | 26 | 31 | 26 | 29 | 0 | 3 |
| 1.50 格错位，1.004 m/s 共格，最强路径移近 | 33 | 21 | 0 | 4 | 1 | 18 |
| 1.50 格错位，1.004 m/s 共格，中间路径反向 | 16 | 21 | 0 | 12 | 1 | 20 |
| 1.50 格错位，2.008 m/s 邻格，两条较强路径移远 | 50 | 52 | 50 | 0 | 56 | 56 |

每项确认检出分母为 56 帧。错位口径为同条件路径间最大位移差，主扫描代表点也等于最强路径与参考的位移差。后期以未保护时至少有一帧误吸收超过 1 dB 为准，共 40 个受影响的速度与位置条件，历史保护在其中 33 个提高检出、6 个持平、1 个下降。同一批条件的确认检出合计从 621 增至 886（各 2,240 个评估帧），为描述性计数。对全部 23 组独立漂移，邻格的 46 个条件中有 17 个提高、29 个持平。共格的 46 个条件中有 24 个提高、21 个持平、1 个下降。与其余五方案都比较，后期严格领先的分别为 6 个邻格条件和 5 个共格条件。表中的 0.25 格错位共格条件在误吸收降低后仍为零检出，0.375 格错位的邻格虽恢复 7 帧，仍低于单参考和固定图。前期两种位置几乎无检出变化，共格有两组少检出，保护需要积累历史后才生效。

**误吸收和虚警。** 23 个独立漂移组合的后期，超过 1 dB 的误吸收从 1,132/5,152 降到 9/5,152，最大额外衰减从 6.354 dB 降到 1.157 dB。邻格从 224/2,576 降到 0/2,576，共格由 908/2,576 降到 9/2,576。前期对应计数由 139/2,208 降到 92/2,208。0.85 展宽、0.375 格错位、1.004 m/s 邻格案例中，保护令最强路径后期平均估计从 0.060 格恢复到 0.351 格（真值 0.375 格），最大误吸收由 5.288 dB 降至 0.126 dB。中间路径反向的 1.004 m/s 共格案例中，最大误吸收由 6.354 dB 降至 1.035 dB，超过门槛的帧由 56 降至 1。

25 组的后期移动窗口均观测到零局部虚警，与未保护分路径一致。主扫描 1.50 格错位时，单参考仍为 57–58/5,040，两种分路径均为 0/5,040。前期移动窗口为 1–3 次，23 个独立漂移条件的计数均与未保护分路径相同。零计数只描述此次样本。保护利用了当前仿真中目标在同一距离–Doppler 单元内的跨帧相干性，未来若目标相位在这些单元内快速变化，或杂波在非零 Doppler 上也保持相干，需验证该规则的适用性。

**验证与复现。** 用交替相位的背景和单元内注入的固定复数回波验证保护门及拟合残差，绝对容限 $10^{-12}$。改变第 31 帧及其后观测，前 31 帧的配准保持逐值一致。未保护分路径的原始、移除后关联、确认检出及虚警计数在全部 25 组中复现存档。独立核对 1,200 行检测和 1,800 行虚警的配对关系与分母。隔离复跑 0.85 Doppler 格下五个条件，240 行检测和 360 行虚警逐字段一致。全仓 20 项测试通过。

PCG64 根种子为 `20261219`，沿用子流 24、28、61、62、63 对应共享帧、感知噪声、测试杂波相位、标定噪声和标定杂波相位，无新增随机子流。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`。新脚本 SHA-256 为 `31ba7b29e1a8e5e7bbf37c23242420381e05d5851c9c75b2293a83dbc2c99334`。隔离复跑使用 Phase 4 MVP Notebook 和扫参脚本、Phase 5 模型脚本、Phase 6 前序入口及上轮分路径配准的两份 CSV。

[运行脚本](phase6/ofdm_isac_history_target_guard.py) · [配对检出和误吸收](phase6/isac_history_target_guard_metrics.csv) · [虚警](phase6/isac_history_target_guard_false_alarms.csv) · [对照图](phase6/isac_history_target_guard_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_history_target_guard.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 低速目标的跨帧相位复测

**复测范围。** 沿用上一轮的共享 OFDM 帧、配对噪声、+3 dB 逐帧杂波总功率、512 帧空场标定和 23 组独立漂移场景。展宽为 0.75、0.85、1.00 Doppler 格，三条路径间最大相对错位覆盖 0.25–1.50 距离格，主目标仍为 1.004 或 2.008 m/s，初始位置为邻格或共格。主扫描复测上一轮后期至少有一帧误吸收超过 1 dB 的全部 40 个条件（9 个邻格、31 个共格），另加 0.85 格展宽、最强路径与参考位移相同的两个原先无误吸收邻格条件。连续帧诊断另取 0.85 格展宽下的 0.375 格错位、1.50 格错位和中间路径反向三组漂移，扫描两种速度和两种位置，共 12 个条件。沿用原 CA-CFAR、去均值、固定图、单参考、未保护分路径、历史保护六种方法，不调整保护阈值、配准或 CFAR。每组播放 120 帧，在第 1–24 帧和第 65–120 帧分别评分。

**相位模型。** 第 $t$ 帧起点在 $tT_f$。令 $Z_p$ 为低速主目标第 $p$ 条路径的首帧复距离–Doppler 图，令 $v_p$ 为原模型中的该径有符号径向速度，则第 $t$ 帧的孤立低速目标为 $\sum_p Z_p\exp(j2\pi(2v_p/\lambda)tT_f)$，其中直达径与副径的速度符号相反，$\lambda$ 为 28 GHz 载频的波长，$T_f$ 的单位为秒。保留每径幅度及原有帧内距离走动、差分 Doppler 和 ICI。帧间冻结距离包络，保持邻格与共格对照，另一弱快目标仍按原帧重放。主扫描采用 $T_f=3.1$ ms，含约 0.433 ms 帧间空隙，两种速度的直达径每帧折回相位增量分别为 −150.75° 和 +58.50°。连续帧间隔则为 2.6667 ms，相应增量为 180° 和 0°（后一速度每帧转整圈）。未逐帧重缩放目标，物理相位变化导致的双径合成目标功率变化相对首帧最大为 0.0025 dB。

**配对评分。** 同一帧和同一背景图上的原始检测与移除低速主目标后的检测配对，用于确认检出。对误吸收，另以同噪声、同杂波、同弱目标但移除低速主目标的序列独立更新背景图，再比较两张图的权重对该帧孤立主目标在真值门内的加权功率，额外衰减超过 1 dB 记一次。虚警在独立无目标序列中统计，局部口径沿用按实际杂波位置移动的三行窗口及两侧各五个非零 Doppler 格。

| 相位与位置，后期原受影响条件 | 原 CA-CFAR | 去均值 | 固定图 | 单参考 | 未保护分路径 | 历史保护 | 两种分路径误吸收帧 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 固定相位，全部（2,240 帧） | 1,222 | 1,328 | 315 | 984 | 621 | 886 | 1,132 → 9 |
| 3.1 ms，全部（2,240 帧） | 1,490 | 1,416 | 398 | 1,179 | 677 | 677 | 1,012 → 1,009 |
| 3.1 ms，邻格（504 帧） | 364 | 351 | 398 | 431 | 131 | 131 | 161 → 161 |
| 3.1 ms，共格（1,736 帧） | 1,126 | 1,065 | 0 | 748 | 546 | 546 | 851 → 848 |

表中各方法列为确认检出帧计数。3.1 ms 下，两种分路径在 40 个条件的前期和后期逐帧确认检出完全一致。后期全部 40 个条件仍出现过误吸收，两法的最大衰减均为 5.272 dB。两种分路径后期确认检出均为 30.22%，相对单参考在 11 个条件领先、2 个持平、27 个落后，领先的 11 个均为 2.008 m/s 共格目标。两个无误吸收邻格对照在 3.1 ms 下仍无误吸收，确认检出分别为 44/56 和 56/56，两法相同。

| 0.85 格展宽代表点，后期各 56 帧 | 帧间时序 | 原 CA-CFAR | 去均值 | 固定图 | 单参考 | 未保护分路径 | 历史保护 | 两种分路径误吸收帧 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.25 格错位，1.004 m/s 共格，最强路径与中路同移 | 3.1 ms | 28 | 37 | 0 | 38 | 0 | 0 | 6 → 6 |
| 0.375 格错位，1.004 m/s 邻格 | 3.1 ms | 36 | 38 | 54 | 50 | 25 | 25 | 15 → 15 |
| 1.50 格错位，1.004 m/s 共格，最强路径移近 | 3.1 ms | 25 | 24 | 0 | 4 | 3 | 3 | 53 → 53 |
| 1.50 格错位，2.008 m/s 共格，最强路径移近 | 3.1 ms | 47 | 53 | 0 | 26 | 42 | 42 | 23 → 23 |
| 同上，2.008 m/s 共格 | 连续帧 | 47 | 53 | 0 | 21 | 44 | 47 | 23 → 0 |

**时间间隔与保护机制。** 保护门使用未作相位补偿的历史复均值。对单径理想相位序列，48 帧平均的幅度保留比例为 $\left|\sum_{t=0}^{47}\exp(jt\Delta\phi)\right|/48$，3.1 ms 下两种速度分别只有约 0.0067 和 0.0251。40 个条件的后期保护触发由固定相位的 7,837 个单元帧降至 894。连续帧下交替翻转的 1.004 m/s 组，后期检出均为 78/336，误吸收仅由 116 降至 115。2.008 m/s 混叠为帧间零相位增量，误吸收由 25 降至 0，确认检出由 203 增至 205，两个速度的差异与相位积累机制一致。

**局部虚警。** 23 组无目标独立漂移场景后期，原 CA-CFAR、去均值、固定图、单参考在同一 113,680 个局部检测单元中分别有 1,220、1,432、1,090、360 次虚警。两种分路径每组均为零，前期均为 44/48,720，每组 1–3 次。主扫描 1.50 格错位的各展宽下，单参考为 57–58/5,040，两种分路径均为 0/5,040。零计数是本次有限样本的观测。无目标序列没有目标相位项，因此局部虚警是配准方案的独立对照。

**验证与复现。** 首帧的两径合成与原目标图以绝对容限 $10^{-10}$、相对容限 $10^{-12}$ 一致，逐帧相位比和两径共轭关系以绝对容限 $10^{-12}$ 校验。连续帧 2.008 m/s 的 6 个条件在 72 行逐方法、逐窗口计数中复现旧存档的原始检出和确认检出。23 组两种分路径的虚警逐统计区域复现存档，其余四种方法沿用对应存档。核对了 1,236 行检测、1,656 行虚警的配对关系和分母。隔离复跑 0.85 格展宽的 0.375 和 1.50 格错位，228 行检测及 144 行虚警逐字段一致。全仓 20 项测试通过。

PCG64 根种子为 20261219，沿用共享帧、感知噪声、杂波相位、标定噪声和标定杂波相位的子流 24、28、61、62、63，无新增随机性。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，运行脚本 SHA-256 为 `15b6c2381bd8f4417e29b7e92927f0862ad15c6683fdc041809d229c43cf2159`。复跑依赖原 Phase 4 MVP、Phase 5 模型、Phase 6 前序入口和历史保护的两份 CSV。隔离复跑仅将脚本的展宽设为 0.85、漂移扫描限于 `gap_0375` 和 `gap_1500` 并清空额外诊断漂移，仍包含这两组的连续帧对照。

[运行脚本](phase6/ofdm_isac_interframe_phase.py) · [配对检出和误吸收](phase6/isac_interframe_phase_metrics.csv) · [虚警](phase6/isac_interframe_phase_false_alarms.csv) · [对照图](phase6/isac_interframe_phase_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_interframe_phase.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 历史目标保护的跨帧相位斜率补偿

**设计与对照。** 固定 3.1 ms 帧起点间隔，回放上一轮的 120 帧共享 OFDM 帧、配对噪声和 +3 dB 逐帧杂波总功率，保持 512 帧空场标定、28 GHz 载频、512 子载波、120 kHz 间隔、256 符号、128 点 CP、−34 dB 感知参考 SNR 和 −6 dB 弱主功率差。沿用 0.75、0.85、1.00 Doppler 格展宽，23 组独立漂移，路径间最大错位为 0.25–1.50 距离格。主任务是复测上轮 40 个受误吸收的条件（9 个邻格、31 个共格，1.004 或 2.008 m/s），另带两个原先无误吸收的邻格对照。低速主目标的直达径和副径仍按各自的有符号速度推进跨帧相位，帧间距离包络固定，另一弱快目标沿用原帧重放。本轮仅加入相位斜率补偿，比较原 CA-CFAR、去均值、固定图、单参考、未保护分路径和原历史保护。前期取第 1–24 帧，后期取第 65–120 帧，全程继续更新。

**因果相位补偿。** 对每个参与分路径拟合的正负一格 Doppler 单元，用上一轮相同的 16–48 帧历史窗。令 $x[n]=z[n]/\sigma_n$，以窗首为 $n=0$，取 $L$ 帧历史，在 256 点 FFT 的全帧间频率范围内找最大投影 $|\widehat A(f)|$，其中 $\widehat A(f)=L^{-1}\sum_{n=0}^{L-1}x[n]\exp(-j2\pi fn)$，$\widehat f$ 的单位为周/帧。当前帧的预测为 $\widehat A(\widehat f)\exp(j2\pi\widehat f L)$。令 $s^2$ 为去掉该投影后的历史残差样本方差，若 $L|\widehat A|^2>g(L)s^2$ 才从当前帧的配准输入扣除预测值，分路径配准的指数更新和 CFAR 阈值沿用原设定。每单元只拟合一个相干分量，算法所用输入为复观测及噪声方差，速度、位置、路径漂移真值只用于场景生成及离线评分。

**搜索门限。** 假设单元内历史为独立同分布圆对称复高斯噪声，固定一个频点的统计量 $L|\widehat A|^2/s^2$ 超过 $g$ 的概率为 $(1+g/(L-1))^{-(L-1)}$。用 256 个频点的并集界，将单个单元窗在该噪声模型下的超过门限概率限制在 $\exp(-4)$。因此 $g(L)=(L-1)[\exp((4+\ln 256)/(L-1))-1]$，在运行前固定。杂波可能偏离该零假设，实际局部虚警另在无目标序列中实测。

**评分。** 对检出比较保留的原始当前帧和移除低速目标的同帧同背景图，只有前者在真值门内关联成功才记确认检出。误吸收额外用同噪声、同杂波、同弱目标但移除低速主目标的序列独立更新，再用两条序列所得权重评估该帧孤立目标在真值门内的加权功率。额外衰减超过 1 dB 记一次。局部虚警在独立无目标序列、按实际路径漂移后的三行窗口与两侧各五个非零 Doppler 格中统计。

| 后期确认检出，按目标位置汇总 | 原 CA-CFAR | 去均值 | 固定图 | 单参考 | 未保护分路径 | 原历史保护 | 相位斜率补偿 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 个受影响条件（2,240 帧） | 1,490 | 1,416 | 398 | 1,179 | 677 | 677 | 886 |
| 邻格（504 帧） | 364 | 351 | 398 | 431 | 131 | 131 | 158 |
| 共格（1,736 帧） | 1,126 | 1,065 | 0 | 748 | 546 | 546 | 728 |

**误吸收与低速检出。** 后期超过 1 dB 的误吸收由未保护的 1,012 帧、原保护的 1,009 帧降至 220 帧，最大额外衰减从 5.272 dB 降至 2.485 dB。相比原保护，39 个条件误吸收帧数降低、1 个持平，仍有 30 个条件至少出现一次超过 1 dB 的误吸收。邻格由 161 降至 24 帧，共格由 848 降至 196 帧。确认检出由 30.22% 提高到 39.55%，28 个条件增加、10 个持平、2 个下降。逐帧配对为新方案单独检出 213 帧，原保护单独检出 4 帧。1.004 m/s 贡献了净增 209 帧中的 199 帧。相对单参考，21 个条件领先、1 个持平、18 个落后。所有 9 个邻格条件仍落后，共格合计已由 546/1,736 提高至 728/1,736，接近单参考的 748/1,736。前期确认检出为 129/960，原保护为 130/960，误吸收计数分别为 154 和 153。两个原先无误吸收的邻格对照，后期仍为 0 次误吸收，确认检出和原保护相同（44/56、56/56）。

| 0.85 格展宽，后期各 56 帧 | 单参考确认检出 | 原保护 → 相位补偿确认检出 | 原保护 → 相位补偿误吸收帧 |
| --- | ---: | ---: | ---: |
| 0.25 格错位，1.004 m/s 共格，最强路径与中路同移 | 38 | 0 → 0 | 6 → 0 |
| 0.375 格错位，1.004 m/s 邻格 | 50 | 25 → 31 | 15 → 0 |
| 1.50 格错位，1.004 m/s 共格，最强路径移近 | 4 | 3 → 13 | 53 → 7 |
| 1.50 格错位，1.004 m/s 共格，中间路径反向 | 24 | 6 → 24 | 56 → 5 |
| 1.50 格错位，2.008 m/s 共格，最强路径移近 | 26 | 42 → 44 | 23 → 18 |

**相位估计诊断。** 以独立于配准的真值诊断选出主目标直达径幅度最大的拟合单元。在后期 2,240 个目标帧中，该单元全部通过门限，估计斜率与理论折回斜率的循环差均在 $1/48$ 周/帧以内。整个拟合区域的补偿触发合计 6,272 个单元帧，配对移除低速目标后为 521 个。斜率在强直达径单元可恢复，但共格点即使消除误吸收仍可能漏检，例如表中 0.25 格例子。

**局部虚警。** 23 组无目标独立漂移中，新方案前期 44/48,720，后期 0/113,680，移动窗口的逐场景计数与两种分路径对照一致。后期原 CA-CFAR、去均值、固定图和单参考分别是 1,220、1,432、1,090、360 次。主扫描 1.50 格错位的各展宽中，新方案均为 0/5,040，单参考为 57–58/5,040。无目标后期仍有 272 个拟合单元帧通过相干门限，本样本的局部虚警计数没有增加。

**验证与复现。** 合成栅格内正负斜率的补偿残差在 $2\times10^{-12}$ 以内。0.1625 周/帧的格外合成信号估计在半个搜索格内，预测残差小于 0.27 倍信号幅度。更改第 31 帧及之后的观测，至第 31 帧的保护判定、相位估计和背景配准图逐项相同。42 个条件的未保护和原保护重算结果复现上一轮的检出和误吸收计数，衰减绝对误差在 $10^{-12}$ dB 以内。23 组两种分路径虚警逐区域复现存档，其余四种基线沿用上轮对应配对数据。独立检查 588 行检测、1,932 行虚警和配对分母。用独立进程和输出目录复跑了 0.85 格展宽的 0.25、0.375、1.50 格主扫描代表点，56 行检测和 252 行虚警逐字段一致。全仓 20 项测试通过。

PCG64 根种子为 20261219，沿用子流 24、28、61、62、63，无新增随机性。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，运行脚本 SHA-256 为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。输入为原 Phase 4 MVP、Phase 5 模型、Phase 6 前序入口和上一轮跨帧相位的两份 CSV。

[运行脚本](phase6/ofdm_isac_phase_slope_guard.py) · [检出与误吸收](phase6/isac_phase_slope_guard_metrics.csv) · [虚警](phase6/isac_phase_slope_guard_false_alarms.csv) · [对照图](phase6/isac_phase_slope_guard_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_phase_slope_guard.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 非零多普勒杂波的跨帧相干性扫描

**固定场景。** 保持 3.1 ms 帧起点间隔、120 帧共享 OFDM 帧、配对噪声、逐帧 +3 dB 杂波总功率和上一轮 512 帧空场标定。沿用 28 GHz 载频、512 个子载波、120 kHz 间隔、256 符号、128 点 CP、−34 dB 感知参考 SNR 和 −6 dB 弱主功率差。固定 0.85 Doppler 格展宽，选取上一轮四组独立漂移，包括 0.25、1.125 和 1.50 距离格最大路径错位以及另一组 1.50 格的中间路径反向场景。每组复测无目标，以及初始共格的 1.004、2.008 m/s 低速主目标。仍以有符号双径 Doppler 推进目标跨帧相位，距离包络固定，弱快目标沿用原帧重放。七种方法在每个相干档下重新运行，沿用原 CA-CFAR、去均值、固定背景图、单参考配准、未保护分路径、原历史保护和相位斜率补偿。补偿沿用 16–48 帧窗口、256 点相位斜率搜索和原门限，全程不调参。

**杂波相干扫描。** 每条路径每个非零 Doppler 格的复系数使用原幅度和首帧相位，乘以帧间相位 $e^{j(2\pi f_b t+q\epsilon_t)}$。$f_b$ 是每帧折回频率，按格内 Doppler $(b-0.2\,\mathrm{sgn}(b))\,\Delta f_D$ 和 3.1 ms 间隔换算，其中 $b$ 是有符号 Doppler 格号，$\Delta f_D$ 为格宽（Hz）。拟合的 −1、+1 格杂波斜率分别为 +0.07、−0.07 周/帧，与两种直达目标斜率的循环距离均大于 $2/48$ 周/帧。$\epsilon_t$ 是将原独立均匀相位去掉载波旋转后的均匀相位，跨档共用，首帧抖动为零。以 $\rho=\mathrm{sinc}^2(q)$ 表示名义相干功率占比。对首帧之后、独立抖动的两帧，去旋转复系数相关的期望为 $\rho$。九档取 0、0.05、0.10、0.20、0.35、0.50、0.70、0.85、1。每帧的 DC 复列与零相干对照逐值相同。独立距离漂移混合后，非零 Doppler 各列的距离积分功率逐帧对齐零相干档，保留相位叠加造成的空间分布差异。标定和接收器参数固定。

**评分和判据。** 每帧取三个真实漂移路径最近的距离行与 ±1 Doppler 格，共六个强杂波单元作为离线诊断。只有原保护门判为有效且估计斜率和注入杂波斜率的循环差在 $1/48$ 周/帧内，才记杂波锁定。对含目标序列，另在最强直达径拟合单元统计杂波锁定和目标锁定。分别报告首次观察到锁定、强杂波单元窗锁定率首次超过一半的扫描档位，后者为本实验的多数锁定口径。真值只用于场景生成、诊断和评分。确认检出继续用冻结同一当前图的移除目标对照。误吸收由独立目标移除更新序列计算，额外衰减超过 1 dB 即记一次。局部虚警来自无目标序列的三行移动窗口与两侧各五个非零 Doppler 格。评分取第 1–24 帧和第 65–120 帧，背景图在所有 120 帧均在线更新。

| 相干功率占比 $\rho$ | 无目标杂波锁定（/1,344） | 确认检出，原保护 → 相位补偿（/448） | 误吸收帧，原保护 → 相位补偿（/448） | 局部虚警，单参考 / 相位补偿（各 /19,040） |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 106 → 136 | 142 → 32 | 72 / 0 |
| 0.05 | 13 | 104 → 134 | 151 → 34 | 71 / 0 |
| 0.10 | 104 | 100 → 132 | 152 → 28 | 71 / 0 |
| 0.20 | 595 | 97 → 114 | 154 → 64 | 72 / 0 |
| 0.35 | 1,335 | 90 → 105 | 162 → 109 | 74 / 0 |
| 0.50 | 1,344 | 87 → 95 | 159 → 200 | 71 / 0 |
| 0.70 | 1,344 | 90 → 77 | 154 → 218 | 71 / 3 |
| 0.85 | 1,344 | 91 → 67 | 159 → 234 | 71 / 4 |
| 1.00 | 1,344 | 83 → 41 | 154 → 156 | 78 / 159 |

表中为后期合计。未保护分路径在所有相干档的后期确认检出与原历史保护计数相同，误吸收计数最多差一帧。两种对照分路径的后期局部虚警均为零。

**什么时候锁到杂波。** 无目标首次出现锁定在 $\rho=0.05$，为 13/1,344。多数锁定在总体的 0.20–0.35 之间出现，锁定率由 595/1,344（44.27%）升至 1,335/1,344（99.33%），中间路径反向场景在 0.20 档已超过一半（211/336），其余三组在 0.35 档超过一半。含目标时，强杂波单元从 0.20 档的 1,129/2,688 升至 0.35 档的 2,555/2,688。低速目标最强直达径单元在各档 448 个后期目标帧均正确锁定目标斜率。故障出现在其他用于拟合背景的杂波单元，这一结果把杂波锁定与直达径斜率估计失败区分开。

**误吸收与低速检出。** 相位补偿相对原历史保护的误吸收优势保持到 0.35，0.50 档首次反转（200 对 159 帧）。合计确认检出领先到 0.50，0.70 档首次落后（77 对 90 帧）。单独看 2.008 m/s，0.20 档已从领先转为落后（87 对 94 帧），1.004 m/s 同档仍领先（27 对 3 帧）。0.85 和 1.00 档的 1.004 m/s 共格目标均为 0/224 确认检出。全相干时，误吸收的最大衰减为 13.151 dB，原保护为 4.549 dB。分路径补偿方案在所有相干档的合计检出均低于单参考、原 CA-CFAR 和去均值，高于固定图。全相干档对应检出分别为 41、236、236、273、0，各以 448 帧为分母。前期新方案确认检出为 8–11/192，原保护为 8–12/192，未见持续的前期检出收益。

**局部虚警与配准。** 新方案后期在 0–0.50 各档均为 0/19,040，0.70 与 0.85 档分别为 3 与 4 次，仍低于单参考。全相干时升至 159/19,040（0.835%），单参考为 78/19,040（0.410%），原 CA-CFAR、去均值和固定图分别为 235、277、225 次。前期新方案与原保护在每个相干档的合计局部虚警一致，为 7–10/8,160。在 1.50 格错位、最强路径移近的无目标例子中，单独重算了背景配准轨迹。相位补偿分支的后期三路径平均绝对位置误差从 0.50 档的 0.079 格升到全相干的 0.900 格，同档未保护分路径为 0.052 格。锁到杂波后，补偿从背景拟合输入扣除了杂波的相干分量，强相干时配准所用的距离轮廓因而失真。这些档位适用于本轮固定的展宽、载波斜率、四组漂移及 120 帧配对样本。

**验证与复现。** 新脚本直接调用原相位斜率算法。检查了完全相干时 ±1 格逐帧相位比的 $10^{-12}$ 绝对误差、各档固定逐列功率的 $10^{-9}$ 绝对和 $10^{-12}$ 相对容限。另用种子 748 的独立合成相位检查九档的去旋转一阶相关，各档与设定差的绝对值小于 0.015。完全相干的合成正对照正确识别全部后期杂波斜率，原算法的因果性自检通过。零相干档的 84 行检出和 336 行虚警与上一轮对应存档计数一致。独立核对 1,008 行检测、3,024 行虚警和 216 行锁定的分母与配对关系。用路径基的 Gram 矩阵直接计算距离积分功率，独立重算的 36 组后期无目标锁定数一致。另用独立进程和输出目录，在最强路径移近的 1.50 格场景复跑 0、0.20、0.35、0.50、1.00 五档，140 行检测、420 行虚警和 30 行锁定逐字段一致。全仓 20 项测试通过。

PCG64 根种子为 20261219，仿真沿用子流 24、28、61、62、63。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，新脚本 SHA-256 为 `3cd202a79ebd1edd2765f2f8b78afe1644b7de857b0255603375e2b07343ac75`，原补偿脚本 SHA-256 为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。复跑使用 Phase 4 MVP、Phase 5 模型、Phase 6 前序代码和上一轮相位斜率补偿的检出、虚警两份 CSV 校验零相干档。

[运行脚本](phase6/ofdm_isac_clutter_coherence.py) · [检出与误吸收](phase6/isac_clutter_coherence_metrics.csv) · [局部虚警](phase6/isac_clutter_coherence_false_alarms.csv) · [相位锁定](phase6/isac_clutter_coherence_locks.csv) · [对照图](phase6/isac_clutter_coherence_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_clutter_coherence.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 低速目标与非零多普勒杂波的帧间斜率混叠

**固定场景。** 沿用上一轮 0.85 Doppler 格展宽、3.1 ms 帧起点间隔、120 帧共享 OFDM 帧、配对噪声、逐帧 +3 dB 杂波总功率和 512 帧空场标定。载频为 28 GHz，512 子载波间隔 120 kHz，每帧 256 符号、128 点 CP，感知参考 SNR 为 −34 dB，弱主功率差为 −6 dB。沿用四组独立漂移（最大路径错位 0.25、1.125、1.50 格以及 1.50 格中间路径反向）和初始共格的 1.004、2.008 m/s 主目标。低速双径相位、固定距离包络以及原弱快目标重放全部保留。以 0.20、0.35、0.50、0.70 相干功率占比作四组固定对照，每组仅改变目标和杂波的帧间斜率间隔。

**斜率模型。** 保持上一轮零相干档归一化后的测试杂波。仅将 ±1 Doppler 列的复值乘 $e^{j2\pi(f'_b-f_b)t}$，其中 $f_b$ 为上一轮斜率，$f'_b$ 为新斜率，单位为周/帧。三条路径同一 Doppler 列使用相同旋转，因此该列的逐单元幅度、路径间相对相位、原抖动样本和首帧复值均保持。DC 与其余 Doppler 列也保持。可分辨基线保持 +1 列的原斜率 −0.07 周/帧，与 1.004、2.008 m/s 目标直达径分别相隔 0.34875、0.23250 周/帧。接近档将 +1 列斜率设在从目标斜率朝原杂波斜率偏移 $1/96$ 周/帧的位置，混叠档取零间隔；−1 列使用相反斜率。接近间隔小于 48 帧窗口的 $1/48$ 周/帧分辨尺度。这是固定帧内多普勒谱的跨帧相位试验。对两个目标速度分别生成匹配的无目标杂波序列。

**方法与评分。** 固定上一轮的 16–48 帧窗口、256 点相位斜率搜索、门限、背景拟合和 CFAR。接近与混叠两档重新运行原 CA-CFAR、去均值、固定图、单参考、未保护分路径、原历史保护和斜率补偿。可分辨档沿用同场景存档，并以 1.50 格、0.35 相干功率场景重算验证。确认检出仍用相同当前背景图的目标移除配对；误吸收用另一路独立更新图计算，门槛为额外衰减超过 1 dB。虚警仍取真实杂波行周围三行、正负五格内的非零 Doppler 单元。前期为第 1–24 帧，后期为第 65–120 帧，所有 120 帧都用于递推。无目标锁定要求拟合通过门限且斜率在杂波斜率的 $1/48$ 周/帧内。有目标时，最强直达径单元分别记只匹配目标、只匹配杂波、以及同时匹配，并在配对移除低速目标后复查同一单元。完全混叠时，目标和杂波的相干项同为 $e^{j2\pi ft}$，单元时序的相干振幅是两者复振幅之和，频率匹配无法单独归因。

| 斜率间隔 | 相干功率 | 无目标杂波锁定（/2,688） | 确认检出，原保护 → 相位补偿（/448） | 误吸收帧，原保护 → 相位补偿（/448） | 局部虚警，单参考 / 相位补偿 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 可分辨 | 0.20 | 1,190 | 97 → 114 | 154 → 64 | 72 / 0 |
| 可分辨 | 0.35 | 2,670 | 90 → 105 | 162 → 109 | 74 / 0 |
| 可分辨 | 0.50 | 2,688 | 87 → 95 | 159 → 200 | 71 / 0 |
| 可分辨 | 0.70 | 2,688 | 90 → 77 | 154 → 218 | 71 / 3 |
| 接近 | 0.20 | 1,066 | 104 → 137 | 143 → 47 | 148 / 0 |
| 接近 | 0.35 | 2,582 | 96 → 120 | 143 → 120 | 148 / 0 |
| 接近 | 0.50 | 2,688 | 95 → 115 | 142 → 153 | 151 / 0 |
| 接近 | 0.70 | 2,688 | 93 → 105 | 140 → 216 | 148 / 1 |
| 混叠 | 0.20 | 913 | 105 → 128 | 125 → 22 | 144 / 0 |
| 混叠 | 0.35 | 2,425 | 105 → 126 | 128 → 41 | 149 / 0 |
| 混叠 | 0.50 | 2,682 | 97 → 128 | 126 → 69 | 153 / 0 |
| 混叠 | 0.70 | 2,688 | 95 → 121 | 127 → 115 | 150 / 0 |

表中为后期合计。局部虚警的分母在可分辨档为 19,040，在接近与混叠档为 38,080，后者包含两套速度对应的无目标序列。可分辨档对应的这两套序列相同，锁定计数按两套场景配对显示，物理样本数为 1,344。所有结果使用配对样本做描述性比较。

**杂波锁定的档位。** 三种间隔在最低复测档 0.20 均已出现无目标杂波锁定，首次超过半数的扫描档均为 0.35。接近与混叠没有使总体多数锁定提前。含目标时，可分辨档最强直达径单元在每档的 448 个后期帧只匹配目标斜率，接近与混叠档的 448 个后期帧全部同时匹配两种斜率。完全混叠时，配对移除低速主目标后该单元仍匹配杂波的帧数随相干功率从 186/448 增至 448/448。因此混叠下的高频率匹配率不能作为正确分离目标的证据。

**误吸收与低速检出。** 相对原历史保护，误吸收的汇总优势在可分辨与接近档都于 0.50 首次反转。完全混叠档在 0.20–0.70 四个档均仍降低误吸收，0.70 档从 127 帧降至 115 帧。在该档按速度拆开，1.004 m/s 为 113 → 81 帧，2.008 m/s 则为 14 → 34 帧。合计确认检出在可分辨档于 0.70 首次低于原保护，接近与混叠的四档汇总检出均领先。0.70 档在三种间隔的检出分别是 77 对 90 帧、105 对 93 帧、121 对 95 帧。按速度看，接近档的 1.004 m/s 在 0.70 已微降（16 → 15 帧），2.008 m/s 在四档均改善。完全混叠档的 2.008 m/s 在 0.20 与 0.35 分别少 3、6 帧，0.50 与 0.70 则多 6、12 帧。前期相位补偿的汇总确认检出仍无持续增益。

**与其余基线对比。** 在 0.70 档，可分辨、接近、混叠的单参考确认检出分别为 239、247、254 帧；原 CA-CFAR 为 238、240、245 帧，去均值为 290、286、301 帧，固定图三组均为零。未保护分路径分别为 90、93、95 帧。两种分路径对照的后期局部虚警在本扫描各组均为零。相位补偿在接近档仍于 0.70 首次出现非零局部虚警，仅 1/38,080，单参考为 148/38,080。混叠档到 0.70 仍为 0/38,080，单参考为 150/38,080。原 CA-CFAR、去均值、固定图在该混叠档分别为 493、566、474/38,080。相干档上限为 0.70，结果来自固定展宽、固定首帧复相位和此批共享随机样本，暂未测混叠下更高相干比例或改变初始相对相位。

**验证与复现。** 逐档检查 ±1 列旋转前后的逐单元幅度（绝对容限 $10^{-10}$、相对容限 $10^{-12}$）、首帧复值以及斜率间隔（绝对容限 $10^{-12}$ 周/帧）。合成测试验证逐帧复相位比、完全同频的相干和与原估计器的因果性。重算可分辨档的 1.50 格、0.35 场景，命中与误吸收计数以及各局部区域虚警与存档一致。独立核对 1,344 行检测、8,064 行虚警及 384 行斜率匹配数据。用距离响应 Gram 矩阵独立复算后期杂波锁定、目标移除后的匹配和误吸收，另用带训练环边界的局部 CA-CFAR 验证配准方法的后期局部虚警，结果均一致。另以独立进程和输出目录复跑 1.50 格最强路径移近场景、0.35 和 0.50 两档，168 行检测、1,008 行虚警和 48 行锁定逐字段一致。全仓 20 项测试通过。

PCG64 根种子为 20261219，沿用子流 24、28、61、62、63，未新增仿真随机性。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，新脚本 SHA-256 为 `3e2d20b4d6c704c6247762d3646bd28dc0bd0f24338e3c91c643cc105c8c1a2c`，原补偿脚本 SHA-256 为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。运行依赖 Phase 4 MVP、Phase 5 模型、Phase 6 前序代码与上一轮杂波相干性扫描的三份 CSV。

[运行脚本](phase6/ofdm_isac_clutter_slope_gap.py) · [检出与误吸收](phase6/isac_clutter_slope_gap_metrics.csv) · [局部虚警](phase6/isac_clutter_slope_gap_false_alarms.csv) · [相位锁定](phase6/isac_clutter_slope_gap_locks.csv) · [对照图](phase6/isac_clutter_slope_gap_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_clutter_slope_gap.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 完全混叠下的目标与杂波初相扫描

**固定场景。** 采用上一轮 0.85 Doppler 格展宽、完全混叠和 0.70 相干功率档。坚持 3.1 ms 帧起点间隔、120 帧共享 OFDM 帧、配对噪声、逐帧 +3 dB 的固定参考杂波功率和 512 帧空场标定。保留 28 GHz、512 个子载波及 120 kHz 间隔、每帧 256 符号和 128 点循环前缀、−34 dB 参考感知 SNR、−6 dB 弱主功率差。场景仍是四组独立漂移（0.25、1.125、1.50 格最大路径错位和 1.50 格中间路径反向），以及初始共格的 1.004、2.008 m/s 低速双径目标。保持弱快目标、所有径向速度、帧间斜率、距离包络、杂波与相位抖动原样。

**初相定义与扫描。** 在每个速度与漂移场景中，取低速目标直达径幅度最大的 ±1 Doppler 拟合单元（本实验均为 +1）。首帧该单元的目标直达径和三条路径合成的无噪声杂波复幅度分别记为 $A$ 和 $C$。定义相对初相为 $\phi=\arg(AC^*)$，0° 表示同相，180° 表示反相。给低速目标两径共同乘以 $e^{j(\phi_{\mathrm{set}}-\phi)}$，保留原有的副径相对相位和每径幅度。帧间复相位比、孤立目标功率及接收端噪声保持原值，无逐帧功率重标定。该单元只考虑这两项时，合成功率为 $|A|^2+|C|^2+2|A||C|\cos\phi_{\mathrm{set}}$。其他单元还有不同的初相与双径干涉，因此该标尺只在指定参考单元对齐。所有场景先扫 0–330° 的 30° 步长；后期各速度或两速度汇总的检出、误吸收或移除目标后的局部标记相对原历史保护在相邻档间从更差变为持平或更好（或反向变化），则在该 30° 圆弧加测两个 10° 间隔点。按实测符号给出反转边界，档位之间未作连续插值。旧版完全混叠的原始初相也逐场景复跑作为对照，它们在此新标尺上各不相同。

**方法与评分。** 原 CA-CFAR、去均值、固定背景图、单参考、未保护分路径、原历史保护和相位补偿全部比较。补偿算法继续使用 16–48 帧历史窗、256 点斜率搜索和原门限。确认检出比较同一当前图的完整输入与配对移除低速主目标的输入；误吸收比较有无低速主目标的独立历史更新图，超过 1 dB 计一次。局部窗口继续取每条实际漂移路径附近三行、正负五个非零 Doppler 格。独立无目标序列的检测结果适用于所有初相，重算一次。另比较从当前帧移除低速主目标、继续使用含目标历史所更新的配准图时，窗口内出现的检测标记。该诊断保留原弱快目标（两径速度均在局部慢速窗口外）。前后期分别取第 1–24 和第 65–120 帧，所有 120 帧均用于在线递推。

| 初相 | 两速度确认检出，原保护 → 相位补偿（/448） | 2.008 m/s 确认检出，原保护 → 相位补偿（/224） | 两速度误吸收帧，原保护 → 相位补偿（/448） | 移除当前主目标后的局部标记，原保护 → 相位补偿（/38,080） |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 134 → 156 | 119 → 116 | 130 → 116 | 0 → 1 |
| 30° | 129 → 150 | 113 → 111 | 136 → 118 | 0 → 1 |
| 40° | 123 → 141 | 108 → 106 | 136 → 119 | 0 → 1 |
| 50° | 116 → 137 | 102 → 103 | 136 → 118 | 0 → 1 |
| 60° | 108 → 135 | 99 → 102 | 138 → 116 | 0 → 1 |
| 70° | 103 → 132 | 95 → 100 | 140 → 117 | 0 → 1 |
| 80° | 92 → 125 | 86 → 98 | 140 → 116 | 0 → 0 |
| 90° | 88 → 117 | 81 → 92 | 141 → 119 | 0 → 0 |
| 120° | 69 → 100 | 68 → 82 | 139 → 104 | 0 → 0 |
| 150° | 55 → 91 | 55 → 75 | 124 → 96 | 0 → 0 |
| 180° | 47 → 80 | 45 → 66 | 122 → 92 | 0 → 0 |
| 210° | 50 → 81 | 50 → 69 | 122 → 103 | 0 → 0 |
| 240° | 71 → 92 | 70 → 81 | 140 → 100 | 0 → 0 |
| 270° | 92 → 109 | 89 → 91 | 146 → 111 | 0 → 0 |
| 280° | 99 → 113 | 96 → 94 | 144 → 113 | 0 → 1 |
| 290° | 108 → 122 | 101 → 100 | 141 → 112 | 0 → 1 |
| 300° | 119 → 126 | 107 → 102 | 139 → 114 | 0 → 1 |
| 330° | 131 → 140 | 116 → 113 | 135 → 110 | 0 → 1 |

表中为后期合计。18 个测试角度各用相同的 448 个目标评估帧，每种速度占 224 帧。

**检出敏感性和反转。** 相位补偿的汇总确认检出为 80–156 帧，原保护为 47–134 帧，18 档的配对增益为 7–36 帧。1.004 m/s 在每档均多检出 10–25 帧。2.008 m/s 在 50–270° 内所有已测点多检出 1–21 帧，在 280–330° 与 0–40° 内所有已测点少检出 1–5 帧。两侧反转边界分别落在 40–50°、270–280°。例如 40° 为 108 → 106，50° 为 102 → 103；270° 为 89 → 91，280° 为 96 → 94。未保护分路径和原保护在 18 档的后期确认检出合计一致。跨相位，原 CA-CFAR 为 173–287 帧、去均值为 161–366 帧、单参考为 97–351 帧、固定图为零，三种高检出基线在逐档合计上仍领先相位补偿。前期相位补偿在各档比原保护少检出 1–6 帧。

**误吸收敏感性。** 相位补偿在每档合计少 14–40 帧误吸收。1.004 m/s 每档少 36–59 帧，2.008 m/s 每档却多 6–27 帧，说明合计结果掩盖了两种速度的相反变化。按超过 1 dB 的帧数，两个速度组各自在已测角度内都没有发生符号转换。误吸收帧数和最大额外衰减也可能反向变化。例如 240° 的误吸收帧从 140 降到 100，但该档最大额外衰减从 4.087 dB 升至 5.928 dB。

**独立虚警与含目标历史诊断。** 后期八套独立无目标序列中，相位补偿、原历史保护及未保护分路径均为 0/38,080。单参考为 150/38,080，原 CA-CFAR、去均值、固定图分别为 493、566、474 次。独立虚警优势在全部初相下相同。使用含目标历史图并移除当前低速主目标时，原保护和未保护分路径各档仍为零；相位补偿在 280–330° 与 0–70° 内的已测点各多一个标记，均来自 2.008 m/s 组，离开和进入该区的边界分别在 70–80°、270–280°。这一条件诊断的单参考固定为 148/38,080，原 CA-CFAR、去均值、固定图固定为 487、562、464 次。相位补偿在该诊断中的波动为 0–1/38,080，仍远低于单参考。相位区间来自四组漂移和固定配对样本，反转角度以相邻测试点界定。

**验证与复现。** 验证参考单元初相（绝对容限 $10^{-12}$）、恒定旋转后的帧间复相位比，以及 40 组合成功率图中局部更新的 CA-CFAR 标记和原全图结果完全相同。实测抽查的全图与局部更新标记也完全相同。全图候选峰排序及两峰上限保持。复算上一轮完全混叠原始初相的 112 行检测及 672 行无目标虚警计数，均吻合存档，误吸收均值与极值的绝对误差小于 $10^{-10}$ dB。空间 Gram 矩阵独立复算的 12 档粗扫误吸收计数一致。另在最强路径移近的 1.50 格错位场景，用独立进程跑 0°、90°、180°、270° 及原始初相，140 行检测和 168 行虚警逐字段一致。核对最终 2,128 行检测与 672 行虚警。粗扫完成后用相同测量入口追加 40°、50°、70°、80°、280°、290°，默认入口可复现这一筛选过程。全仓 20 项测试通过。

PCG64 根种子为 20261219，场景沿用子流 24、28、61、62、63，无新增仿真随机性。合成 CFAR 检查种子为 708。环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，运行脚本 SHA-256 为 `a5bcddd5e6f1e5d33315dc87cca960825db76f0253f2bf18c6b4e38c4911cafd`，原补偿脚本 SHA-256 为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。依赖 Phase 4 MVP、Phase 5 模型、Phase 6 既有代码和上一轮斜率间隔扫描的检测及虚警 CSV。

[运行脚本](phase6/ofdm_isac_initial_phase.py) · [检出、误吸收与移除诊断](phase6/isac_initial_phase_metrics.csv) · [无目标虚警](phase6/isac_initial_phase_false_alarms.csv) · [对照图](phase6/isac_initial_phase_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_initial_phase.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 独立噪声和杂波抖动下的 2.008 m/s 初相边界复测

**固定场景。** 只复测上一轮出现反转的 2.008 m/s 共格低速双径目标。保持四组独立漂移（0.25、1.125、1.50 格最大错位与 1.50 格中间路径反向）、0.85 Doppler 格展宽、±1 Doppler 列与目标帧间斜率完全混叠、0.70 名义相干功率和 3.1 ms 帧起点间隔。沿用 120 帧共享 OFDM 波形、28 GHz、512 子载波、120 kHz 间隔、256 符号、128 点循环前缀、−34 dB 参考感知 SNR、−6 dB 弱主功率差、+3 dB 固定参考杂波功率和同一张 512 帧空场标定图。使用上一轮单元相位定义 0°，同时旋转低速双径的复反射系数，保持每径功率和帧间斜率。

**随机分组。** 第 0 组复现原有限样本，另预设 8 组独立受测序列。PCG64 根种子沿用 20261219。新组 $j=1,\ldots,8$ 的接收噪声和杂波相位抖动分别从 SeedSequence 路径 $(28,j)$ 和 $(61,j)$ 生成，原组仍使用 $(28)$、$(61)$。共享 OFDM 帧、标定噪声及标定杂波保持子流 24、62、63。各组共用上一轮杂波首帧的每径复相位，并把混合后的逐帧 Doppler 列功率和 DC 复列固定在原参照上。因此组间比较针对测试噪声和首帧之后的相位抖动。在组内，四个漂移场景、各初相、七种方法及有无主目标评分共用同一份噪声和同一份抖动底样。四场景和连续帧都视为组内配对观测，统计单位为随机组。

**判定和评分。** 分别在 30°、40°、50°、60° 与 260°、270°、280°、290° 采样，比较原 CA-CFAR、去均值、固定背景、单参考、未保护分路径、原历史保护及原相位补偿。补偿继续使用 16–48 帧历史、256 点斜率搜索和原门限。后期每组每个角度合计 $4\times56=224$ 个帧。以相位补偿确认检出减去原历史保护确认检出的帧数作为配对差，40–50° 严格复现要求负转正，270–280° 要求正转负。零差单列，方向相反和发生在外侧 10° 小区间的严格反转都单列，不对端点或零差跨段作插值。误吸收用独立移除低速主目标的历史更新图计算，超过 1 dB 计一次。独立无目标局部虚警继续使用漂移行的三行窗口与 ±1–5 Doppler 格；另报告冻结含目标历史图、移除当前低速主目标后的局部标记。早期为第 1–24 帧，后期为第 65–120 帧，120 帧全程在线递推。

| 随机组 | 40° | 50° | 270° | 280° | 两段搜索窗中观察到的相邻测点严格反转 |
| --- | ---: | ---: | ---: | ---: | --- |
| 0（原序列） | −2 | +1 | +2 | −2 | 40–50° 负转正，270–280° 正转负 |
| 1 | −4 | 0 | +4 | −4 | 270–280° 正转负 |
| 2 | −21 | −20 | −8 | −12 | 无 |
| 3 | −5 | −1 | −3 | −4 | 50–60° 负转正，260–270° 正转负，280–290° 负转正 |
| 4 | −21 | −21 | −11 | −7 | 无 |
| 5 | +3 | +3 | −2 | 0 | 无 |
| 6 | −12 | −10 | −24 | −20 | 无 |
| 7 | −12 | −9 | −6 | −3 | 无 |
| 8 | −15 | −15 | −22 | −21 | 无 |

表中为后期配对确认检出差（相位补偿减原历史保护，每组每角度 224 帧）。**40–50° 在 8 组新序列中复现 0 组，270–280° 复现 1 组，两处同时复现为 0 组。** 两处各有一组端点持平。按随机组计算的 Clopper–Pearson 95% 区间分别为 0%–36.94%、0.32%–52.65%。第 3 组在外侧找到变化，另外多组在整个所测窗口均少检出。两处原边界对本次噪声和杂波抖动的更换都不稳定，这个判定限于本次初相和模型的搜索范围。

| 初相 | 确认检出，原保护 → 相位补偿（/1,792） | 组均检出差（帧/224） | 误吸收帧，原保护 → 相位补偿（/1,792） |
| ---: | ---: | ---: | ---: |
| 30° | 939 → 849 | −11.25 | 232 → 376 |
| 40° | 911 → 824 | −10.875 | 249 → 374 |
| 50° | 871 → 798 | −9.125 | 258 → 374 |
| 60° | 835 → 772 | −7.875 | 260 → 369 |
| 260° | 680 → 611 | −8.625 | 263 → 374 |
| 270° | 725 → 653 | −9.00 | 263 → 383 |
| 280° | 779 → 708 | −8.875 | 263 → 383 |
| 290° | 820 → 742 | −9.75 | 262 → 385 |

**检测和误吸收。** 每个角度合计八组新样本。64 个组与角度的配对结果中，确认检出少于原历史保护的有 52 个，持平 3 个，多检出 9 个，差值范围为 −27 至 +8 帧。未保护分路径在八档各合计 680–940 帧，原历史保护为 680–939 帧，两者接近。相位补偿为 611–849 帧，单参考为 1,225–1,624 帧，原 CA-CFAR 为 1,051–1,215 帧，去均值为 1,389–1,471 帧，固定图为 0–1 帧。原保护相比未保护的误吸收帧差较小，七组在四个名义端点都因相位补偿增加误吸收，第 5 组在四端点均减少。八角度合计的 64 个配对条件中，误吸收增加 55 个、减少 9 个，无持平。这个复测支持上一轮针对 2.008 m/s 的误吸收劣化方向，同时显示随机组差异。

**局部虚警。** 八组新序列的后期独立无目标虚警，相位补偿为 21/152,320（每组 0–7/19,040），原保护与未保护分路径均为 15/152,320，单参考为 712/152,320（每组 84–100/19,040）。原 CA-CFAR、去均值和固定图分别为 1,847、2,132、1,781/152,320。相位补偿相对单参考的低虚警优势在八组均复现，相对原保护则在四组多、一组少、三组持平。早期相位补偿、原保护和未保护分路径均为 50/65,280。另在移除当前低速主目标的条件诊断中，补偿图相对原保护图的后期局部标记在 25 个组与角度条件多 1–3 个，另外 39 个相同。

**验证与复现。** 原组与上一轮重合的 392 行检出、误吸收和移除目标诊断及 56 行局部虚警计数全部复现。验证种子分支可重复、子流样本不同、首帧杂波相位和 DC 列一致，并检查完全混叠与设定相对初相（绝对容限 $10^{-12}$）、各组参考单元的首帧复值和逐帧列功率。用独立的距离响应 Gram 矩阵重构，与主扫描的四端点误吸收和全部后期局部虚警计数一致。第 1 组、1.50 格错位且最强路径移近的四端点在独立进程复跑，56 行检出和 14 行局部虚警逐字段一致。全量核对 4,032 行检测、504 行虚警及 18 行边界摘要。全仓 20 项测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU。基础 Git HEAD 为 `02272eb`，新脚本 SHA-256 为 `82eaf426a0d3547ac49cc262ef317ec2753605c5382bdda2e5916a343f604ceb`。原补偿脚本 SHA-256 为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。Phase 4 MVP、Phase 5 模型和 Phase 6 现有配对检测入口是本次运行依赖；上一轮初相扫描 CSV 用于校验第 0 组。

[运行脚本](phase6/ofdm_isac_phase_boundary_replicates.py) · [边界摘要](phase6/isac_phase_boundary_replicates_boundaries.csv) · [检出与误吸收](phase6/isac_phase_boundary_replicates_metrics.csv) · [局部虚警](phase6/isac_phase_boundary_replicates_false_alarms.csv) · [对照图](phase6/isac_phase_boundary_replicates_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_phase_boundary_replicates.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 八组随机序列的 2.008 m/s 整周初相扫描

**固定条件。** 沿用边界复测的第 1–8 组随机序列，排除旧第 0 组。PCG64 根种子为 20261219，各组接收噪声与杂波抖动分别由 SeedSequence 路径 $(28,j)$、$(61,j)$ 生成。保留子流 24、62、63 对应的波形及标定，组内所有初相和检测方法继续共享波形、杂波、噪声及目标移除对照。固定 2.008 m/s 初始共格低速双径目标、四组独立漂移（0.25、1.125、1.50 格错位与 1.50 格中间路径反向）、0.85 Doppler 格展宽、±1 Doppler 格跨帧斜率完全混叠、0.70 名义相干功率、3.1 ms 帧起点间隔和逐帧 +3 dB 固定参考杂波功率。其余沿用 120 帧、28 GHz、512 个子载波、120 kHz 间隔、每帧 256 符号与 128 点循环前缀、−34 dB 感知参考 SNR、−6 dB 弱主功率差、512 帧空场标定和原补偿算法。

**扫描与核对。** 在 +1 Doppler 格的原参考单元，以首帧目标直达径与三条路径的无噪声合成杂波同相为 0°，两条低速目标路径共乘同一单位复相位。先以 $0^\circ,30^\circ,\ldots,330^\circ$ 覆盖全圆，再并入上一轮八档 $(30,40,50,60,260,270,280,290)^\circ$。两项主要指标在相邻采样间的改善支持数跨越 7/8 时，加测该圆弧内的 10° 网格点。在每组重跑 40° 作为对照，核对波形、子流和配对评分与上一轮一致后，才将新角度与原边界档的记录合并。独立无目标序列与初相无关，直接沿用上一轮按组核验的无目标局部虚警记录，每组仅计一次暴露量。

**评分和稳定性口径。** 七种方法为原 CA-CFAR、去均值、固定背景、单参考、未保护分路径、原历史保护和原相位补偿。原补偿继续使用 16–48 帧历史、256 点相位斜率搜索和原门限。有效检出由同图目标移除配对确定，误吸收由有无低速主目标历史的两张图确定，额外衰减超过 1 dB 记一次。局部诊断记录保留含目标历史的背景图、移除当前主目标后，三行漂移窗口及 ±1–5 Doppler 格内的检测标记。主要统计取第 65–120 帧，每组每角度 224 帧、19,040 个局部单元，第 1–24 帧为前期，120 帧均用于递推。对每个角度、指标先计算八组的配对差，再分别给出中位数、极值和改善、持平、变差组数。检出差以越多越好、误吸收和标记以越少越好，均相对原历史保护。全 8 组严格改善定义为已测角度的稳定收益，7/8 只作支持度对照。圆周上的结论以采样点和相邻测试档界定。

| 初相 | 确认检出增益（帧/224） | 误吸收减少（帧/224） | 移除当前主目标后局部标记减少（个/19,040） |
| ---: | --- | --- | --- |
| 0° | −9.5 [−19, 2] · 1/0/7 | −21 [−47, 1] · 1/0/7 | 0 [−3, 0] · 0/6/2 |
| 30° | −10.5 [−24, 4] · 1/0/7 | −16 [−45, 3] · 1/0/7 | 0 [−3, 0] · 0/5/3 |
| 40° | −12 [−21, 3] · 1/0/7 | −12 [−46, 7] · 1/0/7 | 0 [−3, 0] · 0/5/3 |
| 50° | −9.5 [−21, 3] · 1/1/6 | −8.5 [−47, 9] · 1/0/7 | 0 [−3, 0] · 0/5/3 |
| 60° | −9 [−17, 2] · 2/1/5 | −7.5 [−45, 9] · 1/0/7 | −0.5 [−3, 0] · 0/4/4 |
| 90° | −10.5 [−19, 7] · 2/0/6 | −7.5 [−48, 10] · 2/0/6 | 0 [−3, 0] · 0/5/3 |
| 120° | −4 [−18, 12] · 2/1/5 | −8 [−45, 10] · 2/1/5 | 0 [−3, 0] · 0/5/3 |
| 150° | 2.5 [−19, 12] · 5/0/3 | −10 [−44, 14] · 3/0/5 | 0 [−3, 1] · 1/4/3 |
| 180° | 7.5 [−21, 13] · 5/0/3 | −8.5 [−41, 14] · 3/0/5 | −0.5 [−3, 1] · 1/3/4 |
| 210° | 3 [−24, 14] · 5/0/3 | −7 [−46, 16] · 3/0/5 | −0.5 [−3, 0] · 0/4/4 |
| 240° | −2 [−25, 8] · 2/0/6 | −8.5 [−47, 6] · 3/0/5 | 0 [−3, 0] · 0/5/3 |
| 260° | −7.5 [−26, 8] · 2/0/6 | −8 [−48, 3] · 2/0/6 | 0 [−3, 0] · 0/5/3 |
| 270° | −7 [−24, 4] · 1/0/7 | −9.5 [−47, 3] · 1/0/7 | 0 [−3, 0] · 0/5/3 |
| 280° | −5.5 [−21, 0] · 0/1/7 | −9.5 [−46, 4] · 1/0/7 | 0 [−3, 0] · 0/5/3 |
| 290° | −6.5 [−27, 1] · 1/0/7 | −9.5 [−46, 5] · 1/0/7 | 0 [−3, 0] · 0/5/3 |
| 300° | −7.5 [−25, 0] · 0/1/7 | −9.5 [−45, 6] · 1/0/7 | 0 [−3, 0] · 0/5/3 |
| 330° | −12.5 [−17, 0] · 0/1/7 | −18.5 [−46, 0] · 0/1/7 | 0 [−3, 0] · 0/5/3 |

单元格依次给出后期配对差的中位数 [最小值, 最大值] 和改善/持平/变差的组数。0° 和 360° 表示同一个测点，只记录一次。

**检出与稳定区间。** 17 个实测角度均无八组同向的检出或误吸收改善，也无角度达到 7/8 的加测口径。检出支持最高的测点是 150°、180°、210°，均为 5/8；180° 的中位增益为 7.5 帧，但组间从少检出 21 帧到多检出 13 帧。180°、210° 是八组合计检出增加的两个角度，分别由 421 增至 438 帧和由 458 增至 461 帧。150° 的增益中位数为正，合计却由 471 降至 464 帧。若同时要求多检出、少误吸收且局部标记不增加，最高支持度是 150° 的 3/8。前期各角度的组均检出差为 −2.375 至 −1.0 帧，未出现组均改善。

**误吸收与整周等权结果。** 误吸收的后期组均增加在各角度介于 9.125–21.625 帧，改善最多的测点也只有 3/8 组。按 12 个等间隔角度等权汇总（21,504 个组内配对帧），相位补偿对比原历史保护的确认检出为 7,937 对 8,522（36.91% 对 39.63%），超过 1 dB 的误吸收为 4,405 对 3,034（20.48% 对 14.11%）。按此角度权重，2/8 组平均多检出，2/8 组平均少误吸收。相同角度权重下，原 CA-CFAR、去均值、固定图、单参考及未保护分路径分别确认检出 12,468、16,255、6、14,748、8,536 帧。17 个测点各自的七方法绝对计数分布和相对原保护的配对分布见汇总 CSV。

**局部虚警。** 无目标对照与相位无关，相位补偿为 21/152,320（每组 0–7/19,040），原保护和未保护分路径均为 15/152,320，单参考为 712/152,320。相位补偿相对单参考的低虚警优势在全部 8 组保留。对有目标历史图的移除诊断，任一角度相对原保护的局部标记变化范围最宽为少 1 个至多 3 个，最多 1/8 组出现减少；17 个测点的中位变化为持平或多 0.5 个。按 12 档等权合计，原保护为 156 个标记，相位补偿为 230 个，共同分母为 1,827,840 个局部单元评估，该分母包含同组角度的重复配对评估。

**验证与复现。** 提取上一轮固定场景运行入口，保持相位估计、历史图更新、目标移除配对、CFAR 及候选峰逻辑。八组四漂移的 40° 探针共 448 行与上一轮计数完全一致，误吸收均值与极值用 $10^{-10}$ dB 绝对容限核对。在 0° 和 180° 用距离响应 Gram 矩阵独立复算八组误吸收计数，结果一致。检查 3,584 行既有相位记录、4,032 行新增相位记录、626 行方法与相位汇总，以及直接沿用的 448 行独立无目标虚警记录。用合成支持度检验 330°–0° 跨缝加测逻辑，并逐项复核八组配对差、暴露分母和方向计数。全仓 20 项测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU，基础 Git HEAD 为 `02272eb`。整周入口 SHA-256 为 `1dad711b240e2fe11057d891e19485d5379d4ad05cdaee413a196343ad53fa0b`，抽取共享入口后的边界复测脚本为 `517f57a6f6c9d41fa44b44c02b8b6fb2aa0bab7aaeeaf5fd4f8d1b973a970ef4`，补偿脚本仍为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。复跑依赖前序 Phase 4–6 代码及未经改写的边界复测检测 CSV `b4ca9d8083440bc6cae415802c90cc8f1f8d69d33eeee7cdd8b54e0c4476782f` 与虚警 CSV `85fc0b95e10bbf36f82bd8a4132cec6884a49a11a98e471ce4689dbe19568df5`（均为 SHA-256）。

[运行脚本](phase6/ofdm_isac_phase_cycle_replicates.py) · [方法与相位分布](phase6/isac_phase_cycle_replicates_summary.csv) · [场景级配对数据](phase6/isac_phase_cycle_replicates_metrics.csv) · [独立无目标虚警](phase6/isac_phase_boundary_replicates_false_alarms.csv) · [对照图](phase6/isac_phase_cycle_replicates_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_phase_cycle_replicates.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 完全混叠下的 0.70 与 1.00 相干功率整周配对

**固定条件。** 继续使用上轮第 1–8 组子流、2.008 m/s 初始共格低速双径目标、同一 512 帧标定图和四组独立漂移（0.25、1.125、1.50 格错位与 1.50 格中间路径反向）。保留 ±1 Doppler 列帧间斜率完全混叠、0.85 Doppler 格展宽、3.1 ms 帧起点间隔、+3 dB 固定参考杂波功率，以及 28 GHz、512 子载波、120 kHz 间隔、256 符号、128 点循环前缀、−34 dB 参考感知 SNR、−6 dB 弱主功率差和 120 个共享 OFDM 帧。相位补偿沿用 16–48 帧历史、256 点搜索及原门限。

**两档配对。** 以 0.70 为参照补测完全相干的 1.00 档。两档取相同的 12 个整周初相（0° 到 330°，步长 30°），各角度等权。0° 表示参考单元首帧目标直达径与无噪声合成杂波同相。两档每组使用相同的首帧杂波复相位、波形、噪声样本、杂波抖动底样和逐帧 Doppler 列参考功率。相干功率由 $\rho=\mathrm{sinc}^2(q)$ 控制，完全相干取 $q=0$。因此 1.00 档八组使用相同的确定性杂波，接收噪声仍各自独立。PCG64 根种子 20261219，噪声及抖动使用 $(28,j)$、$(61,j)$ 子流，$j=1,\ldots,8$。共享帧和标定仍使用 24、62、63。

**评分。** 以同图移除低速主目标判定确认检出，以独立移除目标的历史更新图判定超过 1 dB 的误吸收。无目标虚警沿用三行漂移窗口和正负五个非零 Doppler 格，每组每档仅计一次；另测保留含目标历史图、移除当前低速主目标后的局部标记。后期为第 65–120 帧，每组每角度四场景共 224 帧，无目标局部窗每组 19,040 个单元。第 1–24 帧为前期，全部 120 帧均参与历史递推。每个角度先算组内方法差，再报告八组的中位数、范围和方向计数。跨档变化在同一随机组内配对，再比较各组 12 档等权的结果。

| 初相 | 检出增益 0.70 | 检出增益 1.00 | 误吸收减少 0.70 | 误吸收减少 1.00 | 移除目标后局部标记减少 1.00 |
| ---: | --- | --- | --- | --- | --- |
| 0° | −9.5 [−19, 2] · 1/0/7 | −23 [−58, −6] · 0/0/8 | −21 [−47, 1] · 1/0/7 | −38.5 [−78, 15] · 1/0/7 | −26.5 [−44, −9] · 0/0/8 |
| 30° | −10.5 [−24, 4] · 1/0/7 | −27 [−55, −6] · 0/0/8 | −16 [−45, 3] · 1/0/7 | −36 [−66, 19] · 1/0/7 | −25 [−45, −9] · 0/0/8 |
| 60° | −9 [−17, 2] · 2/1/5 | −29 [−56, 2] · 1/0/7 | −7.5 [−45, 9] · 1/0/7 | −16.5 [−59, 28] · 1/0/7 | −25 [−46, −8] · 0/0/8 |
| 90° | −10.5 [−19, 7] · 2/0/6 | −35 [−51, 3] · 2/0/6 | −7.5 [−48, 10] · 2/0/6 | −17.5 [−65, 24] · 1/0/7 | −25 [−45, −6] · 0/0/8 |
| 120° | −4 [−18, 12] · 2/1/5 | −20.5 [−39, 14] · 2/0/6 | −8 [−45, 10] · 2/1/5 | −27 [−63, 22] · 1/0/7 | −24.5 [−45, −4] · 0/0/8 |
| 150° | 2.5 [−19, 12] · 5/0/3 | −5.5 [−30, 28] · 3/0/5 | −10 [−44, 14] · 3/0/5 | −24.5 [−60, 29] · 1/0/7 | −26 [−45, −6] · 0/0/8 |
| 180° | 7.5 [−21, 13] · 5/0/3 | 2.5 [−21, 35] · 4/0/4 | −8.5 [−41, 14] · 3/0/5 | −25.5 [−44, 27] · 1/0/7 | −29 [−45, −10] · 0/0/8 |
| 210° | 3 [−24, 14] · 5/0/3 | −0.5 [−30, 32] · 4/0/4 | −7 [−46, 16] · 3/0/5 | −26.5 [−56, 29] · 1/0/7 | −27 [−45, −12] · 0/0/8 |
| 240° | −2 [−25, 8] · 2/0/6 | −19.5 [−51, 14] · 2/0/6 | −8.5 [−47, 6] · 3/0/5 | −31.5 [−61, 26] · 1/0/7 | −26.5 [−46, −13] · 0/0/8 |
| 270° | −7 [−24, 4] · 1/0/7 | −35 [−54, 7] · 1/0/7 | −9.5 [−47, 3] · 1/0/7 | −29.5 [−61, 27] · 1/0/7 | −28.5 [−46, −15] · 0/0/8 |
| 300° | −7.5 [−25, 0] · 0/1/7 | −32 [−53, 3] · 1/0/7 | −9.5 [−45, 6] · 1/0/7 | −30 [−61, 27] · 2/0/6 | −28 [−43, −13] · 0/0/8 |
| 330° | −12.5 [−17, 0] · 0/1/7 | −27 [−52, −6] · 0/0/8 | −18.5 [−46, 0] · 0/1/7 | −36 [−65, 14] · 1/0/7 | −27 [−44, −9] · 0/0/8 |

表中为后期相位补偿相对原历史保护的配对差，正值表示改善。单元格依次为中位数 [最小值, 最大值] 及改善/持平/变差组数。检出和误吸收的分母为每组每角度 224 帧，局部标记为 19,040 个单元。0.70 档的局部标记逐角度结果和两档七方法绝对计数见汇总 CSV。

| 方法 | 0.70 确认检出（/21,504） | 1.00 确认检出（/21,504） | 0.70 无目标局部虚警（/152,320） | 1.00 无目标局部虚警（/152,320） |
| --- | ---: | ---: | ---: | ---: |
| 原 CA-CFAR | 12,468 | 12,491 | 1,847 | 1,870 |
| 去均值 | 16,255 | 16,449 | 2,132 | 2,148 |
| 固定图 | 6 | 4 | 1,781 | 1,770 |
| 单参考 | 14,748 | 14,742 | 712 | 715 |
| 未保护分路径 | 8,536 | 8,638 | 15 | 18 |
| 原历史保护 | 8,522 | 8,632 | 15 | 18 |
| 相位补偿 | 7,937 | 6,744 | 21 | 267 |

**检出与组间变化。** 12 个角度等权后，相位补偿的确认检出率由 36.91% 降至 31.36%，原保护由 39.63% 升至 40.14%。相对原保护的差由 −2.72 变到 −8.78 个百分点，扩大 6.06 个百分点。按每组每角度的检出差做两档配对，7/8 组在完全相干时变差，中位变化为 −19.08 帧/224。完全相干时支持最多的是 180°、210°，各有 4/8 组多检出。0°、30°、330° 的八组均少检出。两档均有零个已测角度达到八组严格一致的检出改善。

**误吸收。** 相位补偿在 0.70 与 1.00 的误吸收分别为 4,405/21,504 与 5,898/21,504，原保护分别为 3,034/21,504 与 3,682/21,504。相对原保护的额外误吸收从 6.38 增至 10.31 个百分点。按各组整周均值比较这种相对差，6/8 组变差，中位新增 15.21 帧/224。1.00 档每角度的组均误吸收都多于原保护，个别组在部分初相仍改善。未保护分路径在两档分别有 2,981 与 3,663 帧误吸收。

**局部虚警。** 相位补偿的独立无目标虚警从 21 增至 267（0.01379% → 0.17529%），八组均增加。1.00 档各组为 20–52/19,040，均高于原保护，也均低于单参考的 79–119/19,040。保留含目标历史图并移除当前主目标时，1.00 的全部 96 个组与角度组合均比原保护多 4–46 个局部标记。跨相位合计，0.70 为 156 → 230 个，1.00 为 192 → 2,752 个，每档分母 1,827,840 个局部单元评估，包含同组跨角度的配对重复。1.00 的前期独立局部虚警在三种分路径方案均为 55/65,280，后期出现明显分化。

**验证与复现。** 0.70 档 5,376 行相位记录和 448 行无目标记录逐字段匹配旧档。核对两档的 10,752 行检测、896 行虚警、892 行分布汇总的配对与分母。用独立的距离 Gram 矩阵与含训练边界的窄窗 CFAR 复算 1.00 档八组的后期无目标虚警及 0°、180° 的误吸收，结果一致。用降低峰值内存的原位接收缓冲独立复跑第 6–8 组，2,016 行相位记录和 168 行虚警逐字段一致。验证完全相干杂波在组间相同、原位缓冲与原表达式逐值相同。20 项仓库测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU，基础 Git HEAD 为 `02272eb`。实验入口 SHA-256 为 `20766ba0b9cf85ade04914205b0942686f361919e84adcf3c98a344a10094c56`，共享场景入口为 `bf4f63c0ae55cc1d56fb918b172b6a94bdbbfc347b18b6899a7be930c089b56b`，原补偿算法为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。0.70 档整周检测 CSV 及边界复测虚警 CSV 的 SHA-256 分别为 `c37e999d109206fe9216f273fcd81baad629da701b6473c2573b77f49ae20813`、`85fc0b95e10bbf36f82bd8a4132cec6884a49a11a98e471ce4689dbe19568df5`。

[运行脚本](phase6/ofdm_isac_coherence_replicates.py) · [方法与相位分布](phase6/isac_coherence_replicates_summary.csv) · [场景级配对数据](phase6/isac_coherence_replicates_metrics.csv) · [局部虚警](phase6/isac_coherence_replicates_false_alarms.csv) · [对照图](phase6/isac_coherence_replicates_comparison.png)

~~~powershell
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_coherence_replicates.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests
~~~

### Phase 6 完全混叠下的 0.85 相干功率补测

**配对条件。** 只补跑相干功率占比 $\rho=0.85$。沿用上节的 2.008 m/s 初始共格目标、四个独立漂移场景、+3 dB 固定参考杂波功率、0.85 Doppler 格展宽、3.1 ms 帧间隔及 ±1 Doppler 列的完全斜率混叠。共享 OFDM 帧、固定 512 帧空场标定、相位补偿和七种方法的评分代码均沿用上节。取 0°–330° 的 12 个等权初相。PCG64 根种子为 20261219，第 $j=1,\ldots,8$ 组复用噪声 $(28,j)$ 和杂波相位抖动 $(61,j)$ 子流，波形和标定继续用 24、62、63。沿用 $\rho=\mathrm{sinc}^2(q)$ 缩放相位抖动，三档 $q$ 分别为 0.323363、0.220450 和 0。各档的首帧杂波相位、零 Doppler 列及逐帧各 Doppler 列的距离积分功率均固定。0.70 和 1.00 档读取上轮归档。

下表各单元格按 **0.70 / 0.85 / 1.00** 排列，汇总第 65–120 帧。确认检出及超过 1 dB 的误吸收均以每档 21,504 个目标帧评估为分母。相位重复使用组内同一帧和噪声。独立无目标局部虚警的分母为每档 152,320 个单元，每组每场景只计一次。

| 方法 | 确认检出帧 | 误吸收帧 | 独立无目标局部虚警数 |
| --- | ---: | ---: | ---: |
| 原 CA-CFAR | 12,468 / 12,430 / 12,491 | — | 1,847 / 1,866 / 1,870 |
| 去均值 | 16,255 / 16,260 / 16,449 | — | 2,132 / 2,150 / 2,148 |
| 固定图 | 6 / 3 / 4 | — | 1,781 / 1,783 / 1,770 |
| 单参考 | 14,748 / 14,788 / 14,742 | 0 / 0 / 0 | 712 / 715 / 715 |
| 未保护分路径 | 8,536 / 8,616 / 8,638 | 2,981 / 3,123 / 3,663 | 15 / 16 / 18 |
| 原历史保护 | 8,522 / 8,606 / 8,632 | 3,034 / 3,092 / 3,682 | 15 / 16 / 18 |
| 相位补偿 | 7,937 / 7,622 / 6,744 | 4,405 / 4,935 / 5,898 | 21 / 42 / 267 |

**检出。** 三档相位补偿检出率分别为 36.91%、35.44%、31.36%，相对原历史保护的差为 −2.72、−4.58、−8.78 个百分点。0.70 到 0.85 的这项配对差在 6/8 组下滑，每组 12 个初相等权后中位变化为 −5.71 帧/224。0.85 档在 150°、180°、210° 的八组合计分别多检出 7、43、14 帧。180° 有 6/8 组改善，配对中位数为 +9.5 帧/224，范围 −22 至 +23 帧。这是 12 个已测初相中一致性最高的测点。

**误吸收。** 三档相位补偿误吸收率为 20.48%、22.95%、27.43%，高于原历史保护 6.38、8.57、10.31 个百分点。0.70 到 0.85 的相对误吸收增加见于 5/8 组，各组整周均值的中位变化为额外 6.50 帧/224。0.85 档在 96 个组与角度组合中有 93 个比原保护多误吸收，180° 也有 7/8 组误吸收增加。

**局部虚警。** 相位补偿的独立无目标局部虚警率为 0.01379%、0.02757%、0.17529%。0.70 到 0.85 翻倍，每组配对的计数差依次为 +1、+5、+3、+5、+3、−2、0，中位数 +3/19,040。四个漂移场景的合计计数均增加。0.85 到 1.00 再增 225 个且 8/8 组增加。0.85 档相位补偿比原保护多虚警的组数为 7/8，八组均低于单参考。前期三档的相位补偿、原历史保护及未保护分路径均分别为 50、52、55/65,280。保留含目标历史图并移除当前主目标后，三档相位补偿的后期局部标记为 230、421、2,752 个，原历史保护为 156、168、192 个，分母均为 1,827,840 个局部单元评估。0.85 档的相对标记增量由 74 升至 253 个，7/8 组扩大。两种分母对应不同试验；后者包含同组跨初相的重复配对。中间档已出现可观测退化，两个局部指标的大部分计数增量都出现在 0.85 到 1.00 之间。这个判断限于已测三档和这八组模拟序列。

**验证与复现。** 实际以两个进程调用 `measure_middle` 跑第 1–4、5–8 组，再用 `compare_midpoint` 合并。三档按随机组、漂移、时间窗、方法及适用的初相核对唯一键和分母，新增 5,376 条场景记录、448 条无目标虚警记录，三档共 1,338 条分布汇总。两端档的汇总与上轮逐字段一致。0.85 首帧目标旋转角与 0.70 档在 $10^{-10}$ 度以内一致。用距离 Gram 矩阵和直接环窗 CFAR 独立复算八组全部 448 条无目标虚警，以及 0° 和 180° 的 512 条误吸收与 896 条移除目标后局部标记，计数逐项一致。检查确认检出与歧义命中的计数恒等式及虚警率分母，仓库 20 项单元测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU，基础 Git HEAD 为 `02272eb`。新入口及共享采样入口的 SHA-256 分别为 `04bb7d5482b8abda77fef16600852372e20af00540a3a8603bffb3b2673ea18d`、`bf4f63c0ae55cc1d56fb918b172b6a94bdbbfc347b18b6899a7be930c089b56b`，原补偿入口为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。端点归档的场景记录和虚警文件 SHA-256 分别为 `81f0f703225220f32934afccafeec4464a0b976e10aa9809b4a044b6ec855050`、`c1da37f9fa6f875a45904200bcb45d1670385c3c48a6b73b21667346a9594604`。下列单进程命令按相同组和档位复现。

[运行脚本](phase6/ofdm_isac_coherence_midpoint.py) · [0.85 场景级配对数据](phase6/isac_coherence_midpoint_metrics.csv) · [0.85 局部虚警](phase6/isac_coherence_midpoint_false_alarms.csv) · [三档方法与相位分布](phase6/isac_coherence_midpoint_summary.csv)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_coherence_midpoint.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 完全混叠下的 0.925 相干功率补测

**配对条件。** 只补跑相干功率占比 $\rho=0.925$，使用已验证的 0.85、1.00 归档作为配对端点。沿用上节 2.008 m/s 初始共格目标、0.85 Doppler 格展宽、3.1 ms 帧起点间隔、相同 OFDM 帧及 512 帧空场标定。四个场景的路径错位为 0.25、1.125、1.50 格和 1.50 格中间路径反向。保持 ±1 Doppler 列的帧间斜率完全混叠、+3 dB 逐帧参考杂波功率，以及原相位补偿和各基线。12 个等权初相取 0°–330°，步长 30°。PCG64 根种子为 20261219，第 $j=1,\ldots,8$ 组使用配对的噪声 $(28,j)$ 和抖动 $(61,j)$ 子流，波形和标定子流为 24、62、63。通过 $\rho=\mathrm{sinc}^2(q)$ 缩放同一相位抖动底样，0.85、0.925、1.00 对应 $q$ 为 0.220450、0.153339、0。各档首帧杂波相位、零 Doppler 列和逐帧各 Doppler 列的距离积分功率保持一致。

表内计数按 **0.85 / 0.925 / 1.00** 排列，仅取后期第 65–120 帧。每档确认检出和大于 1 dB 的误吸收均为 21,504 个目标帧评估。独立无目标虚警每档评估 152,320 个局部单元。保留含目标的历史图、移除当前低速主目标后，局部标记每档评估 1,827,840 个单元，包含同组重复的跨初相配对。

| 方法 | 确认检出帧 | 误吸收帧 | 独立无目标虚警 | 移除当前目标后的局部标记 |
| --- | ---: | ---: | ---: | ---: |
| 原 CA-CFAR | 12,430 / 12,440 / 12,491 | — | 1,866 / 1,870 / 1,870 | 22,392 / 22,452 / 22,452 |
| 去均值 | 16,260 / 16,250 / 16,449 | — | 2,150 / 2,164 / 2,148 | 25,776 / 25,932 / 25,764 |
| 固定图 | 3 / 0 / 4 | — | 1,783 / 1,779 / 1,770 | 21,384 / 21,348 / 21,228 |
| 单参考 | 14,788 / 14,741 / 14,742 | 0 / 0 / 0 | 715 / 717 / 715 | 8,580 / 8,584 / 8,573 |
| 未保护分路径 | 8,616 / 8,632 / 8,638 | 3,123 / 3,425 / 3,663 | 16 / 18 / 18 | 168 / 192 / 192 |
| 原历史保护 | 8,606 / 8,623 / 8,632 | 3,092 / 3,423 / 3,682 | 16 / 18 / 18 | 168 / 192 / 192 |
| 相位补偿 | 7,622 / 7,372 / 6,744 | 4,935 / 5,441 / 5,898 | 42 / 78 / 267 | 421 / 802 / 2,752 |

**两种局部虚警的组间一致性。** 下表是相位补偿在较高档减去较低档的后期计数。独立无目标虚警在每组四场景只计一次，分母为 19,040。移除当前目标后按每组 12 个初相等权加总，分母为 228,480。

| 局部指标 | 0.85 → 0.925 的第 1–8 组增量 | 增 / 平 / 降 | 0.925 → 1.00 的第 1–8 组增量 | 增 / 平 / 降 |
| --- | --- | ---: | --- | ---: |
| 独立无目标虚警 | +7、+3、0、+5、+6、+4、+9、+2 | 7 / 1 / 0 | +28、+18、+46、+15、+40、+15、+13、+14 | 8 / 0 / 0 |
| 移除目标后的局部标记 | +60、+52、+11、+38、+78、+14、+101、+27 | 8 / 0 / 0 | +372、+92、+529、+145、+320、+110、+196、+186 | 8 / 0 / 0 |

0.925 档的独立无目标局部虚警率已由 0.02757% 升至 0.05121%，1.00 档进一步升至 0.17529%。减去同组原历史保护的计数变化后，低段仍有 6 组增加、2 组持平，高段八组均增加。移除当前目标后的局部标记在两段均有 8/8 组原始计数和相对原保护的计数差同时上升。低段有 86/96 个组与初相组合标记增加、9 个持平、1 个下降，高段 96 个均增加。独立无目标虚警拆到组与漂移组合时，两段的增/平/降分别为 19/11/2、26/5/1。两项指标分别有 189/225 和 1,950/2,331 的计数增量发生在 0.925 至 1.00。前期独立无目标虚警在三种分路径方法均为 52、53、55/65,280。后期 0.925 档相位补偿的两种局部计数在八组仍均低于单参考。这些结果表明，组间上升方向在 0.925 已趋同，增量最大的区间仍靠近完全相干。

**检出与误吸收。** 相位补偿检出率为 35.44%、34.28%、31.36%，相对原历史保护低 4.58、5.82、8.78 个百分点，两段的配对差各有 6/8 组继续下降。0.925 档的 180° 仍有 6/8 组多检出，八组合计比原保护多 63 帧。同时，相位补偿的误吸收率逐档为 22.95%、25.30%、27.43%，相对原保护多 8.57、9.38、10.31 个百分点。从 0.85 到 0.925，误吸收原始计数 7 组增加、1 组持平，扣除原保护变化后 5 组增、3 组减。180° 虽然检出增加，仍有 7/8 组比原历史保护误吸收更多。

**验证与复现。** 两个进程分别调用 `measure_high` 跑第 1–4、5–8 组，以 `compare_high` 合并。验证 5,376 条新增场景记录与 448 条无目标虚警记录在三档逐行匹配随机组、场景、时间窗、方法、适用的初相和分母。0.925 与 0.85 的首帧目标旋转角在 $10^{-10}$ 度以内一致。以距离 Gram 矩阵和直接环窗 CFAR 独立复算全部 448 条无目标虚警、0° 和 180° 的 512 条误吸收及 1,536 条移除当前目标后的局部标记计数。后者覆盖两个锚定角度的全部方法，并覆盖两种历史保护在所有 12 个角度的后期结果。计数均逐项一致。逐行复核三档 400 条组级汇总、确认检出计数恒等式和率值分母。仓库 20 项单元测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU，基础 Git HEAD 为 `02272eb`。新入口 SHA-256 为 `1f2036344811657795e2fac12809d873055e35f73b8a71fdc956eba317dabc39`，共享采样与原相位补偿入口分别为 `bf4f63c0ae55cc1d56fb918b172b6a94bdbbfc347b18b6899a7be930c089b56b` 和 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。0.85 归档的场景记录与无目标虚警 SHA-256 分别为 `f60bccb83142bf923c91d8941d32ea5ffc99e90c758fda1266a25f4db8e0f756`、`4e544b5e3722ab60863fa6cfab6b51ed3392b9e9cefbC863ab04ad24f5806214`，1.00 数据沿用上节记录的两端档归档。

[运行脚本](phase6/ofdm_isac_high_coherence_replicates.py) · [0.925 场景数据](phase6/isac_high_coherence_replicates_metrics.csv) · [0.925 无目标虚警](phase6/isac_high_coherence_replicates_false_alarms.csv) · [三档逐组配对结果](phase6/isac_high_coherence_replicates_groups.csv)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_high_coherence_replicates.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 完全混叠下的杂波首帧复相位扫描

**配对条件。** 在 $\rho=0.925$ 和 $1.00$ 两档扫非零 Doppler 杂波的共同首帧相位偏移 $\psi\in\{0°,90°,180°,270°\}$。对每个非零 Doppler 列、每条路径的全序列杂波应用 $C_\psi[t]=e^{j\psi}C[t]$。这样改变首帧复相位，同时保持跨帧斜率、抖动和路径间相对相位。零 Doppler 分量保持固定。每个场景以偏移后的首帧杂波为锚，重新设置目标直达径与杂波的相对初相，仍取 0°–330° 的 12 个等权测点。该扫描覆盖共同旋转的四个测点，路径间相对复相位属于另一变量。

沿用 2.008 m/s 初始共格目标、四个独立漂移场景、0.85 Doppler 格展宽、3.1 ms 帧起点间隔、±1 Doppler 列完全斜率混叠、逐帧 +3 dB 杂波参考功率和固定 512 帧空场标定。保留共享 OFDM 帧、七种方法及原相位补偿。PCG64 根种子为 20261219。第 $j=1,\ldots,8$ 组在所有外层偏移及两档相干功率之间复用噪声 $(28,j)$ 与杂波相位抖动 $(61,j)$ 子流，波形及标定使用 24、62、63。0° 偏移读取上一轮两档配对归档，新跑其余三个偏移。

下表为相位补偿在第 65–120 帧的结果。箭头表示 **0.925 → 1.00**。每个偏移与相干档的分母依次为 21,504 个目标帧评估、21,504 个目标帧评估、152,320 个局部单元及 1,827,840 个局部单元评估。最后一列保留含主目标的历史图，只移除当前帧的低速主目标，并包含组内跨初相的重复配对。

| 杂波首帧偏移 | 确认检出帧 | 大于 1 dB 的误吸收帧 | 独立无目标局部虚警 | 移除当前目标后的局部标记 |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 7,372 → 6,744 | 5,441 → 5,898 | 78 → 267 | 802 → 2,752 |
| 90° | 7,219 → 7,025 | 5,959 → 5,972 | 80 → 233 | 858 → 2,533 |
| 180° | 7,403 → 7,283 | 5,610 → 6,175 | 78 → 256 | 782 → 3,026 |
| 270° | 8,159 → 7,275 | 4,859 → 6,048 | 79 → 224 | 927 → 2,436 |

**局部虚警的组间一致性。** 两种局部计数在四个测点各有 8/8 组增加。扣掉相同偏移及随机组中原历史保护的计数变化后，两种增量在全部 32 个偏移与组的配对中仍为正。独立无目标虚警原始增量为每组 +6 至 +46/19,040，移除当前目标后的局部标记为 +92 至 +529/228,480。两档、四个偏移下的相位补偿局部计数均低于同组单参考。四个偏移改变了增量的大小，组间上升方向在已测设置中一致。跨偏移重复使用同一批八组子流。

**检出。** 相位补偿的整周确认检出在四个偏移下均随相干功率升高而减少，按组拆开为 22/32 个配对减少、10/32 个增加。180° 杂波偏移下，5/8 组多检出，合计少 120 帧。相对原历史保护，四个偏移整周合计在两档都少检出。270° 杂波偏移且目标相对初相为 180° 时，两档均有 7/8 组比原保护多检出，合计分别多 107 与 100 帧。这一测点的收益与整周结果并存。

**误吸收。** 相位补偿的整周误吸收在四个偏移下均增加，按组拆开为 23/32 个增加、1/32 个持平、8/32 个减少。90° 偏移的合计只增 13 帧，270° 偏移增 1,189 帧。扣除原历史保护的同组变化后仍有 22/32 个配对的误吸收增量为正。原历史保护在四个偏移的合计误吸收分别为 3,423 → 3,682、3,905 → 4,046、3,729 → 3,679、2,507 → 2,861 帧，显示补偿与原保护均受共同首相影响。

**验证与复现。** 实际以三个进程分别调用 `measure_offset` 跑 90°、180°、270°，各跑两档相干功率与八组，再用 `collect_offsets` 合并。原补偿评分继续使用原实现。核对逐帧功率、零 Doppler 列以及 $10^{-10}$ 度的相位偏移容限。新增 32,256 条场景记录和 2,688 条独立无目标虚警，合并归档后分别为 43,008 和 3,584 条，逐组配对表为 1,600 行。0° 归档逐字段一致。用距离 Gram 矩阵和直接环窗 CFAR 独立核对 3,584 条无目标虚警、24,576 条误吸收及 12,288 条移除当前目标后局部标记的计数和分母。后者覆盖两个锚定相对初相的全部方法及两种历史保护的全初相后期结果。独立计数全部吻合，并复核确认检出计数恒等式。仓库 20 项单元测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU，基础 Git HEAD 为 `02272eb`。实验入口 SHA-256 为 `475877a15be6a57c202bba3eb84a4101b1a8bedcf9e1dcad2573f7d873ff8f20`，新增相位参数的共享采样入口为 `89c886cda0e42035a8c2bf221c9a40e87051ffecc254cea8cff1bf50d0e857fb`，原补偿入口仍为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。0.925 档归档的场景记录及无目标虚警 SHA-256 分别为 `1d75de37d260356caf6d35de9ab9384b64380aeb7cdea3892c19e388a5c492b2`、`06320a3f1390d23d39e1051784e555ba184257152cb68554a5c4977336736cea`，1.00 档使用先前记录的两端档归档。

[运行脚本](phase6/ofdm_isac_clutter_initial_phase_replicates.py) · [场景级配对数据](phase6/isac_clutter_initial_phase_replicates_metrics.csv) · [独立无目标虚警](phase6/isac_clutter_initial_phase_replicates_false_alarms.csv) · [七种方法逐组对照](phase6/isac_clutter_initial_phase_replicates_groups.csv) · [两种局部计数的配对增量图](phase6/isac_clutter_initial_phase_replicates_local_changes.png)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_clutter_initial_phase_replicates.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 完全混叠下的低速目标跨帧距离走动

**配对条件。** 使用上一轮全部四个杂波共同首相偏移（0°、90°、180°、270°）、0.925 和 1.00 相干功率、八组随机序列、四个独立漂移场景与 12 个等权目标相对初相，保留 +3 dB 参考杂波功率、0.85 Doppler 格展宽、120 个共享 OFDM 帧、3.1 ms 帧起点间隔、512 帧空场标定及原相位补偿。±1 Doppler 列的载波帧间斜率仍按完全混叠设置。PCG64 根种子为 20261219，组 $j$ 使用相同的 $(28,j)$ 噪声和 $(61,j)$ 抖动子流，波形及标定沿用 24、62、63。固定距离结果读取上一轮归档，弱快目标沿用其固定重放模型。

**距离模型。** 主径及次径的等效径向速度分别为 +2.007539 和 −2.007539 m/s。对两条路径各自按 $R_p[j]=R_p[0]-v_p jT_f$ 更新帧中点距离，$T_f=3.1$ ms，$j=0,\ldots,119$。以 $2(R_p[j]+v_p t_{\rm mid})/c$ 为该帧起始时延，调用 Phase 5 的 `moving_grid` 计算帧内时变时延与 Doppler，再乘上一轮的载波跨帧相位 $e^{j2\pi(2v_p/\lambda)jT_f}$。保留原双径 tap 与共同增益，首帧与固定距离模型对齐。主径从 87.829822 m 变为 87.089241 m，末帧走动 −0.740581 m（−0.303552 个距离格）；次径从 95.154323 m 变为 95.894904 m。逐帧主目标双径总功率相对固定距离同帧的变化为 −0.000562 至 +0.000568 dB。

检出仍使用原全局两峰筛选和一格椭圆关联条件，并以当帧移动的四路径真值中的相应位置评分。误吸收仍比较含主目标与配对移除主目标历史更新图对孤立主目标功率的权重，真值门跟随主径距离。第一帧的椭圆门实际含四个格点，后续 119 帧各含两个格点。因此本实验的检出和误吸收比较对应连续距离包络变化及动态评分门的联合场景。独立无目标控制没有主目标，读取既有配对归档并独立复算所有计数。

下表为相位补偿后期第 65–120 帧的计数，每格按 **固定距离 → 距离走动** 排列。每行检出及大于 1 dB 的误吸收各评估 21,504 个目标帧，独立无目标虚警分母为 152,320 个局部单元，移除当前目标后的局部标记分母为 1,827,840 个局部单元评估（包含同组重复的跨初相配对）。

| 杂波首相偏移 | 相干功率 | 确认检出帧 | 误吸收帧 | 独立无目标虚警 | 移除当前目标后的局部标记 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0° | 0.925 | 7,372 → 8,356 | 5,441 → 3,030 | 78 → 78 | 802 → 921 |
| 0° | 1.00 | 6,744 → 8,885 | 5,898 → 3,975 | 267 → 267 | 2,752 → 4,113 |
| 90° | 0.925 | 7,219 → 8,332 | 5,959 → 3,076 | 80 → 80 | 858 → 943 |
| 90° | 1.00 | 7,025 → 8,875 | 5,972 → 4,323 | 233 → 233 | 2,533 → 4,019 |
| 180° | 0.925 | 7,403 → 8,427 | 5,610 → 3,197 | 78 → 78 | 782 → 920 |
| 180° | 1.00 | 7,283 → 9,368 | 6,175 → 4,097 | 256 → 256 | 3,026 → 4,248 |
| 270° | 0.925 | 8,159 → 8,913 | 4,859 → 3,186 | 79 → 79 | 927 → 1,031 |
| 270° | 1.00 | 7,275 → 9,604 | 6,048 → 4,451 | 224 → 224 | 2,436 → 4,006 |

**检出优势反转。** 四个杂波偏移等权汇总，0.925 档的相位补偿确认检出率由 35.06% 升至 39.56%，1.00 档由 32.93% 升至 42.70%。原历史保护在走动下的两档分别为 30.09% 和 30.42%，相位补偿由固定距离的劣势转为分别领先 9.47 和 12.28 个百分点。两档相位补偿的相对检出优势比固定距离在 32/32 个偏移与随机组配对中均扩大，绝对检出分别在 24/32 和 32/32 个配对中增多。加入走动的两档，各有 29/32 个配对的整周检出高于原历史保护。目标相对初相 120° 时，四个杂波偏移在两档均有 8/8 组多检出。相干功率从 0.925 提升至 1.00 后，走动模型检出在 25/32 个配对进一步增加。相位补偿的绝对检出仍在两档及四偏移的每组低于单参考方法。

**误吸收优势反转。** 四偏移等权后，0.925 档相位补偿误吸收率由 25.42% 降至 14.52%，1.00 档由 28.01% 降至 19.58%。走动模型的原历史保护误吸收率分别为 27.23% 和 28.47%。相位补偿的误吸收相对原保护在 0.925 档全部 32 个配对减少，1.00 档有 31 个减少、1 个增加。走动模型自身从 0.925 到 1.00 时，仍有 29/32 个配对误吸收增加。

**两种局部虚警一致性。** 独立无目标计数与固定距离逐项一致，升至 1.00 时相位补偿在全部 32 个配对仍增加。保留历史图并移除当前主目标后的局部标记，从 0.925 到 1.00 的原始计数及相对原保护的计数差同样在 32/32 个配对增加，原始增量范围为每组 +227 至 +637/228,480（固定距离为 +92 至 +529）。相较固定距离，0.925 档的这项计数有 21/32 个配对增加、11 个减少，合计由 3,369 增至 3,815；1.00 档则全部 32 个配对增加，合计由 10,747 增至 16,386。两种局部指标在两档和四偏移的全部组仍低于单参考。组间上升方向在引入走动后保持，完全相干档含目标历史的局部标记增量进一步放大。四个偏移共享同一批八组序列。

**验证与复现。** 实际按 `measure_motion` 分三个进程完成 64 个偏移、相干档和随机组组合，`collect_motion` 合并 43,008 条走动记录及 1,600 条七方法逐组配对结果。核对与固定距离逐行相同的场景、分母及首帧相对相位，误差容限 $10^{-10}$ 度。独立距离 Gram 矩阵及直接环窗计算复核 3,584 条无目标虚警、24,576 条误吸收与 12,288 条移除当前目标后的局部标记（含两种历史保护全初相后期结果），均逐项一致。为了缩短运行时间，走动评分只对需要的 CUT 计算相同 CA-CFAR 训练环，并按原稳定排序和 NMS 计算候选峰是否位于全局前两名；历史拟合算法依旧调用原 `fit_histories`。检查 200 张全图 CFAR 与 800 次峰值归属、一个零走动组的完整 672 条归档结果、一个走动组的完整 672 条全图 CFAR 及全局峰值重放，全部一致（误吸收浮点值绝对容限 $10^{-10}$ dB）。22 项仓库单元测试通过，包括新增的距离符号及稀疏评分回归测试。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU，基础 Git HEAD 为 `02272eb`。新实验入口 SHA-256 为 `44544f8ff9efd2de09acf5518f2afa3a01853eb3c9b21528abb1b4f0cf7b317b`，运动评分模块为 `2382fbce96c5710199db3c6b58681afe69f9fb6ab77b462f35d41f5d5b920f07`，共享采样入口为 `4cbbaaf2459aa76afdc9a9ca9e0f63e8a69a3a1078adbcd647ae3d5a50f4cda2`，相位扫描评分行输出入口为 `e34e0d210b7e90200e0e2e773765bde1e9904f3ffb12a1d813fb9eceb27f1856`，原相位补偿入口仍为 `f1356d6057210ded150eb811bc90aa8fb42cb2ec74f8298edebef32cfd493a55`。固定距离归档场景及无目标文件分别为 `813e177a0ca31b4aa3bad3abb0b5d32152ec6264dc7682aa6c6c6bffd7ec756f` 与 `1be359f17f39ee3b7aa34ce38466841d81e8debeBA9f7993cf45b9bc5cec9f2c`（均为 SHA-256）。

[运行脚本](phase6/ofdm_isac_interframe_range_walk.py) · [逐帧目标轨迹](phase6/isac_interframe_range_walk_trajectory.csv) · [走动场景数据](phase6/isac_interframe_range_walk_metrics.csv) · [固定与走动逐组配对](phase6/isac_interframe_range_walk_groups.csv) · [配对变化图](phase6/isac_interframe_range_walk_comparison.png)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_interframe_range_walk.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 固定距离与走动回波上的静态/动态真值门 2×2 分解

**配对条件与 2×2 因子设计。** 完全沿用上一轮同一批随机序列（PCG64 根种子 20261219，第 $j=1,\ldots,8$ 组噪声子流 $(28,j)$ 与杂波相位抖动子流 $(61,j)$，共享帧及标定子流 24、62、63）、120 个共享 OFDM 帧（28 GHz、512 子载波、120 kHz 间隔、256 符号、128 点 CP、−34 dB 感知参考 SNR、−6 dB 弱主功率差、512 帧空场标定、3.1 ms 帧起点间隔）、四组独立杂波漂移（0.25、1.125、1.50 格错位与 1.50 格中间路径反向）、0.85 Doppler 格展宽、+3 dB 固定参考杂波功率、±1 Doppler 列完全混叠、四个杂波共同首相偏移（0°、90°、180°、270°）、12 个等权相对初相（0°–330°，步长 30°）、0.925 和 1.00 两档相干功率以及未经改动的原相位补偿算法（`fit_histories`，16–48 帧历史、256 点 FFT 搜索和原门限）。

在同一批物理回波（固定距离 `fixed` vs 跨帧距离走动 `walk`）与两套评分真值门（静态门 `static` vs 动态门 `dynamic`）上构成完整 2×2 因子对照：
- **静态真值门**：全部 120 帧固定为四格点 $\{(36,0),(36,+1),(36,+2),(37,+1)\}$（首帧 `(35,+1)` 的归一化椭圆平方距离为 $1+6.22\times 10^{-15}>1$ 而不入围，`(37,+1)` 为 $1-5.55\times 10^{-15}\le 1$ 而入围）。
- **动态真值门**：第 1 帧为同一四格点，第 2–120 帧因主径向距离格 35 走动（$-0.00255$ 至 $-0.303552$ 格）而恒收缩为两格点 $\{(35,+1),(36,+1)\}$。
- **四单元来源**：`固定回波+静态门`（FS）与 `走动回波+动态门`（WD）读取既有配对归档；本轮在共享噪声、杂波和历史拟合上补算全部两个交叉单元——`固定回波+动态门`（FD）与 `走动回波+静态门`（WS），各 43,008 条场景记录。记相位补偿相对原历史保护的指标优势为 $A(e,g)$（检出取 `NEW − OLD`，误吸收减少取 `OLD − NEW`，正值表示相位补偿更优），总反转 $A(\mathrm{WD})-A(\mathrm{FS})$ 按双路径与对称 Shapley 主效应 $\bar\Delta_{\rm gate}=\frac12[(A_{\rm FD}-A_{\rm FS})+(A_{\rm WD}-A_{\rm WS})]$、$\bar\Delta_{\rm echo}=\frac12[(A_{\rm WS}-A_{\rm FS})+(A_{\rm WD}-A_{\rm FD})]$ 及交互项 $(A_{\rm WD}-A_{\rm WS})-(A_{\rm FD}-A_{\rm FS})$ 精确分解。

下表汇总后期第 65–120 帧在四个杂波偏移等权合并后的结果（每档相干功率分母为 86,016 个目标帧评估；表中为相位补偿相对原历史保护的配对优势，正值表示相位补偿领先）。

| 指标与相干功率 | FS（固定+静态） | FD（固定+动态） | WS（走动+静态） | WD（走动+动态） | 总反转 WD−FS | 纯门效应（固定 / 走动） | 纯回波效应（静态 / 动态） | Shapley 占比（回波 / 门） | 交互项 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 检出优势 0.925 | −4,230 (−4.92 pp) | −3,839 (−4.46 pp) | +6,848 (+7.96 pp) | +8,143 (+9.47 pp) | +12,373 (+14.38 pp) | +391 (3.16%) / +1,295 (10.47%) | +11,078 (89.53%) / +11,982 (96.84%) | 93.19% / 6.81% | +904 (+7.31%) |
| 检出优势 1.00 | −6,159 (−7.16 pp) | −4,092 (−4.76 pp) | +6,508 (+7.57 pp) | +10,562 (+12.28 pp) | +16,721 (+19.44 pp) | +2,067 (12.36%) / +4,054 (24.24%) | +12,667 (75.76%) / +14,654 (87.64%) | 81.70% / 18.30% | +1,987 (+11.88%) |
| 误吸收减少 0.925 | −8,305 (−9.66 pp) | −8,305 (−9.66 pp) | +13,735 (+15.97 pp) | +10,929 (+12.71 pp) | +19,234 (+22.36 pp) | 0 (0.00%) / −2,806 (−14.59%) | +22,040 (114.59%) / +19,234 (100.00%) | 107.29% / −7.29% | −2,806 (−14.59%) |
| 误吸收减少 1.00 | −9,825 (−11.42 pp) | −9,825 (−11.42 pp) | +9,589 (+11.15 pp) | +7,641 (+8.88 pp) | +17,466 (+20.31 pp) | 0 (0.00%) / −1,948 (−11.15%) | +19,414 (111.15%) / +17,466 (100.00%) | 105.58% / −5.58% | −1,948 (−11.15%) |

**检出优势反转的成因与门效应机制。** 保持静态真值门不变、仅把回波换成距离走动（FS → WS）时，相位补偿相对原历史保护的确认检出优势已在两档均由负转正（0.925：−4.92 → +7.96 pp，32/32 个偏移与随机组配对提升，WS 领先占 29/32；1.00：−7.16 → +7.57 pp，32/32 配对提升，WS 领先占 26/32）。相反，保持固定距离回波不变、仅换动态门（FS → FD）时，两档仍维持净劣势（−4.46 与 −4.76 pp）。因此**检出优势反转的主因是物理距离走动回波本身**（Shapley 贡献 93.19% 与 81.70%）：走动使原历史保护检出由 34,383 / 34,486 骤降至 25,263 / 25,493 帧，而相位补偿由 30,153 / 28,327 升至 32,111 / 32,001 帧。

同时，动态真值门对检出优势确实提供**次要正向增益**（Shapley 贡献 6.81% 与 18.30%，且存在正交互项 +904 与 +1,987 帧），在完全相干档更明显（FD−FS 在 32/32 配对为正，WD−WS 在 31/1/0 配对为正）。拆解 `raw / removed_gate / ambiguous` 可明确其机制：1.00 档下相位补偿在静态四格点（含零多普勒 `(36,0)` 及 `(36,+2)`、`(37,+1)`）触发大量目标移除后门内误检（FS：`removed_gate=3,010`、`ambiguous=2,947`；WS：`removed_gate=5,387`、`ambiguous=5,015`），收缩至动态两格点 $\{(35,+1),(36,+1)\}$ 后歧义帧分别锐减至 691 与 831 帧（减 2,256 与 4,184 帧），且走动回波在 `(35,+1)` 额外带来 +547 帧 `raw` 检出；而原历史保护的 `removed_gate` 极少（FS 26、FD 2、WS 34、WD 65 帧），故动态门对相位补偿的确认检出提升显著大于原历史保护。四个杂波偏移分别检验均一致。另在原 CA-CFAR 上，从静态门剔除强直流杂波格 `(36,0)` 使固定距离确认检出由 50,055 跳升至 67,499 帧（0.925 档），进一步印证静态门含 `(36,0)` 的歧义效应。

**误吸收优势反转完全由走动回波驱动，动态门反而削弱优势。** 在固定距离回波上，后期第 65–120 帧主目标功率有 $>99.999\%$ 集中在 `(36,+1)`（`(35,+1)` 功率占比仅 $5.05\times 10^{-10}$），该格点同属两套真值门，故固定回波上切换评分门对全部 86,016 帧的误吸收计数影响为严格零（0/32/0 配对变化）。引入走动回波后，保持静态门（WS）时原历史保护误吸收由 13,564 / 14,268 激增至 26,822 / 27,765 帧，而相位补偿由 21,869 / 24,093 降至 13,087 / 18,176 帧，优势已全面反转（32/32 配对均为正，+15.97 与 +11.15 pp）。再切换至动态门（WS → WD）时，因走动主目标在后期已有 3.67%–15.96%（均值 8.95%）的动态门功率泄漏到 `(35,+1)`，按两格点加权衰减使原历史保护超 1 dB 误吸收减少 3,404 / 3,278 帧，多于相位补偿的 −598 / −1,330 帧，反而使相位补偿的相对误吸收优势缩小 2,806 帧（0/0/32 配对，−14.59%）与 1,948 帧（3/0/29 配对，−11.15%）。前期第 1–24 帧在两档下均未出现检出优势反转（0.925：`NEW` 3,242/3,242/3,163/3,163 对 `OLD` 4,135/4,135/4,025/4,025）。

**两种局部虚警复查。** 两项局部指标均与目标评分真值门无关：
- **独立无目标局部虚警**（四偏移合计每档 609,280 个后期局部单元）：在全部四个 Echo×Gate 单元严格一致，相位补偿在 0.925 → 1.00 为 315（0.05170%）→ 980（0.16085%），全部 32/32 配对增加（+665），原历史保护为 62 → 60，单参考为 2,828 → 2,838（相位补偿在全部组低于单参考）。前期三种分路径方法在两档分别为 219 与 222。
- **保留含目标历史图并移除当前主目标后的局部标记**（四偏移合计每档 7,311,360 个后期局部单元评估，含组内跨初相重复配对）：实测全部 43,008 条 `FD` 记录与 `FS` 归档逐行一致，全部 43,008 条 `WS` 记录与 `WD` 归档逐行一致（门效应严格为 0）。仅由走动回波引起的变化在相位补偿上为 0.925 档 3,369 → 3,815（+446，21/0/11 配对）和 1.00 档 10,747 → 16,386（+5,639，32/0/0 配对）；0.925 → 1.00 的增幅在固定（+7,378）与走动（+12,571）两种回波下均有 32/32 配对增加，且全组低于单参考（33,869 → 33,993 与 33,864 → 33,994）。

**验证与复现。** 实际按 `(offset, coherence)` 启动 8 个进程并行调用 `measure_cross_gates` 完成全部 64 组双交叉条件（总耗时 971.8 s），由 `collect_decomposition` 合并并校验：86,016 条交叉记录（`FD` 与 `WS` 各 43,008 条）与对应归档逐行核对场景设计、首帧旋转角（容限 $10^{-10}$ 度）、`removed_local_flags` 严格不变性及 `confirmed == raw - ambiguous` 恒等式；1,600 条逐组配对与 250 条汇总记录核对精确 2×2 恒等式。探针帧逐位核对 `score_from_power` 与原 `fit.score`（`assert_array_equal`）及 `SparseCFAR` 与全图 CFAR 一致性，并在第 1 组（0°、0.925）核对缓存与未缓存结果逐项一致。另用独立 Dirichlet-sinc 距离响应公式与直接环窗 CFAR（不调用 `SparseCFAR`）跨全部 4 个偏移、2 档相干功率、第 1/8 组、4 漂移与 0°/180° 锚定初相独立复算 1,536 条误吸收（计数精确、均值与最大值容限 $10^{-10}$ dB）、512 条移除当前目标后局部标记及 192 条独立无目标虚警，全部逐项吻合。新增 [2×2 分解回归测试](tests/test_phase6_gate_decomposition.py)，全仓 25 项单元测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU（20 逻辑核心），基础 Git HEAD 为 `02272eb`。新实验入口 SHA-256 为 `53bf0e62e24ac15e462123e7a8df10b1c329f87761b8384052b074d3ff11aa17`，沿用的运动评分、共享采样、相位评分及原相位补偿入口 SHA-256 与上节一致；依赖的固定归档场景/无目标 CSV 及走动归档场景 CSV SHA-256 分别为 `813e177a0ca31b4aa3bad3abb0b5d32152ec6264dc7682aa6c6c6bffd7ec756f`、`1be359f17f39ee3b7aa34ce38466841d81e8debeba9f7993cf45b9bc5cec9f2c`、`98bd6b84cb1dca456be1b83dbb356a7267c363f14274cef6aa6bed6959093bc2`；新增产物 `fixed_dynamic`、`walk_static`、`groups`、`summary` CSV 的 SHA-256 分别为 `2eac1de4e2ee5353b4e05c5c5fa13034532133f49f130ef3d1296fa24de5312b`、`c53461d0465000e8315954dcdf360354eda7656facc97a1f26be58b1e88b8f79`、`63feeb5a2654aa9a7da428c4ef7a0f7aeedf78b2aca416cf579af207907fc8ff`、`09f676c870a7d7bc1eddec28b8c012cafa429085e6c51fab443f1e326a72fc87`。下列单进程命令可完整复现。

[运行脚本](phase6/ofdm_isac_gate_decomposition.py) · [固定回波动态门数据](phase6/isac_gate_decomposition_fixed_dynamic_metrics.csv) · [走动回波静态门数据](phase6/isac_gate_decomposition_walk_static_metrics.csv) · [2×2 逐组配对分解](phase6/isac_gate_decomposition_groups.csv) · [2×2 汇总表](phase6/isac_gate_decomposition_summary.csv) · [2×2 因子分解图](phase6/isac_gate_decomposition_comparison.png)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_gate_decomposition.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 杂波锁定、路径配准失配与局部虚警激增的微观机制诊断

**配对条件与观测口径。** 完全沿用上一轮同一批随机序列（PCG64 根种子 20261219，第 $j=1,\ldots,8$ 组噪声 $(28,j)$ 与抖动 $(61,j)$，波形及标定 24、62、63）、120 个共享 OFDM 帧、四组独立漂移场景（`gap_0250` $(+0.50,+0.50,+0.75)$、`gap_1125` $(-0.375,+0.50,+0.75)$、`gap_1500` $(-0.75,+0.50,+0.75)$、`middle_reversed` $(+0.75,-0.75,+0.75)$）、四个杂波共同首相偏移（0°、90°、180°、270°）、12 个等权目标相对初相（0°–330°）、0.925 与 1.00 相干功率及原相位补偿算法（`fit_histories`）。在全部 64 组配对序列上，对无目标（`empty`）、固定距离回波（`fixed`）和走动回波（`walk`）三种输入、以及未保护分路径、原历史保护（`OLD`）和相位补偿（`NEW`）三种分路径方法，在后期第 65–120 帧统一量测：（1）补偿在三条杂波路径拟合行带（34–37、38–41、42–45）与 `±1` Doppler 列的触发率与混叠斜率命中率；（2）送入 `PathRegistration.fit` 的因果 `min(-1,+1)` 正杂波剖面保留比（`prof_ratio`）；（3）三条杂波路径的绝对漂移跟踪误差 $|\hat d_q-d_q|$（MAE、$\ge 0.25/\ge 0.50$ 格失配帧占比）及相对无目标历史的扰动误差 `PerturbMAE`；（4）两种局部虚警按互斥杂波路径归属（`path0`、`path01_overlap`、`path1`、`path2`）与 Doppler 偏移（`±1..±5`）及失配条件归因的精确拆解。

下表汇总四漂移、四首相偏移与八组合并后的后期统计（`empty` 每档 14,336 帧 / 609,280 局部单元；`fixed` 与 `walk` 每档 172,032 目标帧拟合评估 / 7,311,360 局部单元评估）。

| 输入与相干档 | 方法 | 局部虚警总数 | 失配 $\ge 0.25$ 格帧占比（虚警占比） | 路径 0/1/2 MAE（距离格） | 路径 0/1/2 PerturbMAE | `NEW` 任一列触发率（路径 0/1/2） | `NEW` `min(-1,+1)` 剖面保留比 |
| --- | --- | ---: | ---: | --- | --- | --- | --- |
| `empty` 0.925 | `OLD` | 62 (0.0102%) | 25.00% (12.9%) | 0.0410 / 0.0460 / 0.1221 | 0 / 0 / 0 | — | — |
| `empty` 0.925 | `NEW` | 315 (0.0517%) | 93.11% (98.7%) | 0.1795 / 0.2849 / 0.6928 | 0 / 0 / 0 | 96.1% / 93.1% / 73.1% | 0.1289 / 0.1368 / 0.1837 |
| `empty` 1.00 | `OLD` | 60 (0.0098%) | 27.41% (16.7%) | 0.0434 / 0.0478 / 0.1258 | 0 / 0 / 0 | — | — |
| `empty` 1.00 | `NEW` | 980 (0.1608%) | 99.00% (99.8%) | 0.3196 / 0.5173 / 0.8777 | 0 / 0 / 0 | 96.7% / 93.7% / 77.1% | 0.0587 / 0.0713 / 0.1362 |
| `fixed` 0.925 | `OLD` | 657 (0.0090%) | 19.25% (9.7%) | 0.0438 / 0.0489 / 0.1136 | 0.0293 / 0.0237 / 0.0226 | — | — |
| `fixed` 0.925 | `NEW` | 3,369 (0.0461%) | 90.16% (98.7%) | 0.1744 / 0.2703 / 0.6774 | 0.0641 / 0.0654 / 0.0303 | 96.1% / 93.1% / 73.1% | 0.1366 / 0.1453 / 0.1837 |
| `fixed` 1.00 | `OLD` | 620 (0.0085%) | 21.47% (3.5%) | 0.0474 / 0.0509 / 0.1175 | 0.0317 / 0.0256 / 0.0232 | — | — |
| `fixed` 1.00 | `NEW` | 10,747 (0.1470%) | 98.26% (99.8%) | 0.3081 / 0.4841 / 0.8697 | 0.1068 / 0.1050 / 0.0199 | 96.7% / 93.7% / 77.1% | 0.0665 / 0.0789 / 0.1362 |
| `walk` 0.925 | `OLD` | 820 (0.0112%) | 29.55% (36.8%) | 0.0842 / 0.0899 / 0.1241 | 0.0843 / 0.0813 / 0.0780 | — | — |
| `walk` 0.925 | `NEW` | 3,815 (0.0522%) | 92.98% (98.2%) | 0.1914 / 0.3119 / 0.6963 | 0.1016 / 0.1737 / 0.1834 | 97.7% / 94.6% / 76.5% | 0.1219 / 0.1303 / 0.1829 |
| `walk` 1.00 | `OLD` | 894 (0.0122%) | 32.69% (43.3%) | 0.0926 / 0.0960 / 0.1292 | 0.0925 / 0.0864 / 0.0811 | — | — |
| `walk` 1.00 | `NEW` | 16,386 (0.2241%) | 99.06% (99.9%) | 0.3859 / 0.5621 / 0.8782 | 0.2346 / 0.2990 / 0.1878 | 97.9% / 94.9% / 79.5% | 0.0553 / 0.0676 / 0.1332 |

**机制一：杂波锁定掏空 `min(-1,+1)` 剖面是 `0.925 → 1.00` 局部虚警暴增的直接成因。** 在 `empty` 纯杂波下，`NEW` 在三条杂波路径的 `±1` Doppler 单元中分别有 96.1%–96.7%、93.1%–93.7% 与 73.1%–77.1% 的 `(帧, 行)` 触发补偿，且 99.4%–100.0% 的触发直接锁定在混叠杂波斜率上（同期 `OLD` 触发率仅 0.1%–1.3%）。相干功率由 0.925 升至 1.00 消除杂波相位抖动后，被 `compensated_samples` 抵消后的残差送入 `PathRegistration.fit` 时，正 `min(-1,+1)` 杂波剖面保留比腰斩（路径 0/1/2 从 12.89%/13.68%/18.37% 塌陷至 5.87%/7.13%/13.62%），使 `NEW` 的三路配准 MAE 从 `(0.180, 0.285, 0.693)` 飙升至 `(0.320, 0.517, 0.878)` 距离格，$\ge 0.50$ 格严重失配帧由 59.70% 增至 85.38%（而 `OLD` 仅 0.04%）。由此背景图无法对准真实杂波，99.8%（978/980）的 1.00 档无目标局部虚警与 99.9% 的走动局部标记均发生在失配 $\ge 0.25$ 格帧上（其中 99.1% 与 98.6% 发生在 $\ge 0.50$ 格帧上）。

**空间与多普勒定位。** 1.00 档下 `NEW` 的局部虚警高度集中于 `±1` Doppler 列——`empty` 占 95.6%（937/980）、`fixed` 占 94.8%（10,187/10,747）、`walk` 占 96.5%（15,807/16,386），`|dv|>=3` 仅占 0.3%–0.6%；按路径拆解，最强杂波路径 0 与 `middle_reversed` 的路径 0/1 重叠行（行 37–38）合计贡献 75.4%（739/980，`empty`）、75.4%（8,105/10,747，`fixed`）与 82.1%（13,447/16,386，`walk`），其中 `walk` 1.00 档 `path01_overlap` 标记率达 1.0328%（`middle_reversed` 场景单占 5,005 次）。最弱的路径 2 虽配准 MAE 最大（0.878 格），因标定幅度弱，其局部标记率在 0.925→1.00 仅 0.0326%→0.0377%（`empty`）与 0.0353%→0.0393%（`walk`）。

**机制二：走动离格旁瓣同时污染 `-1/+1` 击穿 `profile.min(axis=1)`，同时解释 `OLD` 塌陷与 `NEW` 走动局部标记再增 +5,639。** 实测后期孤立目标在 `reg.rows × (-1,+1)` 的均值功率（相对噪声方差）：固定距离回波因主径 `(36,+1)` 与次径 `(39,-1)` 严格落于整数距离格，其余全部拟合行旁瓣均为 `0.000`，`min(-1,+1)` 天然把两列孤立目标隔绝在拟合之外（`OLD` 路径 0/1 `PerturbMAE` 仅 0.029–0.032 / 0.024–0.026）。走动离格后，双径产生宽带 Dirichlet-sinc 距离旁瓣，使主径（`+1`：行 35 达 2.891、行 37 达 1.058、行 38 达 0.325、行 39 达 0.155）与次径（`-1`：行 36 达 0.026、行 38 达 0.174、行 40 达 0.479）在相同距离行同时污染 `-1` 与 `+1` 两列，与强相干杂波干涉直接击穿 `min(-1,+1)`，令 `OLD` 路径 0/1 `PerturbMAE` 激增约 3 倍至 `(0.084–0.093, 0.081–0.086)`、路径 0 MAE 翻倍（0.044→0.084 / 0.047→0.093），从而在全部四场景放大 `OLD` 误吸收并压低检出。对于 `NEW`，斜率补偿虽剥离了大部分旋转目标分量从而在走动下反转检出与误吸收优势，但走动缓慢时变包络在已被掏空至仅剩 5.5%–6.8% 的杂波残差剖面上引入非平稳残余，使 `NEW` 1.00 档路径 0/1 MAE 进一步恶化（0.308→0.386、0.484→0.562）、`PerturbMAE` 翻倍以上（0.107→0.235、0.105→0.299），导致四个场景的 `walk` 局部标记全面上升（`gap_0250` 3,568→4,402、`gap_1125` 2,221→3,345、`gap_1500` 2,149→3,634、`middle_reversed` 2,809→5,005）。

**验证与复现。** 8 进程按 `(offset, coherence)` 并行完成全部 64 组诊断（总耗时 237.5 s），`collect_diagnosis` 合并 2,304 条分组场景记录、90 条汇总与 720 条空间-多普勒记录。全量校验 2,304 条记录的 `local_flags` 与既有归档（`isac_clutter_initial_phase_replicates_false_alarms.csv`、`isac_clutter_initial_phase_replicates_metrics.csv` 及 `isac_interframe_range_walk_metrics.csv`）逐场景逐方法精确一致，并核对全部 720 条空间-多普勒计数加总恒等式与失配归因单调性。新增 [机制诊断回归测试](tests/test_phase6_mismatch_diagnosis.py)，全仓 27 项单元测试通过。

环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1，本地 CPU（20 逻辑核心），基础 Git HEAD 为 `02272eb`。新脚本及产物 SHA-256：`ofdm_isac_mismatch_diagnosis.py` 为 `1532cf034ede003d55adfb1e43b37ee447fc881a27b0603d1c767301fe3e31a5`，`groups`/`summary`/`spatial` CSV 分别为 `ca606bff41a25d1b36517a1d7d53496ee62704cb5f8894d17bc4250b7d86afa5`、`a1cef09e3048a0c9583c8cc05576ec59d24942c9f1be19cd811ed9926932928c`、`3337fca2f6b22fbbdea370b1b38a450f5d5cece1075928cf2776c4794fd733a9`。下列单进程命令可完整复现。

[运行脚本](phase6/ofdm_isac_mismatch_diagnosis.py) · [分组场景诊断](phase6/isac_mismatch_diagnosis_groups.csv) · [机制汇总表](phase6/isac_mismatch_diagnosis_summary.csv) · [空间-多普勒拆解](phase6/isac_mismatch_diagnosis_spatial.csv) · [机制诊断图](phase6/isac_mismatch_diagnosis_comparison.png)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_mismatch_diagnosis.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 对称性门控相位斜率补偿与消融验证

**原理与严格无魔数门限。** 针对上节查明的“无条件斜率补偿锁定对称 `±1` 相干杂波并掏空 `min(-1,+1)` 剖面”根因，设计严格因果的 **$F$-比对称性门控相位斜率补偿**（`symmetry_gated_phase_slope_ca_cfar`，记作 `ASYM_F99`）。零均值多普勒展宽杂波在对称列 $(-1,+1)$ 具有近似相等的期望总功率 $\mu_-=\mu_+=1+c(r)$；在指数平滑系数 $\alpha=1/8$ 下，因果总功率估计 $S_c[r,t-1]=1+\mathrm{EMA}_c[r,t-1]$ 的精确有效样本数为 $K_{\rm eff}=(2-\alpha)/\alpha=15$，故纯杂波原假设 $H_0$ 下双列功率比 $S_+/S_-$ 与 $S_-/S_+$ 近似服从自由度为 $(2K_{\rm eff},2K_{\rm eff})=(30,30)$ 的 $F$ 分布，且对任意杂波幅度与噪声方差尺度严格不变。在显著性水平 $\alpha_{\rm sym}=0.01$ 下取精确分位数 $\tau_F=F_{0.99}(30,30)=2.385967$（灵敏度消融取 $\alpha_{\rm sym}=0.005$，即 $\tau_F=F_{0.995}(30,30)=2.627781$），仅当某列功率满足 $S_c[r,t-1]>\tau_F S_{\bar c}[r,t-1]$（存在显著单边目标不对称）时才允许对该列施加原 `compensated_samples` 斜率抵消，对称杂波列则原样保留，零依赖直流列、零目标真值、严格因果。另设消融基线 `tri_doppler_median_per_path_ca_cfar`（`TRI_MED`），用标定加权的 `(-1,0,+1)` 三列中位数替代 `±1` 最小值且不做 FFT 斜率搜索。

**全量 64 组配对结果。** 完全沿用上一轮 8 组随机序列、4 漂移、4 杂波首相偏移、12 相对初相、0.925/1.00 相干功率、固定距离（静态门）与跨帧走动（动态门）及独立无目标流。下表为后期第 65–120 帧四偏移等权汇总（检出与误吸收分母 86,016 帧；无目标虚警分母 609,280 单元；移除当前目标后局部标记分母 7,311,360 单元评估）。

| 相干档与方法 | 固定检出（%） | 走动检出（%） | 固定误吸收（%） | 走动误吸收（%） | 独立无目标虚警 | 固定移除局部标记 | 走动移除局部标记 | 路径 0 MAE（空/固/走） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.925 · 单参考 | 68.20% | 61.93% | 0.00% | 0.00% | 2,828 (0.464%) | 33,869 | 33,864 | — |
| 0.925 · 原历史保护 (`OLD`) | 39.97% | 30.09% | 15.77% | 27.23% | 62 (0.010%) | 657 | 820 | 0.041 / 0.044 / 0.084 |
| 0.925 · 原相位补偿 (`NEW`) | 35.06% | 39.56% | 25.42% | 14.52% | 315 (0.052%) | 3,369 | 3,815 | 0.180 / 0.174 / 0.191 |
| 0.925 · **对称门控 F99 (`PROP`)** | **45.79%** | **50.89%** | **8.85%** | **8.26%** | **62 (0.010%)** | **664** | **1,647** | 0.041 / 0.058 / 0.171 |
| 0.925 · 对称门控 F995（消融） | 45.51% | 50.61% | 9.55% | 8.55% | 62 (0.010%) | 659 | 1,571 | 0.041 / 0.056 / 0.158 |
| 0.925 · 三列中位数 `TRI_MED` | 31.59% | 22.73% | 12.66% | 12.46% | 66 (0.011%) | 705 | 696 | 0.027 / 0.033 / 0.032 |
| 1.00 · 单参考 | 68.15% | 61.91% | 0.00% | 0.00% | 2,838 (0.466%) | 33,993 | 33,994 | — |
| 1.00 · 原历史保护 (`OLD`) | 40.09% | 30.42% | 16.59% | 28.47% | 60 (0.010%) | 620 | 894 | 0.043 / 0.047 / 0.093 |
| 1.00 · 原相位补偿 (`NEW`) | 32.93% | 42.70% | 28.01% | 19.58% | 980 (0.161%) | 10,747 | 16,386 | 0.320 / 0.308 / 0.386 |
| 1.00 · **对称门控 F99 (`PROP`)** | **47.01%** | **54.74%** | **8.43%** | **8.64%** | **60 (0.010%)** | **691** | **2,163** | 0.044 / 0.067 / 0.203 |
| 1.00 · 对称门控 F995（消融） | 46.75% | 54.69% | 9.17% | 8.80% | 60 (0.010%) | 683 | 1,983 | 0.044 / 0.064 / 0.188 |
| 1.00 · 三列中位数 `TRI_MED` | 31.62% | 22.73% | 12.96% | 12.83% | 63 (0.010%) | 661 | 668 | 0.028 / 0.033 / 0.033 |

**32 组配对一致性与权衡边界。** 在全部 32 个 `(偏移, 随机组)` 配对中，`PROP` 相对 `OLD`：独立无目标虚警 **0/32/0 逐组严格持平**（空场触发率从 `NEW` 的 ~90% 降至 2.02%–2.47%，空场三路 MAE 完全恢复至 `OLD` 水平）；固定与走动确认检出及误吸收在两档均 **32/32 全胜**（走动检出中位增 +548 / +647 帧/2,688，误吸收中位降 510 / 530.5 帧/2,688）。相对 `NEW`：1.00 档无目标虚警 **32/32 下降**（980→60，降 16.3 倍），固定与走动移除目标后局部标记 **32/32 下降**（10,747→691 降 15.6 倍，16,386→2,163 降 7.6 倍），且固定/走动检出（32/32、31/32）与误吸收（30/32、32/32）同步大幅改善。`F995` 消融与 `F99` 数值高度贴合，验证算法对显著性水平不敏感。同时如实记录两项边界与权衡：（1）`PROP` 在走动目标存在时局部开启补偿（触发率 10.89%–11.38%）会造成轻微外推负平均衰减（−1.265 / −1.490 dB）、路径 0 MAE 略高于 `OLD`（0.171 / 0.203 vs 0.084 / 0.093），导致走动移除当前目标后的局部标记仍高于 `OLD`（1,647 / 2,163 vs 820 / 894，但远低于 `NEW` 的 3,815 / 16,386 与单参考的 33,864 / 33,994）；（2）`TRI_MED` 虽保持最低配准 MAE（0.033）与最低局部虚警（668），但因对准格内杂波抑制更紧反而使共格目标检出跌至 31.6%/22.7%，低于 `OLD`。

**验证与复现。** 先通过 `verify_causality` 断言修改第 31 帧起输入不影响前 31 帧输出；8 进程按 `(offset, coherence)` 跑完全部 64 组（总耗时 879.5 s），保存 1,536 行无目标虚警、各 18,432 行固定/走动指标、1,792 行逐组配对与 56 行汇总，核对全部 `confirmed == raw - ambiguous` 恒等式。脚本及产物 SHA-256：`ofdm_isac_symmetry_gated_guard.py` 为 `0a5912d0e934dd17e7ad19af403fbe2ce706875fc1b986249e396ca8a6d3288e`，`false_alarms`/`fixed`/`walk`/`groups`/`summary` CSV 依次为 `8df61811b1e27ab1b701a801ccded9afdb0a45136cae64b4dfe4cb0a1346d3ae`、`42dcb8328063341434800302a5397deca1d40e35b7a89680b95ff5dc714b26da`、`bd3d9abe02108a96b174106564b25f97f8726623224df95b1b743b915b91e80e`、`89dc054670ddd8d1483aca396fa5c0809b31e3b88436e76a2eeda9eb05c466bb`、`fad24a6cf1711f0e72f220a0f14a9e961294e3ab016846881232fddc4e14a58f`。

[运行脚本](phase6/ofdm_isac_symmetry_gated_guard.py) · [无目标虚警](phase6/isac_symmetry_gated_guard_false_alarms.csv) · [固定指标](phase6/isac_symmetry_gated_guard_fixed_metrics.csv) · [走动指标](phase6/isac_symmetry_gated_guard_walk_metrics.csv) · [逐组对比](phase6/isac_symmetry_gated_guard_groups.csv) · [汇总表](phase6/isac_symmetry_gated_guard_summary.csv) · [对照图](phase6/isac_symmetry_gated_guard_comparison.png)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_symmetry_gated_guard.py
~~~

### Phase 6 泛化性检验、复杂度统计与负结果汇总

在同一套 8 组随机序列、4 独立漂移与 4 锚定相对初相（0°、90°、180°、270°，每配置 7,168 目标帧 / 152,320 无目标局部单元）上开展三轴泛化测试，并在单线程（`OPENBLAS_NUM_THREADS=1`、`OMP_NUM_THREADS=1`）下以 5 次干净运行中位数测算全部 9 种方法的 120 帧耗时与复杂度。

1. **相干度全阶梯泛化（$\rho\in\{0.00, 0.50, 0.70, 0.85, 0.925, 1.00\}$，1.0 Δv）**：
   - 在完全非相干 $\rho=0.00$ 下，`PROP` 保持与 `OLD` 相同的无目标虚警（10/152,320，0.0066%），同时将走动误吸收由 `OLD` 的 11.30% 压至 4.28%（`NEW` 为 1.94%）、走动检出由 30.09% 升至 31.99%。
   - 在 $\rho=0.50\text{–}1.00$ 全部五档，`PROP` 的固定与走动确认检出（走动：37.79% → 42.55% → 48.41% → 52.13% → 56.18%）全面领先 `OLD`（28.5%–28.7%）与 `NEW`（34.49%–41.02%），走动误吸收稳定保持在 7.71%–8.48%，且独立无目标虚警全阶梯严格贴合 `OLD`（15–18 次，0.0098%–0.0118%，对比 `NEW` 升至 267 次 / 0.1753%）。
2. **目标速度与走动速率泛化（$0.5\,\Delta v=1.004$、$1.0\,\Delta v=2.008$、$1.5\,\Delta v=3.011\text{ m/s}$，$\rho=0.925\text{ / }1.00$）**：
   - `PROP` 在全部三档速度的固定与走动场景均居确认检出第一且显著降低误吸收与局部标记：1.00 档走动检出在 `0.5 / 1.0 / 1.5 Δv` 依次为 **31.65% / 56.18% / 21.37%**（对比 `OLD` 1.16% / 28.66% / 13.73%，`NEW` 22.08% / 41.02% / 16.22%），走动移除目标局部标记为 **111 / 183 / 131**（对比 `NEW` 3,408 / 1,402 / 1,011，压低 7.7–30.7 倍）。
   - **明确负结果记录**：消融基线 `TRI_MED` 在 $0.5\,\Delta v$ 下固定与走动确认检出均跌至 **0.00%**（误吸收达 74.5%–81.5%），因其半格速目标同时泄漏至直流 `0` 与 `+1` 两列，超过 3 列中位数 1 列抗污染上限，从反面验证了纯 `±1` 对称门控的不可替代性。
3. **杂波路径间独立首帧相对相位（$(\psi_{36},\psi_{39},\psi_{43})\in\{(0,0,0),(0,90,180),(0,180,90),(0,270,180)\}^\circ$，$\rho=0.925\text{ / }1.00$）**：
   - 非共同路径初相会改变各方法绝对误吸收水平（如 1.00 档 `(0,90,180)` 下 `OLD` 固定误吸收由 16.87% 升至 40.62%，`PROP` 由 9.18% 升至 29.48%），但方法排序与核心结论全部稳健：1.00 档四组配置下 `PROP` 走动检出为 **56.18%–62.71%**（`OLD` 23.21%–34.91%，`NEW` 40.39%–42.75%）、走动误吸收 **4.79%–14.98%**（`OLD` 28.46%–44.36%，`NEW` 19.25%–20.10%）、独立无目标虚警 **15–25 次**（与 `OLD` 逐配置相同，对比 `NEW` 233–268 次）、走动移除目标局部标记 **132–183 次**（对比 `NEW` 1,251–1,485 次）。
4. **单线程复杂度与运行耗时（120 帧，$512\times 256$ RD 图，5 次中位数）**：

| 方法 | 每帧渐近复杂度 | 120 帧历史更新（ms） | 120 帧评分+CFAR（ms） | 120 帧总耗时（ms） | 单帧均值（ms） | 历史更新占比 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 原 CA-CFAR | $O(N_c M)$ | 0.00 | 504.95 | 504.95 | 4.21 | 0.0% |
| 慢时间去均值 | $O(N_c M)$ | 0.00 | 450.11 | 450.11 | 3.75 | 0.0% |
| 固定背景归一化 | $O(N_c M)$ | 0.00 | 501.17 | 501.17 | 4.18 | 0.0% |
| 单参考在线配准 | $O(N_c M + G L_s)$ | 0.52 | 493.39 | 493.91 | 4.12 | 0.1% |
| 未保护分路径 | $O(N_c M + Q G L_p)$ | 6.49 | 509.64 | 516.13 | 4.30 | 1.3% |
| 原历史保护 (`OLD`) | $O(N_c M + Q G L_p + L_p W)$ | 6.71 | 509.64 | 516.35 | 4.30 | 1.3% |
| 原相位斜率补偿 (`NEW`) | $O(N_c M + Q G L_p + L_p K\log K)$ | 15.04 | 509.64 | 524.68 | 4.37 | 2.9% |
| **对称门控 F99 (`PROP`)** | $O(N_c M + Q G L_p + L_p K\log K)$ | **16.59** | **509.64** | **526.23** | **4.39** | **3.2%** |
| 三列中位数 `TRI_MED` | $O(N_c M + Q G L_p)$ | 7.26 | 509.64 | 516.90 | 4.31 | 1.4% |

符号说明：$N_c=512$、$M=256$、$Q=3$ 杂波路径、$G=81$ 偏移搜索网格、$L_s=5$、$L_p=12$、$W=48$ 历史窗长、$K=256$ FFT 点数。`PROP` 相对 `NEW` 仅增加 1.55 ms/120 帧（+0.3% 总开销），相对原 CA-CFAR 仅增加 4.2% 总开销，且历史更新仅占整链路 3.2%。

脚本及产物 SHA-256：`ofdm_isac_phase6_generalization_complexity.py` 为 `280096226368ad6cc359b03e6226e59337716fc97f61cc86c938f8f3028df10b`，`coherence`/`speed`/`interpath_phase`/`complexity` CSV 依次为 `dd59ba4697b8d6d1d3dbb25c5b97dca1c764bdbd7ff7910a9c27cb6e53be8188`、`40a4e0955c999a5b5ff2626e41eae5efd3dfed20cf3c00aae2477aafb9117dd8`、`bcf15dc56886e51c3bdabc5048f3c626bb0f095ade9cc02fa3b04e52d55e5c4f`、`5ef1a6170f34d8c0e7a23c99a3068101c9cc0a4a9f92df60fd62351e520ea979`。

[泛化与复杂度脚本](phase6/ofdm_isac_phase6_generalization_complexity.py) · [相干度泛化 CSV](phase6/isac_phase6_generalization_coherence.csv) · [速度泛化 CSV](phase6/isac_phase6_generalization_speed.csv) · [路径间初相 CSV](phase6/isac_phase6_generalization_interpath_phase.csv) · [复杂度基准 CSV](phase6/isac_phase6_complexity.csv) · [泛化对照图](phase6/isac_phase6_generalization_complexity.png)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase6/ofdm_isac_phase6_generalization_complexity.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

### Phase 6 阶段验收与 Phase 7 入口

- **规划对齐核验**（对照 [PROJECT_PLAN.md](PROJECT_PLAN.md) Phase 6 验收条件）：
  1. **论文方法复现与统一对照基准**：在 Phase 4–5 共享帧 28 GHz OFDM ISAC 框架下复现慢时间去均值与空场背景归一化，并演进构建单参考在线配准、分路径配准、历史保护、相位斜率补偿及对称门控相位斜率补偿全序列对照，全部实验采用统一根种子（`20261219`）、配对噪声与可复现命令。
  2. **问题收敛、机理拆解与负结果留存**：系统记录并保留全部关键负结果与失效边界——静止/展宽杂波与近零速抑制损失、单参考对多路径独立漂移失效、3.1 ms 跨帧相位失效、高相干混叠下原相位补偿的杂波锁定与局部虚警 16 倍暴增、静态/动态真值门 2×2 因子分解（量化回波与评分门各自贡献及交互项）、走动离格旁瓣击穿 `min(-1,+1)` 的微观根因，以及 `TRI_MED` 消融在 $0.5\,\Delta v$ 下检出归零的负结果。
  3. **机制驱动改进、消融、泛化与复杂度**：基于微观诊断提出无魔数因果 $F(30,30)$ 对称门控相位斜率补偿（`ASYM_F99`），完成 64 组全量配对主基准、门限灵敏度（`F995`）与多列中位数（`TRI_MED`）消融、三轴泛化（相干度 0.00–1.00、速度 0.5/1.0/1.5 Δv、路径间独立杂波初相）及 9 方法单线程复杂度与耗时核算。
- **工程验收与测试状态**：`phase6/` 合计交付 26 份可独立运行脚本、68 份 CSV 实测数据与 23 张 PNG 对照图；新增 [对称门控与泛化回归测试](tests/test_phase6_symmetry_gated_guard.py)，全仓 9 份测试模块共 29 项单元测试（`.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v`）全部通过（11.60 s）。
- **结论**：**Phase 6 全阶段工程与科研验收通过**，Phase 0–6 全部仿真建模、基线复现、专题深化与验证闭环已完成，具备进入可选 Phase 7（SDR/GNU Radio、FPGA 实时 FFT 或定点量化误差验证）的入口条件。

### Phase 7A 定点存储精度扫描（ASYM_F99）

#### 目的、模型及验收口径

以 Phase 6 最终 `ASYM_F99`（`symmetry_gated_phase_slope_ca_cfar`）原始 float64 入口为配对基准，量化自适应背景配准链路在统一 12/16/20 位有符号定点存储下的舍入误差、配准变化和检测性能。该实验覆盖噪声归一化后的 $\pm1$ Doppler 参考复数历史、FFT 所选复系数、相位预测量、补偿残差、总功率 EMA、拟合剖面 EMA、路径拟合模板以及 F99 门限。FFT 蝶形计算、相干性检验的宽精度中间乘加、相位旋转、拟合归一化与相似度比较采用浮点宽精度代理；共享 OFDM 帧、RD 图生成、配准增益图生成、CFAR 及真值门保持 Phase 6 浮点模型。结论适用于上述存储边界的位宽敏感性，完整收发链定点、硬件累加器位宽、FPGA 时序和资源尚需位真验证。

定义 $B$ 为每个实数 I/Q 分量或状态的总位数（含符号位），固定二进制动态范围 $[-A,A-\delta]$，量化步长 $\delta=A/2^{B-1}$。采用就近偶数舍入及饱和：

$$Q_B(x)=\delta\,\operatorname{clip}\left(\operatorname{round}_{\mathrm{even}}(x/\delta),-2^{B-1},2^{B-1}-1\right).$$

参考样本按噪声标准差 $\sigma_n$ 归一化，复数量化分别作用于实部和虚部。$\alpha=1/8$，对称门保持因果形式 $A_{t+1}=Q_B[(1-\alpha)A_t+\alpha|z_t|^2]$，比较 $A_t$ 两列的功率比后决定是否应用历史相位预测。拟合剖面使用同样的 EMA 舍入，输入功率为补偿选择后的 $|z'_t|^2-1$，并在下一帧进行三路径配准。每级无饱和时舍入绝对误差不超过半个 LSB。三个扫描位宽共享固定量程，依据原独立标定得到的静态参考幅度（最大约 7.90 倍噪声标准差）、拟合初始剖面（最大 15.08）及模板（最大 14.84）设置带裕量的二进制范围。

| 存储量 | $A$ | 12 / 16 / 20 位小数位数 |
| --- | ---: | --- |
| 参考、FFT 所选复系数 | 16 | 7 / 11 / 15 |
| 预测、残差、路径模板 | 32 | 6 / 10 / 14 |
| 总功率及拟合剖面 EMA | 128 | 4 / 8 / 12 |
| F99 门限 $\tau=2.38596735346$ | 4 | 9 / 13 / 17 |

工程验收门限在读取全量结果前确定。每一配置在 8 组配对随机序列汇总后，确认检出绝对变化 $\le 1$ 个百分点、超过 1 dB 的误吸收率增加 $\le 1$ 个百分点、独立无目标和移除主目标局部标记新增数分别 $\le\max(5,\lceil0.1n_{\mathrm{float}}\rceil)$，配准偏移相对浮点的 RMSE $\le 0.025$ 距离格（一个搜索步长）。同时所有实际存储级饱和次数须为零。主基准按共同初相、相干度、空场/固定/走动及早晚时窗形成 48 个验收配置，三轴泛化另形成 48 个配置。上述为本阶段工程容限，逐随机组的尾部误差另外记录。

#### 共同参数及执行记录

- 复用 Phase 4–6 的 28 GHz、120 kHz 子载波间隔、512 子载波、256 符号、128 采样 CP、Gray QPSK 共享帧和 120 帧/序列，帧起点间隔 3.1 ms，感知输入 SNR −34 dB，杂波功率相对主目标 +3 dB，杂波 Doppler 展宽 0.85 格。空场标定 512 帧、展宽 0.875 格，CA-CFAR 设计 PFA $10^{-4}$、训练环半宽 5、保护半宽 2、96 训练单元。相位预测使用 48 帧历史、最少 16 帧、256 点 FFT、`COHERENCE_GATE=4`，距离配准搜索 −1 至 +1 格、步长 0.025 格。
- 使用原根种子 `20261219`，数据流 `(24,)`、感知噪声 `(28, replicate)`、杂波抖动 `(61, replicate)`、独立标定噪声 `(62,)`、标定相位 `(63,)`，`replicate=1..8`。固定与物理走动双径目标、主目标移除反事实以及独立空场的原噪声和杂波实现均在四种精度间严格配对。三条杂波位于原距离格 36/39/43，四个漂移场景 `gap_0250`、`gap_1125`、`gap_1500`、`middle_reversed` 的偏移分别为 (0.50, 0.50, 0.75)、(−0.375, 0.50, 0.75)、(−0.75, 0.50, 0.75)、(0.75, −0.75, 0.75) 格。
- 主基准覆盖 $\rho=0.925/1.00$、共同杂波初相 0/90/180/270°、每组 12 个目标相对初相（0:30:330°）、$v=1\Delta v=2.008\,\mathrm{m/s}$，早期帧 0–23、晚期帧 64–119；同原 64 组配对。泛化覆盖相干度 0/0.50/0.70/0.85/0.925/1.00，0.5/1/1.5 Δv（1.004/2.008/3.011 m/s），以及路径间初相 (0,0,0)/(0,90,180)/(0,180,90)/(0,270,180)°，晚期使用原 4 个锚定相对初相。泛化额外记录对应速度下的独立空场局部计数。
- 环境为 Windows 11 build 22631、Intel64 Family 6 Model 183、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2。Phase 6 基准代码版本 `3e849a9f98abf97bb97ba3182866820e6f1d0eee`（本次新增 Phase 7A 文件），3 个仿真进程，每个进程 BLAS/OMP 单线程。全量评价实际历时 1570.00 s（目标回波预生成时间另计），处理 67,328 条逐漂移/初相/精度/时窗记录。浮点复核严格匹配 Phase 6 归档的 12,800 条主基准及 160 条泛化汇总记录的样本数、检出、误吸收和局部标记计数，支持对定点变化的配对归因。

#### 实测结果与位宽选择

下表为 96 个汇总验收配置的最坏值。两种局部虚警分别统计独立空场局部 CFAR 标记，以及保留有目标历史配准图、同帧移除主目标回波后得到的局部标记。后者反映目标诱发的配准失配，并具有与 Phase 6 相同的反事实定义。

| 位宽 | 最大检出变化绝对值 (百分点) | 最大误吸收增加 (百分点) | 空场局部最大新增 | 移除目标局部最大新增 | 配准最大 RMSE (格) | 通过配置 | 历史及 EMA 紧凑存储 (B) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| float64 | 0 | 0 | 0 | 0 | 0 | 96/96 | 18,816 |
| 12 | 0.30692 | 0.73940 | 2 | 7 | 0.054107 | 42/96 | 3,528 |
| **16** | **0.06975** | **0.08371** | **1** | **2** | **0.018864** | **96/96** | **4,704** |
| 20 | 0.02790 | 0.02790 | 0 | 1 | 0.011433 | 96/96 | 5,880 |

三档共 24 个位宽/存储级组合的实际饱和次数均为零，舍入误差均通过半 LSB 界限核验。参考样本舍入 RMSE（12/16/20 位）分别为 $2.25537\times10^{-3}$、$1.40936\times10^{-4}$、$8.80996\times10^{-6}$；拟合剖面 EMA 舍入 RMSE 分别为 $1.80417\times10^{-2}$、$1.12724\times10^{-3}$、$7.04952\times10^{-5}$。每增加 4 位，存储舍入误差约缩小 16 倍。相对浮点配准的最大配置索引变化率分别为 42.5828%、4.4503%、0.4139%，补偿实际启用决策变化率为 0.42725%、0.03139%、0.00465%，目标衰减量差异的最大配置 RMSE 为 0.28021/0.07463/0.03904 dB。12 位的 54 个汇总失败配置全部源于配准 RMSE，表明离散搜索索引对精度敏感，即使最终检出和误吸收计数净变化较小。

**低速走动目标（晚期）**，半格速度 $1.004\,\mathrm{m/s}$ 每档相干度 7,168 帧，完全相干时 16 位检出与浮点计数相同。下表误吸收率为真实主目标被背景拟合额外压低超过 1 dB 的帧数比例。

| 相干度 | 位宽 | 走动确认检出 (%) | 走动误吸收 (%) | 走动移除目标局部标记数 |
| --- | --- | ---: | ---: | ---: |
| 0.925 | float64 | 26.64621 | 17.18750 | 89 |
| 0.925 | 12 | 26.95312 | 17.31306 | 88 |
| 0.925 | 16 | 26.63225 | 17.18750 | 89 |
| 0.925 | 20 | 26.64621 | 17.18750 | 89 |
| 1.00 | float64 | 31.65458 | 17.18750 | 111 |
| 1.00 | 12 | 31.50112 | 17.34096 | 112 |
| 1.00 | 16 | 31.65458 | 17.20145 | 110 |
| 1.00 | 20 | 31.65458 | 17.18750 | 111 |

**主基准晚期（每相干度 86,016 目标帧、609,280 独立无目标 CUT、7,311,360 固定或走动移除目标 CUT）**，浮点到 16 位的结果如下。完整四精度、逐窗口和三轴数据保存在 CSV。

| 相干度 | 指标 | float64 | 16 位 |
| --- | --- | ---: | ---: |
| 0.925 | 固定 / 走动确认检出帧 | 39,387 / 43,773 | 39,382 / 43,777 |
| 0.925 | 固定 / 走动误吸收帧 | 7,609 / 7,103 | 7,613 / 7,092 |
| 0.925 | 独立空场局部标记 | 62 | 62 |
| 0.925 | 固定 / 走动移除目标局部标记 | 664 / 1,647 | 665 / 1,646 |
| 1.00 | 固定 / 走动确认检出帧 | 40,437 / 47,083 | 40,438 / 47,080 |
| 1.00 | 固定 / 走动误吸收帧 | 7,255 / 7,432 | 7,227 / 7,415 |
| 1.00 | 独立空场局部标记 | 60 | 60 |
| 1.00 | 固定 / 走动移除目标局部标记 | 691 / 2,163 | 691 / 2,165 |

复杂度估计按 48 帧 × 12 距离行 × 2 Doppler 列 × 2 个 I/Q 分量加两组 12×2 的 EMA 状态，共 2,352 个实数存储字。16 位理论紧凑存储 4,704 B，较 float64 减少 75%，较 20 位减少 20%。FFT 点数、路径数、搜索格数和渐近运算次数沿用 Phase 6，宽精度仿真本身的运行时间仅作为复现记录，尚无硬件资源利用率及实时性实测。

**结论：Phase 7A 按预设汇总工程容限通过，推荐 16 位作为当前已扫描三档中的最低可用位宽。** 逐随机组复查（8×96=768 个配置与随机组组合）保留数值尾部负结果：12/16/20 位总失败数 284/17/1，其中 16 与 20 位的失败均仅因配准 RMSE。16 位逐组最大 RMSE 0.04415 格，20 位为 0.03187 格，且汇总口径下仍出现单路径单帧较大离散位移（最大 1.475/1.175 格）。因此 16 位的选择适用于综合性能和汇总数值容限；若下一阶段要求每随机组严格满足同一配准容限，则本次三档均未通过该更严口径，需要进一步研究拟合稳定性或分级位宽。13–15 位未扫描，绝对最低位宽尚未知。

#### 交付、复现与验收

[定点扫描入口](phase7/ofdm_isac_fixed_point.py) · [归档复核与汇总](phase7/summarize_fixed_point.py) · [逐场景统计](phase7/isac_fixed_point_metrics.csv) · [数值误差原始统计](phase7/isac_fixed_point_numeric.csv) · [数值误差汇总](phase7/isac_fixed_point_numeric_summary.csv) · [性能汇总](phase7/isac_fixed_point_summary.csv) · [位宽验收表](phase7/isac_fixed_point_decision.csv) · [六面板对照图](phase7/isac_fixed_point_comparison.png) · [验收测试](tests/test_phase7_fixed_point.py)。

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase7/ofdm_isac_fixed_point.py --workers 3
.\.venv\Scripts\python.exe -X utf8 phase7/summarize_fixed_point.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

三条命令实际退出码均为 0。新增 3 项测试分别覆盖手算舍入/饱和、浮点一致性及因果性、全量归档及位宽选择复核，全仓 **32/32** 项通过（12.495 s）。代码及关键产物 SHA-256：扫描入口 `33cc8d94815dffb261a029f8c42dcad842e4b61ac724f38df54512da8a4a89c5`，汇总入口 `a6aebeb3b92f9c4a7ce90a7a7acde56878ad64836e4a223a9428d0b29a7479c6`，逐场景 CSV `fe379fa9000373ed0b9141d6316320a89b6c54ee6a3cc5e3c5f8c0206d12262c`，位宽验收 CSV `210654930b23669137d99f717ee6e52dc5228923ce1835c5442b34b940c5789c`。临时目标 `.npy` 和逐组中间检查点运行时位于 `phase7/work`，本次完成验收后已清理，可由入口重新生成。

### Phase 7B 配准稳定性诊断与混合精度优化（ASYM_F99）

#### 范围、对照与选择准则

以 Phase 7A 已验证的统一 16 位及 20 位为基线，复用全部原共享帧、8 组配对噪声/杂波、64 组主基准、四个漂移与三轴泛化场景。保持 7A 的有符号二进制量程、就近偶数舍入、饱和规则、因果历史及评分定义。Phase 7B 调整 8 个既有存储级的独立字长 $B_s\in\{16,20\}$，对应量化步长 $\delta_s=A_s/2^{B_s-1}$。FFT 蝶形、乘加中间结果及坐标搜索归一化相似度保持宽精度代理，增益图及 CFAR 仍为浮点评分。额外对诊断帧的拟合相似度进行 16/20 位就近舍入探针，用于判断未来位真比较器的敏感性。

本阶段将 Phase 7A 的容限同时用于 96 个汇总配置及 8×96=768 个配置与随机组组合：确认检出绝对变化及误吸收率增加均 $\le1$ 个百分点，两类局部新增标记数分别 $\le\max(5,\lceil0.1n_{\rm float}\rceil)$，配准相对浮点 RMSE $\le0.025$ 距离格，所有量化级零饱和。优先选择两层都通过的配置，并在通过候选中最小化历史、EMA、模板及门限的紧凑持久存储位数，再比较中间存储位数和最坏 RMSE。若无严格通过者，则从汇总通过者中按逐组失败数、最坏逐组 RMSE 及存储成本排序。结论适用于已评价的候选集合与既定场景，独立新场景及遍历全部 $2^8$ 字长组合尚未开展。

#### 原超限复现、逐级消融及机制定位

使用 Phase 7A 逐场景 CSV，选出统一 16 位的 17 个及统一 20 位的 1 个逐组超限配置，以两者并集包含的 536 个唯一序列/评分窗为诊断样本（包括同组内的小误差序列）。所有 16/20 位的配准平方误差、最大偏移、索引变化数与补偿决策变化数均逐条复现归档。保持其他级 16 位，分别将单个级提升至 20 位，再测 7 种组合/逆向消融。18 个已知超限配置的误差复核如下；同一原配置按失败宽度归档，统一 16/20 行分别仍有 17/1 个失败。

| 20 位提升策略 | 18 个已知配置失败数 | 536 窗整体配准 RMSE (格) | 最坏已知配置 RMSE (格) |
| --- | ---: | ---: | ---: |
| 统一 16 位 | 17 | 0.0290220 | 0.0441450 |
| 参考历史 | 16 | 0.0281805 | 0.0462067 |
| FFT 所选系数 | 17 | 0.0287771 | 0.0441450 |
| 相位预测 | 16 | 0.0287752 | 0.0441450 |
| 补偿残差 | 16 | 0.0288040 | 0.0441450 |
| 总功率 EMA | 15 | 0.0264294 | 0.0441450 |
| **拟合剖面 EMA** | **7** | **0.0193319** | **0.0401729** |
| 路径模板 | 12 | 0.0275972 | 0.0417361 |
| F99 门限 | 17 | 0.0290220 | 0.0441450 |
| 两组 EMA (`ema20`) | 6 | 0.0151675 | 0.0401729 |
| 拟合剖面 EMA + 模板 (`fit20`) | 1 | 0.0127193 | 0.0250217 |
| **两组 EMA + 模板 (`ema_template20`)** | **0** | **0.0042526** | **0.0118540** |
| 参考历史 16 位、其余 20 位 (`history16`) | 0 | 0.0042339 | 0.0118474 |
| 统一 20 位 | 1 | 0.0114610 | 0.0318652 |

逆向消融把模板、拟合剖面 EMA、总功率 EMA 分别从统一 20 位降至 16 位，已知配置失败数为 6、8、1。拟合剖面 EMA 为最敏感的单级存储环节，单独提精度使 536 窗整体 RMSE 降低 33.39%；两组 EMA 和模板联合提精度使其降低 85.35%。参考历史单独提精度的最坏已知配置 RMSE 反增至 0.046207 格，说明精度增加与离散配准误差之间存在非单调性。

**拟合近并列候选机制**。原路径拟合使用三路径、两轮坐标搜索，每一步最大化归一化模板相似度 $s_i=\mathbf{c}_i^T\mathbf{o}/\|\mathbf{c}_i\|_2$，其中 $\mathbf{o}$ 为两列 EMA 剖面的逐行最小值。对于挑选出的 14 条统一 16 位非零误差轨迹，逐条复核首个偏离浮点的坐标选择。浮点胜出模板与定点所选模板的相对评分差 $\left(s_{i^*}-s_{i_q}\right)/|s_{i^*}|$ 为 $1.84\times10^{-9}$ 至 $4.56\times10^{-5}$，中位数 $2.00\times10^{-6}$，首次偏离前均无有效补偿决策翻转。在同一浮点观测与起始索引上，对相似度采用 $[-128,128-\delta]$ 的 16/20 位舍入探针，首个偏离帧的完整拟合结果分别改变 13/14、9/14 条。这些实测表明评分近并列、剖面 EMA 和模板舍入可触发索引换位，支持后续位真实现对相似度精度和决策裕量开展专项验证。

**F99 门限翻转机制**。统一 20 位最严重的异常发生于 `replicate=6`、$\rho=1.00$、共同杂波初相 90°、`gap_0250`、走动目标相对初相 0°。第 86 帧距离格 37、Doppler −1 的因果 EMA 功率比与门限非常接近，所有比较方案的相干性检验均为真，估计帧间斜率均为 −0.1640625 周/帧。原浮点、统一 16 位和统一 20 位实际门控状态不同，联合混合精度恢复该帧浮点决策：

| 配置 | EMA 功率比 | F99 门限 | 比值减门限 | 有效补偿 | 下一帧最大配准差 (格) |
| --- | ---: | ---: | ---: | --- | ---: |
| float64 | 2.3858783852 | 2.3859673535 | −8.89683e−5 | 关闭 | 0 |
| 16 | 2.3842645382 | 2.3859863281 | −0.00172179 | 关闭 | 0 |
| 20 | 2.3860037095 | 2.3859710693 | +3.26402e−5 | 开启 | 1.175 |
| `ema_template20` | 2.3858335117 | 2.3859863281 | −0.000152816 | 关闭 | 0 |
| `history16` | 2.3858335117 | 2.3859710693 | −0.000137558 | 关闭 | 0 |

第 87 帧统一 20 位的拟合观测剖面差异 RMSE 达 0.38494，路径 0 在首次分歧的坐标搜索中由 0.625 格选为 −0.55 格（差 1.175 格），浮点两候选相对评分差 20.23%，由前一帧门控翻转引发明显剖面变化。混合配置中的 16 位参考和 20 位 EMA 在这个已知临界样本中使误差方向恢复门限决策，需保留新数据下仍可能翻转的风险。11 条有偏离的统一 20 位诊断轨迹中其余 10 条在首偏离前没有补偿决策翻转。

#### 全量配对验证及最优配置

从敏感性扫描选择低成本 `ema20`、接近阈值的 `fit20` 及两个已知配置全通过者 `ema_template20`、`history16` 进行完整评分。每个配置与原 float64、统一 16/20 位严格配对；复用 7A 的全量 16/20 位归档，重新评价 float64 及四种混合精度，共产生 84,160 条新逐场景记录。新 float64 全部 16,832 条记录（含各指标和上下文字段）逐条与 7A 匹配，并继续与 Phase 6 主基准 12,800 条、泛化 160 条记录匹配。统一 16/20 位另外在 536 个诊断窗逐条数值复现。全量比较共 117,824 条 float64 与六种定点配置记录，所有 48 个配置/存储级组合均零饱和，舍入误差通过半 LSB 界限。

| 配置 | 96 个汇总失败数 | 768 个逐组失败数 | 最坏汇总 RMSE (格) | 最坏逐组 RMSE (格) | 历史+EMA (B) | 含模板及门限持久存储 (B) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 0 | 17 | 0.018864 | 0.044145 | 4,704 | 10,538 |
| 20 | 0 | 1 | 0.011433 | 0.031865 | 5,880 | 13,173 |
| `ema20` | 0 | 8 | 0.016307 | 0.040173 | 4,728 | 10,562 |
| `fit20` | 0 | 1 | 0.010006 | 0.025022 | 4,716 | 12,008 |
| **`ema_template20`** | **0** | **0** | **0.006727** | **0.018626** | **4,728** | **12,020** |
| `history16` | 0 | 0 | 0.006708 | 0.018619 | 4,728 | 12,021 |

`ema20` 的 8 个逐组失败中 6 个源于配准 RMSE，另两个为第 5 组、$\rho=0.925$、共同初相 90°、早期固定/走动场景的误吸收率增加 1.04167 个百分点（各新增 12 帧），均保留为负结果。`fit20` 唯一失败为第 4 组、$\rho=1.00$、共同初相 180° 的走动晚期，RMSE 0.02502169 格；增加总功率 EMA 的 4 位，仅增加 12 B 状态即可通过。`ema_template20` 与 `history16` 两层均全通过，前者以较低的持久存储及中间量字宽入选。

**推荐位宽分配（`ema_template20`）**：

| 存储量 | 总位数（含符号） | 小数位数 | 固定量程参数 $A$ |
| --- | ---: | ---: | ---: |
| 参考 I/Q、FFT 所选复系数 | 16 | 11 | 16 |
| 相位预测、补偿残差 | 16 | 10 | 32 |
| 总功率 EMA、拟合剖面 EMA | 20 | 12 | 128 |
| 路径模板 | 20 | 14 | 32 |
| F99 门限 | 16 | 13 | 4 |

推荐配置的最坏逐组 RMSE 相对统一 16/20 位减少 57.81%/41.55%，最坏汇总 RMSE 相对统一 16 位减少 64.34%。量化级实测参考舍入 RMSE $1.40936\times10^{-4}$，拟合剖面和总功率 EMA 分别 $7.05111\times10^{-5}$/$7.05060\times10^{-5}$，模板 $1.75441\times10^{-5}$。配准最大单路径单帧误差仍达 1.2 格，汇总配置最大索引变化率 0.50223%，补偿决策变化率 0.00543%，说明逐组 RMSE 通过仍允许少量离散索引跳变。

各汇总配置相对浮点的最大检出绝对变化为 0.013951 个百分点、最大误吸收率增加 0.027902 个百分点、独立空场及移除目标局部最大新增分别为 0、1 次；逐组最大检出绝对变化 0.111607 个百分点、最大误吸收增加 0.223214 个百分点。半格低速 1.004 m/s 走动目标在 $\rho=0.925/1.00$ 的确认检出分别为 1910/7168（26.64621%）与 2269/7168（31.65458%），均与浮点相同；误吸收帧分别为 1232 与 1234（浮点均为 1232），对应走动移除目标局部标记均与浮点一致（89/111 次）。

主基准晚期每相干度 86,016 个目标帧、609,280 个独立空场 CUT、每种移除目标 7,311,360 个 CUT：

| 相干度 | 指标 | float64 | `ema_template20` |
| --- | --- | ---: | ---: |
| 0.925 | 固定 / 走动确认检出帧 | 39,387 / 43,773 | 39,387 / 43,774 |
| 0.925 | 固定 / 走动误吸收帧 | 7,609 / 7,103 | 7,606 / 7,105 |
| 0.925 | 独立空场局部标记 | 62 | 62 |
| 0.925 | 固定 / 走动移除目标局部标记 | 664 / 1,647 | 664 / 1,646 |
| 1.00 | 固定 / 走动确认检出帧 | 40,437 / 47,083 | 40,438 / 47,081 |
| 1.00 | 固定 / 走动误吸收帧 | 7,255 / 7,432 | 7,259 / 7,435 |
| 1.00 | 独立空场局部标记 | 60 | 60 |
| 1.00 | 固定 / 走动移除目标局部标记 | 691 / 2,163 | 691 / 2,163 |

持久存储复杂度分别核算动态历史/EMA 和静态模板/门限。动态历史含 48×12×2×2=2,304 个 I/Q 实数，两个 EMA 各 24 个状态；推荐配置为 $2304\times16+48\times20=37824$ bit（4,728 B），较统一 16 位仅增加 24 B，较统一 20 位减少 19.59%。3×81×12=2,916 个模板系数及 1 个 F99 门限共 $2916\times20+16=58336$ bit，加动态状态总计 96,160 bit（12,020 B），较统一 20 位总持久存储减少 8.75%，较统一 16 位增加 1,482 B。FFT 所选复系数、预测和残差若各保存一个当前帧的 I/Q 缓冲，推荐配置为 $3\times48\times16=2304$ bit（288 B），`history16` 为 360 B。渐近运算复杂度沿用 Phase 6，尚无实际 FPGA 存储对齐、DSP、LUT、功耗或时钟时序证据。

**阶段结论：Phase 7B 工程验收通过。** 推荐 `ema_template20` 为当前已实际全量评价候选中的最低持久存储严格通过方案。对 Phase 7A 已知的 18 个逐组失败配置全部恢复，并在完整 768 个逐组配置上未发生 RMSE 或性能超限；统一 20 位仍有 1 个配准 RMSE 超限。该结果建立在既有合成配对场景上，保留单帧索引较大偏差及高敏感门限的负结果，后续在位真运算及新增随机场景中验证。

#### 执行、交付与复现

全部共享参数、单位、种子及扫描范围沿用上节 Phase 7A。Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、Windows build 22631（Intel64 Family 6 Model 183），`OPENBLAS_NUM_THREADS=1`、`OMP_NUM_THREADS=1`。诊断 3 进程耗时 211.39 s，全量 2 进程（含门限探针）2180.99 s，确定性目标回波预生成另计。Phase 7B 对共享 7A 入口增加按级位宽、共用场景构造、相同参考位宽的 FFT 缓存及更低内存的评分路径；原 7A 归档完整保留，统一位宽的原始入口行为通过测试和数值复核验证。历史 7A 执行时的入口哈希见上节，当前共享入口版本见下。

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase7/phase7b/ofdm_isac_mixed_precision.py diagnose --workers 3
.\.venv\Scripts\python.exe -X utf8 phase7/phase7b/ofdm_isac_mixed_precision.py full --workers 2 --candidates ema20 fit20 ema_template20 history16
.\.venv\Scripts\python.exe -X utf8 phase7/phase7b/summarize_mixed_precision.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

诊断、全量、最终汇总与测试均退出码 0。首次汇总时原归档核验函数尝试将混合配置标签转为整数，退出码 1，已将输入限定至浮点记录后重跑通过。新增 5 项测试覆盖字长/存储计算、统一入口和缓存一致性及因果性、原超限窗覆盖、门限事件复核、全量配对及推荐配置判定；全仓 **37/37 项**通过（17.229 s）。

[诊断与全量入口](phase7/phase7b/ofdm_isac_mixed_precision.py) · [全量汇总与选择](phase7/phase7b/summarize_mixed_precision.py) · [逐级消融统计](phase7/phase7b/mixed_precision_diagnosis_ranking.csv) · [诊断逐窗结果](phase7/phase7b/mixed_precision_diagnosis_metrics.csv) · [18 组复核](phase7/phase7b/mixed_precision_diagnosis_groups.csv) · [拟合轨迹](phase7/phase7b/mixed_precision_fit_trace.csv) · [F99 临界门控](phase7/phase7b/mixed_precision_gate_probe.csv) · [全量重放](phase7/phase7b/mixed_precision_replay_metrics.csv) · [数值原始统计](phase7/phase7b/mixed_precision_replay_numeric.csv) · [汇总数值误差](phase7/phase7b/mixed_precision_numeric_summary.csv) · [全量性能汇总](phase7/phase7b/mixed_precision_summary.csv) · [逐随机组汇总](phase7/phase7b/mixed_precision_replicate_summary.csv) · [决策表](phase7/phase7b/mixed_precision_decision.csv) · [敏感性图](phase7/phase7b/mixed_precision_sensitivity.png) · [全量对照图](phase7/phase7b/mixed_precision_comparison.png) · [验收测试](tests/test_phase7_mixed_precision.py)。

关键 SHA-256：共享入口 `5982d709ff6f774c2106b44fd9b0672956d0c245300d65a3a47191d3ca7e1a1d`，7B 诊断及全量入口 `0c2b53eacdbce182366ef4953c2a4ff1a704cb5c23f6ed95300d4988a9ca4aa0`，汇总入口 `342c9d8c4e5a1b9faf4362afbae27ab97dc0234155ec53e09b67ed4f1bc886e0`，重放 CSV `ac4ca33e02c48b76c1ba85db64797a6216cd341ed4935e875e3fcc793434735b`，决策 CSV `46419d6cabd775e45de5aba4adb3affab4945f1a583a103d77654fd51b746f9a`，敏感性排序 CSV `29f4dd6afd36a5da93fe448d43338c8e8cc7fb7f82bb32d76eb891a5b29e1137`。运行时临时目标与逐组检查点位于 `phase7/phase7b/work`，验收后已清理，入口可重新生成。

### Phase 7C 位真定点 FFT、配准与 CA-CFAR（ASYM_F99）

#### 范围、验收与整数运算定义

Phase 7C 采用 Phase 7B 推荐的 `ema_template20` 混合字长，共用 Phase 7A/B 全部参数、根种子 `20261219`、8 组噪声/杂波、22 个非重叠场景配置、四个漂移、固定与走动回波及移除目标反事实。原场景生成直接在 RD 域合成目标、噪声与杂波，故全量处理链的输入定义为按噪声标准差归一化的复 RD 观测。全量位真化算法内部的 256 点跨帧历史 FFT、EMA、F99 决策、归一化模板配准、配准后增益、功率定点乘法及 CA-CFAR 比较和峰值规则。另将每个场景/漂移/随机组抽取一帧，逆变换至共享帧已知符号相除后的匹配观测域，开展 512 点距离 IFFT 与 256 点 Doppler FFT 的整数前端探针。探针保留原物理回波和噪声，完整合成场景的逐帧前端重放、AGC、ADC/DAC、收发时域同步及硬件部署仍未实现。

验收沿用 Phase 7B 双层容限，分别直接与浮点及 `ema_template20` 代理比较。确认检出绝对变化及超过 1 dB 的误吸收率增加均 $\le1$ 个百分点，两种局部标记新增数分别 $\le\max(5,\lceil0.1n_{\mathrm{ref}}\rceil)$，配准 RMSE $\le0.025$ 距离格。要求原场景各标称累加器零溢出、实际执行的存储量化零饱和。RD 前端探针要求每帧复 RMSE $\le1$ 输出 LSB（$2^{-11}$），同一观测直接量化与整数前端输出的每个实数分量差值不超过 2 码。

为确保历史 FFT 与三路径搜索的全量执行效率，采用本机已安装的 Windows .NET Framework C# 编译器构建整数参考核（源码 [bittrue_kernel.cs](phase7/phase7c/bittrue_kernel.cs)），Python/NumPy 负责共享场景生成、整型增益和 CA-CFAR、评价与归档。旋转因子、门限和校准模板在离线固化时由浮点量化为 ROM 码字，运行时整数核使用有符号 64 位与 192 位多字载体，Python 数据面用 `int64`。每级候选标称宽度以定点动态范围推导、运算峰值审计和压力探针核验，在无越界条件下与该标称位宽的整数运算等价。F99、相干筛选和 CA-CFAR 比较均无需浮点除法，目标真值、dB、RMSE 及场景生成仍为离线浮点评价。

**历史 FFT 和相位预测**。参考 I/Q 每个实分量 16 位（F11，即 11 个小数位），48 帧有效历史零填充至 256 点，radix-2 DIT 蝶形保持 F24 的中间精度，旋转因子 F26。复乘后分量按就近偶数舍入恢复 F24，FFT 无逐级缩放，输出以 F21 的实/虚分量计算平方模排序并选择首个最大值。所选复幅度按有效历史长度 $L$ 进行整数除法和就近舍入，恢复 16 位 F11。相位预测从同一整数旋转表读取 $\exp(j2\pi kL/256)$ 对应的码字，复乘预测与残差使用 16 位 F10。原相干性筛选可将分式化为整数比较

$$L(L-1)C>\Gamma_L\max(P-LC,0),\qquad\Gamma_L=(L-1)\operatorname{expm1}\!\left(\frac{4+\ln256}{L-1}\right),$$

其中 $C$ 和 $P$ 分别为已选幅度的平方模与历史功率和（共有 F22）。$\Gamma_L$ 预量化为 F20，比较时左项等效左移 20 位。F99 门控采用 20 位 F12 的两列总功率 EMA，门限保持 16 位 F13（码字 19546，2.385986328125），当 $A_i\,2^{13}>19546 A_j$ 才开启；最小正状态 LSB 远大于原浮点的 $10^{-6}$ 功率下限，零与非零状态的比较结果保持一致。剖面 EMA 选用补偿后输入功率，更新先在共同 F22 尺度计算 $7A_t+|z_t|^2$，再作等效除以 8 和回到 F12 的就近偶数移位；两组 EMA 都保持因果前一帧状态。

**整数配准**。模板存储为 20 位 F14。三模板相加候选的相似度 $s=d/\sqrt{n}$ 中，$d=\mathbf{c}^T\mathbf{o}$ 为有符号整数点积、$n=\|\mathbf{c}\|_2^2$ 为非负整数。利用符号及交叉乘积 $d_1^2n_2$ 与 $d_2^2n_1$ 的严格比较，完全保留归一化相似度的次序与首个并列最大候选，从而避免量化开方和商。负评分时反转绝对值比较方向。两轮坐标搜索以预计算的原三个模板组的点积、范数平方、两两交叉内积实现相同候选和，使用多字乘法（2,000 个任意 64 位三数乘积与 `BigInteger` 独立逐条核实）。所选三路径索引与原搜索网格一致。

**整数增益及 CA-CFAR**。归一化 RD 评分 I/Q 入口采用 18 位 F11，为强单元留出额外整数范围。功率码为 I/Q 平方和（F22）；固定背景增益、距离响应核为无符号 21 位 F20，路径超额功率及残余背景为无符号 24 位 F18。移位后的背景分母保留 F38，定点增益由 $G=\operatorname{RNE}(2^{58}/D)$ 整数除法计算（F20），再将功率增益乘积从 F42 舍入至 F20 评分码。96 个训练单元的整数求和得到 $S$，CA-CFAR 标称阈值系数 0.10069417125220959 采用 F24（码字 1689368），比较 $P_{\rm CUT}\,2^{24}>1689368 S$。同帧移除主目标保持相同整数配准图；峰值比较、稳定同分排序及最多两个候选的选择均沿用原定义。为降低仿真开销先按需精确计算门内 CUT、训练环和邻域的整数评分，门内存在候选时生成整图继续全局排序，已通过对应完整整数图的等价测试。

**二维 RD 探针**。将原合成 RD 图按已验证的单位正交变换逆算至匹配域，输入 22 位 F16，中间 F19，F26 旋转因子；每第二级蝶形缩小 2 倍。256 点 FFT 等效 $1/16$，512 点 IFFT 在相应缩放后追加量化的 $1/\sqrt2$ 系数，等效 $1/\sqrt{512}$。移回原 Doppler 居中约定后输出 18 位 F11。探针每个配置/随机组/漂移一帧，帧 64，空场与相对初相 0° 的走动回波交替选择，共 352+352 帧，并用同一个整数配准索引比较直接 RD 量化及整数 FFT 后的局部标记和检测判决。

#### 累加器位宽、压力与溢出结果

标称宽度依据存储动态范围、加法项数及全精度乘积增长给出。以下为原场景实际最大所需字长及选定预算，包含符号位（有符号阶段）或幅值位（非负阶段）。测试记录的较窄宽度越界数为每个运算数组、FFT 向量级、拟合帧或存储标量的峰值检查中超出该较窄预算的次数，具体单位随步骤而异。实际标称运算无越界，较窄候选用于量化所需保护位；另进行了实际削幅的压力探针。

| 算术环节 | 原场景最大所需位数 | 压力样本最大所需位数 | 标称宽度 |
| --- | ---: | ---: | ---: |
| 历史 FFT 蝶形 | 34 | 35 | 36 |
| 历史 FFT 旋转复乘及加减 | 59 | 60 | 63 |
| FFT 峰值平方模排序 | 60 | 63 | 63 |
| 48 帧历史功率和 | 35 | 37 | 38 |
| 相干性阈值交叉乘积 | 60 | 63 | 63 |
| 相位预测复乘 | 42 | 43 | 44 |
| 总功率 / 剖面 EMA 乘加 | 33 / 33 | 34 / 34 | 36 / 36 |
| F99 交叉乘积 | 33 | 34 | 34 |
| 路径拟合点积 / 范数平方 | 36 / 37 | 39 / 37 | 46 / 48 |
| 精确相似度三数交叉乘积 | 106 | 112 | 144 |
| 配准增益分母 | 43 | — | 46 |
| RD 功率 / 评分乘积 | 29 / 49 | 理论 36 / 56 | 36 / 56 |
| CA-CFAR 96 单元求和 | 28 | 41 | 42 |
| CA-CFAR 阈值乘积 | 49 | 62 | 63 |
| RD 前端 FFT 蝶形 / 复乘 | 25 / 50 | 35 / 56 | 36 / 63 |

理论预算的例子：48 个最大 I/Q 样本的 FFT 幅度上界为 $48\sqrt2\,16$，乘 $2^{24}$ 并含符号需要 36 位，F21 峰值平方模需要至多 63 个非负位。相干左积 $48\cdot47\cdot2(2^{15})^2\cdot2^{20}$ 亦需要 63 位，小于 `int64` 正值上界。EMA 最大共同 F22 乘加按满量程保守估计分别需要 34/35 个有符号位。三个 20 位模板合成的单分量绝对值至多 $3\cdot2^{19}$，12 行观测点积及范数平方的上界分别为 $D=12\cdot3\cdot2^{19}\cdot2^{19}$、$N=12(3\cdot2^{19})^2$，有符号点积 45 位、无符号范数 45 位，$D^2N$ 需 132 位。144 位标称比较有理论保护裕量，192 位参考载体用于精确多字运算。全量测得 112 位的较窄比较预算未越界，仍保留理论保护宽度以适应未观测到的满量程组合。

在 16,832 个评分窗对应的全部序列及相关反事实中，标称累加器越界数为 **0**，整数核及 NumPy 存储饱和数均为 **0**。数量级示例：32 位历史 FFT 蝶形预算在 222,363,648 次向量级检查中有 2,960,467 次不足，56 位旋转乘积预算有 10,929,191 次不足；56 位峰值平方模与相干乘积的窄预算分别有 2,675,502 和 2,616,260 次不足。32 位总功率/拟合剖面 EMA 预算不足次数分别为 103,543/2,777，30 位 F99 比较预算不足 2,644,493 次。42 位增益分母预算不足 842,266 次，50 位 CA-CFAR 左侧 CUT 缩放预算有 199 次不足。

专门的对抗满量程探针不属于统计场景。48 个 I/Q 均为 −16 的 256 点历史 FFT 实际逐蝶形饱和测试中，32/34/36 位分别产生 76/6/0 次削幅；DC 峰选中幅度的未舍入 F11 码分别为 −5461.33/−21845.33/−32768，确认 36 位保留正确满量程和。最大 Q18 I/Q 与最大 Q21 增益产生的 96 单元训练和为 1,649,266,655,232（41 位），阈值乘积 2,786,218,310,815,973,376（62 位）；若将训练和饱和到 32 位，等功率 CUT 由原本不报警变为报警，说明窄累加可直接制造虚警。满量程历史和满量程匹配域 RD 探针使 EMA 状态产生 5,668 次、RD 输出产生 2 次实际饱和，合计 5,670 次，所有算术累加器仍在标称范围。该负结果明确了存储的输入动态范围限制，实际前端超强输入需 AGC 或进一步分级缩放。

#### 全量配对结果与误差复核

使用 8×22×4 原场景（含全量固定、走动、空场、目标相对初相及两时窗）共重放 16,832 条评分记录，完整计算 11,136 条 120 帧历史序列（包括无目标反事实）。原浮点及 `ema_template20` 检测/虚警完整归档作为配对基准，当前对每个序列重新计算两个代理的历史及真值门衰减，并逐窗核对原 7B 的配准平方差、最大差、索引变化、有效补偿变化和误吸收计数，全部匹配。位真链重新评价对应的每一个空场局部及目标检测、移除主目标局部标记，与归档逐窗同曝光比较。实际检测率统计使用原归档计数作为基准，未把净率差解释为逐帧检测翻转数。

| 指标 | 位真相对原 float64 | 位真相对 `ema_template20` |
| --- | ---: | ---: |
| 汇总验收通过配置 | 96/96 | 96/96 |
| 逐随机组验收通过配置 | 768/768 | 768/768 |
| 最坏汇总配准 RMSE (格) | 0.00672705 | 0.00017048 |
| 最坏逐组配准 RMSE (格) | 0.01862558 | 0.00048220 |
| 单路径单帧最大配准差 (格) | 1.2 | 0.025 |
| 最大汇总检出变化绝对值 (百分点) | 0.027902 | 0.027902 |
| 最大汇总误吸收率增加 (百分点) | 0.027902 | 0.009301 |
| 独立空场 / 移除主目标最大汇总局部新增数 | 1 / 1 | 1 / 0 |
| 最大逐组检出绝对变化 / 误吸收增加 (百分点) | 0.223214 / 0.223214 | 0.223214 / 0.074405 |

与 `ema_template20` 的 2,213,376 个评分窗配准索引仅发生 1 个索引位移（0.025 格），17,707,008 个评分窗有效补偿决策严格相同。差异复查为第 1 组、$\rho=1.00$、0.5 Δv、`gap_1500`、走动目标初相 270°。第 43 帧首次发生 1 个 F12 剖面码差，至第 94 帧使路径 0 的搜索索引由 1 变为 0，其余路径仍为 64/65。首个索引差异前总功率码、FFT 峰频索引、相干和 F99 门控均一致；把整数剖面交由原混合代理拟合与整数比较器的选择一致，表明此处由 1 LSB 剖面误差诱发而非比较器排序本身。相对混合代理最大的目标衰减差汇总 RMSE 为 0.00065029 dB。

低速走动半格目标（1.004 m/s）的晚期检出在 $\rho=0.925/1.00$ 分别为 1909/7168（26.63225%）和 2269/7168（31.65458%），相比 7B 分别减少 1 帧/一致；误吸收分别 1232/1234 帧，移除主目标局部标记 89/111 次，均与混合代理一致。主基准晚期每相干度的曝光同 7A/B（86,016 目标帧、609,280 独立空场 CUT、各 7,311,360 移除目标 CUT）：

| 相干度 | 指标 | `ema_template20` | 位真整数模型 |
| --- | --- | ---: | ---: |
| 0.925 | 固定 / 走动确认检出帧 | 39,387 / 43,774 | 39,389 / 43,773 |
| 0.925 | 固定 / 走动误吸收帧 | 7,606 / 7,105 | 7,606 / 7,105 |
| 0.925 | 独立空场局部标记 | 62 | 62 |
| 0.925 | 固定 / 走动移除目标局部标记 | 664 / 1,646 | 664 / 1,646 |
| 1.00 | 固定 / 走动确认检出帧 | 40,438 / 47,081 | 40,435 / 47,081 |
| 1.00 | 固定 / 走动误吸收帧 | 7,259 / 7,435 | 7,261 / 7,435 |
| 1.00 | 独立空场局部标记 | 60 | 60 |
| 1.00 | 固定 / 走动移除目标局部标记 | 691 / 2,163 | 691 / 2,163 |

**两个前端 FFT 的探针结果**：704 帧平均复 RMSE 0.000199424（归一化 I/Q），最坏单帧 RMSE 0.000199932（0.40946 LSB），最大单元复误差 0.000361827。直接 RD 与整数 FFT 量化输出的最大 I/Q 码差为 1，0.82487% 的实数分量码发生变化。352 个空场和 352 个走动样本的局部标记均保持 0/316 次，352 个有目标探针的检测判决全部一致。所有探针达到 1 LSB RMSE 和 2 码差容限。

#### 阈值精度与临界样本敏感性

在完整位真运算的原有历史、功率和评分状态上执行阈值小数位数的条件比较消融。以下为相同输入状态的比较决定变化数；CA-CFAR 比较包括门内、局部与进入全局排序的 CUT，可能重复访问相同单元，故比较次数分母与局部独立 PFA 分母含义不同。F99/相干性替代门限的条件消融不递推更新状态，另对临界实际序列开展完整递推 ±LSB 试验。

| 比较 | 标称小数位 | 提供替代的小数位 | 比较次数 | 决定变化数（按替代精度顺序） |
| --- | ---: | --- | ---: | --- |
| F99 | 13 | 9 / 11 / 15 / 17 | 31,804,416 | 1,243 / 411 / 46 / 19 |
| 相干性门 | 20 | 12 / 16 / 18 | 27,795,456 | 16 / 3 / 2 |
| CA-CFAR | 24 | 12 / 16 / 20 | 49,926,711 | 827 / 10 / 3 |

F99 的对应有效补偿决定变化数为 987/316/33/14。重放 Phase 7B 的临界样本（第 6 组、第 86 帧、距离格 37、Doppler −1），整数总功率比保持 2.3858335117，标称 F99 门限 2.3859863281，门闭合，次帧配准差为 0。标称码降低 1 LSB 时功率比仍低于门限 $3.07461\times10^{-5}$，降低 2 LSB 时越过门限 $9.13242\times10^{-5}$ 并产生 1.175 格次帧配准差。标称、+1 和 +2 LSB 均保持原决策和该序列的混合代理配准。这一实际递推负结果支持保留 F99 的 F13 码字并专项关注临界门控。

CA-CFAR 系数的 F12/16/20/24 码字依次为 412/6599/105585/1689368。相对标称 F24，小数位 12 在全部 16,832 个原评分窗（未重复合并泛化汇总）增加 90 次局部标记，小数位 16 与 20 的全部局部计数无净改变；在 $\rho=1.00$ 主基准晚期 F12 的独立空场、固定移除主目标和走动移除主目标新增 1/3/15 次。标称仍以 F24 完整验证为准，较窄 CA 系数的另行全递推/候选排序验证可在硬件资源优化时开展。

#### 结论、交付及复现

**Phase 7C 位真整数参考链在预设边界和原合成场景通过工程验收。** 推荐保留 Phase 7B 的存储字长，以及本节标称累加器和 F99/相干性/CA-CFAR 系数字长。配准误差尾部相对原浮点仍可达 1.2 格，实际不同目标或射线信道、新随机组、全量前端及 HDL 综合时序/资源需继续验证。当前位真结果为可核验的整数运算参考实现，尚无 FPGA 板卡实测。

运行环境为 Windows build 22631、Intel64 Family 6 Model 183、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、Windows .NET Framework 64 位 `csc.exe` 4.8.9032.0（`/optimize+`）。全部参数和随机流见 Phase 7A，正式全量 2 个 Python 进程及各自 1 个整数核进程，BLAS/OMP 单线程，实际 3,499.32 s，目标回波预生成与编译另计。最后完整压力/临界试验 19.63 s，最坏差异复查 13.29 s。执行命令：

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
.\.venv\Scripts\python.exe -X utf8 phase7/phase7c/ofdm_isac_bittrue.py pilot --workers 2
.\.venv\Scripts\python.exe -X utf8 phase7/phase7c/ofdm_isac_bittrue.py full --workers 2
.\.venv\Scripts\python.exe -X utf8 phase7/phase7c/ofdm_isac_bittrue.py difference
.\.venv\Scripts\python.exe -X utf8 phase7/phase7c/summarize_bittrue.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
~~~

上述正式运行退出码均为 0。前期编译相对路径测试曾因 Windows `csc.exe` 未解析正斜线相对源码路径退出 1，改用解析后的绝对路径通过；最初增益测试的固定 $6\times10^{-6}$ 容限小于系数量化误差传播界限，改按各分量半 LSB 和倒数误差界限推导后通过。新增 5 项测试覆盖整数舍入和严格阈值相等、稀疏与整图整数评分、编译核的幅度/配准/因果性和 RD FFT、满量程压力及临界门控、全量配对及验收。全仓 **42/42 项测试**通过（19.653 s）。

[整数核](phase7/phase7c/bittrue_kernel.cs) · [整数接口及增益/CFAR](phase7/phase7c/bittrue_runtime.py) · [实验入口](phase7/phase7c/ofdm_isac_bittrue.py) · [汇总入口](phase7/phase7c/summarize_bittrue.py) · [逐场景全量统计](phase7/phase7c/bittrue_metrics.csv) · [性能汇总](phase7/phase7c/bittrue_summary.csv) · [逐组汇总](phase7/phase7c/bittrue_replicate_summary.csv) · [累加器宽度及越界](phase7/phase7c/bittrue_accumulator_summary.csv) · [各组原始累加器统计](phase7/phase7c/bittrue_accumulators.csv) · [原场景饱和统计](phase7/phase7c/bittrue_saturation.csv) · [门限敏感性](phase7/phase7c/bittrue_threshold_summary.csv) · [临界 F99 探针](phase7/phase7c/bittrue_gate_probe.csv) · [配准差异复查](phase7/phase7c/bittrue_difference_probe.csv) · [RD FFT 全配置代表探针](phase7/phase7c/bittrue_rd_probe.csv) · [RD 汇总](phase7/phase7c/bittrue_rd_probe_summary.csv) · [满量程累加压力](phase7/phase7c/bittrue_stress_accumulators.csv) · [窄蝶形实际饱和](phase7/phase7c/bittrue_narrow_fft_stress.csv) · [CFAR 宽度压力](phase7/phase7c/bittrue_cfar_width_stress.csv) · [决策表](phase7/phase7c/bittrue_decision.csv) · [对照图](phase7/phase7c/bittrue_comparison.png) · [验收测试](tests/test_phase7_bittrue.py)。

关键 SHA-256：整数核 `a222f85af5934444589153154fd2a58065deb9ed8fdb01e738aa952e6db2fcd4`，整数接口 `8627ac16142f50bc47ca51222f317b41b771063d8bd6c4b6033779e1586acf42`，实验入口 `fb2336d290180b9ef94e53cc83b878f8e381db4a33423edb5f5d0d01dccd4a88`，汇总入口 `572540f61a2f32778781908668b972d17bc2557c2d40420cebcd773671a29d00`，全量统计 `2af61d1a07d7c3cfc08bad17aa85742c51a70834436fe2058b46926d44e9f2ad`，决策表 `75ddead8b69da0c0f6d7da6724695436791710dc936c86bd30dd800cb43653ed`，累加器汇总 `7b6b1e5829da6adf6c311a92d9044f58a8d8bcbdc9a252e781ef1a042530e816`，RD 探针 `399a8fb9e4262b44e86a4c77c817bca7a112e50f1059cf27c0f514d88580a6a9`。临时回波、编译 EXE 和逐配置检查点运行时在 `phase7/phase7c/work`，已于验收后清理，可由入口重新生成。

### Phase 7D RD 前端逐帧验证及 FPGA RTL 验收

范围与随机种子沿用 Phase 7C 代表探针，8 个随机组、22 个配置、4 种漂移、每轨迹 120 帧，根随机种子 `20261219`。Q22 F16 匹配输入、Q36 F19 FFT 内部、Q26 旋转因子、酉归一化与 Q18 F11 输出。176/176 个检查点、704/704 条轨迹、84,480/84,480 帧实际归档完成。RD 最大 RMSE 0.000200129536、最大复误差 0.000368799380、最大分量差 1 LSB，输入输出零饱和；16 个整帧逐码 C# 对照完全一致。原索引下检出 21,079/21,079 零翻转；局部标记 28,525/28,524（rep=6/config=10/middle_reversed/walk/frame=1 的 2→1）。

闭环复查 46 条受影响轨迹的 63 个变化帧，共 64 个配准索引变化、3 个门控变化，配准 RMSE 0.005689 格、最大 1.175 格。4 次新增漏检（87、88、89、92 帧）与 4 个逐格局部标记翻转（87、89、92、94 帧）均集中在 rep=6/config=9/gap_0250/walk 的 F99 临界轨迹。最大吸收差 −2.023 dB；7 帧绝对差超过 1 dB。其余 703 条轨迹无配准闭环引起的两类翻转。

实际 RTL 回归：6 通道脉冲、噪声、四拍读延时+随机停顿及满量程测试全部 0 失配，262,144 读/写，正常 288,012 周期、压力 358,717 周期，满量程预期饱和命中且无内部溢出。4/5 通道新增噪声回归均 0 失配，分别 428,304/344,757 周期及 64/80 DSP。最终 ASYM_F99 顶层 Icarus 回归 120 帧历史和配准、5,632 个近零增益、123,492 个 CFAR CUT 及局部极大/Top-2 全 0 误差。最大配准/历史 77,149/47,569 周期，近零增益 197,120 周期，全图评分+CFAR 131,088 周期。上述循环不含实际外存控制器。

在 Lattice ECP5-85F CABGA381 speed 8、seed 42、100 MHz、router1 下完成各模块实际布局布线。配准、历史、增益、CFAR、集成顶层 Fmax 分别为 105.80、111.77、128.58、108.44、104.69 MHz；集成顶层以 placer heap timingweight 40 达标，使用 66 DSP/32 EBR。六通道 RD 使用 96 DSP/60 EBR，实际 Fmax 108.73111 MHz（100 MHz 约束通过），以该 Fmax 换算理想 2.64885 ms、压力 3.29912 ms。100 MHz 时 RD 理想 2.88012 ms、压力 3.58717 ms，分别满足和超过 3.1 ms 节拍。6 通道加自适应 DSP 162/156，4/5 通道分别 130/146 个 DSP，但 100 MHz 下延迟均超 3.1 ms。双片资源可容纳；自适应串行周期和 452,926，充分重叠的理论下界 274,269 周期，持续端到端调度、1.522 GB/s 外存有效吞吐与实板仍待验证。

本次收尾复用已完成的全量 CSV 和六通道位真日志，重新执行自适应顶层回归及各级综合/布线、新增 4/5 通道仿真与综合。环境 Windows build 22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Numba 0.68.1、llvmlite 0.50.0、Icarus 12.0 WSL、Yosys 0.72、nextpnr 0.11.1。全仓 `python -m unittest discover -s tests -v` 退出码 0，49/49 项通过（22.168 s）。详细数学原理、参数、资源/时序表、缓存分析与完整命令见 [Phase 7D README](phase7/phase7d/README.md)，[逐帧](phase7/phase7d/rd_frame_validation.csv)、[汇总](phase7/phase7d/rd_frame_summary.csv)、[闭环](phase7/phase7d/closed_loop_summary.csv)、[临界帧](phase7/phase7d/closed_loop_changed_frames.csv)、[最终自适应仿真](phase7/phase7d/evidence/sim_asym_f99_release.log)、[RD 布线](phase7/phase7d/evidence/rd_frame_parallel_pnr.json)、[集成布线](phase7/phase7d/evidence/asym_f99_top_release_tw40_pnr.json)、[全仓测试](phase7/phase7d/evidence/unit_tests_final.log) 和 [源码哈希](phase7/phase7d/evidence/source_sha256.csv)。


2026-12-26 发布前独立复核，已重算所有 84,480 帧汇总和 63 个闭环变动帧统计；176 个检查点逐字段等于最终 CSV，704 个第 64 帧探针对应 Phase 7C，30 个源码/ROM/CSV 哈希匹配。23 份 PNR JSON 对应日志，六个正式报告的资源与原网表及文档一致。两套顶层独立重新综合网表逐字节相同，七项 Icarus RTL 回归退出码 0 且日志逐字节相同，未重跑长时间数值实验或布线。全仓复测 49 项通过（27.385 s）。修正根 README 索引、Git 原始字节属性与临时工作目录忽略规则。[独立复核证据](phase7/phase7d/evidence/independent_review.log) · [复测日志](phase7/phase7d/evidence/unit_tests_recheck.log)。

## 待解决问题

- Phase 2 尚未实现盲/导频频偏估计器、定时偏移与 ICI 消除均衡，留待高动态专题阶段处理。
- Phase 3 暴露的 CA-CFAR 强干扰遮蔽效应（训练环内强目标导致弱目标 $P_d\to 0$）仍待抗遮蔽 CFAR（如 OS-CFAR）研究。Phase 4 的 16QAM 匹配滤波旁瓣已在单目标下量化，旁瓣对多目标弱回波的影响待验证。
- Phase 4 首版将两支路 SNR 作为独立输入。已完成固定能量下的导频与感知资源复用对照，面向共同发射功率的链路预算、距离门控和空洞复制峰的多目标影响仍待验证。
- Phase 5 已量化 ICI、距离走动和固定双抽头差分多普勒的影响。实际定时与相位估计误差、走动补偿及更一般的多径多普勒扩展仍需配对验证。
- Phase 5 已对比同速与差速下的弱目标漏检和副径误锁。在双目标模型中改变初始距离间隔和功率差的影响仍待验证。
- Phase 6 已全阶段验收通过，系统闭环覆盖论文复现、高相干杂波锁定诊断、2×2 评分门分解、因果 $F(30,30)$ 对称门控改进、消融、三轴泛化与复杂度统计。尚留待后续或 Phase 7 拓展的开放问题包括：走动目标下 `ASYM_F99` 残留的轻微负平均衰减（−1.27/−1.49 dB）及少量走动移除目标局部标记（0.023%–0.030%），以及非合成实测/3GPP 射线追踪信道与定点/硬件实现误差。
- Phase 7A 已完成 ASYM_F99 自适应存储精度敏感性扫描，其原场景逐随机组尾部稳健性及分级位宽问题已进入 Phase 7B 验证闭环。
- Phase 7B 混合字长选择已进入 Phase 7C 位真整数参考实现，原配置及当前字长的累加器、FFT 缩放与门控敏感性已核验。
- Phase 7C 保留相对浮点的单帧 1.2 格配准差、F99 降 2 LSB 触发门控、对抗满量程存储饱和等实测负结果。Phase 7D 已开展代表轨迹全量 RD 前端、HDL 及综合布线验收；独立随机序列、其它 Phase 7C 轨迹、真实信道与实际 FPGA 或 SDR 验证仍待开展。
- Phase 7D 保留 F99 临界轨迹、压力读写停顿超时、单片 DSP/吞吐权衡；真实外存控制器、跨芯片接口和连续帧调度、板级时序/功耗/上板实测以及未覆盖的其它 Phase 7C 初相和反事实轨迹仍待验证。

## 当前收尾状态

Phase 0–7 已完成原定软件与参考 RTL 工程验收。当前仅维护现有成果的文档和复现环境，暂不安排新增实验。实际硬件和合成场景的适用边界见 [Phase 7D 记录](phase7/phase7d/README.md) 及上面的待解决问题。
