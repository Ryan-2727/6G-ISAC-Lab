# 6G-ISAC-Lab 科研进度

## 当前阶段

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

## 已完成任务

- 建立 [AGENTS.md](AGENTS.md)，记录开发、科研、教学、复现和测试规范。
- 将用户提供的总体路线整理进 [PROJECT_PLAN.md](PROJECT_PLAN.md)，细化了三天分工、前 30 天安排、阶段验收和 Phase 4 最小通感模型。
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

## 待解决问题

- Phase 2 尚未实现盲/导频频偏估计器、定时偏移与 ICI 消除均衡，留待高动态专题阶段处理。
- Phase 3 暴露的 CA-CFAR 强干扰遮蔽效应（训练环内强目标导致弱目标 $P_d\to 0$）仍待抗遮蔽 CFAR（如 OS-CFAR）研究。Phase 4 的 16QAM 匹配滤波旁瓣已在单目标下量化，旁瓣对多目标弱回波的影响待验证。
- Phase 4 首版将两支路 SNR 作为独立输入。已完成固定能量下的导频与感知资源复用对照，面向共同发射功率的链路预算、距离门控和空洞复制峰的多目标影响仍待验证。
- Phase 5 已量化 ICI、距离走动和固定双抽头差分多普勒的影响。实际定时与相位估计误差、走动补偿及更一般的多径多普勒扩展仍需配对验证。
- Phase 5 已对比同速与差速下的弱目标漏检和副径误锁。在双目标模型中改变初始距离间隔和功率差的影响仍待验证。
- Phase 5 已核验弱目标直达径全帧遮挡的 LOS/NLOS 对照，部分遮挡、随时间变化的遮挡和杂波仍待验证。

## 下一步计划

**Phase 5 进行中。** 以已验证的时变两径、差速双目标及全帧直达径遮挡对照为基线，按 [PROJECT_PLAN.md](PROJECT_PLAN.md) 继续验证时变遮挡和杂波的影响。
