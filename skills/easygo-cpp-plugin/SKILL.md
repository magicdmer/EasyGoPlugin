---
name: easygo-cpp-plugin
description: 创建、修改或调试 EasyGo 启动器的 C++ 原生插件（PluginType "c++"）。当用户要编写 EasyGo 动态库插件、处理 InitPlugin/Query/GetContextMenu/UpdateSetting/自定义动作导出函数、plugin.json 元数据、JSON 结果项、Ra_* 内置动作、CMake 构建、跨 Windows/Linux 路径和进程兼容性时使用。
author: magicdmer
version: 1.1.0
updated: 2026-12-23
---

# 编写 EasyGo C++ 插件

EasyGo 的 C++ 插件是放到 `EasyGo/Plugins/<name>/` 下的动态库插件。主程序读取
`plugin.json`，把插件目录和 `ExeName` 拼成完整路径后交给 `QLibrary` 加载，然后按固定
C ABI 解析导出函数。新插件优先用 `templates/cmake-plugin/` 作为起点。

## 独立开发与验证

基于 EasyGo 2.0.3。只需本技能、CMake 3.20+、C++17 工具链和测试用 Python。Linux 需要支持 GBK 的 iconv（常见 glibc 已提供），Windows 用系统 API。无需 EasyGo 源码、Qt SDK、宿主导入库或联网下载 JSON 库。

脚本使用 Python 3.7+ 标准库。以下命令在技能目录执行，Windows 可将 `python3` 换为 `py -3`。实际开发时可用脚本绝对路径和工作区内的目标目录，避免在技能目录内留下项目。只测试可信插件，会执行初始化、查询和菜单逻辑。

```sh
python3 scripts/test_plugin.py MyNative --init
cmake -S MyNative -B build-native -DCMAKE_BUILD_TYPE=Release
cmake --build build-native --config Release
cmake --install build-native --config Release --prefix stage/MyNative
python3 scripts/test_plugin.py stage/MyNative --demo
```

`--init` 仅创建新目录并生成 32 位大写十六进制随机 ID。更新已有插件时保留原 ID。
`--demo` 专用于原始模板，额外断言中文、引号、反斜杠等能从查询传到菜单。改业务后去掉该选项，按需重复传 `--query "测试"` 指定输入。
普通测试检查清单、资源、返回结构、每次查询首行的菜单，允许空结果。需另核对业务期望、实际点击效果和 UI。发布时保留随模板附带的许可文件。

测试用 Python、插件库和最终宿主位数须匹配。脚本用 ctypes 校验导出、二段式长度及结尾、动作结构和自定义动作符号，不执行点击。修改 `project(...)` 时同步改 `ExeName`，新增资源同步修改 CMake 安装规则。只发布 `stage/MyNative` 的内容，使用新的暂存目录以免覆盖用户配置。

## 工作流

1. 先对齐导出函数的 C ABI（`InitPlugin`/`Query`/`GetContextMenu` 及可选的
   `UpdateSetting`/自定义动作），契约见下文与 `references/cpp-plugin-contract.md`。若手头
   有目标 EasyGo 版本的 `Plugin.h` 可再核对签名，但没有源码也能照本 skill 复刻的 ABI 开发。
2. 新插件优先复制 `templates/cmake-plugin/`，改 `plugin.json`、目标名、关键字、图标和
   `main.cpp` 的业务逻辑。
3. 修改现有插件时保留 ABI，隔离平台相关代码，并把路径、文件和进程操作改成跨平台实现。
4. 构建后把动态库、`plugin.json`、图标、配置文件放在同一插件目录；新插件的
   `ExeName` 推荐写动态库基名，不写平台前缀和后缀。
5. 用本地 harness 或 EasyGo 实际加载测试：空查询、正常查询、右键菜单、每个自定义动作、
   配置更新和错误路径都要覆盖。

## plugin.json

EasyGo 加载插件时读取这些字段：

```json
{
  "ID": "98451A7B5C764F6A9A3814EF7E4AFEEC",
  "Keyword": "demo",
  "Name": "Demo Native Plugin",
  "Description": "Demo EasyGo C++ plugin",
  "Author": "yourname",
  "Version": "1.0.0",
  "PluginType": "c++",
  "PluginMode": "EnterMode",
  "IconPath": "img/app.png",
  "Platforms": ["win32", "linux"],
  "ExeName": "easygo_demo",
  "CfgPath": "setting.json"
}
```

