<script setup lang="ts">
import { onMounted, ref } from 'vue'

const props = defineProps({
  api: {
    type: Object,
    default: () => ({}),
  },
})

const emit = defineEmits(['switch', 'close', 'action'])

const loading = ref(false)
const history = ref<any[]>([])
const stats = ref<any>({})
const total = ref(0)
const error = ref('')
const brokenImages = ref<Record<string, boolean>>({})

onMounted(() => {
  loadHistory()
})

async function loadHistory() {
  loading.value = true
  error.value = ''
  try {
    if (!props.api?.get) throw new Error('API 不可用')
    const result = await props.api.get('plugin/RankDataSubscribe/history')
    const data = result?.data || result || {}
    history.value = data.history || []
    stats.value = data.stats || {}
    total.value = data.total || history.value.length
  } catch (err: any) {
    error.value = err?.message || '加载失败'
  } finally {
    loading.value = false
  }
}

function posterUrl(item: any) {
  return item.poster || item.source_poster || item.tmdb_poster || ''
}

function posterKey(item: any) {
  return `${item.unique || item.tmdbid || item.title}-${item.time || ''}`
}

function tmdbLink(item: any) {
  if (!item.tmdbid) return ''
  const type = item.type === 'movie' ? 'movie' : 'tv'
  return `https://www.themoviedb.org/${type}/${item.tmdbid}`
}

function setBroken(item: any) {
  brokenImages.value[posterKey(item)] = true
}
</script>

<template>
  <div class="rank-page">
    <div class="toolbar">
      <div class="stats">
        <v-chip size="small" variant="tonal">历史 {{ total }}</v-chip>
        <v-chip size="small" variant="tonal">新增 {{ stats.added || 0 }}</v-chip>
        <v-chip size="small" variant="tonal">已存在 {{ (stats.library_exists || 0) + (stats.subscribe_exists || 0) }}</v-chip>
        <v-chip size="small" variant="tonal">识别失败 {{ stats.recognize_failed || 0 }}</v-chip>
      </div>
      <div class="actions">
        <v-btn icon="mdi-refresh" variant="text" :loading="loading" @click="loadHistory" />
        <v-btn variant="tonal" color="primary" @click="emit('switch')">配置</v-btn>
        <v-btn icon="mdi-close" variant="text" @click="emit('close')" />
      </div>
    </div>

    <v-alert v-if="error" class="mb-3" density="compact" variant="tonal" color="error">
      {{ error }}
    </v-alert>

    <div v-if="!loading && !history.length" class="empty">
      暂无订阅历史
    </div>

    <div v-else class="history-grid">
      <v-card v-for="item in history" :key="posterKey(item)" variant="outlined" class="history-card">
        <div class="poster">
          <v-img
            v-if="posterUrl(item) && !brokenImages[posterKey(item)]"
            :src="posterUrl(item)"
            cover
            @error="setBroken(item)"
          />
          <div v-else class="poster-fallback">无海报</div>
        </div>
        <div class="content">
          <div class="title-row">
            <a v-if="tmdbLink(item)" :href="tmdbLink(item)" target="_blank" rel="noreferrer">{{ item.title || '未命名' }}</a>
            <strong v-else>{{ item.title || '未命名' }}</strong>
          </div>
          <div class="chips">
            <v-chip size="x-small" variant="tonal" color="primary">{{ item.source_label || item.source || '未知来源' }}</v-chip>
            <v-chip size="x-small" variant="tonal" color="teal">{{ item.category_label || item.category || '未知分类' }}</v-chip>
            <v-chip size="x-small" variant="tonal" color="indigo">{{ item.sort_label || item.sort || '默认排序' }}</v-chip>
          </div>
          <div class="meta">
            <span>发布：{{ item.source_release_date || item.year || '未知' }}</span>
            <span>更新：{{ item.source_update_date || '未知' }}</span>
            <span>订阅：{{ item.time || '未知' }}</span>
          </div>
        </div>
      </v-card>
    </div>
  </div>
</template>

<style scoped>
.rank-page {
  padding: 4px;
}

.toolbar {
  align-items: center;
  display: flex;
  gap: 12px;
  justify-content: space-between;
  margin-bottom: 12px;
}

.stats,
.actions,
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.actions {
  align-items: center;
}

.empty {
  color: rgba(var(--v-theme-on-surface), 0.66);
  padding: 34px 0;
  text-align: center;
}

.history-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
}

.history-card {
  border-radius: 8px;
  display: grid;
  gap: 12px;
  grid-template-columns: 82px minmax(0, 1fr);
  min-height: 140px;
  padding: 12px;
}

.poster {
  aspect-ratio: 2 / 3;
  background: rgba(var(--v-theme-on-surface), 0.08);
  border-radius: 6px;
  overflow: hidden;
  width: 82px;
}

.poster-fallback {
  align-items: center;
  color: rgba(var(--v-theme-on-surface), 0.58);
  display: flex;
  font-size: 12px;
  height: 100%;
  justify-content: center;
}

.content {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.title-row {
  font-size: 15px;
  font-weight: 700;
  line-height: 1.35;
  min-height: 20px;
}

.title-row a {
  color: rgb(var(--v-theme-primary));
  text-decoration: none;
}

.meta {
  color: rgba(var(--v-theme-on-surface), 0.66);
  display: flex;
  flex-direction: column;
  font-size: 12px;
  gap: 4px;
  line-height: 1.35;
}

@media (max-width: 520px) {
  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .history-grid {
    grid-template-columns: 1fr;
  }
}
</style>
