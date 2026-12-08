<script setup>
import { watch } from 'vue'
import { useRoute } from 'vue-router'
import { usePostStore } from '../../stores/post'
import PostDetail from '../../components/common/PostDetail.vue'
import { site } from '../../config/site'

const route = useRoute()
const postStore = usePostStore()

watch(
  () => route.params.slug,
  async (slug) => {
    if (!slug) return
    await postStore.fetchPost(slug)
    if (postStore.currentPost?.title) {
      document.title = `${postStore.currentPost.title} · Articles · ${site.name}`
    }
  },
  { immediate: true },
)
</script>

<template>
  <PostDetail
    v-if="postStore.currentPost"
    :post="postStore.currentPost"
    section-label="Articles"
    section-class="ctf"
    section-path="/ctf"
  />
  <div v-else-if="postStore.postError" class="detail-state">
    <p>这篇文章没找到，可能已删除或更换了地址。</p>
    <router-link to="/ctf" class="back-link">返回 Articles</router-link>
  </div>
  <div v-else class="detail-state">加载中...</div>
</template>

<style scoped>
.detail-state {
  min-height: 60vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 120px 24px;
  color: var(--color-ink-muted);
  text-align: center;
}

.back-link {
  padding: 8px 18px;
  border-radius: 8px;
  border: 1px solid rgba(34, 211, 238, 0.32);
  color: var(--color-ctf);
  font-size: 14px;
}
</style>
