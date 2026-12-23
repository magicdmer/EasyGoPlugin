#ifdef _MSC_VER
#pragma execution_character_set("utf-8")
#endif

#include "EasyGoPlugin.h"

#include <fstream>
#include <mutex>

static std::filesystem::path g_pluginPath;
static std::string g_copyTitle = "Copy text";
static std::mutex g_mutex;

EASYGO_EXPORT void UpdateSetting()
{
	try
	{
		std::lock_guard<std::mutex> lock(g_mutex);
		std::ifstream file(g_pluginPath / "setting.json");
		if (!file) return;
		const auto cfg = nlohmann::json::parse(file, nullptr, false);
		if (cfg.is_object() && cfg.contains("CopyTitle") && cfg["CopyTitle"].is_string())
		{
			g_copyTitle = cfg["CopyTitle"].get<std::string>();
		}
	}
	catch (...)
	{
		// Keep the previous setting on read errors.
	}
}

static std::string buildQueryResults(const nlohmann::json &row)
{
	const QueryText query{row.value("RawQuery", ""), row.value("Keyword", ""), row.value("Parameter", "")};
	const std::string text = query.parameter;

	if (text.empty())
	{
		return makeResultsJson({
		
		{
				"Demo Native Plugin",
				"Type text after the keyword",
				"img/app.png",
				"",
				0,
				{"Ra_ChangeQuery", query.keyword + " hello", false},
			},
		});
	}

	std::lock_guard<std::mutex> lock(g_mutex);
	return makeResultsJson({
	
	{
			g_copyTitle,
			text,
			"img/app.png",
			text,
			0,
			{"Ra_CopyPath", text, true},
		},
	});
}

static std::string buildMenuResults(const nlohmann::json &row)
{
	const std::string data = row.value("ExtraData", "");
	if (data.empty())
	{
		return makeResultsJson({});
	}

	return makeResultsJson({
	
	{
			"Copy from context menu",
			data,
			"img/app.png",
			"",
			0,
			{"Ra_CopyPath", data, true},
		},
	});
}

EASYGO_EXPORT bool InitPlugin(char *pluginPath)
{
	if (!pluginPath || !*pluginPath)
		return false;
	try
	{
		g_pluginPath = std::filesystem::path(pluginPath);
		UpdateSetting();
		return true;
	}
	catch (...)
	{
		return false;
	}
}

EASYGO_EXPORT bool Query(char *queryJson, char *resultJson, int *length)
{
	return reply<buildQueryResults>(queryJson, resultJson, length);
}

EASYGO_EXPORT bool GetContextMenu(char *rowJson, char *menuJson, int *length)
{
	return reply<buildMenuResults>(rowJson, menuJson, length);
}

EASYGO_EXPORT void CustomAction(char *parameter)
{
	// 自定义动作在宿主进程内执行：写文件、更新状态等副作用放这里。
	// 需要反向调用 EasyGo 的 Ra_* 主动 API（改查询/刷新/提示）时，不要直接链接 EasyGo——
	// 用 GetProcAddress(GetModuleHandle(NULL), "Ra_Xxx") / dlsym(RTLD_DEFAULT, "Ra_Xxx")
	// 运行时解析宿主符号。完整跨平台 helper 见 references/actions-api.md。
	(void)parameter;
}
