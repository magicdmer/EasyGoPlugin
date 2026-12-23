---
name: easygo-python-plugin
description: 创建或修改 EasyGo 启动器的 Python 插件。当用户想要构建、初始化、扩展或调试 EasyGo 插件（PluginType "python"）时使用——涵盖 plugin.json 元数据、PythonPlugin 基类、Query/GetContextMenu 处理函数、结果项、内置 Ra_* 动作、自定义动作回调、PythonPluginAPI 桥接、配置文件以及本地测试。
author: magicdmer
version: 1.1.0
updated: 2026-12-23
---

# 编写 EasyGo Python 插件

EasyGo 是一个 Qt 启动器（类似 Wox/Flow）。一个 Python 插件就是放到
`EasyGo/Plugins/<name>/` 下的一个文件夹。当用户的查询匹配到插件关键字时，EasyGo 会
启动 Python 解释器，传给它一个 JSON 参数，并从 stdout 读取返回的 JSON。插件渲染出
一列结果行；在某一行上按回车会触发一个 **Action（动作）**。

## 独立开发与验证

本技能包含 EasyGo 2.0.3 的测试基类 `scripts/PythonPlugin.py`。无需下载 EasyGo 源码或安装宿主。

脚本使用 Python 3.7+ 标准库。以下命令在技能目录执行，Windows 可将 `python3` 换为 `py -3`。实际开发时可用脚本绝对路径和工作区内的目标目录，避免在技能目录内留下项目。只测试可信插件，会执行初始化、查询和菜单逻辑。

```sh
python3 scripts/test_plugin.py MyPlugin --init
python3 scripts/test_plugin.py MyPlugin --demo
```

`--init` 仅创建新目录并生成 32 位大写十六进制随机 ID。更新已有插件时保留原 ID。
`--demo` 专用于原始模板，额外断言中文、引号、反斜杠等能从查询传到菜单。改业务后去掉该选项，按需重复传 `--query "测试"` 指定输入。
普通测试检查清单、资源、返回结构、每次查询首行的菜单，允许空结果。需另核对业务期望、实际点击效果和 UI。发布时保留随模板附带的许可文件。

脚本为每次调用启动新进程，自动设置 cwd 和 PYTHONPATH。模板测试还会调用示例 custom_action 并验证提示命令，普通测试不执行自定义回调。发布整个 MyPlugin 文件夹，无需打包 scripts 或修改 sys.path。实际使用时由 EasyGo 发行版提供 JsonRPC。

## EasyGo 如何运行插件（调用约定）

EasyGo 大致这样启动插件：

```
pythonw.exe -B <ExeName> '<json>'      # Windows（Linux 上为 python3）
```

- **工作目录** = 插件文件夹。因此所有相对路径（图标、配置、日志文件）都相对于插件
  文件夹解析。使用 `img/app.png` 这样的相对路径。
- **`PYTHONPATH`** 被设置为 EasyGo 的 `JsonRPC` 文件夹，因此运行时
  `from PythonPlugin import PythonPlugin` 能正常工作。
- **`sys.argv[1]`** 是一个 JSON 对象：`{"FuncName": "<method>", "Parameter": "<text>"}`。
  `FuncName` 取值为 `InitPlugin`、`Query`、`GetContextMenu`，或某个自定义动作名。
- 插件向 stdout **打印一个 JSON 对象**。基类（`JsonRPC/PythonPlugin.py`）负责解析
  argv、分发到对应方法、并包装返回值。你只需重写方法即可。

通常你完全不需要自己解析 argv——只要继承 `PythonPlugin`，基类会替你完成。基类源码
见 `reference/python-plugin-base.md`。

## 查询触发与拖放

- `PluginMode` 缺省为 `RealMode`，输入变化即查询。用户保存的模式和关键词可覆盖清单。
- `EnterMode` 下按空格切分参数并忽略空段。段数小于整数 `Argc`（默认 1）时仍会查询，适合返回提示；达到后通常等回车，强制刷新除外。网络插件应先检查参数，避免空输入发请求。
- `EnableSeparate` 为整数，默认 1 允许进入独立插件窗口，0 关闭。
- `AcceptType` 如 `"png,jpg"`，按拖入文件的后缀匹配，不带点、逗号后不加空格，忽略大小写。目录使用 `folder`，参数为本地路径。仅处理拖放的插件可将 `Keyword` 设为空字符串。

