# EasyGo 插件仓库

EasyGo 是一款支持 Windows 和 Linux 的快捷启动工具。本仓库收录 EasyGo 的插件安装包、部分插件源码和开发资料。下载主程序和了解使用方法，请访问 [EasyGo 主仓库](https://github.com/magicdmer/EasyGo)。

## 工程结构

**plugin**:  插件目录，格式为 `.plugin`  ，其实就是 zip 格式改了后缀，具体可以看压缩包自带的文档

**sources/** 按平台存放插件源码。现有的 C++ 工程和易语言源码在 [win32/](sources/win32/)。后续 Linux 专用插件放在 `sources/linux/`，共用一套源码的跨平台插件放在 `sources/cross-platform/`。Python 插件的源码也可以解压对应的 `.plugin` 包查看。

**skills/** 收录两套插件编写 Skill，包含开发说明、模板和本地测试脚本。

- [编写 EasyGo C++ 插件](skills/easygo-cpp-plugin/SKILL.md)
- [编写 EasyGo Python 插件](skills/easygo-python-plugin/SKILL.md)

## 注意事项
你可以fork或者参考该工程结构，弄一个自己的插件仓库，供自己使用

如需为 EasyGo 的音乐播放功能安装解码器，请从 [LAV Filters 官方发布页](https://github.com/Nevcairiel/LAVFilters/releases/latest) 下载安装包。



## 帮助文档
1. 可以直接查看 github 上的 wiki 分类
2. 查看压缩包类的 mht 文档



## 交流
1. QQ群: 707119847
2. 小众软件论坛
3. Discussions
