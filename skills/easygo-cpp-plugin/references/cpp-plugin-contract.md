# EasyGo C++ 插件协议参考

本参考是对 EasyGo C++ 插件运行时契约的复刻，可在不持有 EasyGo 源码的情况下使用。

## 加载流程

- EasyGo 读取插件目录下的 `plugin.json`。
- 把插件目录和 `ExeName` 拼成完整路径，交给 `QLibrary` 加载动态库。
- 加载成功后，EasyGo 依次解析 `InitPlugin`、`Query`、`GetContextMenu`，并尝试解析可选
  的 `UpdateSetting`。
- `InitPlugin` 返回 `false`，或必需导出函数缺失，插件会初始化失败。

## 运行模型与工作目录

C++ 插件以动态库形式 **加载进 EasyGo 主进程内** 运行（不是独立子进程）。因此：

- 当前工作目录（cwd）是 **宿主 EasyGo 的**，不是插件目录。任何 `fopen`/相对路径文件
  IO 都不能依赖 cwd。
- 用 `InitPlugin` 传入的 `pluginPath` 拼绝对路径来定位配置、数据、日志、资源
  （官方示例：`pluginPath + "/Setting.json"`）。
- 例外：结果项的 `IconPath` 由引擎解析，相对路径会按插件目录展开，所以图标可直接写
  `img/app.png`；`Ra_` 标记和绝对路径原样使用。
- 这与 Python 插件相反——Python 插件是子进程，cwd 就是插件目录。

## C++ 插件 ABI

`PluginType: "c++"`：所有导出函数用 **cdecl** 调用约定，`Query`/`GetContextMenu` 走
`bool(char*, char*, int*)` 的 **二段式 buffer** 协议（见下文）。注意这与插件反向调用宿主
`Ra_*` 时用的 `__stdcall` 不是一回事——插件自己的导出函数不要加 `__stdcall`。

## ExeName

新 C++ 插件推荐把 `ExeName` 写成动态库基名，不带平台前缀和后缀：

```json
"ExeName": "easygo_demo"
```

EasyGo 会传入完整路径 `<插件目录>/<ExeName>` 给 `QLibrary`，由 Qt 按平台解析实际动态
库文件。旧插件的 `"easygo_demo.dll"` 或 `"libeasygo_demo.so"` 写法仍兼容。

## 必需导出函数

```cpp
extern "C" bool InitPlugin(char* pluginPath);
extern "C" bool Query(char* queryJson, char* resultJson, int* length);
extern "C" bool GetContextMenu(char* resultJson, char* menuJson, int* length);
```

### InitPlugin

`InitPlugin` 在动态库加载成功后调用一次。

- `pluginPath`: 当前插件文件夹路径。
- 常见用途：保存插件目录、创建数据目录、读取配置、初始化缓存、启动后台定时任务。
- 返回 `true` 表示初始化成功；返回 `false` 表示插件不可用。

### Query

`Query` 在用户触发插件查询时调用，负责返回结果列表。

- `queryJson`: 查询 JSON，包含 `RawQuery`、`Keyword`、`Parameter`。
- `resultJson`: 输出 buffer。
- `length`: 输出 JSON 长度。

EasyGo 使用二段式 buffer 协议：

1. 第一次调用时 `resultJson == nullptr`，插件生成 JSON 并设置 `*length = json.size()`。
2. 第二次调用时 `resultJson != nullptr`，插件把同一份 JSON 写入 buffer。

写入时包含字符串结尾 `\0`。当前 EasyGo 会分配 `length + 10` 字节。

### GetContextMenu

`GetContextMenu` 在用户打开某条结果行的右键菜单时调用。

- `resultJson`: 当前结果行摘要 JSON，包含 `ID`、`Title`、`SubTitle`、`ExtraData`。
- `menuJson`: 输出 buffer。
- `length`: 输出 JSON 长度。

返回格式和 `Query` 相同，根对象包含 `Results` 数组。没有右键菜单时返回空数组或
`false`。

## 可选导出函数

```cpp
extern "C" void UpdateSetting();
extern "C" void CustomAction(char* parameter);
```

- `UpdateSetting`: 用户修改配置文件后由 EasyGo 调用，插件在这里重新读取配置。
- `CustomAction`: 结果项 `Action.FuncName` 不以 `Ra_` 开头时，EasyGo 会在动态库里解析
  同名 `void(char*)` 函数并调用。

## Query 输入 JSON

```json
{
  "RawQuery": "demo text",
  "Keyword": "demo",
  "Parameter": "text"
}
```

- `RawQuery`: 用户完整输入。
- `Keyword`: 命中的插件关键字。
- `Parameter`: 关键字后的参数部分。

## GetContextMenu 输入 JSON

```json
{
  "ID": "98451A7B5C764F6A9A3814EF7E4AFEEC",
  "Title": "结果标题",
  "SubTitle": "结果副标题",
  "ExtraData": "opaque-data"
}
```

`ExtraData` 是 `Query` 返回结果项时写入的不透明数据，适合传递行 ID、文件路径、业务
对象 key 等。

## 输出 JSON

`Query` 和 `GetContextMenu` 都返回同一结构：

```json
{
  "Results": [
    {
      "Title": "结果标题",
      "SubTitle": "结果副标题",
      "IconPath": "img/app.png",
      "ExtraData": "opaque-data",
      "ShowType": 0,
      "Action": {
        "FuncName": "Ra_CopyPath",
        "Parameter": "payload",
        "HideWindow": true
      }
    }
  ]
}
```

字段说明：

| 字段 | 类型 | 说明 |
|------|------|------|
| `Title` | string | 结果主标题。 |
| `SubTitle` | string | 结果副标题；`ShowType == 1` 时作为富文本内容（**纯文本+内联图片，不支持 HTML/Markdown**，用 `[pic=...]` 插图）。 |
| `IconPath` | string | 相对插件目录的图标路径、绝对路径或特殊 `Ra_*` 图标标记；为空时使用插件默认图标。 |
| `ExtraData` | string | 透传给 `GetContextMenu` 的不透明数据。 |
| `ShowType` | int | 显示类型：`0` 普通、`1` 富文本（纯文本+内联图片，非 HTML/Markdown）、`2` 音乐行。 |
| `Action` | object | 用户回车或点击该行时执行的动作。 |

`Action` 字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `FuncName` | string | `Ra_*` 内置动作，或插件动态库导出的自定义动作函数名。 |
| `Parameter` | string | 传给动作的字符串参数；复杂参数建议用 JSON 字符串。 |
| `HideWindow` | bool | 动作执行后是否隐藏 EasyGo 窗口；默认 `true`。刷新、分页、改查询通常设为 `false`。 |

## 编码注意

EasyGo 2.0.3 对 Query 和 GetContextMenu 的输入均固定使用 GBK，Linux 也一样。先转 UTF-8 再解析；GBK 无法表示的字符可能在宿主侧已丢失。返回值按宿主本地编码读，模板用 `dump(-1, ' ', true)` 输出 ASCII JSON 转义。InitPlugin 的路径和自定义动作参数来自本地编码，不能统一按 GBK 解码。
