<template>
  <div class="shell">
    <header class="hero">
      <div>
        <p class="eyebrow">Hotel Room Operations</p>
        <h1>酒店房间信息维护大屏</h1>
        <p class="subtitle">按日期维护房态、入住、渠道、价格与备注；基础信息独立管理。</p>
      </div>
      <div class="theme-switcher" aria-label="主题切换">
        <el-switch
          v-model="isLightTheme"
          aria-label="切换浅色主题"
          inline-prompt
          active-text="浅"
          inactive-text="深"
          @change="toggleTheme"
        />
      </div>
    </header>

    <nav class="main-nav" aria-label="功能页面">
      <RouterLink to="/dashboard">每日房态</RouterLink>
      <RouterLink to="/rooms">房间基础信息</RouterLink>
      <RouterLink to="/types">房型价格</RouterLink>
      <RouterLink to="/channels">订单渠道</RouterLink>
    </nav>

    <RouterView />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue';

const THEME_KEY = 'hotel-room-theme';
const theme = ref('dark');
const isLightTheme = computed({
  get: () => theme.value === 'light',
  set: value => {
    theme.value = value ? 'light' : 'dark';
  },
});

function applyTheme(value) {
  document.documentElement.dataset.theme = value;
  localStorage.setItem(THEME_KEY, value);
}

function toggleTheme(value) {
  theme.value = value ? 'light' : 'dark';
  applyTheme(theme.value);
}

onMounted(() => {
  const savedTheme = localStorage.getItem(THEME_KEY);
  theme.value = savedTheme === 'light' ? 'light' : 'dark';
  applyTheme(theme.value);
});
</script>
