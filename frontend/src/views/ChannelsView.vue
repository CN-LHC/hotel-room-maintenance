<template>
  <main>
    <el-card class="module-card" shadow="never">
      <template #header>
        <div>
          <h2>新增订单渠道</h2>
          <p>维护可在每日房态中选择的订单来源，例如美团、携程、前台等。</p>
        </div>
      </template>
      <el-form class="channel-form" :model="channelForm" label-position="top" @submit.prevent>
        <el-form-item label="渠道名称">
          <el-input v-model.trim="channelForm.name" placeholder="如：抖音 / 电话 / 前台" @keyup.enter="createChannel" />
        </el-form-item>
        <el-button type="primary" @click="createChannel">新增渠道</el-button>
      </el-form>
    </el-card>

    <el-card class="module-card" shadow="never">
      <template #header>
        <div class="module-head">
          <h2>渠道列表</h2>
          <el-text type="info">停用后不再出现在每日房态的渠道下拉中，历史记录仍会保留。</el-text>
        </div>
      </template>
      <el-table :data="channels" row-key="id" class="data-table">
        <el-table-column label="渠道名称" min-width="220">
          <template #default="{ row }">
            <el-input v-model.trim="row.name" />
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag
              effect="plain"
              :type="row.active ? 'success' : 'danger'"
              :class="row.active ? 'status-tag-active' : 'status-tag-inactive'"
            >
              {{ row.active ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="260" :fixed="fixedActionColumn">
          <template #default="{ row }">
            <el-space>
              <el-button type="primary" round @click="saveChannel(row)">保存</el-button>
              <el-button round @click="toggleChannel(row)">
                {{ row.active ? '停用' : '启用' }}
              </el-button>
              <el-button round type="danger" @click="deleteChannel(row)">删除</el-button>
            </el-space>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </main>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { http } from '../api';
import { useViewport } from '../composables/useViewport';

const channels = ref([]);
const channelForm = reactive({ name: '' });
const { fixedActionColumn } = useViewport();

function normalizeChannel(channel) {
  return { ...channel, active: Boolean(channel.active) };
}

async function loadChannels() {
  const payload = await http.get('/channels');
  channels.value = payload.channels.map(normalizeChannel);
}

async function createChannel() {
  if (!channelForm.name) {
    ElMessage.warning('请填写渠道名称');
    return;
  }
  await http.post('/channels', channelForm);
  channelForm.name = '';
  await loadChannels();
  ElMessage.success('已新增渠道');
}

async function saveChannel(channel) {
  await http.put(`/channels/${channel.id}`, { name: channel.name, active: channel.active ? 1 : 0 });
  await loadChannels();
  ElMessage.success('渠道已保存');
}

async function toggleChannel(channel) {
  const nextActive = channel.active ? 0 : 1;
  await http.put(`/channels/${channel.id}`, { name: channel.name, active: nextActive });
  await loadChannels();
  ElMessage.success(nextActive ? '渠道已启用' : '渠道已停用');
}

async function deleteChannel(channel) {
  try {
    await ElMessageBox.confirm(
      '确认删除这个订单渠道？已有历史记录的渠道不能删除，请使用停用保留历史。',
      '删除渠道',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      },
    );
  } catch {
    return;
  }
  await http.delete(`/channels/${channel.id}`);
  await loadChannels();
  ElMessage.success('渠道已删除');
}

onMounted(loadChannels);
</script>
