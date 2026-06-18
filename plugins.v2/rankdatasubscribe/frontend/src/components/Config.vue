<script setup lang="ts">
import { computed, ref, watch } from 'vue'

const props = defineProps({
  initialConfig: {
    type: Object,
    default: () => ({}),
  },
  api: {
    type: Object,
    default: () => ({}),
  },
})

const emit = defineEmits(['save', 'close', 'switch'])

const defaultSource = {
  id: 'platform_douban_hot',
  name: '平台剧场 / 豆瓣热榜',
  url: 'https://raw.githubusercontent.com/MakkaPakka518/List/refs/heads/main/data/douban-hot.json',
  enabled: true,
  builtin: true,
  categories: [],
  field_map: {},
  last_status: '',
  last_checked: '',
}

const defaultRule = {
  id: 'platform-douban-tv-domestic-updated',
  name: '大陆剧集最近更新',
  enabled: true,
  source_id: 'platform_douban_hot',
  category: 'tv_domestic',
  media_type: 'tv',
  sort: 'updated',
  limit: 10,
  include_keywords: '',
  exclude_keywords: '',
  options: {},
}

const sortOptions = [
  { title: '默认原序', value: 'default' },
  { title: '最近更新', value: 'updated' },
  { title: '最近发布', value: 'recent' },
  { title: '热度最高', value: 'heat' },
  { title: '流行趋势', value: 'trending' },
  { title: '高分优先', value: 'rating' },
]

const mediaTypes = [
  { title: '剧集', value: 'tv' },
  { title: '电影', value: 'movie' },
  { title: '自动', value: 'auto' },
]

const config = ref<any>(normalizeConfig(props.initialConfig))
const busySource = ref('')
const busyPreview = ref('')
const message = ref('')
const preview = ref<any>({ open: false, rule: null, items: [], stats: {}, message: '' })

watch(
  () => props.initialConfig,
  (value) => {
    config.value = normalizeConfig(value)
  },
)

const sourceOptions = computed(() => {
  return config.value.sources.map((source: any) => ({
    title: source.name || source.id,
    value: source.id,
  }))
})

function normalizeConfig(value: any) {
  const next = { ...(value || {}) }
  next.enabled = Boolean(next.enabled)
  next.onlyonce = Boolean(next.onlyonce)
  next.clear = Boolean(next.clear)
  next.notify = next.notify !== false
  next.cron = next.cron || ''
  next.sources = Array.isArray(next.sources) && next.sources.length ? next.sources : [{ ...defaultSource }]
  next.rules = Array.isArray(next.rules) && next.rules.length ? next.rules : [{ ...defaultRule }]
  return next
}

function categoryOptions(rule: any) {
  const source = config.value.sources.find((item: any) => item.id === rule.source_id)
  const categories = Array.isArray(source?.categories) ? source.categories : []
  return categories.map((category: any) => ({
    title: `${category.name || category.key}${Number.isFinite(category.count) && category.count > 0 ? ` (${category.count})` : ''}`,
    value: category.key,
  }))
}

function addSource() {
  const index = config.value.sources.length + 1
  config.value.sources.push({
    id: `json_source_${Date.now()}`,
    name: `JSON 数据源 ${index}`,
    url: '',
    enabled: true,
    builtin: false,
    categories: [],
    field_map: {},
    last_status: '',
    last_checked: '',
  })
}

function removeSource(index: number) {
  const source = config.value.sources[index]
  config.value.sources.splice(index, 1)
  config.value.rules = config.value.rules.filter((rule: any) => rule.source_id !== source.id)
}

function addRule() {
  const sourceId = config.value.sources[0]?.id || defaultSource.id
  const categories = config.value.sources[0]?.categories || []
  config.value.rules.push({
    ...defaultRule,
    id: `rule-${Date.now()}`,
    name: `订阅规则 ${config.value.rules.length + 1}`,
    source_id: sourceId,
    category: categories[0]?.key || 'tv_domestic',
  })
}

function duplicateRule(rule: any) {
  config.value.rules.push({
    ...JSON.parse(JSON.stringify(rule)),
    id: `${rule.id || 'rule'}-copy-${Date.now()}`,
    name: `${rule.name || '订阅规则'} 副本`,
  })
}

function removeRule(index: number) {
  config.value.rules.splice(index, 1)
}

function restoreDefaults() {
  config.value.sources = [{ ...defaultSource }]
  config.value.rules = [{ ...defaultRule }]
  message.value = '已恢复默认数据源和规则'
}

