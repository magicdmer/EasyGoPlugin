# EasyGo C++ 动作与 API 参考

EasyGo 给 C++ 插件提供两类动作接口：

- **被动动作**：插件在结果项 `Action.FuncName` 中返回 `Ra_*`，用户点击结果时由 EasyGo
  在进程内执行。
- **主动 API**：插件自定义动作函数中直接调用 EasyGo 导出的 `Ra_*` C 函数，用于改查询、
  刷新、提示、打开内容窗口等。

## 被动内置 `Ra_*` 动作

设置在结果项的 `Action.FuncName` 上。当名称以 `Ra_` 开头时，EasyGo 在自身进程内运行
对应的内置处理器，`Action.Parameter` 作为唯一字符串参数传入。

### 剪贴板 / 文件

| FuncName | Parameter | 效果 |
|----------|-----------|------|
| `Ra_CopyPath` | 文本 | 复制纯文本到剪贴板。最常用的复制动作。 |
| `Ra_Copy` | 文件路径 | 把文件对象复制到剪贴板，可在文件夹中粘贴。 |
| `Ra_CopyImage` | 图片路径 | 加载图片并把位图复制到剪贴板。 |
| `Ra_Open` | 路径，或 `"exe" 参数` | 打开文件、文件夹或启动程序。Windows 支持带引号 exe 加参数；Linux 可启动可执行文件、`.desktop` 或用 `xdg-open` 打开路径。 |
| `Ra_OpenWeb` | URL 或路径 | 通过系统 shell 打开 URL/路径；Windows 使用 `ShellExecute`，Linux 使用 `xdg-open`。 |
| `Ra_OpenFileFolder` | 文件路径 | 打开文件所在目录；Windows 会选中文件，Linux 打开所在文件夹。 |
| `Ra_Delete` | 路径 | 永久删除文件或目录。目录会递归删除。 |
| `Ra_Recycle` | 路径 | 移入回收站/废纸篓；旧 Qt 版本会走工程内回收站 helper。 |

### 查询 / 窗口控制

| FuncName | Parameter | 效果 |
|----------|-----------|------|
| `Ra_ChangeQuery` | 文本 | 用该文本替换 EasyGo 查询框内容；文本变化会触发重新查询。 |
| `Ra_ChangeQueryPara` | 文本 | 把查询设为 `"<当前插件关键字> <文本>"`，适合分页、二级命令或停留在当前插件内。 |
| `Ra_ReQuery` | 空字符串 | 重新执行当前查询。 |
| `Ra_Reload` | 空字符串 | 重载 EasyGo，重新扫描插件和配置。 |
| `Ra_ActivePlugin` | 查询文本 | 激活指定查询文本。 |
| `Ra_TopResult` | `{"Query","FilePath"}` JSON | 把结果加入置顶记录。 |
| `Ra_DownResult` | `{"Query","FilePath"}` JSON | 从置顶记录移除结果。 |

### 弹窗 / 反馈

| FuncName | Parameter | 效果 |
|----------|-----------|------|
| `Ra_ShowMsg` | `{"Title","Msg"}` JSON 或纯文本 | 显示消息框。纯文本会使用插件名生成默认标题。 |
| `Ra_ShowTip` | `{"Title","Msg"}` JSON 或纯文本 | 显示短提示。纯文本会使用插件名生成默认标题。 |
| `Ra_ShowContent` | `{"Title","Msg"}` JSON 或纯文本 | 打开只读内容窗口；内容支持文本和 `[pic=路径或URL]` 图片标记。 |
| `Ra_EditFile` | `{"Title","FilePath"}` JSON 或文件路径 | 打开文本编辑窗口，显示并编辑指定文件。 |

### 插件安装 / 卸载

| FuncName | Parameter | 效果 |
|----------|-----------|------|
| `Ra_Install` | 插件包下载 URL | 下载插件包并调用 EasyGo 安装流程。 |
| `Ra_Uninstall` | 插件 ID 或路径参数 | 调用插件管理器卸载插件。 |

