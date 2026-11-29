# MyClash-Shadowrocket

[AIsouler/MyClash](https://github.com/AIsouler/MyClash) 的 **Shadowrocket（小火箭）移植版**：保留原项目的分流策略组、地区自动分组、`cn-ip` 兜底分流思路，规则集改为 Shadowrocket 可读的文本格式，并通过 GitHub Actions 每日从上游 [appshubcc/bett-rules](https://github.com/appshubcc/bett-rules) 自动同步。

## 使用方法

Shadowrocket → 配置 → 右上角 `+` → 粘贴下面的链接 → 下载 → 点击配置文件选择「使用配置」。订阅节点照常在首页添加即可，策略组会按节点名自动归类。

- **全量版**（23 个分流组）

```text
https://fastly.jsdelivr.net/gh/zhuoyi0918/MyClash-Shadowrocket@main/Shadowrocket/MyClash.conf
```

- **精简版**（Google / AI / Telegram / Steam）

```text
https://fastly.jsdelivr.net/gh/zhuoyi0918/MyClash-Shadowrocket@main/Shadowrocket/MyClashLite.conf
```

> jsDelivr 打不开时，可把前缀换成 `https://raw.githubusercontent.com/zhuoyi0918/MyClash-Shadowrocket/main/`

## 策略组

| 类别 | 策略组 |
| --- | --- |
| 基础 | 默认代理、手动选择、自动选择、负载均衡（仅全量版） |
| 分流（全量版） | FCM、YouTube、Google、AI、GitHub、Microsoft、Apple、Telegram、Steam、TikTok、Twitter、Meta、Line、Netflix、Emby、PikPak、Spotify、Crypto、PayPal、Patreon、EHentai、AdBlock、漏网之鱼 |
| 分流（精简版） | Google、AI、Telegram、Steam、AdBlock、漏网之鱼 |
| 地区 | 香港、日本、美国、新加坡、台湾、低倍率节点、高倍率节点、家宽节点、其他节点（各带一个 `-自动选择` 测速组） |

默认选中与原项目一致：AI / PayPal / EHentai → 美国，TikTok / Crypto → 日本，Patreon → 香港，FCM → DIRECT。

节点筛选正则直接沿用原项目，并自动排除「剩余流量 / 到期 / 官网」等信息节点。

## 分流顺序

广告拦截 → B 站 PCDN 屏蔽 → 私有网络直连 → 国内域名直连 → 各服务分流 → `geolocation-!cn` 走默认代理 → `cn` IP 直连 → 各服务 IP 分流 → 漏网之鱼

## 与 mihomo 版的差异

Shadowrocket 不是 mihomo 内核，以下功能无法一比一移植：

- **覆写脚本**（JS）不适用；节点改名、补国旗、自定义节点 / 链式代理等脚本功能没有对应实现
- **DNS**：没有 fake-ip-filter / nameserver-policy / 「国外 DNS 走代理」这套配置。改用国内 DoH，命中代理规则的域名由远端解析；只有未命中任何域名规则、需要走 `cn_ip` 判断的域名才会在本地解析
- **直连 IPv4 / IPv6 变体**：Shadowrocket 的 DIRECT 不能指定 IP 版本，统一为 `DIRECT`
- **AdBlock**：没有 `REJECT-DROP` / `PASS`，可选项为 `REJECT`、`DIRECT`
- **图标**：Shadowrocket 不支持策略组图标
- **空分组**：订阅里没有某地区节点时，该地区组为空，不会像 mihomo 一样回退到 `REJECT`，请别选它
- **屏蔽国外 QUIC**：配置里留了一条注释掉的 `AND` 规则，需要时去掉 `#`

## 仓库结构

```text
Shadowrocket/     生成的配置文件
Rules/            转换后的 Shadowrocket 规则集（DOMAIN / DOMAIN-SUFFIX / DOMAIN-WILDCARD / IP-CIDR）
scripts/build.py  规则转换 + 配置生成脚本
.github/workflows 每日自动同步上游规则
```

本地构建：

```bash
git clone --depth 1 -b meta https://github.com/appshubcc/bett-rules /tmp/bett
python3 scripts/build.py --src /tmp/bett
```

要改策略组或规则，请改 `scripts/build.py` 后重新生成，不要直接改 `.conf`。

## 致谢

- [AIsouler/MyClash](https://github.com/AIsouler/MyClash)（MIT）
- [appshubcc/bett-rules](https://github.com/appshubcc/bett-rules)
