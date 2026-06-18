import datetime
import json
from threading import Event
from typing import Any, Dict, List, Optional, Tuple

import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
try:
    from fastapi import Body
except Exception:  # pragma: no cover - MoviePilot runtime provides fastapi.
    def Body(default=None):
        return default

from app.chain.download import DownloadChain
from app.chain.subscribe import SubscribeChain
from app.core.config import settings
from app.core.context import MediaInfo
from app.core.metainfo import MetaInfo
from app.log import logger
from app.plugins import _PluginBase
from app.schemas import MediaType
from app.utils.http import RequestUtils


DATA_URL = "https://raw.githubusercontent.com/MakkaPakka518/List/refs/heads/main/data/douban-hot.json"
DEFAULT_CRON = "0 9 * * *"
PLUGIN_USER = "榜单数据源订阅"

CATEGORY_LABELS = {
    "tv": "全部剧集",
    "tv_domestic": "大陆剧集",
    "tv_american": "欧美剧集",
    "tv_japanese": "日本剧集",
    "tv_korean": "南韩剧集",
    "tv_animation": "动漫番剧",
    "tv_documentary": "纪录片",
    "show_domestic": "大陆综艺",
    "show_foreign": "国外综艺",
}

SORT_LABELS = {
    "default": "默认原序",
    "updated": "最近更新",
    "recent": "最近发布",
    "heat": "热度最高",
    "trending": "流行趋势",
    "rating": "高分优先",
}

MEDIA_TYPE_LABELS = {
    "tv": "剧集",
    "movie": "电影",
    "auto": "自动",
}

FIELD_CANDIDATES = {
    "title": ["title", "name", "cnName", "cn_name", "zhTitle", "zh_title", "subject", "displayName"],
    "tmdbid": ["tmdbid", "tmdb_id", "tmdbId", "tmdbID", "themoviedbId", "id"],
    "media_type": ["mediaType", "media_type", "type", "kind"],
    "poster": ["poster", "posterUrl", "poster_url", "posterPath", "poster_path", "cover", "coverUrl", "image", "img", "pic"],
    "release_date": ["releaseDate", "release_date", "firstAirDate", "first_air_date", "airDate", "air_date", "pubdate", "date", "year"],
    "update_date": ["lastUpdateDate", "updateDate", "update_date", "updated", "updatedAt", "updated_at", "last_update", "modified"],
    "rating": ["rating", "score", "doubanScore", "douban_score", "voteAverage", "vote_average"],
    "vote_count": ["voteCount", "vote_count", "votes", "heat", "hot", "rankHot"],
    "popularity": ["popularity", "trend", "trending", "rankScore", "rank_score"],
    "overview": ["description", "overview", "summary", "intro", "comment"],
}


DEFAULT_SOURCES = [
    {
        "id": "platform_douban_hot",
        "name": "平台剧场 / 豆瓣热榜",
        "url": DATA_URL,
        "enabled": True,
        "builtin": True,
        "categories": [
            {"key": key, "name": value, "count": 0}
            for key, value in CATEGORY_LABELS.items()
        ],
        "field_map": {},
        "last_status": "",
        "last_checked": "",
    }
]

DEFAULT_RULES = [
    {
        "id": "platform-douban-tv-domestic-updated",
        "name": "大陆剧集最近更新",
        "enabled": True,
        "source_id": "platform_douban_hot",
        "category": "tv_domestic",
        "media_type": "tv",
        "sort": "updated",
        "limit": 10,
        "include_keywords": "",
        "exclude_keywords": "",
        "options": {},
    }
]


