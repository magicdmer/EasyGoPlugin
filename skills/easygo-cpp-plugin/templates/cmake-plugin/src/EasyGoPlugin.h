#ifndef EASYGOPLUGIN_H
#define EASYGOPLUGIN_H

#include <climits>
#if defined(_WIN32)
#define NOMINMAX
#include <windows.h>
#else
#include <iconv.h>
#endif
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

#if defined(_WIN32)
#define EASYGO_EXPORT extern "C" __declspec(dllexport)
#else
#define EASYGO_EXPORT extern "C" __attribute__((visibility("default")))
#endif

struct QueryText
{
	std::string rawQuery;
	std::string keyword;
	std::string parameter;
};

struct Action
{
	std::string funcName;
	std::string parameter;
	bool hideWindow = true;
};

struct Result
{
	std::string title;
	std::string subtitle;
	std::string iconPath;
	std::string extraData;
	int showType = 0;
	Action action;
};

// EasyGo 2.0.3 sends both Query and GetContextMenu as GBK.
inline std::string decodeInput(const char *text)
{
	if (!text || !*text)
		return {};
#if defined(_WIN32)
	int count = MultiByteToWideChar(936, MB_ERR_INVALID_CHARS, text, -1, nullptr, 0);
	if (!count)
		return {};
	std::wstring wide(count, L'\0');
	if (!MultiByteToWideChar(936, MB_ERR_INVALID_CHARS, text, -1, wide.data(), count))
		return {};
	int size = WideCharToMultiByte(CP_UTF8, 0, wide.data(), count - 1, nullptr, 0, nullptr, nullptr);
	std::string result(size, '\0');
	if (!WideCharToMultiByte(CP_UTF8, 0, wide.data(), count - 1, result.data(), size, nullptr, nullptr))
		return {};
	return result;
#else
	size_t left = std::strlen(text);
	std::string result(left * 3, '\0');
	char *input = const_cast<char*>(text);
	char *output = result.data();
	size_t available = result.size();
	iconv_t codec = iconv_open("UTF-8", "GBK");
	if (codec == (iconv_t)-1)
		return {};
	size_t status = iconv(codec, &input, &left, &output, &available);
	iconv_close(codec);
	if (status == static_cast<size_t>(-1))
		return {};
	result.resize(result.size() - available);
	return result;
#endif
}

inline std::string makeResultsJson(const std::vector<Result> &results)
{
	nlohmann::json root;
	root["Results"] = nlohmann::json::array();

	for (const auto &result : results)
	{
		nlohmann::json item;
		item["Title"] = result.title;
		item["SubTitle"] = result.subtitle;
		item["IconPath"] = result.iconPath;
		item["ShowType"] = result.showType;
		if (!result.extraData.empty())
		{
			item["ExtraData"] = result.extraData;
		}
		if (!result.action.funcName.empty())
		{
			item["Action"] =
			{
				{"FuncName", result.action.funcName},
				{"Parameter", result.action.parameter},
				{"HideWindow", result.action.hideWindow},
			};
		}
		root["Results"].push_back(std::move(item));
	}

	return root.dump(-1, ' ', true);
}

template<auto build>
inline bool reply(const char *input, char *output, int *length) noexcept
{
	// Separate cache per builder and per calling thread.
	static thread_local std::string s_pending;
	if (!length)
		return false;
	if (output)
	{
		std::string data;
		data.swap(s_pending);
		if (data.empty() || *length < 0 || data.size() != static_cast<size_t>(*length))
			return false;
		std::memcpy(output, data.c_str(), data.size() + 1);
		return true;
	}
	s_pending.clear();
	*length = 0;
	try
	{
		const auto row = nlohmann::json::parse(decodeInput(input), nullptr, false);
		if (!row.is_object())
			return false;
		auto data = build(row);
		if (data.empty() || data.size() > INT_MAX - 10)
			return false;
		s_pending.swap(data);
		*length = static_cast<int>(s_pending.size());
		return true;
	}
	catch (...)
	{
		return false; // Never unwind through the C ABI.
	}
}

#endif
