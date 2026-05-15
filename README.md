<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey" alt="Cross Platform">
  <img src="https://img.shields.io/badge/Dependencies-Zero%20External-success" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Status-Beta-yellow" alt="Beta">
  <img src="https://img.shields.io/badge/Version-1.0.0-orange" alt="v1.0.0">
</p>

<p align="center">
  <b>[简体中文](#简体中文)</b> | <b>[繁體中文](#繁體中文)</b> | <b>[English](#english)</b>
</p>

---

<a id="简体中文"></a>

# 🎙️ VoiceClone-Lite

> 轻量级本地 AI 语音克隆引擎 CLI 工具 —— 零外部依赖，纯 Python 标准库实现

---

## 🎉 项目介绍

VoiceClone-Lite 是一款完全基于 Python 标准库构建的轻量级本地 AI 语音克隆引擎。它无需安装任何第三方依赖包，即可实现从音频文件 I/O、声学特征提取（MFCC）、声纹注册与识别，到语音克隆变换的完整工作流。

项目设计理念是 **"最小依赖，最大功能"** —— 仅使用 `struct`、`math`、`json`、`hashlib`、`os`、`argparse`、`dataclasses`、`enum` 等标准库模块，在保证代码可移植性和可维护性的同时，提供专业的语音处理能力。

### 适用场景

- 语音身份识别与验证系统原型开发
- 声纹数据库管理与分析
- 语音特征提取与对比研究
- 音频信号处理实验与教学
- 跨平台离线语音工具链构建

---

## ✨ 核心特性

### 🔊 音频处理
| 特性 | 说明 |
|------|------|
| WAV 文件读写 | 支持 PCM 8/16-bit、IEEE Float 32-bit、μ-law 格式 |
| 音频归一化 | 自动调整音量至目标 dB 电平 |
| 静音裁剪 | 智能检测并去除首尾静音段 |
| 速度/音调/音量调节 | 灵活的音频参数调整 |
| 淡入淡出 | 可配置时长的音频渐变效果 |
| 重采样 | 线性插值采样率转换 |

### 🧬 声纹特征
| 特性 | 说明 |
|------|------|
| MFCC 提取 | 13 维 MFCC 系数，26 个 Mel 滤波器组 |
| 频谱分析 | 频谱质心、频谱滚降点、频谱带宽、频谱平坦度 |
| 基频检测 | 基于自相关函数的音高检测（80-400Hz） |
| 过零率 | 平均过零率计算 |
| 声纹指纹 | 综合特征哈希生成唯一声纹 ID |

### 🎭 语音克隆
| 方法 | 说明 |
|------|------|
| `pitch_shift` | 基于重采样的音高变换 |
| `formant_shift` | 共振峰频率偏移 |
| `spectral_morph` | 频谱形态变换 |
| `hybrid` | 混合方法（默认），综合以上三种策略 |

### 🖥️ 交互式 TUI
- 彩色终端输出（ANSI 颜色）
- ASCII 波形可视化
- 相似度可视化仪表
- 数据库统计仪表板
- 交互式菜单导航

### 📦 数据库管理
- 声纹注册、查询、搜索、删除
- JSON 格式持久化存储
- 数据库导入/导出
- 批量语音克隆

---

## 🚀 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/gitstq/VoiceClone-Lite.git
cd VoiceClone-Lite

# 以开发模式安装（推荐）
pip install -e .
```

### 直接运行

```bash
# 无需安装，直接通过模块方式运行
PYTHONPATH=src python -m voiceclone_lite.cli --help
```

### 快速体验

```bash
# 1. 生成测试音频（模拟不同音色的语音）
voiceclone generate --voice-like --frequency 150 --duration 2 -o voice_a.wav
voiceclone generate --voice-like --frequency 200 --duration 2 -o voice_b.wav

# 2. 注册声纹到数据库
voiceclone register voice_a.wav --name "Alice"

# 3. 分析音频特征
voiceclone analyze voice_a.wav

# 4. 对比两段语音的相似度
voiceclone compare voice_a.wav voice_b.wav

# 5. 语音克隆 —— 将源音频变换为目标音色
voiceclone clone source.wav target.wav -o output.wav

# 6. 说话人识别
voiceclone identify unknown.wav --threshold 0.65

# 7. 进入交互式 TUI 模式
voiceclone interactive
```

---

## 📖 详细使用指南

### 命令一览

```bash
voiceclone --help                    # 查看帮助信息
voiceclone -v                        # 查看版本号
```

### 音频分析 `analyze`

提取并展示音频文件的完整声学特征。

```bash
voiceclone analyze recording.wav              # 分析音频
voiceclone analyze recording.wav --json       # 输出 JSON 格式
```

输出包括：时长、采样率、声道数、位深、基频、频谱质心、RMS 能量、过零率、MFCC 系数等。

### 声纹注册 `register`

将音频文件的声纹特征注册到本地数据库。

```bash
voiceclone register audio.wav --name "Alice"
```

注册后系统会自动生成唯一的声纹 ID，并持久化存储到 `~/.voiceclone/voices.db`。

### 语音对比 `compare`

对比两段音频的声纹相似度，输出多维度的评分报告。

```bash
voiceclone compare voice1.wav voice2.wav
voiceclone compare voice1.wav voice2.wav --json    # JSON 输出
```

评分维度及权重：

| 维度 | 权重 | 说明 |
|------|------|------|
| MFCC 均值相似度 | 35% | 语音频谱包络的主要特征 |
| MFCC 标准差相似度 | 15% | 语音动态变化特征 |
| 音高相似度 | 25% | 基频一致性 |
| 频谱相似度 | 10% | 频谱质心对比 |
| 过零率相似度 | 8% | 信号频率特性 |
| RMS 能量相似度 | 7% | 音量特征 |

当综合得分 >= 0.65 时判定为同一说话人。

### 语音克隆 `clone`

将源音频的音色变换为目标音色。

```bash
# 基础用法
voiceclone clone source.wav target.wav -o output.wav

# 指定克隆方法
voiceclone clone source.wav target.wav -o output.wav --method hybrid

# 自定义参数
voiceclone clone source.wav target.wav -o output.wav \
  --method hybrid \
  --pitch 2.0 \          # 音高偏移（半音）
  --speed 1.0 \          # 速度因子
  --volume 3.0 \         # 音量调整（dB）
  --formant 1.0 \        # 共振峰偏移（半音）
  --blend 0.5            # 混合因子（0-1）
```

### 说话人识别 `identify`

将未知音频与数据库中已注册的声纹进行匹配。

```bash
voiceclone identify unknown.wav --threshold 0.65
voiceclone identify unknown.wav --threshold 0.65 --verbose    # 详细输出
```

### 数据库管理

```bash
# 列出所有已注册声纹
voiceclone list
voiceclone list --json                  # JSON 格式输出

# 删除指定声纹
voiceclone delete <voice_id>

# 查看数据库统计
voiceclone stats

# 导出数据库
voiceclone export -o backup.json

# 导入数据库
voiceclone import backup.json
voiceclone import backup.json --overwrite    # 覆盖已有记录
```

### 批量克隆 `batch`

对目录下的所有 WAV 文件执行批量语音克隆。

```bash
voiceclone batch ./source_wavs/ target_voice.wav -o ./cloned_output/
voiceclone batch ./source_wavs/ target_voice.wav --method pitch_shift
```

### 测试音频生成 `generate`

生成用于测试的正弦波或类语音测试音。

```bash
# 生成正弦波
voiceclone generate -f 440 -d 1.0 -o sine.wav

# 生成类语音测试音（带谐波、颤音和 ADSR 包络）
voiceclone generate --voice-like --frequency 150 --duration 2 -o voice.wav
voiceclone generate --voice-like --frequency 150 --duration 2 --harmonics 8 -o voice.wav
```

### 交互式模式 `interactive`

进入全功能交互式终端界面，提供菜单驱动的操作体验。

```bash
voiceclone interactive
```

交互模式包含以下功能菜单：
- 注册声纹
- 分析音频
- 对比语音
- 克隆语音
- 识别说话人
- 查看声纹列表
- 数据库统计
- 生成测试音频
- 导出/导入数据库

### 指定数据库路径

所有命令均支持 `--db` 参数自定义数据库路径：

```bash
voiceclone --db /path/to/custom.db list
voiceclone --db ./my_voices.db register audio.wav --name "Bob"
```

---

## 💡 设计思路与迭代规划

### 设计哲学

1. **零依赖原则**：核心功能仅使用 Python 标准库，确保在任何 Python 3.8+ 环境中开箱即用
2. **模块化架构**：音频 I/O、特征提取、声纹管理、克隆引擎、TUI 界面各自独立，便于维护和扩展
3. **数据驱动**：声纹数据库采用 JSON 格式存储，可读性强，便于调试和迁移
4. **渐进式复杂度**：从简单的正弦波生成到复杂的混合克隆方法，满足不同层次的需求

### 架构概览

```
voiceclone_lite/
├── __init__.py          # 包入口，版本信息
├── audio.py             # 音频 I/O 与信号处理（WAV 读写、重采样、归一化等）
├── features.py          # 特征提取（MFCC、频谱分析、基频检测、声纹指纹）
├── database.py          # 声纹数据库管理（注册、查询、导入导出）
├── cloner.py            # 语音克隆引擎（变换算法、批量处理、合成器）
├── cli.py               # 命令行接口（参数解析、命令路由）
└── tui.py               # 终端 UI（彩色输出、波形可视化、交互菜单）
```

### 技术栈

| 模块 | 标准库 |
|------|--------|
| 二进制数据处理 | `struct` |
| 数学计算 | `math` |
| 数据序列化 | `json` |
| 哈希与摘要 | `hashlib` |
| 文件与路径操作 | `os` |
| 命令行解析 | `argparse` |
| 数据结构 | `dataclasses`, `enum` |
| 类型注解 | `typing` |

### 迭代规划

- [x] v1.0.0 - 核心功能：音频 I/O、MFCC 提取、声纹注册/识别、语音克隆、TUI
- [ ] v1.1.0 - 增强特征提取：Delta-MFCC、能量归一化 MFCC
- [ ] v1.2.0 - 高级克隆算法：基于 LPC 的共振峰精确操控
- [ ] v1.3.0 - 实时处理模式：麦克风输入实时识别
- [ ] v2.0.0 - 可选深度学习后端：ONNX Runtime 集成（保持零依赖核心）

---

## 📦 安装与部署

### 系统要求

- Python 3.8 或更高版本
- 操作系统：Windows / macOS / Linux
- 无需任何第三方依赖包

### 安装方式

```bash
# 方式一：pip 安装（推荐）
git clone https://github.com/gitstq/VoiceClone-Lite.git
cd VoiceClone-Lite
pip install -e .

# 方式二：直接运行
cd VoiceClone-Lite
PYTHONPATH=src python -m voiceclone_lite.cli <command>

# 方式三：开发环境（含测试依赖）
pip install -e ".[dev]"
```

### 验证安装

```bash
voiceclone --version
# 输出: VoiceClone-Lite v1.0.0

voiceclone --help
# 输出: 完整的命令帮助信息
```

### 运行测试

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
python -m pytest tests/

# 运行测试并生成覆盖率报告
python -m pytest tests/ --cov=voiceclone_lite
```

### 数据库位置

默认数据库路径为 `~/.voiceclone/voices.db`，可通过 `--db` 参数自定义。

---

## 🤝 贡献指南

我们欢迎并感谢所有形式的贡献！无论是提交 Bug 报告、功能建议，还是直接提交代码。

### 提交 Bug

1. 在 [Issues](https://github.com/gitstq/VoiceClone-Lite/issues) 页面提交，描述清晰
2. 附上操作系统、Python 版本和复现步骤
3. 如有可能，附上相关的音频文件或错误日志

### 提交代码

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feat/your-feature`
3. 编写代码，保持清晰的提交信息
4. 编写或更新对应的测试用例
5. 运行测试确保通过：`python -m pytest tests/`
6. 推送到 Fork 并提交 Pull Request

### 提交信息规范

遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```
feat: 新增功能
fix: 修复缺陷
docs: 文档更新
refactor: 代码重构
test: 测试相关
chore: 维护任务
```

### 代码规范

- 遵循 PEP 8 编码规范
- 所有公开函数需添加 docstring
- 保持函数职责单一、体积精简
- 核心功能保持零外部依赖

---

## 📄 开源协议

本项目基于 [MIT License](https://opensource.org/licenses/MIT) 开源。

```
MIT License

Copyright (c) 2025 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

详见 [LICENSE](LICENSE) 文件。

---

<a id="繁體中文"></a>

# 🎙️ VoiceClone-Lite

> 輕量級本地 AI 語音複製引擎 CLI 工具 —— 零外部依賴，純 Python 標準函式庫實作

---

## 🎉 專案介紹

VoiceClone-Lite 是一款完全基於 Python 標準函式庫構建的輕量級本地 AI 語音複製引擎。它無需安裝任何第三方依賴套件，即可實現從音訊檔案 I/O、聲學特徵擷取（MFCC）、聲紋註冊與辨識，到語音複製變換的完整工作流程。

專案設計理念是 **「最小依賴，最大功能」** —— 僅使用 `struct`、`math`、`json`、`hashlib`、`os`、`argparse`、`dataclasses`、`enum` 等標準函式庫模組，在保證程式碼可攜性與可維護性的同時，提供專業的語音處理能力。

### 適用場景

- 語音身份辨識與驗證系統原型開發
- 聲紋資料庫管理與分析
- 語音特徵擷取與對比研究
- 音訊訊號處理實驗與教學
- 跨平台離線語音工具鏈建構

---

## ✨ 核心特性

### 🔊 音訊處理
| 特性 | 說明 |
|------|------|
| WAV 檔案讀寫 | 支援 PCM 8/16-bit、IEEE Float 32-bit、μ-law 格式 |
| 音訊正規化 | 自動調整音量至目標 dB 電平 |
| 靜音裁剪 | 智慧偵測並去除首尾靜音段 |
| 速度/音調/音量調節 | 彈性的音訊參數調整 |
| 淡入淡出 | 可配置時長的音訊漸變效果 |
| 重取樣 | 線性插值取樣率轉換 |

### 🧬 聲紋特徵
| 特性 | 說明 |
|------|------|
| MFCC 擷取 | 13 維 MFCC 係數，26 個 Mel 濾波器組 |
| 頻譜分析 | 頻譜質心、頻譜滾降點、頻譜頻寬、頻譜平坦度 |
| 基頻偵測 | 基於自相關函數的音高偵測（80-400Hz） |
| 過零率 | 平均過零率計算 |
| 聲紋指紋 | 綜合特徵雜湊生成唯一聲紋 ID |

### 🎭 語音複製
| 方法 | 說明 |
|------|------|
| `pitch_shift` | 基於重取樣的音高變換 |
| `formant_shift` | 共振峰頻率偏移 |
| `spectral_morph` | 頻譜形態變換 |
| `hybrid` | 混合方法（預設），綜合以上三種策略 |

### 🖥️ 互動式 TUI
- 彩色終端輸出（ANSI 顏色）
- ASCII 波形視覺化
- 相似度視覺化儀表
- 資料庫統計儀表板
- 互動式選單導航

### 📦 資料庫管理
- 聲紋註冊、查詢、搜尋、刪除
- JSON 格式持久化儲存
- 資料庫匯入/匯出
- 批次語音複製

---

## 🚀 快速開始

### 安裝

```bash
# 複製專案
git clone https://github.com/gitstq/VoiceClone-Lite.git
cd VoiceClone-Lite

# 以開發模式安裝（推薦）
pip install -e .
```

### 直接執行

```bash
# 無需安裝，直接透過模組方式執行
PYTHONPATH=src python -m voiceclone_lite.cli --help
```

### 快速體驗

```bash
# 1. 產生測試音訊（模擬不同音色的語音）
voiceclone generate --voice-like --frequency 150 --duration 2 -o voice_a.wav
voiceclone generate --voice-like --frequency 200 --duration 2 -o voice_b.wav

# 2. 註冊聲紋到資料庫
voiceclone register voice_a.wav --name "Alice"

# 3. 分析音訊特徵
voiceclone analyze voice_a.wav

# 4. 對比兩段語音的相似度
voiceclone compare voice_a.wav voice_b.wav

# 5. 語音複製 —— 將源音訊變換為目標音色
voiceclone clone source.wav target.wav -o output.wav

# 6. 說話人辨識
voiceclone identify unknown.wav --threshold 0.65

# 7. 進入互動式 TUI 模式
voiceclone interactive
```

---

## 📖 詳細使用指南

### 指令一覽

```bash
voiceclone --help                    # 查看說明資訊
voiceclone -v                        # 查看版本號
```

### 音訊分析 `analyze`

擷取並展示音訊檔案的完整聲學特徵。

```bash
voiceclone analyze recording.wav              # 分析音訊
voiceclone analyze recording.wav --json       # 輸出 JSON 格式
```

輸出包括：時長、取樣率、聲道數、位深度、基頻、頻譜質心、RMS 能量、過零率、MFCC 係數等。

### 聲紋註冊 `register`

將音訊檔案的聲紋特徵註冊到本地資料庫。

```bash
voiceclone register audio.wav --name "Alice"
```

註冊後系統會自動產生唯一的聲紋 ID，並持久化儲存到 `~/.voiceclone/voices.db`。

### 語音對比 `compare`

對比兩段音訊的聲紋相似度，輸出多維度的評分報告。

```bash
voiceclone compare voice1.wav voice2.wav
voiceclone compare voice1.wav voice2.wav --json    # JSON 輸出
```

評分維度及權重：

| 維度 | 權重 | 說明 |
|------|------|------|
| MFCC 均值相似度 | 35% | 語音頻譜包絡的主要特徵 |
| MFCC 標準差相似度 | 15% | 語音動態變化特徵 |
| 音高相似度 | 25% | 基頻一致性 |
| 頻譜相似度 | 10% | 頻譜質心對比 |
| 過零率相似度 | 8% | 訊號頻率特性 |
| RMS 能量相似度 | 7% | 音量特徵 |

當綜合得分 >= 0.65 時判定為同一說話人。

### 語音複製 `clone`

將源音訊的音色變換為目標音色。

```bash
# 基礎用法
voiceclone clone source.wav target.wav -o output.wav

# 指定複製方法
voiceclone clone source.wav target.wav -o output.wav --method hybrid

# 自訂參數
voiceclone clone source.wav target.wav -o output.wav \
  --method hybrid \
  --pitch 2.0 \          # 音高偏移（半音）
  --speed 1.0 \          # 速度因子
  --volume 3.0 \         # 音量調整（dB）
  --formant 1.0 \        # 共振峰偏移（半音）
  --blend 0.5            # 混合因子（0-1）
```

### 說話人辨識 `identify`

將未知音訊與資料庫中已註冊的聲紋進行比對。

```bash
voiceclone identify unknown.wav --threshold 0.65
voiceclone identify unknown.wav --threshold 0.65 --verbose    # 詳細輸出
```

### 資料庫管理

```bash
# 列出所有已註冊聲紋
voiceclone list
voiceclone list --json                  # JSON 格式輸出

# 刪除指定聲紋
voiceclone delete <voice_id>

# 查看資料庫統計
voiceclone stats

# 匯出資料庫
voiceclone export -o backup.json

# 匯入資料庫
voiceclone import backup.json
voiceclone import backup.json --overwrite    # 覆蓋已有記錄
```

### 批次複製 `batch`

對目錄下的所有 WAV 檔案執行批次語音複製。

```bash
voiceclone batch ./source_wavs/ target_voice.wav -o ./cloned_output/
voiceclone batch ./source_wavs/ target_voice.wav --method pitch_shift
```

### 測試音訊產生 `generate`

產生用於測試的正弦波或類語音測試音。

```bash
# 產生正弦波
voiceclone generate -f 440 -d 1.0 -o sine.wav

# 產生類語音測試音（帶諧波、顫音和 ADSR 包絡）
voiceclone generate --voice-like --frequency 150 --duration 2 -o voice.wav
voiceclone generate --voice-like --frequency 150 --duration 2 --harmonics 8 -o voice.wav
```

### 互動式模式 `interactive`

進入全功能互動式終端介面，提供選單驅動的操作體驗。

```bash
voiceclone interactive
```

互動模式包含以下功能選單：
- 註冊聲紋
- 分析音訊
- 對比語音
- 複製語音
- 辨識說話人
- 查看聲紋清單
- 資料庫統計
- 產生測試音訊
- 匯出/匯入資料庫

### 指定資料庫路徑

所有指令均支援 `--db` 參數自訂資料庫路徑：

```bash
voiceclone --db /path/to/custom.db list
voiceclone --db ./my_voices.db register audio.wav --name "Bob"
```

---

## 💡 設計思路與迭代規劃

### 設計哲學

1. **零依賴原則**：核心功能僅使用 Python 標準函式庫，確保在任何 Python 3.8+ 環境中開箱即用
2. **模組化架構**：音訊 I/O、特徵擷取、聲紋管理、複製引擎、TUI 介面各自獨立，便於維護與擴展
3. **資料驅動**：聲紋資料庫採用 JSON 格式儲存，可讀性強，便於除錯與遷移
4. **漸進式複雜度**：從簡單的正弦波產生到複雜的混合複製方法，滿足不同層次的需求

### 架構概覽

```
voiceclone_lite/
├── __init__.py          # 套件入口，版本資訊
├── audio.py             # 音訊 I/O 與訊號處理（WAV 讀寫、重取樣、正規化等）
├── features.py          # 特徵擷取（MFCC、頻譜分析、基頻偵測、聲紋指紋）
├── database.py          # 聲紋資料庫管理（註冊、查詢、匯入匯出）
├── cloner.py            # 語音複製引擎（變換演算法、批次處理、合成器）
├── cli.py               # 命令列介面（參數解析、指令路由）
└── tui.py               # 終端 UI（彩色輸出、波形視覺化、互動選單）
```

### 技術棧

| 模組 | 標準函式庫 |
|------|--------|
| 二進位資料處理 | `struct` |
| 數學計算 | `math` |
| 資料序列化 | `json` |
| 雜湊與摘要 | `hashlib` |
| 檔案與路徑操作 | `os` |
| 命令列解析 | `argparse` |
| 資料結構 | `dataclasses`, `enum` |
| 型別註解 | `typing` |

### 迭代規劃

- [x] v1.0.0 - 核心功能：音訊 I/O、MFCC 擷取、聲紋註冊/辨識、語音複製、TUI
- [ ] v1.1.0 - 增強特徵擷取：Delta-MFCC、能量正規化 MFCC
- [ ] v1.2.0 - 進階複製演算法：基於 LPC 的共振峰精確操控
- [ ] v1.3.0 - 即時處理模式：麥克風輸入即時辨識
- [ ] v2.0.0 - 可選深度學習後端：ONNX Runtime 整合（保持零依賴核心）

---

## 📦 安裝與部署

### 系統需求

- Python 3.8 或更高版本
- 作業系統：Windows / macOS / Linux
- 無需任何第三方依賴套件

### 安裝方式

```bash
# 方式一：pip 安裝（推薦）
git clone https://github.com/gitstq/VoiceClone-Lite.git
cd VoiceClone-Lite
pip install -e .

# 方式二：直接執行
cd VoiceClone-Lite
PYTHONPATH=src python -m voiceclone_lite.cli <command>

# 方式三：開發環境（含測試依賴）
pip install -e ".[dev]"
```

### 驗證安裝

```bash
voiceclone --version
# 輸出: VoiceClone-Lite v1.0.0

voiceclone --help
# 輸出: 完整的指令說明資訊
```

### 執行測試

```bash
# 安裝開發依賴
pip install -e ".[dev]"

# 執行測試
python -m pytest tests/

# 執行測試並產生涵蓋率報告
python -m pytest tests/ --cov=voiceclone_lite
```

### 資料庫位置

預設資料庫路徑為 `~/.voiceclone/voices.db`，可透過 `--db` 參數自訂。

---

## 🤝 貢獻指南

我們歡迎並感謝所有形式的貢獻！無論是提交 Bug 回報、功能建議，還是直接提交程式碼。

### 提交 Bug

1. 在 [Issues](https://github.com/gitstq/VoiceClone-Lite/issues) 頁面提交，描述清晰
2. 附上作業系統、Python 版本和重現步驟
3. 如有可能，附上相關的音訊檔案或錯誤日誌

### 提交程式碼

1. Fork 本儲存庫
2. 建立特性分支：`git checkout -b feat/your-feature`
3. 撰寫程式碼，保持清晰的提交資訊
4. 撰寫或更新對應的測試案例
5. 執行測試確保通過：`python -m pytest tests/`
6. 推送到 Fork 並提交 Pull Request

### 提交資訊規範

遵循 [Conventional Commits](https://www.conventionalcommits.org/) 規範：

```
feat: 新增功能
fix: 修復缺陷
docs: 文件更新
refactor: 程式碼重構
test: 測試相關
chore: 維護任務
```

### 程式碼規範

- 遵循 PEP 8 編碼規範
- 所有公開函式需新增 docstring
- 保持函式職責單一、體積精簡
- 核心功能保持零外部依賴

---

## 📄 開源協議

本專案基於 [MIT License](https://opensource.org/licenses/MIT) 開源。

```
MIT License

Copyright (c) 2025 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

詳見 [LICENSE](LICENSE) 檔案。

---

<a id="english"></a>

# 🎙️ VoiceClone-Lite

> Lightweight Local AI Voice Cloning Engine CLI - Zero external dependencies, pure Python standard library

---

## 🎉 Project Introduction

VoiceClone-Lite is a lightweight local AI voice cloning engine built entirely with the Python standard library. It requires no third-party packages, yet provides a complete workflow from audio file I/O, acoustic feature extraction (MFCC), voiceprint registration and identification, to voice cloning and transformation.

The design philosophy is **"Minimum Dependencies, Maximum Functionality"** -- using only `struct`, `math`, `json`, `hashlib`, `os`, `argparse`, `dataclasses`, `enum`, and other standard library modules, while delivering professional-grade voice processing capabilities with full portability and maintainability.

### Use Cases

- Voice identity recognition and verification system prototyping
- Voiceprint database management and analysis
- Voice feature extraction and comparative research
- Audio signal processing experiments and education
- Cross-platform offline voice toolchain construction

---

## ✨ Core Features

### 🔊 Audio Processing
| Feature | Description |
|---------|-------------|
| WAV File I/O | PCM 8/16-bit, IEEE Float 32-bit, and μ-law format support |
| Audio Normalization | Automatic volume adjustment to target dB level |
| Silence Trimming | Intelligent detection and removal of leading/trailing silence |
| Speed/Pitch/Volume Adjustment | Flexible audio parameter tuning |
| Fade In/Out | Configurable duration audio fade effects |
| Resampling | Linear interpolation sample rate conversion |

### 🧬 Voice Features
| Feature | Description |
|---------|-------------|
| MFCC Extraction | 13-dimensional MFCC coefficients, 26 Mel filter banks |
| Spectral Analysis | Spectral centroid, rolloff, bandwidth, and flatness |
| Pitch Detection | Autocorrelation-based fundamental frequency detection (80-400Hz) |
| Zero-Crossing Rate | Average zero-crossing rate computation |
| Voice Fingerprint | Composite feature hash generating unique voiceprint ID |

### 🎭 Voice Cloning
| Method | Description |
|--------|-------------|
| `pitch_shift` | Resampling-based pitch transformation |
| `formant_shift` | Formant frequency shifting |
| `spectral_morph` | Spectral morphology transformation |
| `hybrid` | Hybrid method (default), combining all three strategies |

### 🖥️ Interactive TUI
- Colored terminal output (ANSI colors)
- ASCII waveform visualization
- Similarity visual meters
- Database statistics dashboard
- Interactive menu navigation

### 📦 Database Management
- Voiceprint registration, query, search, and deletion
- JSON format persistent storage
- Database import/export
- Batch voice cloning

---

## 🚀 Quick Start

### Installation

```bash
# Clone the project
git clone https://github.com/gitstq/VoiceClone-Lite.git
cd VoiceClone-Lite

# Install in development mode (recommended)
pip install -e .
```

### Run Directly

```bash
# Run without installation via module mode
PYTHONPATH=src python -m voiceclone_lite.cli --help
```

### Quick Demo

```bash
# 1. Generate test audio (simulating different voice tones)
voiceclone generate --voice-like --frequency 150 --duration 2 -o voice_a.wav
voiceclone generate --voice-like --frequency 200 --duration 2 -o voice_b.wav

# 2. Register a voiceprint to the database
voiceclone register voice_a.wav --name "Alice"

# 3. Analyze audio features
voiceclone analyze voice_a.wav

# 4. Compare similarity between two voices
voiceclone compare voice_a.wav voice_b.wav

# 5. Clone voice - transform source audio to match target voice
voiceclone clone source.wav target.wav -o output.wav

# 6. Speaker identification
voiceclone identify unknown.wav --threshold 0.65

# 7. Enter interactive TUI mode
voiceclone interactive
```

---

## 📖 Detailed Usage Guide

### Command Overview

```bash
voiceclone --help                    # Show help information
voiceclone -v                        # Show version number
```

### Audio Analysis `analyze`

Extract and display complete acoustic features of an audio file.

```bash
voiceclone analyze recording.wav              # Analyze audio
voiceclone analyze recording.wav --json       # JSON output
```

Output includes: duration, sample rate, channels, bit depth, pitch, spectral centroid, RMS energy, zero-crossing rate, MFCC coefficients, and more.

### Voice Registration `register`

Register the voiceprint features of an audio file to the local database.

```bash
voiceclone register audio.wav --name "Alice"
```

After registration, the system automatically generates a unique voiceprint ID and persists it to `~/.voiceclone/voices.db`.

### Voice Comparison `compare`

Compare voiceprint similarity between two audio files with a multi-dimensional scoring report.

```bash
voiceclone compare voice1.wav voice2.wav
voiceclone compare voice1.wav voice2.wav --json    # JSON output
```

Scoring dimensions and weights:

| Dimension | Weight | Description |
|-----------|--------|-------------|
| MFCC Mean Similarity | 35% | Primary spectral envelope features |
| MFCC Std Similarity | 15% | Dynamic variation features |
| Pitch Similarity | 25% | Fundamental frequency consistency |
| Spectral Similarity | 10% | Spectral centroid comparison |
| ZCR Similarity | 8% | Signal frequency characteristics |
| RMS Energy Similarity | 7% | Volume characteristics |

An overall score >= 0.65 indicates the same speaker.

### Voice Cloning `clone`

Transform the source audio's voice timbre to match the target voice.

```bash
# Basic usage
voiceclone clone source.wav target.wav -o output.wav

# Specify cloning method
voiceclone clone source.wav target.wav -o output.wav --method hybrid

# Custom parameters
voiceclone clone source.wav target.wav -o output.wav \
  --method hybrid \
  --pitch 2.0 \          # Pitch adjustment (semitones)
  --speed 1.0 \          # Speed factor
  --volume 3.0 \         # Volume adjustment (dB)
  --formant 1.0 \        # Formant shift (semitones)
  --blend 0.5            # Blend factor (0-1)
```

### Speaker Identification `identify`

Match unknown audio against registered voiceprints in the database.

```bash
voiceclone identify unknown.wav --threshold 0.65
voiceclone identify unknown.wav --threshold 0.65 --verbose    # Verbose output
```

### Database Management

```bash
# List all registered voiceprints
voiceclone list
voiceclone list --json                  # JSON format output

# Delete a specific voiceprint
voiceclone delete <voice_id>

# View database statistics
voiceclone stats

# Export database
voiceclone export -o backup.json

# Import database
voiceclone import backup.json
voiceclone import backup.json --overwrite    # Overwrite existing records
```

### Batch Cloning `batch`

Perform batch voice cloning on all WAV files in a directory.

```bash
voiceclone batch ./source_wavs/ target_voice.wav -o ./cloned_output/
voiceclone batch ./source_wavs/ target_voice.wav --method pitch_shift
```

### Test Audio Generation `generate`

Generate sine wave or voice-like test tones.

```bash
# Generate a sine wave
voiceclone generate -f 440 -d 1.0 -o sine.wav

# Generate a voice-like test tone (with harmonics, vibrato, and ADSR envelope)
voiceclone generate --voice-like --frequency 150 --duration 2 -o voice.wav
voiceclone generate --voice-like --frequency 150 --duration 2 --harmonics 8 -o voice.wav
```

### Interactive Mode `interactive`

Enter the full-featured interactive terminal interface with menu-driven operation.

```bash
voiceclone interactive
```

The interactive mode includes the following menu options:
- Register a voiceprint
- Analyze audio
- Compare voices
- Clone voice
- Identify speaker
- List registered voiceprints
- Database statistics
- Generate test audio
- Export/Import database

### Custom Database Path

All commands support the `--db` parameter for custom database paths:

```bash
voiceclone --db /path/to/custom.db list
voiceclone --db ./my_voices.db register audio.wav --name "Bob"
```

---

## 💡 Design Philosophy & Roadmap

### Design Principles

1. **Zero Dependencies**: Core functionality uses only the Python standard library, ensuring it works out of the box on any Python 3.8+ environment
2. **Modular Architecture**: Audio I/O, feature extraction, voiceprint management, cloning engine, and TUI are independent modules for easy maintenance and extension
3. **Data-Driven**: Voiceprint database uses JSON format for storage, offering strong readability and easy debugging and migration
4. **Progressive Complexity**: From simple sine wave generation to complex hybrid cloning methods, meeting needs at different levels

### Architecture Overview

```
voiceclone_lite/
├── __init__.py          # Package entry, version info
├── audio.py             # Audio I/O & signal processing (WAV read/write, resampling, normalization, etc.)
├── features.py          # Feature extraction (MFCC, spectral analysis, pitch detection, voice fingerprinting)
├── database.py          # Voiceprint database management (registration, query, import/export)
├── cloner.py            # Voice cloning engine (transformation algorithms, batch processing, synthesizer)
├── cli.py               # Command-line interface (argument parsing, command routing)
└── tui.py               # Terminal UI (colored output, waveform visualization, interactive menu)
```

### Tech Stack

| Module | Standard Library |
|--------|-----------------|
| Binary Data Processing | `struct` |
| Mathematical Computation | `math` |
| Data Serialization | `json` |
| Hashing & Digests | `hashlib` |
| File & Path Operations | `os` |
| Command-Line Parsing | `argparse` |
| Data Structures | `dataclasses`, `enum` |
| Type Annotations | `typing` |

### Roadmap

- [x] v1.0.0 - Core features: Audio I/O, MFCC extraction, voiceprint registration/identification, voice cloning, TUI
- [ ] v1.1.0 - Enhanced feature extraction: Delta-MFCC, energy-normalized MFCC
- [ ] v1.2.0 - Advanced cloning algorithms: LPC-based precise formant manipulation
- [ ] v1.3.0 - Real-time processing mode: microphone input real-time identification
- [ ] v2.0.0 - Optional deep learning backend: ONNX Runtime integration (keeping zero-dependency core)

---

## 📦 Installation & Deployment

### System Requirements

- Python 3.8 or higher
- Operating System: Windows / macOS / Linux
- No third-party packages required

### Installation Methods

```bash
# Method 1: pip install (recommended)
git clone https://github.com/gitstq/VoiceClone-Lite.git
cd VoiceClone-Lite
pip install -e .

# Method 2: Run directly
cd VoiceClone-Lite
PYTHONPATH=src python -m voiceclone_lite.cli <command>

# Method 3: Development environment (with test dependencies)
pip install -e ".[dev]"
```

### Verify Installation

```bash
voiceclone --version
# Output: VoiceClone-Lite v1.0.0

voiceclone --help
# Output: Complete command help information
```

### Running Tests

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
python -m pytest tests/

# Run tests with coverage report
python -m pytest tests/ --cov=voiceclone_lite
```

### Database Location

The default database path is `~/.voiceclone/voices.db`, customizable via the `--db` parameter.

---

## 🤝 Contributing Guide

We welcome and appreciate contributions of all forms! Whether it's submitting bug reports, feature suggestions, or directly submitting code.

### Reporting Bugs

1. Submit on the [Issues](https://github.com/gitstq/VoiceClone-Lite/issues) page with a clear description
2. Include your OS, Python version, and steps to reproduce
3. Attach relevant audio files or error logs if possible

### Submitting Code

1. Fork this repository
2. Create a feature branch: `git checkout -b feat/your-feature`
3. Write code with clear commit messages
4. Write or update corresponding test cases
5. Run tests to ensure they pass: `python -m pytest tests/`
6. Push to your fork and open a Pull Request

### Commit Message Convention

Following [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: new feature
fix: bug fix
docs: documentation update
refactor: code refactoring
test: test-related
chore: maintenance tasks
```

### Code Style

- Follow PEP 8 coding standards
- Add docstrings to all public functions
- Keep functions focused and concise
- Maintain zero external dependencies for core functionality

---

## 📄 License

This project is licensed under the [MIT License](https://opensource.org/licenses/MIT).

```
MIT License

Copyright (c) 2025 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

See the [LICENSE](LICENSE) file for details.
