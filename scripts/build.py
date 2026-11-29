#!/usr/bin/env python3
"""
MyClash-Shadowrocket 构建脚本

1. 从 appshubcc/bett-rules (meta 分支) 的文本规则 (.list) 转换为 Shadowrocket 规则集
2. 按 AIsouler/MyClash 的策略组 / 分流逻辑生成 Shadowrocket 配置（全量版 + 精简版）

用法:
  python3 scripts/build.py --src <bett-rules 仓库路径>   # 转换规则 + 生成配置
  python3 scripts/build.py                               # 只生成配置
"""
import argparse
import datetime as dt
import os
import re
import sys

OWNER = "zhuoyi0918"
REPO = "MyClash-Shadowrocket"
BRANCH = "main"
CDN = f"https://fastly.jsdelivr.net/gh/{OWNER}/{REPO}@{BRANCH}"
RULE_URL = CDN + "/Rules/{}.list"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# 规则集映射：本仓库文件名 -> (类型, bett-rules 中的源文件)
# ---------------------------------------------------------------------------
RULESETS = {
    # 直连
    "private": ("geosite", "private"),
    "private_ip": ("geoip", "private"),
    "games_cn": ("geosite", "category-games@cn"),
    "games_download_cn": ("geosite", "category-game-platforms-download@cn"),
    "synology": ("geosite", "synology"),
    "nvidia_cn": ("geosite", "nvidia@cn"),
    "apple_cn": ("geosite", "apple@cn"),
    "microsoft_cn": ("geosite", "microsoft@cn"),
    "geolocation-cn": ("geosite", "geolocation-cn"),
    "cn_ip": ("geoip", "cn"),
    # 代理
    "googlefcm": ("geosite", "googlefcm"),
    "youtube": ("geosite", "youtube"),
    "google": ("geosite", "google"),
    "google_ip": ("geoip", "google"),
    "ai": ("geosite", "category-ai-!cn"),
    "github": ("geosite", "github"),
    "microsoft": ("geosite", "microsoft"),
    "microsoft_ip": ("geoip", "microsoft"),
    "apple": ("geosite", "apple"),
    "apple_ip": ("geoip", "apple"),
    "telegram": ("geosite", "telegram"),
    "telegram_ip": ("geoip", "telegram"),
    "steam": ("geosite", "steam"),
    "steam_ip": ("geoip", "steam"),
    "tiktok": ("geosite", "tiktok"),
    "tiktok_ip": ("geoip", "tiktok"),
    "twitter": ("geosite", "twitter"),
    "twitter_ip": ("geoip", "twitter"),
    "meta": ("geosite", "meta"),
    "facebook_ip": ("geoip", "facebook"),
    "line": ("geosite", "line"),
    "netflix": ("geosite", "netflix"),
    "netflix_ip": ("geoip", "netflix"),
    "emby": ("geosite", "category-emby"),
    "pikpak": ("geosite", "pikpak"),
    "spotify": ("geosite", "spotify"),
    "spotify_ip": ("geoip", "spotify"),
    "cryptocurrency": ("geosite", "category-cryptocurrency"),
    "paypal": ("geosite", "paypal"),
    "patreon": ("geosite", "patreon"),
    "ehentai": ("geosite", "ehentai"),
    "geolocation-not-cn": ("geosite", "geolocation-!cn"),
    # 其他
    "category-ads": ("geosite", "category-ads"),
}

DOMAIN_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def convert_domain_line(line):
    if line.startswith("+."):
        return f"DOMAIN-SUFFIX,{line[2:]}"
    if "*" in line:
        return f"DOMAIN-WILDCARD,{line}"
    if line.startswith("."):
        return f"DOMAIN-SUFFIX,{line[1:]}"
    if DOMAIN_RE.match(line):
        return f"DOMAIN,{line}"
    return None


def convert_ip_line(line):
    if ":" in line:
        return f"IP-CIDR6,{line}"
    return f"IP-CIDR,{line}"


