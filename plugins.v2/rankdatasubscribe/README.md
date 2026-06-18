# 榜单数据源订阅

按可视化规则监控榜单 JSON 数据源并添加 MoviePilot 订阅。默认内置“平台剧场 / 豆瓣热榜”，默认订阅大陆剧集中最近更新的前 10 条。

## 数据源

首版优先支持“榜单型 JSON”：

```json
{
  "category_key": [
    {
      "title": "剧集标题",
      "id": "TMDB ID",
      "posterPath": "/poster.jpg",
      "releaseDate": "2026-06-01",
      "lastUpdateDate": "2026-06-18"
    }
  ]
}
```

插件会自动识别分类、标题、TMDB ID、媒体类型、海报、发布日期、更新时间、评分、热度和趋势字段。

## 默认数据源

```text
https://raw.githubusercontent.com/MakkaPakka518/List/refs/heads/main/data/douban-hot.json
```

默认规则：

- 数据源：平台剧场 / 豆瓣热榜
- 分类：大陆剧集
- 类型：剧集
- 排序：最近更新
- 条数：前 10 条

## 使用方式

1. 在 MoviePilot 插件市场添加仓库 raw 地址。
2. 安装“榜单数据源订阅”。
3. 打开配置页，点击数据源的“发现分类”。
4. 在订阅规则中选择数据源、分类、类型、排序和条数。
5. 先使用“预览”确认结果，再保存并启用。

## 隐私

公开仓库中只保留插件运行需要的源码、构建产物和文档，不包含本机路径、私有目录或账号敏感信息。