- `ID`: 32 位大写十六进制，必须唯一。
- `Keyword`: 字符串或字符串数组；`"*"` 匹配全部查询。
- `PluginType`: C++ 原生插件必须是 `"c++"`。
- `PluginMode`: `"EnterMode"` 多数插件使用；省略时主程序默认为 `"RealMode"`。
- `Platforms`: 省略时 EasyGo 默认为 `["win32"]`。跨平台插件显式写
  `["win32", "linux"]`。
- `ExeName`: 新插件推荐写动态库基名，例如 `"easygo_demo"`。EasyGo 会传入插件目录下的
  完整基名路径给 `QLibrary`，由 Qt 按平台解析实际库文件。旧插件写
  `"easygo_demo.dll"` 或 `"libeasygo_demo.so"` 仍可兼容。
- `IconPath`/`CfgPath`: 相对插件目录解析；为了 Linux，磁盘大小写必须完全匹配。

## 查询触发与拖放

- `PluginMode` 缺省为 `RealMode`，输入变化即查询。用户保存的模式和关键词可覆盖清单。
- `EnterMode` 下按空格切分参数并忽略空段。段数小于整数 `Argc`（默认 1）时仍会查询，适合返回提示；达到后通常等回车，强制刷新除外。网络插件应先检查参数，避免空输入发请求。
- `EnableSeparate` 为整数，默认 1 允许进入独立插件窗口，0 关闭。
- `AcceptType` 如 `"png,jpg"`，按拖入文件的后缀匹配，不带点、逗号后不加空格，忽略大小写。目录使用 `folder`，参数为本地路径。仅处理拖放的插件可将 `Keyword` 设为空字符串。

## C ABI

导出函数必须使用 C linkage，避免 C++ name mangling。Windows 用
`__declspec(dllexport)`；Linux 用 `__attribute__((visibility("default")))`。不要给插件的
导出函数（`Query`/`GetContextMenu`/自定义动作等）加 `__stdcall`——EasyGo 按普通 C 调用
约定（cdecl）解析它们。注意这与 EasyGo **主动导出** 给插件调用的 `Ra_*` 函数不同：那些
在 Windows 上是 `__stdcall`（见 `references/actions-api.md`）。

必需导出：

```cpp
extern "C" bool InitPlugin(char* pluginPath);
extern "C" bool Query(char* queryJson, char* resultJson, int* length);
extern "C" bool GetContextMenu(char* resultJson, char* menuJson, int* length);
```

可选导出：

```cpp
extern "C" void UpdateSetting();
extern "C" void MyAction(char* parameter);
```

### 导出函数职责

- `InitPlugin(char* pluginPath)`: EasyGo 加载动态库后调用一次。`pluginPath` 是当前插件
  文件夹路径。插件通常在这里保存插件目录、创建数据目录、读取配置、初始化缓存或启动
  定时任务。返回 `false` 会让插件初始化失败。**务必保存 `pluginPath`**：C++ 插件是被
  加载进 EasyGo 进程内运行的，**当前工作目录是宿主的、不是插件目录**，所以配置/数据/
  日志等一切文件 IO 都要用 `pluginPath` 拼绝对路径，不能依赖相对 cwd（官方 Setting
  示例就是用 `pluginPath + "/Setting.json"`）。这点和 Python 插件相反（后者 cwd 就是
  插件目录）。注意：结果项里的 `IconPath` 是例外——引擎会把相对路径按插件目录解析，
  所以图标仍可写 `img/app.png`。
- `Query(char* queryJson, char* resultJson, int* length)`: 用户查询插件时调用。输入是
  查询 JSON，输出是结果列表 JSON。EasyGo 会调用两次：第一次 `resultJson == nullptr`
  取长度，第二次传入 buffer 取内容。
- `GetContextMenu(char* resultJson, char* menuJson, int* length)`: 用户打开某条结果的
  右键菜单时调用。输入是结果行摘要 JSON，输出同样是 `Results` 数组。没有右键菜单时
  返回空 `Results` 或 `false`。
- `UpdateSetting()`: 用户修改插件配置后通知插件刷新配置。没有配置文件或不需要热更新时
  可以不导出。
