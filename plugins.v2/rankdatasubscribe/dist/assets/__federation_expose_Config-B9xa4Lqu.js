import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { _ as _export_sfc } from './_plugin-vue_export-helper-pcqpp-6-.js';

const {defineComponent:_defineComponent} = await importShared('vue');

const {resolveComponent:_resolveComponent,createVNode:_createVNode,withCtx:_withCtx,createTextVNode:_createTextVNode,toDisplayString:_toDisplayString,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementVNode:_createElementVNode,renderList:_renderList,Fragment:_Fragment,createElementBlock:_createElementBlock} = await importShared('vue');

const _hoisted_1 = { class: "rank-config" };
const _hoisted_2 = { key: 0 };
const _hoisted_3 = { class: "chip-row" };
const _hoisted_4 = { class: "stats-row" };
const _hoisted_5 = { class: "preview-grid" };
const _hoisted_6 = { class: "poster" };
const _hoisted_7 = { key: 1 };
const _hoisted_8 = { class: "preview-meta" };
const {computed,ref,watch} = await importShared('vue');

const _sfc_main = /* @__PURE__ */ _defineComponent({
  __name: "Config",
  props: {
    initialConfig: {
      type: Object,
      default: () => ({})
    },
    api: {
      type: Object,
      default: () => ({})
    }
  },
  emits: ["save", "close", "switch"],
  setup(__props, { emit: __emit }) {
    const props = __props;
    const emit = __emit;
    const defaultSource = {
      id: "platform_douban_hot",
      name: "平台剧场 / 豆瓣热榜",
      url: "https://raw.githubusercontent.com/MakkaPakka518/List/refs/heads/main/data/douban-hot.json",
      enabled: true,
      builtin: true,
      categories: [],
      field_map: {},
      last_status: "",
      last_checked: ""
    };
    const defaultRule = {
      id: "platform-douban-tv-domestic-updated",
      name: "大陆剧集最近更新",
      enabled: true,
      source_id: "platform_douban_hot",
      category: "tv_domestic",
      media_type: "tv",
      sort: "updated",
      limit: 10,
      include_keywords: "",
      exclude_keywords: "",
      options: {}
    };
    const sortOptions = [
      { title: "默认原序", value: "default" },
      { title: "最近更新", value: "updated" },
      { title: "最近发布", value: "recent" },
      { title: "热度最高", value: "heat" },
      { title: "流行趋势", value: "trending" },
      { title: "高分优先", value: "rating" }
    ];
    const mediaTypes = [
      { title: "剧集", value: "tv" },
      { title: "电影", value: "movie" },
      { title: "自动", value: "auto" }
    ];
    const config = ref(normalizeConfig(props.initialConfig));
    const busySource = ref("");
    const busyPreview = ref("");
    const message = ref("");
    const preview = ref({ open: false, rule: null, items: [], stats: {}, message: "" });
    watch(
      () => props.initialConfig,
      (value) => {
        config.value = normalizeConfig(value);
      }
    );
    const sourceOptions = computed(() => {
      return config.value.sources.map((source) => ({
        title: source.name || source.id,
        value: source.id
      }));
    });
    function normalizeConfig(value) {
      const next = { ...value || {} };
      next.enabled = Boolean(next.enabled);
      next.onlyonce = Boolean(next.onlyonce);
      next.clear = Boolean(next.clear);
      next.notify = next.notify !== false;
      next.cron = next.cron || "";
      next.sources = Array.isArray(next.sources) && next.sources.length ? next.sources : [{ ...defaultSource }];
      next.rules = Array.isArray(next.rules) && next.rules.length ? next.rules : [{ ...defaultRule }];
      return next;
    }
    function categoryOptions(rule) {
      const source = config.value.sources.find((item) => item.id === rule.source_id);
      const categories = Array.isArray(source?.categories) ? source.categories : [];
      return categories.map((category) => ({
        title: `${category.name || category.key}${Number.isFinite(category.count) && category.count > 0 ? ` (${category.count})` : ""}`,
        value: category.key
      }));
    }
    function addSource() {
      const index = config.value.sources.length + 1;
      config.value.sources.push({
        id: `json_source_${Date.now()}`,
        name: `JSON 数据源 ${index}`,
        url: "",
        enabled: true,
        builtin: false,
        categories: [],
        field_map: {},
        last_status: "",
        last_checked: ""
      });
    }
    function removeSource(index) {
      const source = config.value.sources[index];
      config.value.sources.splice(index, 1);
      config.value.rules = config.value.rules.filter((rule) => rule.source_id !== source.id);
    }
    function addRule() {
      const sourceId = config.value.sources[0]?.id || defaultSource.id;
      const categories = config.value.sources[0]?.categories || [];
      config.value.rules.push({
        ...defaultRule,
        id: `rule-${Date.now()}`,
        name: `订阅规则 ${config.value.rules.length + 1}`,
        source_id: sourceId,
        category: categories[0]?.key || "tv_domestic"
      });
    }
    function duplicateRule(rule) {
      config.value.rules.push({
        ...JSON.parse(JSON.stringify(rule)),
        id: `${rule.id || "rule"}-copy-${Date.now()}`,
        name: `${rule.name || "订阅规则"} 副本`
      });
    }
    function removeRule(index) {
      config.value.rules.splice(index, 1);
    }
    function restoreDefaults() {
      config.value.sources = [{ ...defaultSource }];
      config.value.rules = [{ ...defaultRule }];
      message.value = "已恢复默认数据源和规则";
    }
    async function discoverSource(source) {
      busySource.value = source.id;
      message.value = "";
      try {
        const result = await postApi("plugin/RankDataSubscribe/discover", { source });
        if (result?.success) {
          source.categories = result.categories || [];
          source.field_map = result.field_map || {};
          source.last_status = result.message || "连接成功";
          source.last_checked = result.checked_at || "";
          if (!source.categories.find((category) => category.key === selectedRuleForSource(source.id)?.category)) {
            const rule = selectedRuleForSource(source.id);
            if (rule && source.categories[0]?.key) rule.category = source.categories[0].key;
          }
        }
        message.value = result?.message || "发现完成";
      } catch (error) {
        message.value = error?.message || "发现失败";
        source.last_status = message.value;
      } finally {
        busySource.value = "";
      }
    }
    async function previewRule(rule) {
      busyPreview.value = rule.id;
      try {
        const result = await postApi("plugin/RankDataSubscribe/preview", {
          rule,
          sources: config.value.sources
        });
        preview.value = {
          open: true,
          rule,
          items: result?.items || [],
          stats: result?.stats || {},
          message: result?.message || ""
        };
      } catch (error) {
        preview.value = {
          open: true,
          rule,
          items: [],
          stats: {},
          message: error?.message || "预览失败"
        };
      } finally {
        busyPreview.value = "";
      }
    }
    function selectedRuleForSource(sourceId) {
      return config.value.rules.find((rule) => rule.source_id === sourceId);
    }
    async function postApi(path, data) {
      if (!props.api?.post) throw new Error("API 不可用");
      const result = await props.api.post(path, data);
      return result?.data || result;
    }
    function saveConfig() {
      emit("save", config.value);
    }
    return (_ctx, _cache) => {
      const _component_v_switch = _resolveComponent("v-switch");
      const _component_v_col = _resolveComponent("v-col");
      const _component_v_text_field = _resolveComponent("v-text-field");
      const _component_v_btn = _resolveComponent("v-btn");
      const _component_v_row = _resolveComponent("v-row");
      const _component_v_alert = _resolveComponent("v-alert");
      const _component_v_chip = _resolveComponent("v-chip");
      const _component_v_card_text = _resolveComponent("v-card-text");
      const _component_v_card = _resolveComponent("v-card");
      const _component_v_select = _resolveComponent("v-select");
      const _component_v_icon = _resolveComponent("v-icon");
      const _component_v_card_title = _resolveComponent("v-card-title");
      const _component_v_img = _resolveComponent("v-img");
      const _component_v_dialog = _resolveComponent("v-dialog");
      return _openBlock(), _createElementBlock("div", _hoisted_1, [
        _createVNode(_component_v_row, { dense: "" }, {
          default: _withCtx(() => [
            _createVNode(_component_v_col, {
              cols: "12",
              md: "3"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_v_switch, {
                  modelValue: config.value.enabled,
                  "onUpdate:modelValue": _cache[0] || (_cache[0] = ($event) => config.value.enabled = $event),
                  color: "primary",
                  label: "启用插件",
                  "hide-details": ""
                }, null, 8, ["modelValue"])
              ]),
              _: 1
            }),
            _createVNode(_component_v_col, {
              cols: "12",
              md: "3"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_v_switch, {
                  modelValue: config.value.onlyonce,
                  "onUpdate:modelValue": _cache[1] || (_cache[1] = ($event) => config.value.onlyonce = $event),
                  color: "primary",
                  label: "立即运行一次",
                  "hide-details": ""
                }, null, 8, ["modelValue"])
              ]),
              _: 1
            }),
            _createVNode(_component_v_col, {
              cols: "12",
              md: "3"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_v_switch, {
                  modelValue: config.value.clear,
                  "onUpdate:modelValue": _cache[2] || (_cache[2] = ($event) => config.value.clear = $event),
                  color: "warning",
                  label: "清理历史",
                  "hide-details": ""
                }, null, 8, ["modelValue"])
              ]),
              _: 1
            }),
            _createVNode(_component_v_col, {
              cols: "12",
              md: "3"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_v_switch, {
                  modelValue: config.value.notify,
                  "onUpdate:modelValue": _cache[3] || (_cache[3] = ($event) => config.value.notify = $event),
                  color: "primary",
                  label: "通知摘要",
                  "hide-details": ""
                }, null, 8, ["modelValue"])
              ]),
              _: 1
            }),
            _createVNode(_component_v_col, {
              cols: "12",
              md: "5"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_v_text_field, {
                  modelValue: config.value.cron,
                  "onUpdate:modelValue": _cache[4] || (_cache[4] = ($event) => config.value.cron = $event),
                  label: "执行周期",
                  placeholder: "0 9 * * *",
                  density: "comfortable",
                  "hide-details": ""
                }, null, 8, ["modelValue"])
              ]),
              _: 1
            }),
            _createVNode(_component_v_col, {
              cols: "12",
              md: "7",
              class: "d-flex align-center justify-end ga-2 flex-wrap"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_v_btn, {
                  variant: "tonal",
                  color: "primary",
                  onClick: restoreDefaults
                }, {
                  default: _withCtx(() => [..._cache[8] || (_cache[8] = [
                    _createTextVNode("恢复默认", -1)
                  ])]),
                  _: 1
                }),
                _createVNode(_component_v_btn, {
                  variant: "tonal",
                  onClick: _cache[5] || (_cache[5] = ($event) => emit("switch"))
                }, {
                  default: _withCtx(() => [..._cache[9] || (_cache[9] = [
                    _createTextVNode("历史", -1)
                  ])]),
                  _: 1
                }),
                _createVNode(_component_v_btn, {
                  color: "primary",
                  onClick: saveConfig
                }, {
                  default: _withCtx(() => [..._cache[10] || (_cache[10] = [
                    _createTextVNode("保存", -1)
                  ])]),
                  _: 1
                })
              ]),
              _: 1
            })
          ]),
          _: 1
        }),
        message.value ? (_openBlock(), _createBlock(_component_v_alert, {
          key: 0,
          class: "my-3",
          density: "compact",
          variant: "tonal",
          color: "primary"
        }, {
          default: _withCtx(() => [
            _createTextVNode(_toDisplayString(message.value), 1)
          ]),
          _: 1
        })) : _createCommentVNode("", true),
        _cache[15] || (_cache[15] = _createElementVNode("div", { class: "section-title" }, "数据源", -1)),
        _createVNode(_component_v_row, { dense: "" }, {
          default: _withCtx(() => [
            (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(config.value.sources, (source, index) => {
              return _openBlock(), _createBlock(_component_v_col, {
                key: source.id,
                cols: "12"
              }, {
                default: _withCtx(() => [
                  _createVNode(_component_v_card, {
                    variant: "outlined",
                    class: "item-card"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_v_card_text, null, {
                        default: _withCtx(() => [
                          _createVNode(_component_v_row, { dense: "" }, {
                            default: _withCtx(() => [
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "3"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_text_field, {
                                    modelValue: source.name,
                                    "onUpdate:modelValue": ($event) => source.name = $event,
                                    label: "名称",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "3"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_text_field, {
                                    modelValue: source.id,
                                    "onUpdate:modelValue": ($event) => source.id = $event,
                                    label: "ID",
                                    density: "comfortable",
                                    "hide-details": "",
                                    disabled: source.builtin
                                  }, null, 8, ["modelValue", "onUpdate:modelValue", "disabled"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "6"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_text_field, {
                                    modelValue: source.url,
                                    "onUpdate:modelValue": ($event) => source.url = $event,
                                    label: "JSON URL",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "3"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_switch, {
                                    modelValue: source.enabled,
                                    "onUpdate:modelValue": ($event) => source.enabled = $event,
                                    color: "primary",
                                    label: "启用",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "5",
                                class: "source-status"
                              }, {
                                default: _withCtx(() => [
                                  _createElementVNode("span", null, _toDisplayString(source.last_status || "未检查"), 1),
                                  source.last_checked ? (_openBlock(), _createElementBlock("span", _hoisted_2, " · " + _toDisplayString(source.last_checked), 1)) : _createCommentVNode("", true)
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "4",
                                class: "d-flex align-center justify-end ga-2"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_btn, {
                                    variant: "tonal",
                                    color: "primary",
                                    loading: busySource.value === source.id,
                                    onClick: ($event) => discoverSource(source)
                                  }, {
                                    default: _withCtx(() => [..._cache[11] || (_cache[11] = [
                                      _createTextVNode(" 发现分类 ", -1)
                                    ])]),
                                    _: 1
                                  }, 8, ["loading", "onClick"]),
                                  !source.builtin ? (_openBlock(), _createBlock(_component_v_btn, {
                                    key: 0,
                                    icon: "mdi-delete-outline",
                                    variant: "text",
                                    color: "error",
                                    onClick: ($event) => removeSource(index)
                                  }, null, 8, ["onClick"])) : _createCommentVNode("", true)
                                ]),
                                _: 2
                              }, 1024),
                              source.categories?.length ? (_openBlock(), _createBlock(_component_v_col, {
                                key: 0,
                                cols: "12"
                              }, {
                                default: _withCtx(() => [
                                  _createElementVNode("div", _hoisted_3, [
                                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(source.categories, (category) => {
                                      return _openBlock(), _createBlock(_component_v_chip, {
                                        key: category.key,
                                        size: "small",
                                        variant: "tonal"
                                      }, {
                                        default: _withCtx(() => [
                                          _createTextVNode(_toDisplayString(category.name || category.key) + " · " + _toDisplayString(category.count || 0), 1)
                                        ]),
                                        _: 2
                                      }, 1024);
                                    }), 128))
                                  ])
                                ]),
                                _: 2
                              }, 1024)) : _createCommentVNode("", true)
                            ]),
                            _: 2
                          }, 1024)
                        ]),
                        _: 2
                      }, 1024)
                    ]),
                    _: 2
                  }, 1024)
                ]),
                _: 2
              }, 1024);
            }), 128)),
            _createVNode(_component_v_col, { cols: "12" }, {
              default: _withCtx(() => [
                _createVNode(_component_v_btn, {
                  "prepend-icon": "mdi-plus",
                  variant: "tonal",
                  color: "primary",
                  onClick: addSource
                }, {
                  default: _withCtx(() => [..._cache[12] || (_cache[12] = [
                    _createTextVNode("新增数据源", -1)
                  ])]),
                  _: 1
                })
              ]),
              _: 1
            })
          ]),
          _: 1
        }),
        _cache[16] || (_cache[16] = _createElementVNode("div", { class: "section-title" }, "订阅规则", -1)),
        _createVNode(_component_v_row, { dense: "" }, {
          default: _withCtx(() => [
            (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(config.value.rules, (rule, index) => {
              return _openBlock(), _createBlock(_component_v_col, {
                key: rule.id,
                cols: "12",
                md: "6"
              }, {
                default: _withCtx(() => [
                  _createVNode(_component_v_card, {
                    variant: "outlined",
                    class: "item-card h-100"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_v_card_text, null, {
                        default: _withCtx(() => [
                          _createVNode(_component_v_row, { dense: "" }, {
                            default: _withCtx(() => [
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "8"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_text_field, {
                                    modelValue: rule.name,
                                    "onUpdate:modelValue": ($event) => rule.name = $event,
                                    label: "规则名称",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "4"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_switch, {
                                    modelValue: rule.enabled,
                                    "onUpdate:modelValue": ($event) => rule.enabled = $event,
                                    color: "primary",
                                    label: "启用",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "6"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_select, {
                                    modelValue: rule.source_id,
                                    "onUpdate:modelValue": ($event) => rule.source_id = $event,
                                    items: sourceOptions.value,
                                    label: "数据源",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue", "items"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "6"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_select, {
                                    modelValue: rule.category,
                                    "onUpdate:modelValue": ($event) => rule.category = $event,
                                    items: categoryOptions(rule),
                                    label: "分类",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue", "items"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "4"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_select, {
                                    modelValue: rule.media_type,
                                    "onUpdate:modelValue": ($event) => rule.media_type = $event,
                                    items: mediaTypes,
                                    label: "类型",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "4"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_select, {
                                    modelValue: rule.sort,
                                    "onUpdate:modelValue": ($event) => rule.sort = $event,
                                    items: sortOptions,
                                    label: "排序",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "4"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_text_field, {
                                    modelValue: rule.limit,
                                    "onUpdate:modelValue": ($event) => rule.limit = $event,
                                    modelModifiers: { number: true },
                                    type: "number",
                                    min: "1",
                                    label: "前 N 条",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "6"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_text_field, {
                                    modelValue: rule.include_keywords,
                                    "onUpdate:modelValue": ($event) => rule.include_keywords = $event,
                                    label: "包含关键词",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                md: "6"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_text_field, {
                                    modelValue: rule.exclude_keywords,
                                    "onUpdate:modelValue": ($event) => rule.exclude_keywords = $event,
                                    label: "排除关键词",
                                    density: "comfortable",
                                    "hide-details": ""
                                  }, null, 8, ["modelValue", "onUpdate:modelValue"])
                                ]),
                                _: 2
                              }, 1024),
                              _createVNode(_component_v_col, {
                                cols: "12",
                                class: "d-flex justify-end ga-2"
                              }, {
                                default: _withCtx(() => [
                                  _createVNode(_component_v_btn, {
                                    variant: "tonal",
                                    color: "primary",
                                    loading: busyPreview.value === rule.id,
                                    onClick: ($event) => previewRule(rule)
                                  }, {
                                    default: _withCtx(() => [..._cache[13] || (_cache[13] = [
                                      _createTextVNode("预览", -1)
                                    ])]),
                                    _: 1
                                  }, 8, ["loading", "onClick"]),
                                  _createVNode(_component_v_btn, {
                                    icon: "mdi-content-copy",
                                    variant: "text",
                                    onClick: ($event) => duplicateRule(rule)
                                  }, null, 8, ["onClick"]),
                                  _createVNode(_component_v_btn, {
                                    icon: "mdi-delete-outline",
                                    variant: "text",
                                    color: "error",
                                    onClick: ($event) => removeRule(index)
                                  }, null, 8, ["onClick"])
                                ]),
                                _: 2
                              }, 1024)
                            ]),
                            _: 2
                          }, 1024)
                        ]),
                        _: 2
                      }, 1024)
                    ]),
                    _: 2
                  }, 1024)
                ]),
                _: 2
              }, 1024);
            }), 128)),
            _createVNode(_component_v_col, {
              cols: "12",
              md: "6"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_v_card, {
                  variant: "outlined",
                  class: "add-card",
                  onClick: addRule
                }, {
                  default: _withCtx(() => [
                    _createVNode(_component_v_icon, {
                      icon: "mdi-plus",
                      size: "28"
                    }),
                    _cache[14] || (_cache[14] = _createElementVNode("span", null, "新增规则", -1))
                  ]),
                  _: 1
                })
              ]),
              _: 1
            })
          ]),
          _: 1
        }),
        _createVNode(_component_v_dialog, {
          modelValue: preview.value.open,
          "onUpdate:modelValue": _cache[7] || (_cache[7] = ($event) => preview.value.open = $event),
          "max-width": "980"
        }, {
          default: _withCtx(() => [
            _createVNode(_component_v_card, null, {
              default: _withCtx(() => [
                _createVNode(_component_v_card_title, { class: "d-flex align-center justify-space-between" }, {
                  default: _withCtx(() => [
                    _createElementVNode("span", null, _toDisplayString(preview.value.rule?.name || "预览"), 1),
                    _createVNode(_component_v_btn, {
                      icon: "mdi-close",
                      variant: "text",
                      onClick: _cache[6] || (_cache[6] = ($event) => preview.value.open = false)
                    })
                  ]),
                  _: 1
                }),
                _createVNode(_component_v_card_text, null, {
                  default: _withCtx(() => [
                    preview.value.message ? (_openBlock(), _createBlock(_component_v_alert, {
                      key: 0,
                      class: "mb-3",
                      density: "compact",
                      variant: "tonal",
                      color: "primary"
                    }, {
                      default: _withCtx(() => [
                        _createTextVNode(_toDisplayString(preview.value.message), 1)
                      ]),
                      _: 1
                    })) : _createCommentVNode("", true),
                    _createElementVNode("div", _hoisted_4, [
                      _createVNode(_component_v_chip, {
                        size: "small",
                        variant: "tonal"
                      }, {
                        default: _withCtx(() => [
                          _createTextVNode("拉取 " + _toDisplayString(preview.value.stats?.fetched || 0), 1)
                        ]),
                        _: 1
                      }),
                      _createVNode(_component_v_chip, {
                        size: "small",
                        variant: "tonal"
                      }, {
                        default: _withCtx(() => [
                          _createTextVNode("过滤 " + _toDisplayString(preview.value.stats?.keyword_skipped || 0), 1)
                        ]),
                        _: 1
                      }),
                      _createVNode(_component_v_chip, {
                        size: "small",
                        variant: "tonal"
                      }, {
                        default: _withCtx(() => [
                          _createTextVNode("预览 " + _toDisplayString(preview.value.stats?.previewed || preview.value.items.length), 1)
                        ]),
                        _: 1
                      })
                    ]),
                    _createElementVNode("div", _hoisted_5, [
                      (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(preview.value.items, (item) => {
                        return _openBlock(), _createElementBlock("div", {
                          key: `${item.tmdbid || item.title}-${item.release_date}`,
                          class: "preview-item"
                        }, [
                          _createElementVNode("div", _hoisted_6, [
                            item.poster ? (_openBlock(), _createBlock(_component_v_img, {
                              key: 0,
                              src: item.poster,
                              cover: ""
                            }, null, 8, ["src"])) : (_openBlock(), _createElementBlock("span", _hoisted_7, "无海报"))
                          ]),
                          _createElementVNode("div", _hoisted_8, [
                            _createElementVNode("strong", null, _toDisplayString(item.title || "未命名"), 1),
                            _createElementVNode("span", null, _toDisplayString(item.release_date || "未知日期"), 1),
                            _createElementVNode("span", null, _toDisplayString(item.update_date || "未更新"), 1)
                          ])
                        ]);
                      }), 128))
                    ])
                  ]),
                  _: 1
                })
              ]),
              _: 1
            })
          ]),
          _: 1
        }, 8, ["modelValue"])
      ]);
    };
  }
});

const Config = /* @__PURE__ */ _export_sfc(_sfc_main, [["__scopeId", "data-v-6a909028"]]);

export { Config as default };