async function discoverSource(source: any) {
  busySource.value = source.id
  message.value = ''
  try {
    const result = await postApi('plugin/RankDataSubscribe/discover', { source })
    if (result?.success) {
      source.categories = result.categories || []
      source.field_map = result.field_map || {}
      source.last_status = result.message || '连接成功'
      source.last_checked = result.checked_at || ''
      if (!source.categories.find((category: any) => category.key === selectedRuleForSource(source.id)?.category)) {
        const rule = selectedRuleForSource(source.id)
        if (rule && source.categories[0]?.key) rule.category = source.categories[0].key
      }
    }
    message.value = result?.message || '发现完成'
  } catch (error: any) {
    message.value = error?.message || '发现失败'
    source.last_status = message.value
  } finally {
    busySource.value = ''
  }
}

async function previewRule(rule: any) {
  busyPreview.value = rule.id
  try {
    const result = await postApi('plugin/RankDataSubscribe/preview', {
      rule,
      sources: config.value.sources,
    })
    preview.value = {
      open: true,
      rule,
      items: result?.items || [],
      stats: result?.stats || {},
      message: result?.message || '',
    }
  } catch (error: any) {
    preview.value = {
      open: true,
      rule,
      items: [],
      stats: {},
      message: error?.message || '预览失败',
    }
  } finally {
    busyPreview.value = ''
  }
}

function selectedRuleForSource(sourceId: string) {
  return config.value.rules.find((rule: any) => rule.source_id === sourceId)
}

async function postApi(path: string, data: any) {
  if (!props.api?.post) throw new Error('API 不可用')
  const result = await props.api.post(path, data)
  return result?.data || result
}

function saveConfig() {
  emit('save', config.value)
}
</script>

