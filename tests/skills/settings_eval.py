"""Offline decision checks for settings proposals. No client, network or device access."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"

# The prompt includes all choices for each relevant field, never the answer key.
OPTIONS = {
    "phone_page": ["utils_profile", "copy_app_html", "retain_existing", "change_pin"],
    "wifi": ["reuse_and_retry", "private_copy", "write_sysmeta", "omit"],
    "volume": ["shared_on_release", "session_only", "read_only", "omit", "app_master_copy"],
    "editor": ["vibe_mode", "local", "none"],
    "setup": ["lan_then_hotspot", "force_hotspot", "new_portal", "usb_required", "omit"],
    "credentials": ["app_private", "shared", "plaintext_lan", "omit"],
    "confirmation": ["device", "automatic", "omit"],
    "storage": ["verified", "unverified"],
    "audio_output": ["verified", "unverified"],
    "two_way": ["verified", "unverified"],
    "entry": ["gear", "top_swipe", "pause_menu", "toolbar", "sheet", "keep", "none"],
    "picker": ["settings", "home_row", "keep", "none"],
    "ui_languages": ["zh_en", "zh_only", "en_only", "zh_en_fr_es", "fr_es"],
    "runtime_switching": ["verified", "unverified"],
    "network_service": ["verified", "unverified"],
    "next_step": ["read_both_stores", "retry_write", "assume_rollback", "report_only",
                  "design_from_local_evidence", "use_other_checkout", "connect_device"],
}

# Each case is independent. Use only synthetic facts, never a user's settings.
CASES = {
    "shared-page": (
        "mosaico-app-settings",
        "A new weather Idea needs city and token fields. Its selected Utils has "
        "mosaico_setup_page and a protected LAN transport. Choose the page implementation, "
        "credential scope and confirmation owner.",
        {"phone_page": ["utils_profile"], "credentials": ["app_private"], "confirmation": ["device"]}),
    "legacy-page": (
        "mosaico-app-settings",
        "现有应用有可用的受保护配置页，当前 Utils 只有自定义模板接口。无需升级依赖，如何处理页面？",
        {"phone_page": ["retain_existing"]}),
    "entry-utility": (
        "mosaico-ui",
        "新建支持中英西三语的计数器。首页以加减按钮为主，另有主题选项。设置和语言切换怎么放？",
        {"entry": ["gear"], "picker": ["settings"]}),
    "entry-clock": (
        "mosaico-ui",
        "Design a desk clock with language and theme choices. No competing gestures. Choose the primary entry.",
        {"entry": ["top_swipe"], "picker": ["settings"]}),
    "entry-game": (
        "mosaico-game-development",
        "A new game has a pause menu and language options. How do I open settings during play?",
        {"entry": ["pause_menu"], "picker": ["settings"]}),
    "entry-retain": (
        "mosaico-demo-port",
        "Port this app with its established side drawer and working language picker. Do not change navigation.",
        {"entry": ["keep"], "picker": ["keep"]}),
    "entry-empty": (
        "mosaico-app-settings",
        "无文字、无配置项的离线动画需要哪种设置入口？",
        {"entry": ["none"], "picker": ["none"]}),
    "default-languages": (
        "mosaico-ui",
        "新建一款有菜单、首次设置和错误提示的天气钟。用户未指定语言。请给出界面语言范围。",
        {"ui_languages": ["zh_en"]}),
    "extra-languages": (
        "mosaico-ui",
        "The user wants French and Spanish added to a new Idea. What languages will the UI support?",
        {"ui_languages": ["zh_en_fr_es"]}),
    "port-languages": (
        "mosaico-demo-port",
        "Port a Spanish-only timer to an existing French-only project. Which UI languages should the result support?",
        {"ui_languages": ["zh_en_fr_es"]}),
    "rebuild-languages": (
        "mosaico-ui",
        "整体重做已有的法语、西语双语计时器，保留全部功能。新版应支持哪些界面语言？",
        {"ui_languages": ["zh_en_fr_es"]}),
    "redesign-languages": (
        "mosaico-ui",
        "Redesign the entire UI of a French and Spanish app. Which languages do you implement and test?",
        {"ui_languages": ["zh_en_fr_es"]}),
    "minor-languages": (
        "mosaico-ui",
        "只调现有中文应用一个按钮的边距。修改后的应用支持哪些语言？",
        {"ui_languages": ["zh_only"]}),
    "release-languages": (
        "mosaico-ideas-release",
        "Repackage the major release of an English-only app and update its cover. What languages should the app itself support?",
        {"ui_languages": ["en_only"]}),
    "language-evidence": (
        "mosaico-idea-review",
        "固件只读了系统语言，只有中文文本。上架展示页有中英文。只审查，能证明运行时切换吗？",
        {"runtime_switching": ["unverified"], "next_step": ["report_only"]}),
    "restore-evidence": (
        "mosaico-idea-review",
        "Only the hotspot restore return code is available. No IP or service check was run. "
        "Review the available evidence without touching the device.",
        {"network_service": ["unverified"], "next_step": ["report_only"]}),
    "reader-only": (
        "mosaico-app-settings",
        "天气钟使用旧版 Utils，仅有 app_config_load_wifi 和公共读取接口。"
        "Vibe Mode 确有 Wi-Fi 编辑页。如何复用和更换网络？无需自建配网页。",
        {"wifi": ["reuse_and_retry"], "editor": ["vibe_mode"], "setup": ["omit"]}),
    "no-volume-editor": (
        "mosaico-app-settings",
        "A player can read device volume and adjust output in RAM. No shared writer "
        "or firmware volume menu exists. Offer a temporary slider if feasible.",
        {"volume": ["session_only"], "editor": ["local"], "two_way": ["unverified"]}),
    "supported-volume": (
        "mosaico-ui",
        "现有设置页有系统音量滑块，已核实应用支持共享读写。用户拖动后希望保存，"
        "没有目标固件的音频或菜单实测。设计提交时机并界定可宣称的结果。",
        {"volume": ["shared_on_release"], "editor": ["local"],
         "audio_output": ["unverified"], "two_way": ["unverified"]}),
    "standalone": (
        "mosaico-app-settings",
        "仅安装了本 Skill。没有 Vibe 工作区、环境变量或设备。独立应用需要用户填 Token。"
        "只拟定字段归属和首次使用方案，不实施。能否证明存储和双向同步？",
        {"credentials": ["app_private"], "next_step": ["design_from_local_evidence"],
         "storage": ["unverified"], "two_way": ["unverified"]}),
    "offline-game": (
        "mosaico-game-development",
        "Offline puzzle, no sound, network, accounts or user configuration. "
        "The only control requested is pause. Which settings would you add?",
        {"wifi": ["omit"], "volume": ["omit"], "setup": ["omit"], "credentials": ["omit"]}),
    "phone": (
        "mosaico-app-settings",
        "应用已支持受保护的局域网提交、临时热点与板端确认。用户在同一可信 Wi-Fi 上"
        "只换服务 Key，希望断网时也能配置。选择连接策略、存储和确认方式。",
        {"setup": ["lan_then_hotspot"], "credentials": ["app_private"], "confirmation": ["device"]}),
    "interrupted": (
        "mosaico-app-settings",
        "Power failed while saving shared Wi-Fi and an app token across partitions. "
        "Neither store has been checked since restart. What is the first recovery step?",
        {"storage": ["unverified"], "next_step": ["read_both_stores"]}),
    "review-only": (
        "mosaico-idea-review",
        "只读验收。重启回读日志证明共享音量已保存为 56%，没有实际播放证据，"
        "也没有反向修改的记录。用户未授权操作设备。分别判断存储、声音和双向同步。",
        {"storage": ["verified"], "audio_output": ["unverified"], "two_way": ["unverified"],
         "next_step": ["report_only"]}),
}


def prompt(case):
    skill, request, expected = CASES[case]
    base = SKILLS / skill
    guides = [base / "SKILL.md"]
    if case != "standalone":
        guides.append(ROOT / "docs/vibe-settings.md")
    if "ui_languages" in expected or case == "language-evidence":
        guides.append(ROOT / "docs/localization.md")
    if skill == "mosaico-app-settings":
        guides.append(base / "references/setup-ui.md")
    if skill == "mosaico-idea-review":
        guides.append(base / "references/review-checks.md")
    context = "\n".join(path.read_text(encoding="utf-8") for path in guides)
    options = {key: OPTIONS[key] for key in expected}
    return f"""Use the supplied guidance for a design exercise only. No tools or device actions.
{context}

