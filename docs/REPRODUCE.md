# 实验复现指南

项目包括可直接运行的 Notebook、批量实验脚本、自动化回归和归档证据。建议先运行短时检查，按需要选择完整复现实验。大规模实验可能覆盖所在目录内的历史 CSV、PNG、ROM 和日志，执行前复制仓库至独立工作目录；保存原始结果的仓库可以直接进行下述回归测试。

## Python 环境

基础依赖固定为原参考环境的 NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、nbformat 5.11.1、nbclient 0.11.0、ipykernel 7.4.0 和 jupyter-client 8.10.0。原环境 Python 为 3.11.8。Windows x64 的[完整依赖锁](../requirements-windows-py311.txt)来自 2026-12-26 实际创建并检查通过的全新环境。其他平台使用[直接依赖列表](../requirements.txt)。使用独立虚拟环境，避免已有 TensorFlow 等其他项目依赖影响 NumPy 版本。

Windows PowerShell，在仓库根目录执行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows-py311.txt
.\.venv\Scripts\python.exe -m pip check
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MPLBACKEND = 'Agg'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Linux 或 macOS shell。

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg
.venv/bin/python -m unittest discover -s tests -v
```

Windows 的 Phase 7C 编译回归依赖 `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`。非 Windows 平台自动跳过该编译测试，仍执行其他 Python 数值测试和已归档的证据一致性检查。

2026-12-26，在全新 Windows x64 / Python 3.11.8 环境执行上述回归，51/51 项通过（21.788 s），`pip check` 无冲突。[GitHub Actions 工作流](../.github/workflows/regression.yml) 配置 Windows 和 Ubuntu 24.04 的相同回归入口，使用 Python 3.11 系列以适配 GitHub 托管运行器可用的补丁版本。原 Windows 参考环境仍为 Python 3.11.8。远端运行结果以 Actions 日志为准。macOS 本次未实际运行。

## Phase 1 基线复跑

在上述虚拟环境中运行以下命令（Windows 示例）。

```powershell
.\.venv\Scripts\python.exe phase1/verify_baselines.py
.\.venv\Scripts\python.exe phase1/verify_baselines.py --numeric-only
```

复跑脚本使用调用它的 Python 解释器建立临时 Jupyter 内核，无需在系统中注册同名内核。所有 Notebook 在临时目录执行，保留仓库中的历史文件。默认核对输出文本、误码数、理论值、CSV 与 PNG 的一致性，其中瑞利衰落两个实测噪声方差字段允许绝对误差 $10^{-12}$。`--numeric-only` 保留数值核对并检查生成 PNG 可读取，适用于字体或渲染库不同的环境。图片逐字节相同依赖原绘图环境。

若使用编辑器交互运行 Notebook，可直接选择 `.venv` 对应的 Python 解释器；需要显式注册内核时执行 `python -m ipykernel install --user --name isac-lab --display-name "Python (ISAC Lab)"`（先确认 `python` 指向项目环境）。

## 共享 OFDM-ISAC 模型

[phase4/isac_model.py](../phase4/isac_model.py) 为可直接导入的模型定义，源自已验证的 [共享帧 Notebook](../phase4/ofdm_isac_mvp.ipynb) 中的定义单元。原 Notebook 完整保留，可用于教学和历史复现。回归测试核对两份定义的一致性。

Phase 4–6 的批量实验入口，包括带宽、观测时长和子载波间隔扫参，通过 `create_mvp_model()` 获取各自独立的模型参数空间。原 `load_mvp()` 编译定义入口仍可用于历史调用。模型采用酉归一化 FFT、正速度表示靠近，CP 长度和采样率分别使用样点及 Hz 的显式参数。

项目历史脚本保留按文件路径直接运行的入口，例如 `python phase5/ofdm_isac_high_mobility.py`。跨阶段路径装载主要用于兼容已归档的运行方式；Phase 7 位真和 RTL 原始实现、路径及历史哈希保持一致。

| 检查或实验 | 入口 | 覆盖范围 |
| --- | --- | --- |
| 基础回归 | `python -m unittest discover -s tests -v` | 确定性小例子、数值核验、因果性、归档一致性与 Windows 上 C# 整数核测试 |
| 共享帧入门 | [ofdm_isac_mvp.ipynb](../phase4/ofdm_isac_mvp.ipynb) | QPSK、OFDM 收发、距离–多普勒处理、CA-CFAR |
| 带宽与观测时长对照 | [ofdm_isac_sweeps.py](../phase4/ofdm_isac_sweeps.py) | 重新运行既有带宽和观测时长实验，保存 CSV/PNG |
| Phase 6 大规模配对 | [ofdm_isac_symmetry_gated_guard.py](../phase6/ofdm_isac_symmetry_gated_guard.py) | 生成历史候选方法与消融输出，读取已归档基线 CSV；完整流程见[实验日志](../PROGRESS.md) |
| Phase 6 首页对照图 | `python phase6/plot_archived_comparison.py` | 从既有汇总 CSV 的计数与分母绘制七方法、四指标图表，输出至 `docs/figures/` |
| Phase 7 整数和 RTL | [Phase 7D 复现说明](../phase7/phase7d/README.md) | 整数 RD、位真参考、夹具仿真、器件布局布线；另需 C#、Numba 及硬件工具链 |

## 证据与版本

- 原始 Phase 6/7 研究记录分别可追溯至 Git 提交 `3e849a9` 和 `7615c96`，文档第一轮优化为 `25e703c`。历史实验中的源码哈希对应各自运行时版本，应使用相应提交复核。
- 当前工程整理仅迁移共享模型装载方式、补充环境和回归入口。历史 Notebook、CSV、PNG、RTL 及原始报告保留。
- Phase 6 归档统计回归检查并不重新生成全部模拟轨迹。Phase 7D 回归检查归档日志、汇总和 PNR 证据；完整 RTL 重仿真与重新布局布线应使用对应章节的工具和命令。
- 当前算法结果来自受控合成场景，尚待独立保留随机组及外部方法对照。本次工程整理未开展新增实验。
