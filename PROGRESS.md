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

## 待解决问题

- Phase 2 尚未实现盲/导频频偏估计器、定时偏移与 ICI 消除均衡，留待高动态专题阶段处理。
- Phase 3 暴露的 CA-CFAR 强干扰遮蔽效应（训练环内强目标导致弱目标 $P_d\to 0$）以及非恒模调制（如 16QAM）在倒数滤波与匹配滤波下的差异，留待 Phase 4–5 联合设计与抗遮蔽 CFAR（如 OS-CFAR）研究。
- 进入 Phase 4 前需统一通信与感知共享帧的波形参数（子载波数、$\Delta f$、导频密度、调制阶数与通信/感知双支路 SNR 换算口径）。

## 下一步计划

进入 **Phase 4 首版通感 MVP**：按 [PROJECT_PLAN.md](PROJECT_PLAN.md) 用同一发送 OFDM 帧连接通信接收分支与单站感知分支，先验证无噪声通信零误码与单目标索引/半栅格验收，再开展带宽、子载波间隔、符号数、调制阶数与资源分配的联合权衡实验。
