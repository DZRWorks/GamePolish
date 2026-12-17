# Game Polish Eval · 游戏截图盲评

[English](README.md) · [技能入口](skills/game-polish-eval/SKILL.md) · [样例报告](examples/report.md) · [评分锚点](skills/game-polish-eval/references/rubric.md)

**只给玩家看三张截图，他能发现哪些用心之处？又能说出自己要做什么吗？**

这是一个给游戏开发者和发行团队使用的多模态 LLM Skill。模型看图并指出具体证据，Python 脚本负责准备材料、校验记录和标出分歧。适合挑选 Steam 商店图、检查界面和比较改版前后的变化。

**实机截图 → 独立看图 → 四项举证 → 复核分歧 → 一项改动 → 同条件复测**

## 一份示例

在这款虚构的推理游戏里，玩家能看出两张小票是同一份物证，却可能不知道能拿它做什么。

| 观察项目 | 得分 | 画面证据 |
| --- | ---: | --- |
| A 视觉统一 | 2 / 3 | 图 1 与图 2 的线描和墨色一致。 |
| B 有目的的细节 | 3 / 3 | 图 1 收据的右下缺角与图 2 档案中的票据吻合。 |
| C 视线引导 | 2 / 3 | 图 2 的亮框将视线引向姓名。 |
| D 交互呈现 | 1.5 / 3 | 一人看到了档案选中状态，另一人只看到了台词。 |

**两轮分别 8 分和 9 分，均分 8.5，建议复核。** 先把第三张图换成玩家向角色出示小票的一刻。让两组陌生玩家分别看新旧版五秒，比较能说出下一步操作的人数。[查看原始判断与缺图处理](examples/report.md)。

## 直接让模型看图

在支持图片的智能体里打开本仓库，指定读取 [SKILL.md](skills/game-polish-eval/SKILL.md)。也可把 [game-polish-eval 整个目录](skills/game-polish-eval) 放到智能体的技能目录中。附上同一版本的 2–3 张不同实机图，发送以下要求。

> 使用 $game-polish-eval 评价这组游戏截图。每项分数注明对应图号，只选一个最值得修改的地方。说明应该换图还是改游戏，以及怎么验证。

单评到这里即可。要比较改版，尽量保持分辨率、裁切、机位和操作阶段一致。先独立完成两组评分，再揭晓新旧顺序。

## 让两个模型独立评阅

使用 Python 3.10+ 在仓库根目录运行。工具只用标准库，支持 JPEG、PNG 和 WebP。把下面的文件名换成自己的实机图。

```sh
python skills/game-polish-eval/scripts/packet.py runs/set1 scene.png clue.png choice.png
```

1. 给一个全新视觉会话发送 `runs/set1/R1.md` 和所有编号图片。给另一个隔离会话发送 `R2.md` 和完全相同的图片。不要发送整个目录。两位评分员均只输出一行 JSON。
2. 把返回内容分别存成 UTF-8 文件 `runs/a.jsonl`、`runs/b.jsonl`，保留原编号。认出作品时要按知情评阅记录。
3. 执行下列命令，核对图片、检查分歧、生成报告。

```sh
python skills/game-polish-eval/scripts/score.py runs/a.jsonl runs/b.jsonl --packet runs/set1 --markdown --out runs/review.md
```

图片内容及顺序决定评阅编号。工具会拒绝完全重复的图片或无法匹配的编号。**副本保留图片元数据及画面中的作品名**，提交给模型前请检查。脚本不会联网。把图片发给外部模型时，该模型会收到你附上的素材。

## 如何读分数

四项各 0–3 分，双评取原始均值。总分差或单项差达到 2 分，或者两人分处 9 分分组线两侧，就保留分歧并提示复核。缺评、材料数量不一致或已知作品信息时，不合并为双盲分数。少于两张有效截图只作局部观察。

这套方法衡量截图传达的完成度。手感、音效、因果机制、是否好玩及销量都需要其他证据。程序不能查明两位评阅者是否真正独立、看过指定图片，也不能核实证据是否属实。

## 复现实例

```sh
python skills/game-polish-eval/scripts/score.py examples/round-a.jsonl examples/round-b.jsonl --markdown
python -m unittest discover -s tests -v
```

省略第二个文件可做单评，省略 `--markdown` 输出 JSONL。`--out` 只写新文件。[样例](examples/)全部使用虚构记录，不含游戏素材。