- `MyAction(char* parameter)`: 自定义点击动作。结果项里的 `Action.FuncName` 不以
  `Ra_` 开头时，EasyGo 会在当前动态库里查找同名 `void(char*)` 导出函数并调用。

`Action.FuncName` 以 `Ra_` 开头时由 EasyGo 内置处理；其他名称会被
`QLibrary.resolve(FuncName)` 查找并异步调用同名 `void(char*)` 导出函数。

## Query 和 GetContextMenu

EasyGo 对 C++ 插件使用二段式 buffer 协议：

1. 第一次调用：`pResult == nullptr`，插件构造 JSON，设置 `*length = json.size()`。
2. 第二次调用：`pResult != nullptr`，插件把同一个 JSON 写入调用方提供的 buffer。

每次调用分别加锁仍可能在两次调用之间被其他查询覆盖。宿主在同一线程完成一对调用，模板按线程和接口分别缓存结果，第二次核对长度后连同结尾 `\0` 写入。长度按字节计，不含结尾，宿主分配 `length + 10`。不要跨 C ABI 抛异常。

`Query` 输入 JSON：

```json
{"RawQuery":"demo abc","Keyword":"demo","Parameter":"abc"}
```

`GetContextMenu` 输入 JSON：

```json
{"ID":"...","Title":"row title","SubTitle":"row subtitle","ExtraData":"opaque"}
```

返回 JSON 必须是对象，根字段为 `Results` 数组：

```json
{
  "Results": [
    {
      "Title": "Result title",
      "SubTitle": "Result subtitle",
      "IconPath": "img/app.png",
      "ExtraData": "opaque-id",
      "ShowType": 0,
      "Action": {
        "FuncName": "Ra_CopyPath",
        "Parameter": "text to copy",
        "HideWindow": true
      }
    }
  ]
}
```

可识别结果字段：`Title`、`SubTitle`、`IconPath`、`ExtraData`、`ShowType`、`Action`。
`ShowType`: `0` 默认，`1` 富文本（`SubTitle` 渲染为**纯文本+内联图片，不支持
HTML/Markdown**，用 `[pic=...]` 插图），`2` 音乐行。`IconPath` 为空时回退到插件默认
图标；相对路径以插件目录为基准；`Ra_*` 和绝对路径会原样使用。

## 动作

优先用内置 `Ra_*` 动作表达简单行为：

- `Ra_CopyPath`: 复制文本。
- `Ra_Open`: 打开文件或启动程序。
- `Ra_OpenWeb`: 用系统 shell 打开 URL。
- `Ra_OpenFileFolder`: 打开所在文件夹并选中文件。
- `Ra_EditFile`: 打开编辑文件入口。
- `Ra_ChangeQuery`: 替换整个查询框。
- `Ra_ChangeQueryPara`: 把查询设成 `"<keyword> <parameter>"`。
- `Ra_ReQuery` / `Ra_Reload`: 重新查询 / 重载。

自定义动作只适合插件内部状态修改、文件写入、复杂业务逻辑。需要刷新或提示时，可从
自定义动作中反向调用 EasyGo 主程序导出的 `Ra_ChangeQuery`、`Ra_ReQuery`、`Ra_ShowMsg`
等函数。**这些符号导出在 EasyGo 可执行文件里，发行包不提供导入库，不能直接链接**——要
在运行时按名解析：Windows 用 `GetProcAddress(GetModuleHandle(NULL), "Ra_Xxx")`（函数
指针为 `__stdcall`），Linux 用 `dlsym(RTLD_DEFAULT, "Ra_Xxx")`（默认 cdecl）。完整的
跨平台 helper 和签名见 `references/actions-api.md`。本地单元测试解析不到这些符号，应判空
降级或提供 stub。

完整 `Ra_*` 动作、特殊图标标记、`ShowType`、以及 C++ 自定义动作中可主动调用的
EasyGo 导出函数见 `references/actions-api.md`。

## 跨平台规则

- 用 CMake 组织构建。
- 用 `std::filesystem::path` 处理路径，输出给 EasyGo 的相对资源路径统一用 `/`。
- Windows 专属代码放进 `#ifdef _WIN32`，Linux 提供等价实现或降级提示。
- 启动进程优先返回 `Ra_Open`/`Ra_OpenWeb` 动作，让 EasyGo 处理；必须自己启动时，
  Windows 用 `CreateProcessW`，Linux 用 `std::system`/`posix_spawn`/桌面环境工具并做好
  shell quoting。