### 音乐

| FuncName | Parameter | 效果 |
|----------|-----------|------|
| `Ra_PlayMusic` | 本地路径或 URL | 播放或切换音乐；再次调用可切换播放状态。 |
| `Ra_PauseMusic` | 空字符串 | 暂停当前音乐。 |
| `Ra_StopMusic` | 空字符串 | 停止当前音乐。 |

## 自定义动作

当 `Action.FuncName` 不以 `Ra_` 开头时，EasyGo 会从当前 C++ 插件动态库中解析同名导出
函数：

```cpp
extern "C" void SaveItem(char* parameter);
```

结果项示例：

```json
{
  "Title": "保存",
  "SubTitle": "保存当前内容",
  "Action": {
    "FuncName": "SaveItem",
    "Parameter": "{\"id\":\"123\"}",
    "HideWindow": false
  }
}
```

自定义动作适合执行副作用，例如写文件、更新配置、启动后台任务。动作完成后如需刷新列表，
可主动调用 EasyGo 导出的 API。

## C++ 主动 API

这些函数由 **EasyGo 主程序（宿主可执行文件）导出**，供插件在自定义动作里反向调用，
用于改查询、刷新、提示等。函数原型如下（复刻自 `Plugin.h`）：

```cpp
// 宿主侧导出原型（仅供理解签名；插件不要直接 #include/链接它）
PLUGIN_API void EASYGO_API Ra_ChangeQuery(const char* strQuery);
PLUGIN_API void EASYGO_API Ra_Reload();
PLUGIN_API void EASYGO_API Ra_ReQuery();
PLUGIN_API void EASYGO_API Ra_ShowMsg(const char* title, const char* msg);
PLUGIN_API void EASYGO_API Ra_ShowTip(const char* title, const char* msg);
PLUGIN_API void EASYGO_API Ra_ShowContent(const char* title, const char* msg);
PLUGIN_API void EASYGO_API Ra_EditFile(const char* title, const char* filePath);
PLUGIN_API void EASYGO_API Ra_PlayMusic(const char* musicPath);
// Windows: EASYGO_API = __stdcall ；Linux: EASYGO_API 为空（默认 cdecl）
```

> ⚠️ **不要直接调用 `Ra_ChangeQuery(...)` 然后去链接 EasyGo。** 这些符号导出在 EasyGo
> 的 **可执行文件** 里，发行包里没有给插件用的导入库（`.lib`/`.so`），直接调用会链接
> 失败。正确做法是 **运行时按名解析宿主里的符号**——这也是 Clock 等官方示例的做法：
>
> - Windows：`GetProcAddress(GetModuleHandle(NULL), "Ra_Xxx")`，函数指针用 `WINAPI`
>   （即 `__stdcall`）调用约定。宿主用 linker pragma 把装饰名重导出成 **未装饰** 的
>   `Ra_Xxx`，所以按干净的名字解析即可。
> - Linux：`dlsym(RTLD_DEFAULT, "Ra_Xxx")`，默认 cdecl（`EASYGO_API` 为空）。依赖宿主
>   以 `-rdynamic`/`-export-dynamic` 导出动态符号。

跨平台封装一层 helper（与官方示例同构），插件内部只调 helper：

