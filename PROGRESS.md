# 6G-ISAC-Lab 科研进度

## 当前阶段

2026-11-30，已录入科研总体规划，进入 Phase 0 科研环境与知识体系准备。学员验收待完成。

## 已完成任务

- 建立 [AGENTS.md](AGENTS.md)，记录开发、科研、教学、复现和测试规范。
- 将用户提供的总体路线整理进 [PROJECT_PLAN.md](PROJECT_PLAN.md)，细化了三天分工、前 30 天安排、阶段验收和 Phase 4 最小通感模型。
- 核对 Colab、NumPy、Matplotlib 官方教程和数字通信、OFDM 雷达参考资料，链接已录入规划。
- 确认本机 Python 科学计算库及 Git 可用，完成第 1 天示例的本地自检。
- 2026-12-02，添加 [.gitignore](.gitignore)、[requirements.txt](requirements.txt)、[第 1 天 Colab 起步 Notebook](phase0/day1_sine_fft_starter.ipynb)、[第 3 天文献笔记模板](notes/day3_ofdm_radar_note.md)和 [Phase 0 自检脚本](tests/test_phase0_fft.py)。Notebook 使用规划中的 64 Hz 基准代码，练习填写区均为空。

## 实验结果与验证

- 环境自检于 2026-11-30 在项目根目录执行。Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2、Git 2.54.0.windows.1。此时项目尚无 Git 提交，代码版本为规划文档中的第 1 天示例。
- 用 `python -` 执行从规划提取的示例，并将 Matplotlib 设置为 Agg 后端。采样率 1024 Hz、128 个采样点，输入频率依次为 64 Hz 和 128 Hz。两次峰值分别为 64.0 Hz 和 128.0 Hz，频率栅格间隔均为 8 Hz，绘图通过。该自检为确定性运算，随机种子不适用。
- 当前 Python 解释器未检出 `ipykernel`，本地 Notebook 内核运行待验证。Colab 由学员独立复跑。通信和感知性能实验待进入相应阶段。
- 2026-12-02，在项目根目录运行 `python tests/test_phase0_fft.py -v`，用 Matplotlib `Agg` 后端直接执行 Notebook 的 64 Hz 代码单元。采样率为 1024 Hz，采样点数为 128，峰值为 64.0 Hz，各相邻频点间隔为 8.0 Hz。绝对容限为 `1e-12 Hz`，相对容限为 `0`，1 项测试通过。`plt.show()` 提示后端无法交互显示，脚本正常退出。实验为确定性运算，随机种子不适用。
- 本次验证环境为 Windows 10.0.22631、Python 3.11.8、NumPy 2.3.2、SciPy 1.15.3、Matplotlib 3.11.2 和 Git 2.54.0.windows.1。自检对应的 Notebook Git blob 为 `a1d1505818f38d2148f08f2b964850083fe1f077`。`python -m json.tool phase0/day1_sine_fft_starter.ipynb` 和 `python -c "import nbformat; nbformat.validate(nbformat.read('phase0/day1_sine_fft_starter.ipynb', as_version=4))"` 均通过，格式检查使用 `nbformat` 5.11.1。另核对了代码与规划逐行一致、四个实验栏和三个文献栏为空。
- `python -m pip install --dry-run --no-index -r requirements.txt` 通过，三项依赖均已由当前环境满足。
- Colab 实跑未执行，由学员独立完成。本地 Notebook 内核运行未执行，当前解释器仍未检出 `ipykernel`。

## 待解决问题

- 已确认 GitHub 远端默认分支为 `main`。学员第 2 天的本地提交练习待完成。
- 完成学员独立运行、改参数、读图和文献摘要笔记。

## 下一步计划

按 [PROJECT_PLAN.md](PROJECT_PLAN.md) 的三天安排完成 Phase 0 验收。通过后，从实值基带 BPSK 的手算判决和无噪声回环开始 Phase 1，再加入 AWGN 和理论 BER 对照。