## 入口与清单（另附图标）

**`plugin.json`** —— 由 EasyGo 读取的插件元数据：

```json
{
  "ID": "98451A7B5C764F6A9A3814EF7E4AFEEC",
  "Keyword": "guid",
  "Name": "Generate GUID",
  "Description": "Generate a GUID",
  "Author": "yourname",
  "Version": "1.0.0",
  "PluginType": "python",
  "PluginMode": "EnterMode",
  "IconPath": "img/app.png",
  "Platforms": ["win32", "linux"],
  "ExeName": "main.py"
}
```

| 字段 | 是否必填 | 说明 |
|-------|----------|-------|
| `ID` | 是 | 32 位大写十六进制 GUID，**每个插件唯一**。重新生成，切勿复用。 |
| `Keyword` | 是 | 触发词。字符串，或字符串数组（多个关键字）。`"*"` 匹配一切。 |
| `Name` / `Description` / `Author` / `Version` | 是 | 在插件管理器中显示。 |
| `PluginType` | 是 | 必须为 `"python"`。 |
| `PluginMode` | 否 | `"EnterMode"`（按 Argc 决定何时等回车）或 `"RealMode"`（边输入边实时出结果；省略时为默认值）。 |
| `IconPath` | 是 | 默认图标，相对路径，推荐正斜杠（`img/app.png`）。 |
| `Platforms` | 否 | 例如 `["win32", "linux"]`。省略时默认为 `["win32"]`。 |
| `ExeName` | 是 | 入口 `.py` 文件。 |
| `CfgPath` | 否 | 插件读写的 JSON 配置文件的相对路径（如 `setting.json`）。 |
| `Website` | 否 | 项目地址。 |

**入口脚本**（`ExeName`，例如 `main.py`）：

```python
# -*- coding: utf-8 -*-
from PythonPlugin import PythonPlugin


class Main(PythonPlugin):

    def Query(self, param):
        q = param.strip()
        if not q:
            return [{
                "Title": "Generate GUID",
                "SubTitle": "Type a number to generate that many",
                "IconPath": "img/app.png",
            }]
        # ... 构建结果 ...
        return [{
            "Title": "result text",
            "SubTitle": "press Enter to copy",
            "IconPath": "img/app.png",
            "Action": {"FuncName": "Ra_CopyPath", "Parameter": "result text"},
        }]


if __name__ == '__main__':
    Main()
```

`if __name__ == '__main__': Main()` 这一行是必需的——构造该类对象正是触发分发的动作。

## 结果项结构

`Query` 和 `GetContextMenu` 返回一个 **dict 列表**。可识别的键：

| 键 | 类型 | 含义 |
|-----|------|---------|
| `Title` | str | 主标题行。 |
| `SubTitle` | str | 副标题行。当 `ShowType` 为 1 时，此字段存放富文本内容。 |
| `IconPath` | str | 相对路径（相对插件文件夹）、绝对路径，或特殊的 `Ra_*` 图标标记（见参考）。为空时回退到插件默认图标。 |
| `ExtraData` | str | 透传到 `GetContextMenu` 的不透明数据——用它来标识右键菜单对应的是哪一行。 |
| `ShowType` | int | `0` 默认，`1` 富文本（`SubTitle` 渲染为**纯文本+内联图片**，**不支持 HTML/Markdown**，用 `[pic=...]` 插图），`2` 音乐行（播放/暂停图标）。 |
| `Action` | dict | 回车时执行的动作。`{"FuncName": ..., "Parameter": ..., "HideWindow": bool}`。 |

`Action.HideWindow` 默认为 `true`（执行后窗口关闭）。设为 `false` 可保持 EasyGo 打开
——分页、原地刷新、或需要重新查询的动作都需要它。

## 动作：内置 `Ra_*` 与自定义回调

用户按回车时，EasyGo 查看 `Action.FuncName`：

- **以 `Ra_` 开头** → EasyGo 在进程内运行内置处理器（剪贴板、打开文件、修改查询
  等）。完整列表见 `reference/actions-api.md`。
- **其他任意名称** → EasyGo 以 `FuncName=<该名称>` **重新调用你的 Python 脚本**，
  调用你类上对应的方法 `self.<name>(parameter)`。这就是回车时运行自定义 Python 的
  方式。

最常用的内置动作：

