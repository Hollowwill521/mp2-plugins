import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { _ as _export_sfc } from './_plugin-vue_export-helper-pcqpp-6-.js';

const {defineComponent:_defineComponent} = await importShared('vue');

const {toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,resolveComponent:_resolveComponent,withCtx:_withCtx,createVNode:_createVNode,createElementVNode:_createElementVNode,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementBlock:_createElementBlock,renderList:_renderList,Fragment:_Fragment} = await importShared('vue');

const _hoisted_1 = { class: "rank-page" };
const _hoisted_2 = { class: "toolbar" };
const _hoisted_3 = { class: "stats" };
const _hoisted_4 = { class: "actions" };
const _hoisted_5 = {
  key: 1,
  class: "empty"
};
const _hoisted_6 = {
  key: 2,
  class: "history-grid"
};
const _hoisted_7 = { class: "poster" };
const _hoisted_8 = {
  key: 1,
  class: "poster-fallback"
};
const _hoisted_9 = { class: "content" };
const _hoisted_10 = { class: "title-row" };
const _hoisted_11 = ["href"];
const _hoisted_12 = { key: 1 };
const _hoisted_13 = { class: "chips" };
const _hoisted_14 = { class: "meta" };
const {onMounted,ref} = await importShared('vue');

const _sfc_main = /* @__PURE__ */ _defineComponent({
  __name: "Page",
  props: {
    api: {
      type: Object,
      default: () => ({})
    }
  },
  emits: ["switch", "close", "action"],
  setup(__props, { emit: __emit }) {
    const props = __props;
    const emit = __emit;
    const loading = ref(false);
    const history = ref([]);
    const stats = ref({});
    const total = ref(0);
    const error = ref("");
    const brokenImages = ref({});
    onMounted(() => {
      loadHistory();
    });
    async function loadHistory() {
      loading.value = true;
      error.value = "";
      try {
        if (!props.api?.get) throw new Error("API 不可用");
        const result = await props.api.get("plugin/RankDataSubscribe/history");
        const data = result?.data || result || {};
        history.value = data.history || [];
        stats.value = data.stats || {};
        total.value = data.total || history.value.length;
      } catch (err) {
        error.value = err?.message || "加载失败";
      } finally {
        loading.value = false;
      }
    }
    function posterUrl(item) {
      return item.poster || item.source_poster || item.tmdb_poster || "";
    }
    function posterKey(item) {
      return `${item.unique || item.tmdbid || item.title}-${item.time || ""}`;
    }
    function tmdbLink(item) {
      if (!item.tmdbid) return "";
      const type = item.type === "movie" ? "movie" : "tv";
      return `https://www.themoviedb.org/${type}/${item.tmdbid}`;
    }
    function setBroken(item) {
      brokenImages.value[posterKey(item)] = true;
    }
    return (_ctx, _cache) => {
      const _component_v_chip = _resolveComponent("v-chip");
      const _component_v_btn = _resolveComponent("v-btn");
      const _component_v_alert = _resolveComponent("v-alert");
      const _component_v_img = _resolveComponent("v-img");
      const _component_v_card = _resolveComponent("v-card");
      return _openBlock(), _createElementBlock("div", _hoisted_1, [
        _createElementVNode("div", _hoisted_2, [
          _createElementVNode("div", _hoisted_3, [
            _createVNode(_component_v_chip, {
              size: "small",
              variant: "tonal"
            }, {
              default: _withCtx(() => [
                _createTextVNode("历史 " + _toDisplayString(total.value), 1)
              ]),
              _: 1
            }),
            _createVNode(_component_v_chip, {
              size: "small",
              variant: "tonal"
            }, {
              default: _withCtx(() => [
                _createTextVNode("新增 " + _toDisplayString(stats.value.added || 0), 1)
              ]),
              _: 1
            }),
            _createVNode(_component_v_chip, {
              size: "small",
              variant: "tonal"
            }, {
              default: _withCtx(() => [
                _createTextVNode("已存在 " + _toDisplayString((stats.value.library_exists || 0) + (stats.value.subscribe_exists || 0)), 1)
              ]),
              _: 1
            }),
            _createVNode(_component_v_chip, {
              size: "small",
              variant: "tonal"
            }, {
              default: _withCtx(() => [
                _createTextVNode("识别失败 " + _toDisplayString(stats.value.recognize_failed || 0), 1)
              ]),
              _: 1
            })
          ]),
          _createElementVNode("div", _hoisted_4, [
            _createVNode(_component_v_btn, {
              icon: "mdi-refresh",
              variant: "text",
              loading: loading.value,
              onClick: loadHistory
            }, null, 8, ["loading"]),
            _createVNode(_component_v_btn, {
              variant: "tonal",
              color: "primary",
              onClick: _cache[0] || (_cache[0] = ($event) => emit("switch"))
            }, {
              default: _withCtx(() => [..._cache[2] || (_cache[2] = [
                _createTextVNode("配置", -1)
              ])]),
              _: 1
            }),
            _createVNode(_component_v_btn, {
              icon: "mdi-close",
              variant: "text",
              onClick: _cache[1] || (_cache[1] = ($event) => emit("close"))
            })
          ])
        ]),
        error.value ? (_openBlock(), _createBlock(_component_v_alert, {
          key: 0,
          class: "mb-3",
          density: "compact",
          variant: "tonal",
          color: "error"
        }, {
          default: _withCtx(() => [
            _createTextVNode(_toDisplayString(error.value), 1)
          ]),
          _: 1
        })) : _createCommentVNode("", true),
        !loading.value && !history.value.length ? (_openBlock(), _createElementBlock("div", _hoisted_5, " 暂无订阅历史 ")) : (_openBlock(), _createElementBlock("div", _hoisted_6, [
          (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(history.value, (item) => {
            return _openBlock(), _createBlock(_component_v_card, {
              key: posterKey(item),
              variant: "outlined",
              class: "history-card"
            }, {
              default: _withCtx(() => [
                _createElementVNode("div", _hoisted_7, [
                  posterUrl(item) && !brokenImages.value[posterKey(item)] ? (_openBlock(), _createBlock(_component_v_img, {
                    key: 0,
                    src: posterUrl(item),
                    cover: "",
                    onError: ($event) => setBroken(item)
                  }, null, 8, ["src", "onError"])) : (_openBlock(), _createElementBlock("div", _hoisted_8, "无海报"))
                ]),
                _createElementVNode("div", _hoisted_9, [
                  _createElementVNode("div", _hoisted_10, [
                    tmdbLink(item) ? (_openBlock(), _createElementBlock("a", {
                      key: 0,
                      href: tmdbLink(item),
                      target: "_blank",
                      rel: "noreferrer"
                    }, _toDisplayString(item.title || "未命名"), 9, _hoisted_11)) : (_openBlock(), _createElementBlock("strong", _hoisted_12, _toDisplayString(item.title || "未命名"), 1))
                  ]),
                  _createElementVNode("div", _hoisted_13, [
                    _createVNode(_component_v_chip, {
                      size: "x-small",
                      variant: "tonal",
                      color: "primary"
                    }, {
                      default: _withCtx(() => [
                        _createTextVNode(_toDisplayString(item.source_label || item.source || "未知来源"), 1)
                      ]),
                      _: 2
                    }, 1024),
                    _createVNode(_component_v_chip, {
                      size: "x-small",
                      variant: "tonal",
                      color: "teal"
                    }, {
                      default: _withCtx(() => [
                        _createTextVNode(_toDisplayString(item.category_label || item.category || "未知分类"), 1)
                      ]),
                      _: 2
                    }, 1024),
                    _createVNode(_component_v_chip, {
                      size: "x-small",
                      variant: "tonal",
                      color: "indigo"
                    }, {
                      default: _withCtx(() => [
                        _createTextVNode(_toDisplayString(item.sort_label || item.sort || "默认排序"), 1)
                      ]),
                      _: 2
                    }, 1024)
                  ]),
                  _createElementVNode("div", _hoisted_14, [
                    _createElementVNode("span", null, "发布：" + _toDisplayString(item.source_release_date || item.year || "未知"), 1),
                    _createElementVNode("span", null, "更新：" + _toDisplayString(item.source_update_date || "未知"), 1),
                    _createElementVNode("span", null, "订阅：" + _toDisplayString(item.time || "未知"), 1)
                  ])
                ])
              ]),
              _: 2
            }, 1024);
          }), 128))
        ]))
      ]);
    };
  }
});

const Page = /* @__PURE__ */ _export_sfc(_sfc_main, [["__scopeId", "data-v-ff6466b4"]]);

export { Page as default };