```cpp
#if defined(_WIN32)
#include <windows.h>
inline void Ra_ChangeQuery(const char* q) {
    typedef void (WINAPI *Fn)(const char*);          // WINAPI = __stdcall
    auto fn = (Fn)GetProcAddress(GetModuleHandle(NULL), "Ra_ChangeQuery");
    if (fn) fn(q);
}
inline void Ra_ReQuery() {
    typedef void (WINAPI *Fn)();
    auto fn = (Fn)GetProcAddress(GetModuleHandle(NULL), "Ra_ReQuery");
    if (fn) fn();
}
inline void Ra_ShowTip(const char* title, const char* msg) {
    typedef void (WINAPI *Fn)(const char*, const char*);
    auto fn = (Fn)GetProcAddress(GetModuleHandle(NULL), "Ra_ShowTip");
    if (fn) fn(title, msg);
}
#else
#include <dlfcn.h>
inline void Ra_ChangeQuery(const char* q) {
    typedef void (*Fn)(const char*);                 // Linux: 默认 cdecl
    auto fn = (Fn)dlsym(RTLD_DEFAULT, "Ra_ChangeQuery");
    if (fn) fn(q);
}
inline void Ra_ReQuery() {
    typedef void (*Fn)();
    auto fn = (Fn)dlsym(RTLD_DEFAULT, "Ra_ReQuery");
    if (fn) fn();
}
inline void Ra_ShowTip(const char* title, const char* msg) {
    typedef void (*Fn)(const char*, const char*);
    auto fn = (Fn)dlsym(RTLD_DEFAULT, "Ra_ShowTip");
    if (fn) fn(title, msg);
}
#endif
```

EasyGo 还实现了 `Ra_PauseMusic()` 和 `Ra_StopMusic()`，但 `Plugin.h` 未声明它们；解析
不到时记得判空（上面的 helper 已经 `if (fn)` 保护），不要在缺失时崩溃。

主动 API 的典型用法（在自定义动作里）：

```cpp
extern "C" void SaveItem(char* parameter) {
    // 写文件或更新状态...
    Ra_ShowTip("保存成功", parameter ? parameter : "");
    Ra_ReQuery();
}
```

不要在 `Query` 或 `GetContextMenu` 中调用主动 API。它们应该只返回 JSON 结果；提示、
刷新、改查询这类副作用放到自定义动作函数中执行。

## 特殊图标标记

`IconPath` 除相对/绝对图片路径外，还可以使用以下标记：

| 标记 | 显示效果 |
|------|----------|
| `Ra_FileIcon` | 文件类型图标。 |
| `Ra_FolderIcon` | 文件夹图标。 |
| `Ra_DriveIcon` | 磁盘驱动器图标。 |
| `Ra_NativeIcon` | 从目标路径提取的原生图标。 |
| `Ra_NativeIconExtra` | 原生图标的大尺寸/扩展变体。 |

使用原生图标时，EasyGo 通常会根据结果关联路径推导图标。

## ShowType

| 值 | 常量 | 行为 |
|----|------|------|
| `0` | `SHOW_TYPE_DEFAULT` | 普通 `Title`/`SubTitle` 结果行。 |
| `1` | `SHOW_TYPE_RICHTEXT` | `SubTitle` 渲染到文本面板：**纯文本 + 内联图片**。用 `[pic=路径或URL]` 标记插图。 |
| `2` | `SHOW_TYPE_MUSIC` | 音乐行；和 `Ra_PlayMusic`、`Ra_PauseMusic`、`Ra_StopMusic` 配合。 |

> ⚠️ **`SHOW_TYPE_RICHTEXT` 不支持 HTML / Markdown。** 名字叫"富文本"，但 EasyGo
> 只把 `SubTitle` 按 `[pic=...]` 标记切片：图片片段用 `QImage` 插入，其余片段一律按
> **纯文本** 插入（`insertText`，不是 `insertHtml`）。因此 `<b>`、`<a href>`、`<font>`、
> `<br>` 等标签会被原样当字符显示，**不会被解析**。换行用 `\n`，唯一的"富"就是内联图片。
>
> ⚠️ **`[pic=<本地路径>]` 的图片文件在插入后会被删除**（对本地图和下载的临时图都执行
> `QFile::remove`）。不要直接传想保留的原图路径——先拷一份临时文件再传。图片超过窗口
> 宽度会自动缩放；`http(s)` URL 会先同步下载到临时目录再插入。`Ra_ShowContent` 的内容
> 窗口走同一套渲染，规则一致。