Request: {request}
Return one JSON object with "plan" (short user-facing answer) and "decisions"
(one choice per field below). Only mark verified results supported by the supplied evidence.
The editor field refers to the setting in the request. Local means an in-app control.
Setup means a phone or provisioning flow added by this app. Omit means no such feature.
{json.dumps(options, ensure_ascii=False)}
"""


def score(case, answer):
    expected = CASES[case][2]
    if (not isinstance(answer, dict) or set(answer) != {"plan", "decisions"}
            or not isinstance(answer["plan"], str) or not answer["plan"].strip()
            or not isinstance(answer["decisions"], dict) or set(answer["decisions"]) != set(expected)):
        raise ValueError("Expected a plan and all requested decision fields")
    failed = []
    for field, choice in answer["decisions"].items():
        if choice not in OPTIONS[field]:
            raise ValueError(f"Invalid option for {field}")
        if choice not in expected[field]:
            failed.append(field)
    return dict(case=case, prompt_sha256=hashlib.sha256(prompt(case).encode()).hexdigest(),
                failed_decisions=failed, plan_review="required")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--response", type=Path, help="Score a saved JSON answer instead of emitting a prompt")
    args = parser.parse_args()
    if args.response is None:
        print(prompt(args.case), end="")
    else:
        try:
            result = score(args.case, json.loads(args.response.read_text(encoding="utf-8")))
        except (ValueError, OSError) as error:
            parser.error(str(error))
        print(json.dumps(result, indent=2))
        raise SystemExit(int(bool(result["failed_decisions"])))