<template>
  <div class="rank-config">
    <v-row dense>
      <v-col cols="12" md="3">
        <v-switch v-model="config.enabled" color="primary" label="启用插件" hide-details />
      </v-col>
      <v-col cols="12" md="3">
        <v-switch v-model="config.onlyonce" color="primary" label="立即运行一次" hide-details />
      </v-col>
      <v-col cols="12" md="3">
        <v-switch v-model="config.clear" color="warning" label="清理历史" hide-details />
      </v-col>
      <v-col cols="12" md="3">
        <v-switch v-model="config.notify" color="primary" label="通知摘要" hide-details />
      </v-col>
      <v-col cols="12" md="5">
        <v-text-field v-model="config.cron" label="执行周期" placeholder="0 9 * * *" density="comfortable" hide-details />
      </v-col>
      <v-col cols="12" md="7" class="d-flex align-center justify-end ga-2 flex-wrap">
        <v-btn variant="tonal" color="primary" @click="restoreDefaults">恢复默认</v-btn>
        <v-btn variant="tonal" @click="emit('switch')">历史</v-btn>
        <v-btn color="primary" @click="saveConfig">保存</v-btn>
      </v-col>
    </v-row>

    <v-alert v-if="message" class="my-3" density="compact" variant="tonal" color="primary">
      {{ message }}
    </v-alert>

    <div class="section-title">数据源</div>
    <v-row dense>
      <v-col v-for="(source, index) in config.sources" :key="source.id" cols="12">
        <v-card variant="outlined" class="item-card">
          <v-card-text>
            <v-row dense>
              <v-col cols="12" md="3">
                <v-text-field v-model="source.name" label="名称" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="3">
                <v-text-field v-model="source.id" label="ID" density="comfortable" hide-details :disabled="source.builtin" />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="source.url" label="JSON URL" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="3">
                <v-switch v-model="source.enabled" color="primary" label="启用" hide-details />
              </v-col>
              <v-col cols="12" md="5" class="source-status">
                <span>{{ source.last_status || '未检查' }}</span>
                <span v-if="source.last_checked"> · {{ source.last_checked }}</span>
              </v-col>
              <v-col cols="12" md="4" class="d-flex align-center justify-end ga-2">
                <v-btn
                  variant="tonal"
                  color="primary"
                  :loading="busySource === source.id"
                  @click="discoverSource(source)"
                >
                  发现分类
                </v-btn>
                <v-btn v-if="!source.builtin" icon="mdi-delete-outline" variant="text" color="error" @click="removeSource(index)" />
              </v-col>
              <v-col v-if="source.categories?.length" cols="12">
                <div class="chip-row">
                  <v-chip v-for="category in source.categories" :key="category.key" size="small" variant="tonal">
                    {{ category.name || category.key }} · {{ category.count || 0 }}
                  </v-chip>
                </div>
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12">
        <v-btn prepend-icon="mdi-plus" variant="tonal" color="primary" @click="addSource">新增数据源</v-btn>
      </v-col>
    </v-row>

    <div class="section-title">订阅规则</div>
    <v-row dense>
      <v-col v-for="(rule, index) in config.rules" :key="rule.id" cols="12" md="6">
        <v-card variant="outlined" class="item-card h-100">
          <v-card-text>
            <v-row dense>
              <v-col cols="12" md="8">
                <v-text-field v-model="rule.name" label="规则名称" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="4">
                <v-switch v-model="rule.enabled" color="primary" label="启用" hide-details />
              </v-col>
              <v-col cols="12" md="6">
                <v-select v-model="rule.source_id" :items="sourceOptions" label="数据源" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="6">
                <v-select v-model="rule.category" :items="categoryOptions(rule)" label="分类" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="4">
                <v-select v-model="rule.media_type" :items="mediaTypes" label="类型" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="4">
                <v-select v-model="rule.sort" :items="sortOptions" label="排序" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="4">
                <v-text-field v-model.number="rule.limit" type="number" min="1" label="前 N 条" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="rule.include_keywords" label="包含关键词" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="rule.exclude_keywords" label="排除关键词" density="comfortable" hide-details />
              </v-col>
              <v-col cols="12" class="d-flex justify-end ga-2">
                <v-btn variant="tonal" color="primary" :loading="busyPreview === rule.id" @click="previewRule(rule)">预览</v-btn>
                <v-btn icon="mdi-content-copy" variant="text" @click="duplicateRule(rule)" />
                <v-btn icon="mdi-delete-outline" variant="text" color="error" @click="removeRule(index)" />
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" md="6">
        <v-card variant="outlined" class="add-card" @click="addRule">
          <v-icon icon="mdi-plus" size="28" />
          <span>新增规则</span>
        </v-card>
      </v-col>
    </v-row>

    <v-dialog v-model="preview.open" max-width="980">
      <v-card>
        <v-card-title class="d-flex align-center justify-space-between">
          <span>{{ preview.rule?.name || '预览' }}</span>
          <v-btn icon="mdi-close" variant="text" @click="preview.open = false" />
        </v-card-title>
        <v-card-text>
          <v-alert v-if="preview.message" class="mb-3" density="compact" variant="tonal" color="primary">
            {{ preview.message }}
          </v-alert>
          <div class="stats-row">
            <v-chip size="small" variant="tonal">拉取 {{ preview.stats?.fetched || 0 }}</v-chip>
            <v-chip size="small" variant="tonal">过滤 {{ preview.stats?.keyword_skipped || 0 }}</v-chip>
            <v-chip size="small" variant="tonal">预览 {{ preview.stats?.previewed || preview.items.length }}</v-chip>
          </div>
          <div class="preview-grid">
            <div v-for="item in preview.items" :key="`${item.tmdbid || item.title}-${item.release_date}`" class="preview-item">
              <div class="poster">
                <v-img v-if="item.poster" :src="item.poster" cover />
                <span v-else>无海报</span>
              </div>
              <div class="preview-meta">
                <strong>{{ item.title || '未命名' }}</strong>
                <span>{{ item.release_date || '未知日期' }}</span>
                <span>{{ item.update_date || '未更新' }}</span>
              </div>
            </div>
          </div>
        </v-card-text>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
.rank-config {
  padding: 4px;
}

.section-title {
  font-size: 15px;
  font-weight: 700;
  margin: 18px 0 10px;
}

.item-card {
  border-radius: 8px;
}

.source-status {
  align-items: center;
  color: rgba(var(--v-theme-on-surface), 0.68);
  display: flex;
  font-size: 13px;
  min-height: 40px;
}

.chip-row,
.stats-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.add-card {
  align-items: center;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  gap: 8px;
  justify-content: center;
  min-height: 172px;
}

.preview-grid {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  margin-top: 14px;
}

.preview-item {
  display: grid;
  gap: 10px;
  grid-template-columns: 56px minmax(0, 1fr);
}

.poster {
  align-items: center;
  aspect-ratio: 2 / 3;
  background: rgba(var(--v-theme-on-surface), 0.08);
  border-radius: 6px;
  color: rgba(var(--v-theme-on-surface), 0.58);
  display: flex;
  font-size: 12px;
  justify-content: center;
  overflow: hidden;
  width: 56px;
}

.preview-meta {
  display: flex;
  flex-direction: column;
  font-size: 12px;
  gap: 4px;
  min-width: 0;
}

.preview-meta strong {
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
