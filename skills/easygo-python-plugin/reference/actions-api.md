# EasyGo 动作与 API 参考

`Ra_*` 动作由 EasyGo 引擎内置实现；`PythonPluginAPI` 类来自运行时的
`JsonRPC/PythonPlugin.py`（基类源码见 `python-plugin-base.md`）。

## 内置 `Ra_*` 动作

设置在 `Action.FuncName` 上。当名称以 `Ra_` 开头时，EasyGo 在自身进程内运行对应的
内置处理器，`Parameter` 作为唯一的字符串参数传入。

### 剪贴板 / 文件
| FuncName | Parameter | 效果 |
|----------|-----------|--------|
| `Ra_CopyPath` | 文本 | 复制纯**文本**到剪贴板。最常用的动作。 |
| `Ra_Copy` | 文件路径 | 复制一个**文件**对象到剪贴板（可粘贴到文件夹）。 |
| `Ra_CopyImage` | 图片路径 | 加载图片文件并把**位图**复制到剪贴板。 |
| `Ra_Open` | 路径 或 `"exe" 参数` | 启动文件/程序。若用引号包裹，引号内为 exe，其余为参数。 |
| `Ra_OpenWeb` | url / 路径 | 通过系统 shell 打开（`ShellExecute` / `xdg-open`）。适合 URL。 |
| `Ra_OpenFileFolder` | 文件路径 | 打开所在文件夹并选中该文件。 |
| `Ra_Delete` | 路径 | 永久删除文件或目录（递归）。 |
| `Ra_Recycle` | 路径 | 移入回收站 / 废纸篓。 |

### 查询 / 窗口控制
| FuncName | Parameter | 效果 |
|----------|-----------|--------|
| `Ra_ChangeQuery` | 文本 | 用 `text` 替换整个查询文本。 |
| `Ra_ChangeQueryPara` | 文本 | 把查询设为 `"<插件关键字> <text>"`，停留在插件内。用于分页 / 逐层深入。 |
| `Ra_ReQuery` | "" | 重新执行当前查询（刷新结果）。 |
| `Ra_Reload` | "" | 重载 EasyGo（重新扫描插件）。 |

### 弹窗 / 反馈
| FuncName | Parameter | 效果 |
|----------|-----------|--------|
| `Ra_ShowMsg` | `{"Title","Msg"}` JSON 或纯文本 | 模态消息框。 |
| `Ra_ShowTip` | `{"Title","Msg"}` JSON 或纯文本 | 短暂的 toast / 提示。 |
| `Ra_ShowContent` | `{"Title","Msg"}` JSON 或纯文本 | 只读内容弹窗（适合长文本）。 |
| `Ra_EditFile` | `{"Title","FilePath"}` JSON 或一个路径 | 为该文件打开文本编辑弹窗。 |

### 音乐（与 `ShowType: 2` 配合）
| FuncName | Parameter | 效果 |
|----------|-----------|--------|
| `Ra_PlayMusic` | 本地路径或 URL | 播放/切换该曲目；该行显示播放/暂停图标。 |
| `Ra_PauseMusic` | "" | 暂停。 |
| `Ra_StopMusic` | "" | 停止。 |

> 带 JSON 参数的动作（`Ra_ShowMsg`/`Ra_ShowTip`/`Ra_ShowContent`/`Ra_EditFile`）既可
> 接收原始字符串，也可接收 JSON 对象。推荐用下面的 `PythonPluginAPI` 辅助方法来构建
> JSON，它会替你格式化。

## 自定义（非 `Ra_`）动作

任何不以 `Ra_` 开头的 `FuncName` 都会让 EasyGo 以该 `FuncName` 重新启动你的脚本。基类
会分发到 `self.<FuncName>(parameter)`。该方法可以：
- 执行副作用（写文件、调用 API），以及/或者
- 调用 `PythonPluginAPI.*` 辅助方法，向 EasyGo 推送后续命令。