| FuncName | Parameter | 效果 |
|----------|-----------|--------|
| `Ra_CopyPath` | 文本 | 复制文本到剪贴板（主力动作）。 |
| `Ra_Open` | 路径 / "exe" 参数 | 启动文件或程序。 |
| `Ra_OpenWeb` | url | 通过系统 shell 打开 URL（或文件）。 |
| `Ra_OpenFileFolder` | 文件路径 | 打开所在文件夹并选中该文件。 |
| `Ra_ChangeQuery` | 文本 | 用 `text` 替换整个查询框内容。 |
| `Ra_ChangeQueryPara` | 文本 | 把查询设为 `"<keyword> <text>"`——停留在插件内。适合分页。 |
| `Ra_ReQuery` / `Ra_Reload` | "" | 重新执行当前查询 / 重载 EasyGo。 |

完整表格（复制/删除/回收、消息/提示/内容弹窗、编辑文件、音乐）见
`reference/actions-api.md`。

### 自定义回调模式

```python
class Main(PythonPlugin):
    def Query(self, param):
        return [{
            "Title": "Add to word book",
            "IconPath": "img/app.png",
            "Action": {
                "FuncName": "save_word",       # 非 Ra_* → 调用 self.save_word
                "Parameter": "hello",
                "HideWindow": False,           # 保持窗口打开，以便看到重新查询结果
            },
        }]

    def save_word(self, parameter):
        # 执行操作（写文件、调用 API ……）
        PythonPluginAPI.ReQuery()              # 通知 EasyGo 刷新
```

## PythonPluginAPI：从回调中向 EasyGo 推送动作

在自定义回调里你无法返回结果行——而是调用 `PythonPluginAPI` 的类方法，它们会
**打印** 一条 JSON 命令供 EasyGo 执行（自定义回调的 stdout 由 EasyGo 逐行读取并当作
命令解析）：

`ChangeQuery(q)`、`Reload()`、`ReQuery()`、`ShowMsg(title, msg)`、
`ShowTip(title, msg)`、`ShowContent(title, msg)`、`EditFile(title, filePath)`、
`PlayMusic(path)`、`PauseMusic()`、`StopMusic()`，以及 `ToImageCode(picPath)`（返回
富文本行用的 `[pic=...]` 标记）。与基类一起导入：
`from PythonPlugin import PythonPlugin, PythonPluginAPI`。

> ⚠️ **`PythonPluginAPI` 的方法只能在自定义回调方法中调用——绝不能用于 `Query`、
> `GetContextMenu` 或 `InitPlugin`。**（`ToImageCode` 是唯一例外：它只是拼接字符串、
> 不打印任何内容，所以在任何地方都安全。）
>
> 原因：除 `ToImageCode` 外，每个 `PythonPluginAPI` 方法都会 `print` 一条 JSON 命令。
> 而 `Query` / `GetContextMenu` / `InitPlugin` 的返回值已经被基类 `print` 成 **一个**
> JSON 文档，EasyGo 会把这三者的 **整个 stdout** 当作单个 JSON 对象解析。多打印的命令
> 会让 stdout 出现两段 JSON → 解析失败 → **不显示任何结果**。自定义回调则不同：EasyGo
> 按行切分其 stdout 并逐行当作命令解析，所以那里允许打印。若要从 `Query` 影响结果列表，
> **返回结果行**；若要弹窗/提示/重新查询，请在自定义回调里做。

## 右键菜单

重写 `GetContextMenu(self, data)` 可为选中行添加二级菜单。`data` 是一个 **JSON
字符串**——用 `json.loads` 解析。它包含 `ID`、`Title`、`SubTitle`、`ExtraData`。返回
一个结果 dict 列表（结构相同，通常配合自定义回调动作和 `HideWindow: False`）。用
`Query` 中设置的 `ExtraData` 来识别是哪一行。

```python
def GetContextMenu(self, data):
    data = json.loads(data)
    return [{
        "Title": "Remove from word book",
        "IconPath": "img/app.png",
        "Action": {"FuncName": "remove_word",
                   "Parameter": data["ExtraData"],
                   "HideWindow": False},
    }]
```

## 配置文件

在 plugin.json 中声明 `"CfgPath": "setting.json"` 并随插件提供一个 `setting.json`。
由于工作目录就是插件文件夹，用普通文件 IO 读写即可：