- 不要使用 `MAX_PATH` 固定数组、`strcpy`、`sprintf`、`PathFileExistsA`、
  `CreateDirectoryA`、`DeleteFileA` 作为跨平台实现。用 `std::string`、
  `std::filesystem::{exists,create_directories,remove}` 和安全复制。
- EasyGo 2.0.3 对 Query 和 GetContextMenu 的输入均固定使用 GBK，Linux 也一样。先转 UTF-8 再解析；GBK 无法表示的字符可能在宿主侧已丢失。返回值按宿主本地编码读，模板用 `dump(-1, ' ', true)` 输出 ASCII JSON 转义。InitPlugin 的路径和自定义动作参数来自本地编码，不能统一按 GBK 解码。

## 模板

- `templates/cmake-plugin/`：最小 CMake C++ 插件模板，包含跨平台 `plugin.json`、
  导出宏、JSON 结构、二段式 buffer helper 和示例动作。
- 如需更详细的协议摘要，读取 `references/cpp-plugin-contract.md`。
- 如需完整动作说明，读取 `references/actions-api.md`。

模板自带 nlohmann/json 3.11.3 单头文件及 MIT 许可。无需阅读或改动 third_party。配置示例通过 `setting.json` 的 `CopyTitle` 修改标题，`UpdateSetting` 负责刷新。

## 检查清单

1. `plugin.json` 合法，`ID` 唯一，`PluginType` 为 `"c++"`。
2. `Platforms` 包含目标平台；Linux 发布包不能只继承默认 `win32`。
3. 新插件 `ExeName` 写动态库基名；保留旧插件带后缀写法时要确认文件名大小写匹配。
4. 导出 `InitPlugin`、`Query`、`GetContextMenu`，函数名未被 C++ mangling。
5. `Query` 空参数返回友好提示行，不崩溃。
6. 二段式 buffer 协议正确；第一次设置长度，第二次写入同一 JSON。
7. 所有结果的 `IconPath` 指向存在文件或留空回退。
8. 点击动作优先用 `Ra_*`；自定义动作导出 `void Name(char*)`。
9. 自定义动作要设置 `HideWindow: false`，如果动作后需要留在 EasyGo 中刷新结果。
10. 反向调用 `Ra_*` 主动 API 时用 `GetProcAddress`/`dlsym` 运行时解析宿主符号，并判空
    降级——不要尝试链接 EasyGo。
11. 所有文件/配置/数据路径基于 `InitPlugin` 的 `pluginPath` 拼绝对路径，不依赖 cwd
    （C++ 插件在宿主进程内运行）。
12. 路径、文件、进程启动代码在 Windows/Linux 都有实现或明确降级。
13. 至少运行本地构建，并用 EasyGo 或 harness 测 Query、菜单和动作。

## 外部参考

本技能可独立使用，无需下载 [EasyGo 源码](https://github.com/magicdmer/EasyGo)。遇到未覆盖的接口、运行结果与预期不符，或需要确认版本兼容性时，按下表查阅相关源码。

以下链接指向本技能适配的 `v2.0.3`。用户使用其他版本时，先切换到对应标签或提交。若说明与目标版本源码冲突，以该版本的实际实现为准。无法访问源码时，继续使用随附的协议、模板和测试脚本，并说明哪些行为尚未确认。

| 源码 | 查阅内容 |
| --- | --- |
| [Plugin.h](https://github.com/magicdmer/EasyGo/blob/v2.0.3/Plugin.h) | 核对 C++ 导出函数签名、调用约定及宿主提供的动作。 |
| [Plugin.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/Plugin.cpp) | 查看 CPlusPlugin 如何加载动态库、转换编码、分两次读取结果和执行动作。 |
| [PluginManager.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/PluginManager.cpp) | 排查插件初始化时机、关键词和拖放类型匹配。 |
| [MainDialog.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/MainDialog.cpp) | 核对查询触发条件、回车行为和窗口交互。 |
| [QueryTask.cpp](https://github.com/magicdmer/EasyGo/blob/v2.0.3/QueryTask.cpp) | 追踪查询任务在线程中的执行过程。 |
