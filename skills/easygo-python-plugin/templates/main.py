# -*- coding: utf-8 -*-
from PythonPlugin import PythonPlugin, PythonPluginAPI

ICON = "img/app.png"


class Main(PythonPlugin):

    def Query(self, param):
        q = param.strip()

        # 空查询 -> 显示一个提示行。
        if not q:
            return [{
                "Title": "My Plugin",
                "SubTitle": "Type something to start",
                "IconPath": ICON,
            }]

        try:
            value = self.do_work(q)
        except Exception as exc:
            return [{
                "Title": "Error",
                "SubTitle": str(exc),
                "IconPath": ICON,
            }]

        # 一个结果行，回车动作把文本复制到剪贴板。
        return [{
            "Title": value,
            "SubTitle": "Press Enter to copy",
            "IconPath": ICON,
            "ExtraData": value,            # 透传到 GetContextMenu
            "Action": {
                "FuncName": "Ra_CopyPath",
                "Parameter": value,
            },
        }]

    def GetContextMenu(self, data):
        import json
        data = json.loads(data)
        if not data.get("ExtraData"):
            return []
        return [{
            "Title": "Custom action",
            "SubTitle": "Runs self.custom_action",
            "IconPath": ICON,
            "Action": {
                "FuncName": "custom_action",   # 非 Ra_ -> 调用 self.custom_action
                "Parameter": data["ExtraData"],
                "HideWindow": False,
            },
        }]

    def custom_action(self, parameter):
        # 在这里执行操作，然后向 EasyGo 推送后续命令。
        PythonPluginAPI.ShowTip("My Plugin", "Did something with: %s" % parameter)

    @staticmethod
    def do_work(q):
        # 替换为真正的逻辑。
        return q.upper()


if __name__ == '__main__':
    Main()