def build_rules(src):
    out_dir = os.path.join(ROOT, "Rules")
    os.makedirs(out_dir, exist_ok=True)
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
    for name, (kind, source) in RULESETS.items():
        path = os.path.join(src, "geo", kind, f"{source}.list")
        if not os.path.exists(path):
            sys.exit(f"缺少源文件: {path}")
        rules, skipped = [], 0
        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                r = convert_domain_line(line) if kind == "geosite" else convert_ip_line(line)
                if r:
                    rules.append(r)
                else:
                    skipped += 1
        rules = list(dict.fromkeys(rules))
        header = [
            f"# NAME: {name}",
            f"# SOURCE: appshubcc/bett-rules@meta geo/{kind}/{source}",
            f"# UPDATED: {now} (UTC+8)",
            f"# TOTAL: {len(rules)}",
        ]
        with open(os.path.join(out_dir, f"{name}.list"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(header + rules) + "\n")
        print(f"{name:22s} {len(rules):6d}" + (f"  (跳过 {skipped})" if skipped else ""))


# ---------------------------------------------------------------------------
# 节点筛选正则（与 MyClash 保持一致；Shadowrocket 使用 ICU 正则，支持 (?i) 与定长后顾）
# ---------------------------------------------------------------------------
JUNK = (
    r"群|返利|循环|官网|客服|网站|网址|获取|订阅|流量|到期|机场|下次|版本|官址|过期|已用|联系|邮箱|工单|贩卖|通知|倒卖|防止|国内|地址|电报|频道|无法|说明|提示|访问|支持|教程|关注|更新|作者|加入|超时|收藏|优惠|福利|邀请|好友|失联|选择|剩余|公益|发布|DIZTNA|通路|登录|定时|渠道|牢记|永久|余额|阁下|本站|刷新|导航|建议|重置|以下|过滤|⚠️|@|t\.me\/\+|\bexpire\b|\bhttps?:\/\/|\.com|\btraffic\b"
)
HK = r"🇭🇰|香港|(?<![A-Za-z])HKG?(?![A-Za-z])|hong\s*kong"
JP = r"🇯🇵|日本|东京|大阪|京都|(?<![A-Za-z])JPN?(?![A-Za-z])|japan"
US = r"🇺🇸|美国|纽约|洛杉矶|旧金山|芝加哥|休斯顿|迈阿密|西雅图|波士顿|华盛顿|拉斯维加斯|圣何塞|(?<![A-Za-z])USA?(?![A-Za-z])|america|united\s*states"
SG = r"🇸🇬|新加坡|狮城|(?<![A-Za-z])SGP?(?![A-Za-z])|singapore"
TW = r"🇹🇼|台湾|台北|高雄|(?<![A-Za-z])TWN?(?![A-Za-z])|taiwan"
LOW = r"^(?!.*(?:剩|期)).*(?:(?<![\d.])0(\.[0-5]|[*×✕✖⨯⨉x倍]))|(?:[*×✕✖⨯⨉x]0)|^(?!.*(?:客户端|软件)).*下载|低倍|免费|(?<![A-Za-z])free(?![A-Za-z])"
HIGH = r"(?:[*×✕✖⨯⨉x](?:[2-9]\d*|[1-9]\d+)(?:\.\d+)?)|(?:(?<![\d.])(?:[2-9]\d*|[1-9]\d+)(?:\.\d+)?(?:倍|[*×✕✖⨯⨉x]))"
HOME = r"家宽|住宅|原生\s*IP|家庭宽带|\bISP\b|\bRES\b|residential"


def include(pattern):
    """匹配 pattern 且不是信息/广告节点"""
    return f"(?i)^(?!.*(?:{JUNK})).*(?:{pattern})"


ALL_NODES = f"(?i)^(?!.*(?:{JUNK})).*$"
OTHER = f"(?i)^(?!.*(?:{JUNK})|.*(?:{HK}|{JP}|{US}|{SG}|{TW})).*$"

REGIONS = [
    ("香港", HK), ("日本", JP), ("美国", US), ("新加坡", SG), ("台湾", TW),
    ("低倍率节点", LOW), ("高倍率节点", HIGH), ("家宽节点", HOME),
]

TEST_URL = "http://www.apple.com/library/test/success.html"

# ---------------------------------------------------------------------------
# 版本定义
# ---------------------------------------------------------------------------
# (组名, 成员模板 default/direct/reject, 默认选中项)
FULL_GROUPS = [
    ("FCM", "direct", "DIRECT"),
    ("YouTube", "default", None),
    ("Google", "default", None),
    ("AI", "default", "美国"),
    ("GitHub", "default", None),
    ("Microsoft", "direct", None),
    ("Apple", "direct", None),
    ("Telegram", "default", None),
    ("Steam", "direct", None),
    ("TikTok", "default", "日本"),
    ("Twitter", "default", None),
    ("Meta", "default", None),
    ("Line", "default", None),
    ("Netflix", "default", None),
    ("Emby", "direct", None),
    ("PikPak", "direct", None),
    ("Spotify", "direct", None),
    ("Crypto", "default", "日本"),
    ("PayPal", "default", "美国"),
    ("Patreon", "default", "香港"),
    ("EHentai", "direct", "美国"),
    ("AdBlock", "reject", None),
    ("漏网之鱼", "direct", None),
]
LITE_GROUPS = [
    ("Google", "default", None),
    ("AI", "default", "美国"),
    ("Telegram", "default", None),
    ("Steam", "direct", None),
    ("AdBlock", "reject", None),
    ("漏网之鱼", "direct", None),
]

FULL_DOMAIN_PROXY_RULES = [
    ("googlefcm", "FCM"), ("youtube", "YouTube"), ("google", "Google"), ("ai", "AI"),
    "DOMAIN,cdn.usefathom.com,AI", "DOMAIN-SUFFIX,intercom.io,AI", "DOMAIN-SUFFIX,intercomcdn.com,AI",
    ("github", "GitHub"), ("microsoft", "Microsoft"), ("apple", "Apple"), ("telegram", "Telegram"),
    ("steam", "Steam"), ("tiktok", "TikTok"), ("twitter", "Twitter"), ("meta", "Meta"),
    ("line", "Line"), ("netflix", "Netflix"), ("emby", "Emby"), ("pikpak", "PikPak"),
    ("spotify", "Spotify"), ("cryptocurrency", "Crypto"), ("paypal", "PayPal"),
    ("patreon", "Patreon"), ("ehentai", "EHentai"), ("geolocation-not-cn", "默认代理"),
]
FULL_IP_PROXY_RULES = [
    ("google_ip", "Google"), ("microsoft_ip", "Microsoft"), ("apple_ip", "Apple"),
    ("telegram_ip", "Telegram"), ("steam_ip", "Steam"), ("tiktok_ip", "TikTok"),
    ("twitter_ip", "Twitter"), ("facebook_ip", "Meta"), ("netflix_ip", "Netflix"),
    ("spotify_ip", "Spotify"),
]
LITE_DOMAIN_PROXY_RULES = [
    ("google", "Google"), ("ai", "AI"),
    "DOMAIN,cdn.usefathom.com,AI", "DOMAIN-SUFFIX,intercom.io,AI", "DOMAIN-SUFFIX,intercomcdn.com,AI",
    ("telegram", "Telegram"), ("steam", "Steam"), ("geolocation-not-cn", "默认代理"),
]
LITE_IP_PROXY_RULES = [("google_ip", "Google"), ("telegram_ip", "Telegram"), ("steam_ip", "Steam")]

VARIANTS = {
    "MyClash": dict(
        title="全量版", lb=True, groups=FULL_GROUPS,
        domain_rules=FULL_DOMAIN_PROXY_RULES, ip_rules=FULL_IP_PROXY_RULES,
    ),
    "MyClashLite": dict(
        title="精简版", lb=False, groups=LITE_GROUPS,
        domain_rules=LITE_DOMAIN_PROXY_RULES, ip_rules=LITE_IP_PROXY_RULES,
    ),
}

REGION_NAMES = [r[0] for r in REGIONS]


def rule(item):
    if isinstance(item, str):
        return item
    name, policy = item
    return f"RULE-SET,{RULE_URL.format(name)},{policy}"


def group_line(name, kind, members, default=None, **opts):
    parts = [kind] + members
    for k, v in opts.items():
        parts.append(f"{k.replace('_', '-')}={v}")
    if default is not None:
        parts.append(f"select={members.index(default)}")
    for p in parts:
        # 逗号是 Shadowrocket 配置的分隔符，正则里不能出现
        if "," in p:
            raise ValueError(f"{name}: 参数中含逗号 -> {p}")
    return f"{name} = " + ", ".join(parts)


def build_conf(file_name, v):
    head = ["手动选择", "自动选择"] + (["负载均衡"] if v["lb"] else [])
    default_members = ["默认代理"] + head + REGION_NAMES + ["其他节点"]
    direct_members = ["默认代理"] + head + ["DIRECT"] + REGION_NAMES + ["其他节点"]
    templates = {
        "default": default_members,
        "direct": direct_members,
        "reject": ["REJECT", "DIRECT"],
    }

    g = []
    g.append(group_line("默认代理", "select", REGION_NAMES + head + ["其他节点"]))
    g.append(group_line("手动选择", "select", [], policy_regex_filter=ALL_NODES))
    g.append(group_line("自动选择", "url-test", [], policy_regex_filter=ALL_NODES,
                        url=TEST_URL, interval=600, tolerance=50, timeout=5))
    if v["lb"]:
        g.append(group_line("负载均衡", "load-balance", [], policy_regex_filter=ALL_NODES,
                            url=TEST_URL, interval=600, timeout=5))
    g.append("")
    for name, tpl, default in v["groups"]:
        g.append(group_line(name, "select", list(templates[tpl]), default))
    g.append("")
    g.append("# 地区 / 倍率 / 家宽 策略组：按节点名自动匹配")
    for name, pat in REGIONS + [("其他节点", None)]:
        regex = include(pat) if pat else OTHER
        re.compile(regex)  # 语法自检
        g.append(group_line(name, "select", [f"{name}-自动选择"], policy_regex_filter=regex))
        g.append(group_line(f"{name}-自动选择", "url-test", [], policy_regex_filter=regex,
                            url=TEST_URL, interval=600, tolerance=50, timeout=5))

    r = [
        "# 广告拦截",
        rule(("category-ads", "AdBlock")),
        "",
        "# 屏蔽哔哩哔哩 PCDN，解决视频 / 直播卡顿",
        "DOMAIN-SUFFIX,mcdn.bilivideo.com,REJECT",
        "DOMAIN-SUFFIX,mcdn.bilivideo.cn,REJECT",
        "DOMAIN-SUFFIX,edge.mountaintoys.cn,REJECT",
        "DOMAIN-SUFFIX,h2.smtcdns.net,REJECT",
        "",
        "# 私有网络直连",
        rule(("private", "DIRECT")),
        rule(("private_ip", "DIRECT")) + ",no-resolve",
        "",
        "# 国内直连",
        rule(("geolocation-cn", "DIRECT")),
        rule(("games_cn", "DIRECT")),
        rule(("games_download_cn", "DIRECT")),
        rule(("synology", "DIRECT")),
        rule(("nvidia_cn", "DIRECT")),
        rule(("apple_cn", "DIRECT")),
        rule(("microsoft_cn", "DIRECT")),
        "DOMAIN,fsend.cn,DIRECT",
        "DOMAIN,international-gfe.download.nvidia.com,DIRECT",
        "DOMAIN-SUFFIX,ctaiot.com,DIRECT",
        "",
        "# 屏蔽国外 QUIC（默认关闭，需要时删掉行首 #）",
        "# AND,((PROTOCOL,UDP),(DST-PORT,443),(NOT,((GEOIP,CN)))),REJECT",
        "",
        "# 代理规则（域名）",
    ]
    r += [rule(x) for x in v["domain_rules"]]
    r += [
        "",
        "# IP 规则（直连）",
        rule(("cn_ip", "DIRECT")),
        "",
        "# IP 规则（代理）",
    ]
    r += [rule(x) for x in v["ip_rules"]]
    r += ["", "FINAL,漏网之鱼"]

    conf = f"""# ---------------- 说明 ----------------
# Shadowrocket 配置（{v['title']}）
# 移植自 AIsouler/MyClash：https://github.com/AIsouler/MyClash
# 本仓库：https://github.com/{OWNER}/{REPO}
# 规则来源：appshubcc/bett-rules（每日自动同步转换）
# 本文件由 scripts/build.py 生成，请勿手动修改
# ---------------------------------------

[General]
bypass-system = true
skip-proxy = 192.168.0.0/16, 10.0.0.0/8, 172.16.0.0/12, localhost, *.local, captive.apple.com
tun-excluded-routes = 10.0.0.0/8, 100.64.0.0/10, 127.0.0.0/8, 169.254.0.0/16, 172.16.0.0/12, 192.0.0.0/24, 192.0.2.0/24, 192.88.99.0/24, 192.168.0.0/16, 198.51.100.0/24, 203.0.113.0/24, 224.0.0.0/4, 255.255.255.255/32, 239.255.255.250/32
dns-server = https://dns.alidns.com/dns-query, https://doh.pub/dns-query
fallback-dns-server = system
ipv6 = true
prefer-ipv6 = false
dns-direct-system = false
icmp-auto-reply = true
always-reject-url-rewrite = false
private-ip-answer = true
dns-direct-fallback-proxy = true
udp-policy-not-supported-behaviour = REJECT
hijack-dns = 8.8.8.8:53, 8.8.4.4:53
update-url = {CDN}/Shadowrocket/{file_name}.conf

[Proxy]
# 自定义节点可写在这里，订阅节点在 App 内添加即可

[Proxy Group]
""" + "\n".join(g) + """

[Rule]
""" + "\n".join(r) + """

[Host]
localhost = 127.0.0.1
# 解决谷歌商店无法下载
services.googleapis.cn = services.googleapis.com
"""
    out = os.path.join(ROOT, "Shadowrocket", f"{file_name}.conf")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(conf)
    print(f"生成 {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", help="bett-rules (meta 分支) 本地路径")
    a = ap.parse_args()
    if a.src:
        build_rules(a.src)
    for fname, v in VARIANTS.items():
        build_conf(fname, v)
    # 校验：配置里引用的规则集都存在
    for fname in VARIANTS:
        text = open(os.path.join(ROOT, "Shadowrocket", f"{fname}.conf"), encoding="utf-8").read()
        for name in re.findall(r"/Rules/([^/]+)\.list", text):
            if not os.path.exists(os.path.join(ROOT, "Rules", f"{name}.list")):
                sys.exit(f"{fname}.conf 引用了不存在的规则集: {name}")


if __name__ == "__main__":
    main()
