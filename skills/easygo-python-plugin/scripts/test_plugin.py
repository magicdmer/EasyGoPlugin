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
import os
import subprocess

KIND = "python"
TEMPLATE = ROOT / "templates"


def connect(directory, cfg):
    script = directory / cfg["ExeName"]
    check(script.is_file(), str(script))
    env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"), PYTHONIOENCODING="utf-8")

    def call(name, text):
        request = json.dumps({"FuncName": name, "Parameter": text}, ensure_ascii=False)
        output = subprocess.check_output([sys.executable, "-B", str(script), request],
                                         env=env, cwd=str(directory), timeout=30)
        return json.loads(output.decode("utf-8"))

    check(call("InitPlugin", str(directory))["Result"] is True, "InitPlugin")
    return call


if __name__ == "__main__":
    main()