当你希望 EasyGo 保持打开时（例如让随后的 `ReQuery`/`ChangeQuery` 可见），在这类动作
上设置 `"HideWindow": False`。

## 特殊图标标记（`IconPath`）

除相对/绝对图片路径外，`IconPath` 还接受以下标记，由 EasyGo 在显示时解析：

| 标记 | 显示的图标 |
|-------|------------|
| `Ra_FileIcon` | 操作系统的文件类型图标。 |
| `Ra_FolderIcon` | 通用文件夹图标。 |
| `Ra_DriveIcon` | 磁盘驱动器图标。 |
| `Ra_NativeIcon` | 从目标路径提取的原生图标。 |
| `Ra_NativeIconExtra` | 原生图标（大尺寸/extra 变体）。 |

使用原生/文件图标标记时，图标会根据相关路径推导得出（通常是 `Action.Parameter`）。

## ShowType 取值

| 值 | 常量 | 行为 |
|-------|----------|----------|
| `0` | `SHOW_TYPE_DEFAULT` | 普通的 Title/SubTitle 行。 |
| `1` | `SHOW_TYPE_RICHTEXT` | `SubTitle` 渲染到文本面板：**纯文本 + 内联图片**。用 `[pic=<路径或url>]` 标记插图，用 `PythonPluginAPI.ToImageCode` 构建标记。 |
| `2` | `SHOW_TYPE_MUSIC` | 音乐行；图标反映播放/暂停状态。与 `Ra_PlayMusic`/`Ra_PauseMusic` 配合。 |

> ⚠️ **`SHOW_TYPE_RICHTEXT` 不支持 HTML / Markdown。** 名字叫"富文本"，但 EasyGo
> 只做两件事：把 `SubTitle` 按 `[pic=...]` 标记切片，图片片段用 `QImage` 插入、其余片段
> 一律按 **纯文本** 插入（`insertText`，不是 `insertHtml`）。因此 `<b>`、`<a href>`、
> `<font>`、`<br>` 等标签会被原样当字符显示出来，**不会被解析**。换行直接用 `\n`，排版
> 只能靠空格/换行，唯一的"富"就是内联图片。
>
> ⚠️ **`[pic=<本地路径>]` 的图片文件在插入后会被删除**（源码对本地图和下载的临时图
> 都执行 `QFile::remove`）。所以不要直接传你想保留的原图路径——先拷到一份临时文件再传。
> 图片超过窗口宽度会自动缩放；`http(s)` 开头的 URL 会先同步下载到临时目录再插入。

## PythonPluginAPI（打印命令桥接）

`from PythonPlugin import PythonPluginAPI`。每个类方法都会在你的回调返回后，**打印**
一条 JSON 命令供 EasyGo 执行。

> ⚠️ **这些方法只能在自定义回调方法中调用——绝不能用于 `Query`、`GetContextMenu`
> 或 `InitPlugin`。** 这三者的返回值已经被打印为一个 JSON 文档，EasyGo 会把整个 stdout
> 当作一个 JSON 对象解析；多打印的命令会破坏它，导致调用返回空。例外：`ToImageCode`
> 不打印任何内容，在任何地方都安全。

| 方法 | 签名 | 用途 |
|--------|-----------|---------|
| `ChangeQuery` | `(query)` | 设置 EasyGo 的查询文本。 |
| `Reload` | `()` | 重载 EasyGo。 |
| `ReQuery` | `()` | 重新执行当前查询。 |
| `ShowMsg` | `(title, msg)` | 消息框。 |
| `ShowTip` | `(title, msg)` | toast / 提示。 |
| `ShowContent` | `(title, msg)` | 只读内容弹窗。 |
| `EditFile` | `(title, filePath)` | 打开文本编辑弹窗。 |
| `PlayMusic` | `(musicPath)` | 播放/切换曲目。 |
| `PauseMusic` | `()` | 暂停。 |
| `StopMusic` | `()` | 停止。 |
| `ToImageCode` | `(picPath) -> str` | 为富文本行返回 `"[pic=<picPath>]"`。**不**打印。 |