class RankDataSubscribe(_PluginBase):
    plugin_name = "榜单数据源订阅"
    plugin_desc = "按可视化规则监控多个榜单 JSON 数据源，预览并自动添加 MoviePilot 订阅。"
    plugin_icon = "Moviepilot_A.png"
    plugin_version = "0.2.0"
    plugin_author = "Hollowwill"
    author_url = "https://github.com/Hollowwill521"
    plugin_config_prefix = "rankdatasubscribe_"
    plugin_order = 26
    auth_level = 1

    _event = Event()
    _scheduler: Optional[BackgroundScheduler] = None
    _enabled: bool = False
    _onlyonce: bool = False
    _cron: str = ""
    _clear: bool = False
    _notify: bool = True
    _sources: List[Dict[str, Any]] = []
    _rules: List[Dict[str, Any]] = []

    downloadchain: Optional[DownloadChain] = None
    subscribechain: Optional[SubscribeChain] = None

    def init_plugin(self, config: dict = None):
        self.downloadchain = DownloadChain()
        self.subscribechain = SubscribeChain()
        self.stop_service()

        config = self._migrate_config(config or {})
        self._enabled = bool(config.get("enabled"))
        self._onlyonce = bool(config.get("onlyonce"))
        self._cron = str(config.get("cron") or "").strip()
        self._clear = bool(config.get("clear"))
        self._notify = bool(config.get("notify", True))
        self._sources = self._normalize_sources(config.get("sources"))
        self._rules = self._normalize_rules(config.get("rules"))

        if self._clear:
            self.del_data(key="history")
            self._clear = False
            self.__update_config()
            logger.info("榜单数据源订阅历史清理完成")

        self.__update_config()

        if not self._enabled and not self._onlyonce:
            return

        self._scheduler = BackgroundScheduler(timezone=settings.TZ)
        if self._enabled:
            cron = self._cron or DEFAULT_CRON
            try:
                self._scheduler.add_job(
                    func=self.__refresh,
                    trigger=CronTrigger.from_crontab(cron),
                    name="榜单数据源订阅",
                )
                logger.info(f"榜单数据源订阅服务启动，周期：{cron}")
            except Exception as err:
                message = f"榜单数据源订阅服务启动失败，错误信息：{err}"
                logger.error(message)
                systemmessage = getattr(self, "systemmessage", None)
                if systemmessage:
                    systemmessage.put(message)

        if self._onlyonce:
            logger.info("榜单数据源订阅服务启动，立即运行一次")
            self._scheduler.add_job(
                func=self.__refresh,
                trigger="date",
                run_date=datetime.datetime.now(tz=pytz.timezone(settings.TZ)) + datetime.timedelta(seconds=3),
                name="榜单数据源订阅立即运行",
            )
            self._onlyonce = False
            self.__update_config()

        if self._scheduler.get_jobs():
            self._scheduler.print_jobs()
            self._scheduler.start()

    def get_state(self) -> bool:
        return self._enabled

    @staticmethod
    def get_command() -> List[Dict[str, Any]]:
        return []

    @staticmethod
    def get_render_mode() -> Tuple[str, str]:
        return "vue", "dist/assets"

    def get_api(self) -> List[Dict[str, Any]]:
        return [
            {
                "path": "/defaults",
                "endpoint": self.api_defaults,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查询榜单订阅默认选项",
            },
            {
                "path": "/discover",
                "endpoint": self.api_discover,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "发现 JSON 数据源分类",
            },
            {
                "path": "/preview",
                "endpoint": self.api_preview,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "预览规则命中的榜单条目",
            },
            {
                "path": "/history",
                "endpoint": self.api_history,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "查询榜单订阅历史",
            },
        ]

    def get_form(self) -> Tuple[List[dict], Dict[str, Any]]:
        return [], self._default_config()

    @staticmethod
    def get_page() -> List[dict]:
        return []

    def stop_service(self):
        try:
            if self._scheduler:
                self._scheduler.remove_all_jobs()
                if self._scheduler.running:
                    self._event.set()
                    self._scheduler.shutdown()
                    self._event.clear()
                self._scheduler = None
        except Exception as err:
            logger.error(str(err))

    def api_defaults(self) -> Dict[str, Any]:
        return {
            "sources": DEFAULT_SOURCES,
            "rules": DEFAULT_RULES,
            "sorts": [{"value": key, "title": value} for key, value in SORT_LABELS.items()],
            "media_types": [{"value": key, "title": value} for key, value in MEDIA_TYPE_LABELS.items()],
        }

    def api_discover(self, payload: dict = Body(default={})) -> Dict[str, Any]:
        payload = payload or {}
        source = payload.get("source") if isinstance(payload.get("source"), dict) else payload
        url = self._safe_text(source.get("url"), "")
        if not url:
            return {"success": False, "message": "请先填写 JSON URL", "categories": [], "field_map": {}}

        try:
            payload_json = self._fetch_json(url)
            categories, field_map, samples = self._discover_payload(payload_json)
            return {
                "success": True,
                "message": f"发现 {len(categories)} 个分类",
                "categories": categories,
                "field_map": field_map,
                "sample_items": samples[:5],
                "checked_at": self._now(),
            }
        except Exception as err:
            return {"success": False, "message": f"数据源读取失败：{err}", "categories": [], "field_map": {}, "sample_items": []}

    def api_preview(self, payload: dict = Body(default={})) -> Dict[str, Any]:
        payload = payload or {}
        sources = self._normalize_sources(payload.get("sources") or self._sources)
        rule_payload = payload.get("rule") or {}
        if not isinstance(rule_payload, dict):
            return {"success": False, "message": "规则格式不正确", "items": [], "stats": {}}
        rules = self._normalize_rules([rule_payload])
        if not rules:
            return {"success": False, "message": "规则不可用", "items": [], "stats": {}}

        try:
            items, stats = self._prepare_rule_items(rule=rules[0], sources=sources, preview=True)
            return {
                "success": True,
                "message": f"预览 {len(items)} 条",
                "items": items,
                "stats": stats,
            }
        except Exception as err:
            return {"success": False, "message": f"预览失败：{err}", "items": [], "stats": {"errors": 1}}

    def api_history(self) -> Dict[str, Any]:
        history = self._load_history()
        history = sorted(history, key=lambda item: item.get("time") or "", reverse=True)
        return {
            "success": True,
            "history": history[:200],
            "stats": self.get_data("last_stats") or {},
            "total": len(history),
        }

    def __update_config(self):
        self.update_config(
            {
                "enabled": self._enabled,
                "onlyonce": self._onlyonce,
                "cron": self._cron,
                "clear": self._clear,
                "notify": self._notify,
                "sources": self._sources or self._normalize_sources(DEFAULT_SOURCES),
                "rules": self._rules or self._normalize_rules(DEFAULT_RULES),
            }
        )

    def __refresh(self):
        logger.info("开始刷新榜单数据源订阅 ...")
        sources = self._normalize_sources(self._sources)
        rules = self._normalize_rules(self._rules)
        if not rules:
            logger.warn("没有可用的榜单订阅规则")
            return

        history = self._load_history()
        history_uniques = {str(item.get("unique")) for item in history if item.get("unique")}
        total_stats = self._new_stats()

        for rule in rules:
            if self._event.is_set():
                logger.info("榜单数据源订阅服务停止")
                return
            if not rule.get("enabled", True):
                continue
            try:
                rule_stats = self.__refresh_rule(
                    rule=rule,
                    sources=sources,
                    history=history,
                    history_uniques=history_uniques,
                )
                self._merge_stats(total_stats, rule_stats)
            except Exception as err:
                total_stats["errors"] += 1
                logger.error(f"规则 {rule.get('id')} 执行失败：{err}")

        total_stats["finished_at"] = self._now()
        self.save_data("history", history)
        self.save_data("last_stats", total_stats)
        self._send_summary(total_stats)
        logger.info(f"榜单数据源订阅刷新完成：{self._stats_text(total_stats)}")

    def __refresh_rule(self, rule: Dict[str, Any], sources: List[Dict[str, Any]], history: List[dict], history_uniques: set) -> Dict[str, Any]:
        items, stats = self._prepare_rule_items(rule=rule, sources=sources, preview=False)
        logger.info(f"规则 {rule.get('name') or rule.get('id')} 获取到 {len(items)} 条待处理数据")

        for item in items:
            if self._event.is_set():
                return stats
            item_stats = self.__subscribe_item(rule=rule, item=item, history=history, history_uniques=history_uniques)
            self._merge_stats(stats, item_stats)
        return stats

    def __subscribe_item(self, rule: Dict[str, Any], item: Dict[str, Any], history: List[dict], history_uniques: set) -> Dict[str, Any]:
        stats = self._new_stats()
        stats["processed"] += 1
        title = self._safe_text(item.get("title"), "")
        if not title:
            stats["no_title"] += 1
            return stats

        unique = self._build_unique(rule=rule, item=item)
        if unique in history_uniques:
            stats["history_skipped"] += 1
            logger.info(f"{title} 已在历史记录中，跳过")
            return stats

        mtype = self._media_type_from_item(item)
        meta = MetaInfo(title)
        year = item.get("year")
        if year:
            meta.year = year
        if mtype:
            meta.type = mtype

        mediainfo = self._recognize_item(meta=meta, item=item, mtype=mtype)
        if not mediainfo:
            stats["recognize_failed"] += 1
            logger.warn(f"未识别到媒体信息，标题：{title}，TMDBID：{item.get('tmdbid') or '无'}")
            return stats

        exist_flag, _ = self.downloadchain.get_no_exists_info(meta=meta, mediainfo=mediainfo)
        if exist_flag:
            stats["library_exists"] += 1
            logger.info(f"{mediainfo.title_year} 媒体库中已存在")
            return stats

        if self.subscribechain.exists(mediainfo=mediainfo, meta=meta):
            stats["subscribe_exists"] += 1
            logger.info(f"{mediainfo.title_year} 订阅已存在")
            return stats

        season = getattr(meta, "begin_season", None) if getattr(mediainfo, "type", None) == MediaType.TV else None
        self.subscribechain.add(
            title=mediainfo.title,
            year=mediainfo.year,
            mtype=mediainfo.type,
            tmdbid=mediainfo.tmdb_id,
            season=season,
            exist_ok=True,
            username=PLUGIN_USER,
        )

        tmdb_poster = mediainfo.get_poster_image() if hasattr(mediainfo, "get_poster_image") else ""
        record = {
            "title": title,
            "type": getattr(mediainfo.type, "value", str(mediainfo.type)),
            "year": mediainfo.year,
            "poster": tmdb_poster or item.get("poster"),
            "source_poster": item.get("poster"),
            "tmdb_poster": tmdb_poster,
            "overview": getattr(mediainfo, "overview", None) or item.get("overview"),
            "tmdbid": mediainfo.tmdb_id,
            "rule_id": rule.get("id"),
            "rule_name": rule.get("name"),
            "source": rule.get("source_id"),
            "source_label": item.get("source_name") or rule.get("source_name") or rule.get("source_id"),
            "category": rule.get("category"),
            "category_label": item.get("category_name") or CATEGORY_LABELS.get(rule.get("category"), rule.get("category")),
            "sort": rule.get("sort"),
            "sort_label": SORT_LABELS.get(rule.get("sort"), rule.get("sort")),
            "source_update_date": item.get("update_date"),
            "source_release_date": item.get("release_date"),
            "time": self._now(),
            "unique": unique,
        }
        history.append(record)
        history_uniques.add(unique)
        stats["added"] += 1
        logger.info(f"{getattr(mediainfo, 'title_year', title)} 已添加订阅")
        return stats

    def _prepare_rule_items(self, rule: Dict[str, Any], sources: List[Dict[str, Any]], preview: bool = False) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        stats = self._new_stats()
        source = self._source_by_id(sources, rule.get("source_id"))
        if not source:
            stats["errors"] += 1
            raise ValueError(f"未找到数据源：{rule.get('source_id')}")
        if not source.get("enabled", True):
            return [], stats

        payload = self._fetch_json(source.get("url"))
        categories, discovered_map, _ = self._discover_payload(payload)
        category = rule.get("category") or ""
        raw_items = self._category_items(payload, category)
        field_map = source.get("field_map") if isinstance(source.get("field_map"), dict) and source.get("field_map") else discovered_map
        category_name = self._category_name(categories, category)
        items = [
            self._normalize_generic_item(raw_item, rule=rule, source=source, field_map=field_map, category_name=category_name)
            for raw_item in raw_items
            if isinstance(raw_item, dict)
        ]
        stats["fetched"] = len(items)
        items, skipped = self._filter_items(items, rule)
        stats["keyword_skipped"] += skipped
        items = self._sort_items(items, rule.get("sort"))
        items = self._apply_limit(items, rule.get("limit"))
        if preview:
            stats["previewed"] = len(items)
        return items, stats

    def _recognize_item(self, meta: MetaInfo, item: Dict[str, Any], mtype: Optional[MediaType]) -> Optional[MediaInfo]:
        tmdbid = self._safe_text(item.get("tmdbid"), "")
        if tmdbid:
            try:
                return self.chain.recognize_media(meta=meta, tmdbid=tmdbid, mtype=mtype, cache=False)
            except TypeError:
                try:
                    return self.chain.recognize_media(meta=meta, tmdbid=tmdbid)
                except TypeError:
                    return self.chain.recognize_media(meta=meta)

        try:
            return self.chain.recognize_media(meta=meta, mtype=mtype, cache=False)
        except TypeError:
            return self.chain.recognize_media(meta=meta)

    @classmethod
    def _migrate_config(cls, config: Dict[str, Any]) -> Dict[str, Any]:
        migrated = dict(config or {})
        if not migrated.get("sources"):
            migrated["sources"] = DEFAULT_SOURCES

        raw_rules = migrated.get("rules")
        if isinstance(raw_rules, str):
            try:
                raw_rules = json.loads(raw_rules)
            except Exception as err:
                logger.error(f"旧版订阅规则 JSON 解析失败：{err}")
                raw_rules = DEFAULT_RULES
        migrated["rules"] = cls._normalize_rules(raw_rules)
        return migrated

    @staticmethod
    def _default_config() -> Dict[str, Any]:
        return {
            "enabled": False,
            "onlyonce": False,
            "cron": "",
            "clear": False,
            "notify": True,
            "sources": DEFAULT_SOURCES,
            "rules": DEFAULT_RULES,
        }

    @classmethod
    def _normalize_sources(cls, value: Any) -> List[Dict[str, Any]]:
        raw_sources = value or DEFAULT_SOURCES
        if isinstance(raw_sources, dict):
            raw_sources = [raw_sources]
        if not isinstance(raw_sources, list):
            raw_sources = DEFAULT_SOURCES

        sources = []
        seen = set()
        for index, source in enumerate(raw_sources, start=1):
            if not isinstance(source, dict):
                continue
            source_id = cls._safe_text(source.get("id"), f"json_source_{index}")
            if source_id in seen:
                source_id = f"{source_id}_{index}"
            seen.add(source_id)
            categories = source.get("categories") if isinstance(source.get("categories"), list) else []
            normalized_categories = []
            for category in categories:
                if isinstance(category, dict) and category.get("key"):
                    normalized_categories.append(
                        {
                            "key": cls._safe_text(category.get("key"), ""),
                            "name": cls._safe_text(category.get("name") or CATEGORY_LABELS.get(category.get("key")), category.get("key")),
                            "count": cls._safe_int(category.get("count"), 0),
                        }
                    )
            sources.append(
                {
                    "id": source_id,
                    "name": cls._safe_text(source.get("name"), source_id),
                    "url": cls._safe_text(source.get("url"), ""),
                    "enabled": bool(source.get("enabled", True)),
                    "builtin": bool(source.get("builtin", source_id == "platform_douban_hot")),
                    "categories": normalized_categories,
                    "field_map": source.get("field_map") if isinstance(source.get("field_map"), dict) else {},
                    "last_status": cls._safe_text(source.get("last_status"), ""),
                    "last_checked": cls._safe_text(source.get("last_checked"), ""),
                }
            )
        return sources or list(DEFAULT_SOURCES)

    @classmethod
    def _normalize_rules(cls, value: Any) -> List[Dict[str, Any]]:
        raw_rules = value or DEFAULT_RULES
        if isinstance(raw_rules, str):
            try:
                raw_rules = json.loads(raw_rules)
            except Exception as err:
                logger.error(f"订阅规则 JSON 解析失败：{err}")
                return []
        if isinstance(raw_rules, dict):
            raw_rules = [raw_rules]
        if not isinstance(raw_rules, list):
            return []

        rules = []
        for index, raw_rule in enumerate(raw_rules, start=1):
            if not isinstance(raw_rule, dict):
                logger.warn(f"第 {index} 条订阅规则不是对象，已跳过")
                continue
            source_id = cls._safe_text(raw_rule.get("source_id") or raw_rule.get("source"), "platform_douban_hot")
            category = cls._safe_text(raw_rule.get("category"), "tv_domestic")
            sort = cls._safe_text(raw_rule.get("sort"), "default")
            media_type = cls._safe_text(raw_rule.get("media_type"), "auto").lower()
            if sort not in SORT_LABELS:
                sort = "default"
            if media_type not in MEDIA_TYPE_LABELS:
                media_type = "auto"
            rule_id = cls._safe_text(raw_rule.get("id"), f"{source_id}-{category}-{sort}-{index}")
            rules.append(
                {
                    "id": rule_id,
                    "name": cls._safe_text(raw_rule.get("name"), CATEGORY_LABELS.get(category, rule_id)),
                    "enabled": bool(raw_rule.get("enabled", True)),
                    "source_id": source_id,
                    "category": category,
                    "media_type": media_type,
                    "sort": sort,
                    "limit": cls._normalize_limit(raw_rule.get("limit", 10)),
                    "include_keywords": cls._safe_text(raw_rule.get("include_keywords"), ""),
                    "exclude_keywords": cls._safe_text(raw_rule.get("exclude_keywords"), ""),
                    "options": raw_rule.get("options") if isinstance(raw_rule.get("options"), dict) else {},
                }
            )
        return rules

    @staticmethod
    def _fetch_json(url: Any) -> Any:
        url_text = RankDataSubscribe._safe_text(url, "")
        if not url_text.startswith(("http://", "https://")):
            raise ValueError("仅支持 http/https JSON URL")
        response = RequestUtils().get_res(url_text)
        if not response:
            raise ValueError("请求失败或返回为空")
        try:
            return response.json()
        except Exception:
            return json.loads(response.text)

    @classmethod
    def _discover_payload(cls, payload: Any) -> Tuple[List[Dict[str, Any]], Dict[str, str], List[Dict[str, Any]]]:
        categories = []
        samples = []
        if isinstance(payload, dict):
            for key, value in payload.items():
                if isinstance(value, list):
                    first_dict = next((item for item in value if isinstance(item, dict)), None)
                    categories.append(
                        {
                            "key": cls._safe_text(key, ""),
                            "name": CATEGORY_LABELS.get(key, cls._safe_text(key, "")),
                            "count": len(value),
                        }
                    )
                    if first_dict:
                        samples.append(first_dict)
        elif isinstance(payload, list):
            categories.append({"key": "items", "name": "全部条目", "count": len(payload)})
            samples = [item for item in payload if isinstance(item, dict)][:3]
        field_map = cls._detect_field_map(samples)
        return categories, field_map, samples

    @classmethod
    def _detect_field_map(cls, samples: List[Dict[str, Any]]) -> Dict[str, str]:
        keys = []
        for sample in samples or []:
            for key in sample.keys():
                if key not in keys:
                    keys.append(key)
        lower_keys = {str(key).lower(): key for key in keys}
        field_map = {}
        for target, candidates in FIELD_CANDIDATES.items():
            for candidate in candidates:
                if candidate in keys:
                    field_map[target] = candidate
                    break
                matched = lower_keys.get(candidate.lower())
                if matched:
                    field_map[target] = matched
                    break
        return field_map

    @staticmethod
    def _category_items(payload: Any, category: str) -> List[Any]:
        if isinstance(payload, list):
            return payload if category in ("", "items") else []
        if not isinstance(payload, dict):
            return []
        items = payload.get(category)
        return items if isinstance(items, list) else []

    @classmethod
    def _normalize_generic_item(cls, raw_item: Dict[str, Any], rule: Dict[str, Any], source: Dict[str, Any], field_map: Dict[str, str], category_name: str) -> Dict[str, Any]:
        getter = lambda name, default=None: raw_item.get(field_map.get(name), default) if field_map.get(name) else default
        release_date = cls._date_text(getter("release_date"))
        update_date = cls._date_text(getter("update_date"))
        media_type = rule.get("media_type") if rule.get("media_type") != "auto" else cls._safe_text(getter("media_type"), "auto").lower()
        title = cls._safe_text(getter("title"), "")
        return {
            "title": title,
            "tmdbid": cls._safe_text(getter("tmdbid"), ""),
            "media_type": media_type,
            "year": cls._year_from_date(release_date),
            "rating": getter("rating"),
            "vote_count": getter("vote_count"),
            "popularity": getter("popularity"),
            "release_date": release_date,
            "update_date": update_date,
            "poster": cls._image_url(getter("poster")),
            "overview": getter("overview"),
            "source_id": source.get("id"),
            "source_name": source.get("name"),
            "category": rule.get("category"),
            "category_name": category_name,
            "raw": raw_item,
        }

    @classmethod
    def _filter_items(cls, items: List[Dict[str, Any]], rule: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], int]:
        include_words = cls._split_keywords(rule.get("include_keywords"))
        exclude_words = cls._split_keywords(rule.get("exclude_keywords"))
        if not include_words and not exclude_words:
            return items, 0

        kept = []
        skipped = 0
        for item in items:
            haystack = " ".join(
                [
                    cls._safe_text(item.get("title"), ""),
                    cls._safe_text(item.get("overview"), ""),
                    json.dumps(item.get("raw") or {}, ensure_ascii=False),
                ]
            ).lower()
            include_ok = not include_words or any(word.lower() in haystack for word in include_words)
            exclude_ok = not exclude_words or not any(word.lower() in haystack for word in exclude_words)
            if include_ok and exclude_ok:
                kept.append(item)
            else:
                skipped += 1
        return kept, skipped

    @staticmethod
    def _split_keywords(value: Any) -> List[str]:
        text = RankDataSubscribe._safe_text(value, "")
        if not text:
            return []
        return [item.strip() for item in text.replace("，", ",").replace("\n", ",").split(",") if item.strip()]

    @classmethod
    def _sort_items(cls, items: List[Dict[str, Any]], sort: str) -> List[Dict[str, Any]]:
        if not items or not sort or sort == "default":
            return items or []
        key_map = {
            "updated": lambda item: cls._date_score(item.get("update_date")) or cls._date_score(item.get("release_date")),
            "recent": lambda item: cls._date_score(item.get("release_date")),
            "heat": lambda item: cls._float_score(item.get("vote_count")),
            "trending": lambda item: cls._float_score(item.get("popularity")),
            "rating": lambda item: cls._float_score(item.get("rating")),
        }
        key_func = key_map.get(sort)
        if not key_func:
            return items
        return sorted(items, key=key_func, reverse=True)

    @staticmethod
    def _apply_limit(items: List[Dict[str, Any]], limit: Any) -> List[Dict[str, Any]]:
        if limit == "all":
            return items or []
        try:
            limit_num = int(limit)
        except Exception:
            limit_num = 10
        if limit_num <= 0:
            return items or []
        return (items or [])[:limit_num]

    @classmethod
    def _build_unique(cls, rule: Dict[str, Any], item: Dict[str, Any]) -> str:
        tmdbid = cls._safe_text(item.get("tmdbid"), "")
        if tmdbid:
            return f"rankdatasubscribe:{rule.get('id')}:tmdb:{tmdbid}"
        return f"rankdatasubscribe:{rule.get('id')}:title:{cls._safe_text(item.get('title'), '')}:{item.get('year') or ''}"

    def _media_type_from_item(self, item: Dict[str, Any]) -> Optional[MediaType]:
        media_type = self._safe_text(item.get("media_type"), "").lower()
        if media_type == "tv":
            return MediaType.TV
        if media_type == "movie":
            return MediaType.MOVIE
        return None

    @classmethod
    def _image_url(cls, value: Any) -> str:
        text = cls._safe_text(value, "")
        if not text:
            return ""
        if text.startswith(("http://", "https://")):
            return text
        if text.startswith("//"):
            return f"https:{text}"
        if not text.startswith("/"):
            text = f"/{text}"
        return f"https://image.tmdb.org/t/p/w500{text}"

    @staticmethod
    def _source_by_id(sources: List[Dict[str, Any]], source_id: str) -> Optional[Dict[str, Any]]:
        return next((source for source in sources if source.get("id") == source_id), None)

    @staticmethod
    def _category_name(categories: List[Dict[str, Any]], category: str) -> str:
        for item in categories:
            if item.get("key") == category:
                return item.get("name") or category
        return CATEGORY_LABELS.get(category, category)

    @staticmethod
    def _normalize_limit(value: Any):
        if value in (None, ""):
            return 10
        if isinstance(value, str) and value.strip().lower() in ("all", "全部"):
            return "all"
        try:
            limit = int(value)
        except Exception:
            return 10
        return "all" if limit <= 0 else limit

    @staticmethod
    def _safe_text(value: Any, default: str = "") -> str:
        if value is None:
            return default
        text = str(value).strip()
        return text if text else default

    @staticmethod
    def _safe_int(value: Any, default: int = 0) -> int:
        try:
            return int(value)
        except Exception:
            return default

    @staticmethod
    def _year_from_date(value: Any):
        text = RankDataSubscribe._safe_text(value, "")
        if len(text) >= 4 and text[:4].isdigit():
            return int(text[:4])
        return None

    @staticmethod
    def _date_text(value: Any) -> str:
        if isinstance(value, (int, float)):
            text = str(int(value))
            return text if len(text) == 4 else ""
        return RankDataSubscribe._safe_text(value, "")[:10]

    @staticmethod
    def _date_score(value: Any) -> int:
        text = RankDataSubscribe._safe_text(value, "")
        if not text:
            return 0
        if len(text) == 4 and text.isdigit():
            return int(text)
        try:
            return int(datetime.datetime.strptime(text[:10], "%Y-%m-%d").timestamp())
        except Exception:
            return 0

    @staticmethod
    def _float_score(value: Any) -> float:
        try:
            return float(value)
        except Exception:
            return 0.0

    @staticmethod
    def _now() -> str:
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _load_history(self) -> List[dict]:
        history = self.get_data("history") or []
        if isinstance(history, list):
            return history
        return [history]

    @staticmethod
    def _new_stats() -> Dict[str, Any]:
        return {
            "fetched": 0,
            "previewed": 0,
            "processed": 0,
            "added": 0,
            "history_skipped": 0,
            "library_exists": 0,
            "subscribe_exists": 0,
            "recognize_failed": 0,
            "keyword_skipped": 0,
            "no_title": 0,
            "errors": 0,
        }

    @staticmethod
    def _merge_stats(target: Dict[str, Any], source: Dict[str, Any]):
        for key, value in (source or {}).items():
            if isinstance(value, (int, float)):
                target[key] = target.get(key, 0) + value

    def _send_summary(self, stats: Dict[str, Any]):
        if not self._notify:
            return
        text = f"榜单数据源订阅完成：{self._stats_text(stats)}"
        post_message = getattr(self, "post_message", None)
        if post_message:
            try:
                post_message(title="榜单数据源订阅", text=text)
            except Exception as err:
                logger.warn(f"榜单数据源订阅通知发送失败：{err}")

    @staticmethod
    def _stats_text(stats: Dict[str, Any]) -> str:
        return (
            f"拉取 {stats.get('fetched', 0)}，新增 {stats.get('added', 0)}，"
            f"历史跳过 {stats.get('history_skipped', 0)}，媒体库已有 {stats.get('library_exists', 0)}，"
            f"订阅已存在 {stats.get('subscribe_exists', 0)}，识别失败 {stats.get('recognize_failed', 0)}"
        )
