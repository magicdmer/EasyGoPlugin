"""Standalone EasyGo 2.0.3 plugin smoke test. Run only on trusted plugins."""
import argparse
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def validate_rows(response, directory):
    rows = response["Results"]
    check(isinstance(rows, list), "Results must be a list")
    for row in rows:
        check(isinstance(row, dict), "Expected a result object")
        for key in ("Title", "SubTitle", "ExtraData", "IconPath"):
            check(isinstance(row.get(key, ""), str), key)
        icon = row.get("IconPath", "")
        if icon and not icon.startswith("Ra_"):
            check((directory / icon.replace("\\", "/")).is_file(), icon)
        check(row.get("ShowType", 0) in (0, 1, 2), "ShowType")
        if "Action" in row:
            validate_action(row["Action"])
    return rows


def validate_action(action):
    check(isinstance(action, dict), "Action must be an object")
    name = action.get("FuncName")
    check(isinstance(name, str) and name, "FuncName")
    check(isinstance(action.get("Parameter", ""), str), "Parameter")
    check(isinstance(action.get("HideWindow", True), bool), "HideWindow")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--init", action="store_true", help="create a new project and exit")
    parser.add_argument("--query", action="append", help="override default inputs, repeatable")
    parser.add_argument("--demo", action="store_true", help="assert template-specific behavior")
    args = parser.parse_args()
    directory = args.directory.resolve()
    manifest = directory / "plugin.json"
    if args.init:
        shutil.copytree(TEMPLATE, directory)
        cfg = json.loads(manifest.read_text(encoding="utf-8-sig"))
        cfg["ID"] = uuid.uuid4().hex.upper()
        manifest.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Created", directory, cfg["ID"])
        return
    cfg = json.loads(manifest.read_text(encoding="utf-8-sig"))
    check(re.fullmatch("[A-F0-9]{32}", cfg["ID"]), "ID")
    check(cfg["PluginType"] == KIND, "PluginType")
    for key in ("Name", "Version", "ExeName", "IconPath"):
        check(isinstance(cfg[key], str) and cfg[key], key)
    for key in ("IconPath", "CfgPath"):
        if cfg.get(key):
            check((directory / cfg[key].replace("\\", "/")).is_file(), cfg[key])
    keys = cfg["Keyword"]
    if isinstance(keys, str):
        keys = [keys]
    check(isinstance(keys, list) and keys and all(isinstance(k, str) for k in keys), "Keyword")
    check(any(keys) or cfg.get("AcceptType"), "Missing Keyword or AcceptType")
    platforms = cfg.get("Platforms", ["win32"])
    check(isinstance(platforms, list), "Platforms")
    supported = [p.strip().lower() for p in platforms if isinstance(p, str) and p.strip()]
    check(sys.platform in (supported or ["win32"]), "Platforms: " + sys.platform)
    call = connect(directory, cfg)
    for text in args.query or ["", "abc", "中文", 'a "b" \\ c']:
        rows = validate_rows(call("Query", text), directory)
        print(repr(text), len(rows), "results")
        if args.demo:
            check(rows, "Missing demo row")
            if text.strip():
                expected = text.strip().upper() if KIND == "python" else text
                check(rows[0]["Action"]["Parameter"] == expected, "Query round trip")
        for row in rows[:1]:
            summary = {key: row.get(key, "") for key in ("Title", "SubTitle", "ExtraData")}
            summary["ID"] = cfg["ID"]
            menu = validate_rows(call("GetContextMenu", json.dumps(summary, ensure_ascii=False)), directory)
            if args.demo and text.strip():
                action = menu[0]["Action"]
                check(action["Parameter"] == expected, "Menu round trip")
                if KIND == "python":
                    check(action["FuncName"] == "custom_action", "Demo callback")
                    command = call("custom_action", expected)
                    validate_action(command)
                    check(command["FuncName"] == "Ra_ShowTip" and
                          json.loads(command["Parameter"])["Msg"].endswith(expected), "Callback")
    print("PASS")
import ctypes as ct
import locale

KIND = "c++"
TEMPLATE = ROOT / "templates" / "cmake-plugin"


def connect(directory, cfg):
    name = cfg["ExeName"]
    path = directory / name
    if not path.is_file():
        path = directory / (name + ".dll" if sys.platform == "win32" else "lib" + name + ".so")
    check(path.is_file(), str(path))
    lib = ct.CDLL(str(path))
    lib.InitPlugin.argtypes = [ct.c_char_p]
    lib.InitPlugin.restype = ct.c_bool
    encoding = "mbcs" if sys.platform == "win32" else locale.getpreferredencoding(False)
    check(lib.InitPlugin(str(directory).encode(encoding)), "InitPlugin")
    keys = cfg["Keyword"]
    keyword = keys if isinstance(keys, str) else keys[0]
    for func in (lib.Query, lib.GetContextMenu):
        func.argtypes = [ct.c_char_p, ct.POINTER(ct.c_char), ct.POINTER(ct.c_int)]
        func.restype = ct.c_bool

    def call(method, text):
        if method == "Query":
            text = json.dumps(dict(Keyword=keyword, RawQuery=(keyword + " " + text).rstrip(),
                                   Parameter=text), ensure_ascii=False)
        data = text.encode("gbk", "replace")
        func = getattr(lib, method)
        length = ct.c_int()
        if not func(data, None, ct.byref(length)):
            check(method == "GetContextMenu", method)
            return {"Results": []}
        size = length.value
        check(0 < size <= 64 * 1024 * 1024, "Unexpected response length")
        buf = ct.create_string_buffer(size + 10)
        ct.memset(buf, 0x55, len(buf))
        check(func(data, buf, ct.byref(length)), method)
        check(len(buf.value) == size and buf.raw[size+1:] == b"U"*9, "Length or terminator")
        result = json.loads(buf.value.decode(encoding))
        for row in result["Results"]:
            action = row.get("Action", {}).get("FuncName", "")
            if action and not action.startswith("Ra_"):
                check(hasattr(lib, action), "Missing export: " + action)
        return result

    return call


if __name__ == "__main__":
    main()
