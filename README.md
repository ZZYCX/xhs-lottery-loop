# xhs-lottery-loop

小红书私信抽奖快速循环技能，面向 DSH Go 的手机 GUI 自动化。

它会复用已经打开的好友私信聊天框，从底部最新消息向上逐篇打开抽奖笔记，按固定四连处理：

- 点赞
- 收藏
- 关注
- 评论

每篇处理完写入本地状态文件，返回聊天继续上一篇，直到用户手动停止。

## 特点

- **快速模式**：只看标题、正文首屏和首图，不翻置顶评论、不滑图 2、不研究额外动作。
- **固定四连**：不依赖活动规则是否完整；已经点赞/收藏/关注的不会重复点。
- **断点续跑**：作者 + 标题作为去重键，跨回合复用同一状态文件。
- **评论辅助**：内置 50—100 汉字校验，提示虚构经历和通用抽奖口号。
- **安全停止**：验证码、风控、安全窗口、付款或隐私请求会立即停止。
- **可审计**：记录截止时间、参与要求、实际评论、汉字数和未完成的额外动作。

## 安装

```bash
git clone git@github.com:ZZYCX/xhs-lottery-loop.git \
  ~/.dsh/skills/xhs-lottery-loop
```

如果技能目录已存在，先备份再替换。

安装后在 DSH Go 的技能列表里应出现 `xhs-lottery-loop`。

## 使用

直接说：

> 使用 xhs-lottery-loop 继续处理笑笑的抽奖帖

或输入：

```text
/xhs-lottery-loop
```

使用前确保：

1. 小红书已经打开；
2. 私信聊天框已经打开；
3. 手机操控权限可用；
4. 用户明确要求参与抽奖。

## 状态文件

默认状态文件是当前工作区的 `xhs-lottery-state.json`，不会被提交到本仓库。

初始化：

```bash
python3 scripts/xhs_lottery_state.py init --friend "笑笑"
```

查重：

```bash
python3 scripts/xhs_lottery_state.py check \
  --author "作者" --title "帖子标题"
```

记录完成：

```bash
python3 scripts/xhs_lottery_state.py mark \
  --author "作者" --title "帖子标题" \
  --like --collect --follow --comment \
  --requirements "固定四连" \
  --comment-text "实际发布的评论"
```

记录跳过：

```bash
python3 scripts/xhs_lottery_state.py skip \
  --author "作者" --title "帖子标题" \
  --reason "明显过期/资格明显不符/页面完全读不到"
```

校验评论：

```bash
python3 scripts/xhs_lottery_state.py comment-check \
  --text "皓月银耳夹配浅色大衣很利落，通勤路上听着喜欢的歌，整个人都会松下来。冬天戴帽子围巾也不容易和耳机打架，想试试这副新配色。"
```

查看进度：

```bash
python3 scripts/xhs_lottery_state.py show
```

## 开发

```bash
python3 -m unittest discover -s tests -v
```

## 边界

- 不破解验证码、不绕过平台风控、不调用小红书私有接口。
- 不自动付款、不填写身份证/地址/手机号、不加入群聊。
- 遇到安全窗口立即停止。
- 状态文件包含用户自己的帖子和评论记录，默认不提交。

## License

未声明许可证。如需开源授权，请由仓库所有者补充。