```python
with open('setting.json', 'r', encoding='utf-8') as f:
    cfg = json.load(f)
```

`CfgPath` 还会让 EasyGo 的界面提供一个“编辑设置”入口。把密钥/API key 放这里，不要
硬编码。

## 依赖

第三方包（如 `requests`、`lxml`、`cn2an`）写到插件文件夹下的 `requirements.txt`。
EasyGo 安装插件时会检测这个文件并安装依赖。可行时优先用标准库，并对可选导入做保护，
让插件能优雅降级。

## 生命周期、网络与缓存

每次调用都会启动新解释器。启动扫描时可能跳过 Python 的 InitPlugin，安装时可能调用它。不要依赖它设置实例变量、创建目录或预热缓存。Query、菜单和动作通过 ExtraData、Parameter 或文件传递状态。

网络请求显式指定超时，例如 `urllib.request.urlopen(url, timeout=5)`。按查询词和相关设置区分缓存，短期缓存可使用带时间戳的 JSON。并发写入用同目录唯一临时文件加 `os.replace`，损坏或过期按未命中处理。日志只写 stderr 或文件，避免密钥进入日志。

单测纯业务逻辑可直接调用独立 helper。协议测试始终使用上方脚本，避免在入口添加测试 print 或替换基类。

## 构建检查清单

1. 全新的 32 位大写十六进制 `ID`。
2. `plugin.json` 合法；`ExeName` 与入口文件一致；`IconPath` 用 `/`。优先用 **小写**
   源文件/资源文件名（如 `main.py`、`img/app.png`）——Linux 区分大小写，`ExeName`/
   `IconPath` 必须与磁盘上的实际大小写完全一致。
3. 类继承 `PythonPlugin`；`Query(self, param)` 返回一个 dict 列表。
4. 处理 **空查询**（`param.strip() == ""`）并给出有帮助的提示行。
5. 每个可操作的行都有 `Action`；除非需要自定义回调，否则用 `Ra_CopyPath`。
6. 自定义回调若要重新查询或显示反馈，使用 `HideWindow: False`。`PythonPluginAPI.*`
   （`ToImageCode` 除外）**只能** 在自定义回调里调用，绝不用于 `Query` /
   `GetContextMenu` / `InitPlugin`。
7. 图标文件确实存在于所引用的相对路径上。
8. 用 try/except 包裹网络/IO，崩溃时返回一个友好的错误行而不是直接挂掉（崩溃 = stdout
   为空 = 不显示任何结果）。
9. 存在 `if __name__ == '__main__': <Class>()`。
10. 安装前用上面的方式在本地测试所有分支。

## 参考文件

- `reference/actions-api.md` —— 全部 `Ra_*` 动作、特殊图标标记、ShowType 细节，以及
  完整的 `PythonPluginAPI`。
- `reference/python-plugin-base.md` —— 精简展示的 `JsonRPC/PythonPlugin.py` 基类。
- `templates/` —— 可直接复制的 `plugin.json` 与 `main.py` 骨架。

## 外部参考

本技能可独立使用，无需下载 [EasyGo 源码](https://github.com/magicdmer/EasyGo)。遇到未覆盖的接口、运行结果与预期不符，或需要确认版本兼容性时，按下表查阅相关源码。

以下链接指向本技能适配的 `v2.0.3`。用户使用其他版本时，先切换到对应标签或提交。若说明与目标版本源码冲突，以该版本的实际实现为准。无法访问源码时，继续使用随附的协议、模板和测试脚本，并说明哪些行为尚未确认。

| 源码 | 查阅内容 |
| --- | --- |
| [JsonRPC/PythonPlugin.py](https://github.com/magicdmer/EasyGo/blob/v2.0.3/JsonRPC/PythonPlugin.py) | 核对基类如何分发方法、包装返回值，以及 PythonPluginAPI 如何输出命令。 |
| [Plugin.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/Plugin.cpp) | 查看 PythonPlugin 如何启动解释器、传递参数、解析标准输出和执行回调。 |
| [PluginManager.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/PluginManager.cpp) | 排查插件初始化时机、关键词和拖放类型匹配。 |
| [MainDialog.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/MainDialog.cpp) | 核对查询触发条件、回车行为和窗口交互。 |
| [QueryTask.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/QueryTask.cpp) | 追踪查询任务在线程中的执行过程。 |
