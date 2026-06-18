# mp2-plugins

Hollowwill 的 MoviePilot V2 插件仓库。

## 插件列表

### 榜单数据源订阅

目录：`plugins.v2/rankdatasubscribe`

按可视化规则监控多个榜单 JSON 数据源，支持预览命中结果并自动添加 MoviePilot 订阅。默认内置“平台剧场 / 豆瓣热榜”，默认规则为“大陆剧集、最近更新、剧集、前 10 条”。

主要能力：

- 多个 JSON 数据源管理。
- 自动发现顶层分类和常见字段。
- 规则下拉配置数据源、分类、订阅类型、排序方式和前 N 条。
- 每条规则支持包含关键词、排除关键词和预览。
- 执行后记录新增、已存在、识别失败等统计。
- 历史页展示海报、来源、分类、排序、更新时间、订阅时间和 TMDB 链接。

## MoviePilot 插件市场

插件市场索引：

```text
package.v2.json
```

仓库 raw 地址：

```text
https://raw.githubusercontent.com/Hollowwill521/mp2-plugins/main/package.v2.json
```

## 本地检查

```sh
python3 -m py_compile plugins.v2/rankdatasubscribe/__init__.py tests/test_rankdatasubscribe.py
python3 tests/test_rankdatasubscribe.py
cd plugins.v2/rankdatasubscribe/frontend && npm run build
```
