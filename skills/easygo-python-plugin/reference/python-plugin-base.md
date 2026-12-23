# PythonPlugin 基类（协议摘录）

这是 EasyGo 自带的 `JsonRPC/PythonPlugin.py`，运行时会被放到 `PYTHONPATH` 上。你的
插件从它导入——**不要**把它复制到插件文件夹里。这里协议摘录是为了让你准确理解基类
都做了什么。

关键行为：
- `__init__` 解析 `sys.argv[1]`（`{"FuncName","Parameter"}`），按名称查找方法，用
  `Parameter` 调用它，然后打印包装后的结果。
- 对 `Query` / `GetContextMenu`，打印 `{"Results": <你的列表>}`。
- 对 `InitPlugin`，打印 `{"Result": <你的布尔值>}`。
- 对任何其他（自定义动作）`FuncName`，方法会运行但不会自动打印——你需自行通过
  `PythonPluginAPI` 发出后续命令。

```python
# -*- coding: utf-8 -*-
from __future__ import print_function
import json
import sys
import inspect

class PythonPlugin(object):
    """
    EasyGo python plugin base
    """

    def __init__(self):
        rpc_request = json.loads(sys.argv[1])
        request_method_name = rpc_request.get("FuncName")
        request_parameter = rpc_request.get("Parameter")
        methods = inspect.getmembers(self, predicate=inspect.ismethod)

        request_method = dict(methods)[request_method_name]
        results = request_method(request_parameter)

        if request_method_name == "Query" or request_method_name == "GetContextMenu":
            print(json.dumps({"Results": results}))
        elif request_method_name == "InitPlugin":
            print(json.dumps({"Result": results}))

    def InitPlugin(self, pluginPath):
        return True

    def Query(self, query):
        """sub class need to override this method"""
        return []

    def GetContextMenu(self, data):
        """optional context menu entries for a result"""
        return []


class PythonPluginAPI(object):

    @classmethod
    def ChangeQuery(cls, query):
        print(json.dumps({"FuncName": "Ra_ChangeQuery", "Parameter": query}))

    @classmethod
    def Reload(cls):
        print(json.dumps({"FuncName": "Ra_Reload", "Parameter": ""}))

    @classmethod
    def ReQuery(cls):
        print(json.dumps({"FuncName": "Ra_ReQuery", "Parameter": ""}))

    @classmethod
    def ShowMsg(cls, title, msg):
        param = json.dumps({"Title": title, "Msg": msg})
        print(json.dumps({"FuncName": "Ra_ShowMsg", "Parameter": param}))

    @classmethod
    def ShowTip(cls, title, msg):
        param = json.dumps({"Title": title, "Msg": msg})
        print(json.dumps({"FuncName": "Ra_ShowTip", "Parameter": param}))

    @classmethod
    def ShowContent(cls, title, msg):
        param = json.dumps({"Title": title, "Msg": msg})
        print(json.dumps({"FuncName": "Ra_ShowContent", "Parameter": param}))

    @classmethod
    def EditFile(cls, title, filePath):
        param = json.dumps({"Title": title, "FilePath": filePath})
        print(json.dumps({"FuncName": "Ra_EditFile", "Parameter": param}))

    @classmethod
    def PlayMusic(cls, musicPath):
        print(json.dumps({"FuncName": "Ra_PlayMusic", "Parameter": musicPath}))

    @classmethod
    def PauseMusic(cls):
        print(json.dumps({"FuncName": "Ra_PauseMusic", "Parameter": ""}))

    @classmethod
    def StopMusic(cls):
        print(json.dumps({"FuncName": "Ra_StopMusic", "Parameter": ""}))

    @classmethod
    def ToImageCode(cls, picPath):
        return "[pic=" + picPath + "]"
```
