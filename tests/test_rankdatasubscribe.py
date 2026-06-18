import importlib.util
import json
import sys
import types
from enum import Enum
from pathlib import Path


class MediaType(Enum):
    MOVIE = "movie"
    TV = "tv"


class Logger:
    def info(self, *args, **kwargs):
        pass

    def warn(self, *args, **kwargs):
        pass

    def warning(self, *args, **kwargs):
        pass

    def error(self, *args, **kwargs):
        pass


class PluginBase:
    def __init__(self):
        self.chain = types.SimpleNamespace(recognize_media=lambda **kwargs: None)

    def get_data(self, *args, **kwargs):
        return None

    def save_data(self, *args, **kwargs):
        pass

    def del_data(self, *args, **kwargs):
        pass

    def update_config(self, *args, **kwargs):
        pass


def install_stubs():
    module_names = [
        "app",
        "app.chain",
        "app.chain.download",
        "app.chain.subscribe",
        "app.core",
        "app.core.config",
        "app.core.context",
        "app.core.metainfo",
        "app.log",
        "app.plugins",
        "app.schemas",
        "app.utils",
        "app.utils.http",
        "fastapi",
        "pytz",
        "apscheduler",
        "apscheduler.schedulers",
        "apscheduler.schedulers.background",
        "apscheduler.triggers",
        "apscheduler.triggers.cron",
    ]
    for name in module_names:
        sys.modules.setdefault(name, types.ModuleType(name))

    sys.modules["app.chain.download"].DownloadChain = lambda: types.SimpleNamespace(
        get_no_exists_info=lambda **kwargs: (False, None)
    )
    sys.modules["app.chain.subscribe"].SubscribeChain = lambda: types.SimpleNamespace(
        exists=lambda **kwargs: False,
        add=lambda **kwargs: None,
    )
    sys.modules["app.core.config"].settings = types.SimpleNamespace(TZ="Asia/Shanghai")
    sys.modules["app.core.context"].MediaInfo = type("MediaInfo", (), {})
    sys.modules["app.core.metainfo"].MetaInfo = type(
        "MetaInfo",
        (),
        {"__init__": lambda self, title: setattr(self, "title", title), "begin_season": None},
    )
    sys.modules["app.log"].logger = Logger()
    sys.modules["app.plugins"]._PluginBase = PluginBase
    sys.modules["app.schemas"].MediaType = MediaType
    sys.modules["app.utils.http"].RequestUtils = lambda: types.SimpleNamespace(get_res=lambda url: None)
    sys.modules["fastapi"].Body = lambda default=None: default
    sys.modules["pytz"].timezone = lambda name: None
    sys.modules["apscheduler.schedulers.background"].BackgroundScheduler = type(
        "BackgroundScheduler",
        (),
        {
            "__init__": lambda self, *args, **kwargs: None,
            "add_job": lambda self, *args, **kwargs: None,
            "get_jobs": lambda self: [],
            "print_jobs": lambda self: None,
            "start": lambda self: None,
            "remove_all_jobs": lambda self: None,
            "shutdown": lambda self: None,
            "running": False,
        },
    )
    sys.modules["apscheduler.triggers.cron"].CronTrigger = type(
        "CronTrigger",
        (),
        {"from_crontab": staticmethod(lambda cron: cron)},
    )


def load_plugin():
    install_stubs()
    plugin_path = Path(__file__).resolve().parents[1] / "plugins.v2" / "rankdatasubscribe" / "__init__.py"
    spec = importlib.util.spec_from_file_location("rankdatasubscribe", plugin_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_old_json_rules_migrate_sort_limit_and_unique():
    module = load_plugin()
    plugin_cls = module.RankDataSubscribe

    old_rules = json.dumps(
        [
            {
                "id": "platform-douban-tv-domestic-updated",
                "enabled": True,
                "source": "platform_douban_hot",
                "category": "tv_domestic",
                "media_type": "tv",
                "sort": "updated",
                "limit": 10,
            }
        ]
    )
    migrated = plugin_cls._migrate_config({"rules": old_rules})
    assert migrated["rules"][0]["source_id"] == "platform_douban_hot"
    assert migrated["rules"][0]["category"] == "tv_domestic"
    assert migrated["rules"][0]["media_type"] == "tv"
    assert migrated["rules"][0]["sort"] == "updated"
    assert migrated["rules"][0]["limit"] == 10

    items = [
        {"title": "Old", "tmdbid": "1", "update_date": "2026-06-01", "release_date": "2026-01-01"},
        {"title": "New", "tmdbid": "2", "update_date": "2026-06-15", "release_date": "2026-01-02"},
        {"title": "Middle", "tmdbid": "3", "update_date": "2026-06-10", "release_date": "2026-01-03"},
    ]
    sorted_items = plugin_cls._sort_items(items, "updated")
    assert [item["title"] for item in sorted_items] == ["New", "Middle", "Old"]
    assert [item["title"] for item in plugin_cls._apply_limit(sorted_items, 2)] == ["New", "Middle"]

    unique = plugin_cls._build_unique(migrated["rules"][0], sorted_items[0])
    assert unique == "rankdatasubscribe:platform-douban-tv-domestic-updated:tmdb:2"


def test_discover_field_map_and_generic_normalization():
    module = load_plugin()
    plugin_cls = module.RankDataSubscribe

    payload = {
        "tv_domestic": [
            {
                "id": "292696",
                "title": "莫离",
                "rating": 9.7,
                "voteCount": 3,
                "popularity": 36.4392,
                "releaseDate": "2026-06-09",
                "lastUpdateDate": "2026-06-14",
                "posterPath": "/pRPDAGXmoUnWlRj34BHQ1Gt05ai.jpg",
                "mediaType": "tv",
            }
        ]
    }

    categories, field_map, samples = plugin_cls._discover_payload(payload)
    assert categories[0]["key"] == "tv_domestic"
    assert categories[0]["count"] == 1
    assert field_map["title"] == "title"
    assert field_map["tmdbid"] == "id"
    assert samples[0]["title"] == "莫离"

    item = plugin_cls._normalize_generic_item(
        payload["tv_domestic"][0],
        rule={"media_type": "auto", "category": "tv_domestic"},
        source={"id": "platform_douban_hot", "name": "平台剧场 / 豆瓣热榜"},
        field_map=field_map,
        category_name="大陆剧集",
    )
    assert item["title"] == "莫离"
    assert item["tmdbid"] == "292696"
    assert item["media_type"] == "tv"
    assert item["year"] == 2026
    assert item["poster"].startswith("https://image.tmdb.org/t/p/w500/")


def test_keyword_filter():
    module = load_plugin()
    plugin_cls = module.RankDataSubscribe
    items = [
        {"title": "普通剧集", "overview": "都市"},
        {"title": "短剧合集", "overview": "都市"},
        {"title": "悬疑剧集", "overview": "刑侦"},
    ]
    kept, skipped = plugin_cls._filter_items(
        items,
        {"include_keywords": "剧集", "exclude_keywords": "短剧"},
    )
    assert [item["title"] for item in kept] == ["普通剧集", "悬疑剧集"]
    assert skipped == 1


if __name__ == "__main__":
    test_old_json_rules_migrate_sort_limit_and_unique()
    test_discover_field_map_and_generic_normalization()
    test_keyword_filter()
    print("ok")
