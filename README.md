# 背屏音乐歌词

这是一个基于小米官方背屏音乐卡片的运行时模板，提供自适应标题/歌词排版、普通显示与 AOD 布局，以及 Magisk/KernelSU 模块安装方式。

## 使用说明

安装模块后，无需额外配置：

1. 打开网易云音乐的“蓝牙音乐歌词”功能。
2. 连接蓝牙设备。
3. 播放音乐，背屏音乐卡片会自动显示歌词并按容器宽度调整字号和行数。

除网易云音乐外，其他播放器也会使用自适应标题排版。标题达到两行或三行时，作者详情会自动隐藏；三行仍放不下时只在末尾省略。

## 构建

需要 Windows PowerShell 和 Python 3。先在仓库根目录执行：

```powershell
python -X utf8 Lyrics-Music/source/build_card.py
python -X utf8 Lyrics-Music-Magisk/source/build_module.py
```

构建结果：

- `Lyrics-Music.zip`：卡片 ZIP，根目录直接包含 `manifest.xml`。
- `Lyrics-Music-Magisk-v1.0.0.zip`：Magisk/KernelSU 模块 ZIP，可直接刷入。

模块会接管：

`/data/system/theme_magic/users/0/subscreencenter/smart_assistant/music`

不会修改小米背屏助手 APK 或系统分区。模块服务会在开机后检查运行时模板，如果背屏助手重新释放官方模板，会自动恢复自定义卡片。

## 目录结构

```text
Lyrics-Music/              卡片源码、资源和电脑预览器
Lyrics-Music-Magisk/       模块脚本和模块元数据
```

`payload/`、`rendered/`、ZIP 和 Python 缓存均为构建生成物，不提交到源码仓库。

## 卸载

在 Magisk 或 KernelSU 中卸载“背屏音乐歌词”模块即可。模块卸载脚本会解除临时锁并尝试恢复官方运行时模板。
