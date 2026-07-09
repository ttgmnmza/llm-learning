# 斗地主AI助手

一个基于 [DouZero](https://github.com/kwai/DouZero) 深度强化学习的斗地主辅助工具。

通过识别屏幕上的手牌和记录场上出牌历史，利用 ResNet 神经网络模型评估所有合法出牌方案，推荐胜率最高的出牌选择。

## ✨ 功能特性

- **屏幕识别手牌**：通过 OpenCV 模板匹配自动识别手牌，支持鼠标框选识别区域和实时截屏识别
- **AI 出牌推荐**：基于 DouZero ResNet 预训练模型，评估所有合法出牌，给出胜率最高的推荐及 Top10 备选方案
- **出牌历史追踪**：逐轮记录场上出牌（谁出了什么），自动推算上家出牌、剩余牌数、炸弹数，让模型获得完整历史上下文
- **多种皮肤支持**：内置 m/c/o/z 四种扑克牌模板前缀，适配不同游戏界面
- **GUI + CLI 双入口**：图形界面方便日常使用，命令行适合脚本集成

## 🖥️ 界面预览

```
┌─────────────────────────────────────────┐
│ 角色: [landlord ▼]                      │
├─────────────────────────────────────────┤
│ 我的手牌: [3 4 5 6 7 10 10 J Q K A 2 X D] │
├─────────────────────────────────────────┤
│ 截图识别手牌                              │
│ 区域 x,y,w,h: [100][100][800][150] [框选] │
│ [从图片识别] [截屏识别] [实时识别] 模板:[m] │
├─────────────────────────────────────────┤
│ 当前要接的牌: [8 8]  (有历史时自动填充)    │
├─────────────────────────────────────────┤
│ 出牌历史                                 │
│ 角色: [地主 ▼] [10 10 或 不出] [添加][撤销][清空] │
│ ┌──┬──────┬────────┐                    │
│ │# │ 角色  │ 出牌    │                    │
│ │1 │ 地主  │ 3 4 5 6 7 │                  │
│ │2 │ 地主下家│ 8 8    │                    │
│ │3 │ 地主上家│ 不出   │                    │
│ └──┴──────┴────────┘                    │
├─────────────────────────────────────────┤
│ 牌局信息: 炸弹[0] 剩余[15][17][15]       │
│              [获取AI推荐]                 │
├─────────────────────────────────────────┤
│ 最佳出牌: 10 10                          │
│ AI评分: 0.0665                           │
│ ┌──┬──────────┬────────┐                │
│ │# │ 推荐出牌  │ AI评分  │                │
│ │1 │ 10 10    │ 0.0665 │                │
│ │2 │ X D      │-0.0573 │                │
│ │3 │ 不出      │-0.0780 │                │
│ └──┴──────────┴────────┘                │
└─────────────────────────────────────────┘
```

## 📦 安装

### 环境要求

- Windows 10/11
- Python 3.9+（已在 Python 3.13 验证）

### 步骤

```bash
cd doudizhu-assistant
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

> 模型文件已包含在 `assets/models/` 下（来自社区 ResNet 版本）。

## 🚀 使用

### 图形界面

```bash
.venv\Scripts\python main.py
```

**操作流程：**

1. **选角色**：选择你是地主 / 地主上家 / 地主下家
2. **识别手牌**：
   - 点击「框选识别区域」→ 在屏幕上拖拽框选手牌所在区域
   - 点击「开始实时识别」→ 每 2 秒自动截屏识别并刷新手牌
   - 也可以手动输入或从图片文件识别
3. **记录出牌历史**（可选但推荐）：
   - 选择角色 → 输入出的牌（如 `10 10` 或 `不出`）→ 点击「添加」
   - 系统自动更新剩余牌数、炸弹数、当前要接的牌
4. **获取推荐**：点击「获取AI推荐」→ 得到胜率最高的出牌及 Top10 备选

### 命令行

```bash
.venv\Scripts\python cli.py --hand "3 4 5 6 7 10 10 J Q K A 2 X D" --last "10 10" --role landlord
```

参数说明：
- `--hand`：手牌，空格分隔，10 用 `10`，小王 `X`，大王 `D`
- `--last`：上家出的牌（留空表示先手）
- `--role`：`landlord` / `landlord_up` / `landlord_down`
- `--bomb`：已出现炸弹数（默认 0）
- `--left`：各玩家剩余牌数，格式 `地主,上家,下家`（如 `15,17,15`）

## 📁 项目结构

```
doudizhu-assistant/
├── main.py               # PyQt6 GUI 主窗口
├── cli.py                # 命令行入口
├── ai.py                 # AI 推理（加载模型、构造 InfoSet、调用 DeepAgent）
├── rules.py              # 斗地主合法出牌生成
├── recognizer.py         # OpenCV 模板匹配识别手牌
├── region_selector.py    # 全屏鼠标框选器
├── capture_worker.py     # 实时截屏识别线程
├── search_utility.py     # 出牌路径搜索（辅助工具）
├── paths.py              # PyInstaller 资源路径解析
├── rthook_torch.py       # PyInstaller 运行时钩子（修复 torch DLL 加载）
├── doudizhu_ai.spec      # PyInstaller 构建配置
├── requirements.txt      # Python 依赖
├── assets/
│   ├── models/           # 3个 ResNet 预训练模型 (41MB)
│   └── pics/             # 扑克牌模板图片 (4种皮肤)
└── douzero/              # DouZero 框架
    ├── env/              # 游戏环境、规则引擎、出牌生成器
    ├── dmc/              # 模型定义、训练代码
    └── evaluation/       # DeepAgent 推理接口
```

## 🔧 打包成 EXE

```bash
.venv\Scripts\pip install pyinstaller
.venv\Scripts\pyinstaller doudizhu_ai.spec --noconfirm
```

产物在 `dist/DouDizhuAI/`，将整个文件夹拷贝即可使用（约 1.2GB，主要是 PyTorch）。

**打包注意事项：**
- PyQt6 需使用 6.7.x 版本（6.11.x 存在 DLL 兼容性问题）
- `rthook_torch.py` 用于修复 PyInstaller 环境下 torch DLL 初始化失败
- `recognizer.py` 使用 `np.fromfile + cv2.imdecode` 替代 `cv2.imread` 以支持中文路径

## 🧠 技术原理

### 识别

使用 OpenCV 的 `cv2.matchTemplate` 进行模板匹配。每种牌面（3~2, 小王, 大王）有 4 种皮肤模板（m/c/o/z 前缀），根据游戏界面选择对应前缀。匹配后通过中心点距离去重，避免同一张牌被多次识别。

### AI 推理

1. **合法出牌生成**：根据手牌和上家出牌，生成所有合法出牌组合（单张、对子、三张、顺子、炸弹等 14 种牌型）
2. **特征构造**：将手牌、对手手牌、历史出牌序列、剩余牌数等编码为 ResNet 输入特征
3. **模型评估**：ResNet 模型对每个合法出牌输出胜率预测值
4. **推荐排序**：按胜率排序，给出 Top10 推荐

### 出牌历史追踪

每轮出牌记录为 `(位置, 出牌)` 元组，从中自动推算：
- **last_move**：倒序扫描历史，找到上一个非自己出的非 pass 牌
- **played_cards**：累积每个位置已出的所有牌
- **last_move_dict**：每个位置最后一次出的牌
- **bomb_num**：自动统计四条和王炸
- **剩余牌数**：初始值减去已出牌数

## 📚 参考资料

- [kwai/DouZero](https://github.com/kwai/DouZero) — 快手开源的斗地主 AI
- [tianqiraf/DouZero_For_HappyDouDiZhu](https://github.com/tianqiraf/DouZero_For_HappyDouDiZhu) — 欢乐斗地主适配版
- [Vincentzyx/DouZero_For_HLDDZ_FullAuto](https://github.com/Vincentzyx/DouZero_For_HLDDZ_FullAuto) — 全自动版（ResNet 模型来源）
- [ZDZX-T/cardRecorder](https://github.com/ZDZX-T/cardRecorder) — 记牌器参考

## ⚠️ 免责声明

本项目仅供学习和技术交流，请勿用于作弊或违反游戏用户协议的场景。作者不对因使用本项目而产生的任何后果负责。
