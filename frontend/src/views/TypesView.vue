<template>
  <main>
    <el-card class="module-card" shadow="never">
      <template #header>
        <div>
          <h2>新增房型</h2>
          <p>维护房型展示、床型说明、默认窗户和价格，新建房间时会自动引用这些信息。</p>
        </div>
      </template>
      <el-form class="type-form" :model="typeForm" label-position="top" @submit.prevent>
        <el-form-item label="房型名称"><el-input v-model.trim="typeForm.name" /></el-form-item>
        <el-form-item label="床型说明"><el-input v-model.trim="typeForm.bed_label" /></el-form-item>
        <el-form-item label="默认窗户">
          <el-select v-model="typeForm.default_window_type">
            <el-option v-for="item in meta.window_types" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="推荐/挂牌价"><el-input-number v-model="typeForm.list_price" :min="0" controls-position="right" /></el-form-item>
        <el-form-item label="渠道价"><el-input-number v-model="typeForm.channel_price" :min="0" controls-position="right" /></el-form-item>
        <el-form-item label="预计实收"><el-input-number v-model="typeForm.expected_price" :min="0" controls-position="right" /></el-form-item>
        <el-form-item label="钟点价"><el-input v-model.trim="typeForm.hourly_price" placeholder="如：80/3小时" /></el-form-item>
        <el-button type="primary" @click="createType">新增房型</el-button>
      </el-form>
    </el-card>

    <el-card class="module-card" shadow="never">
      <template #header>
        <div class="module-head">
          <h2>房型价格表</h2>
          <el-text type="info">停用后不再出现在新增房间下拉中，已存在房间仍保留原房型信息。</el-text>
        </div>
      </template>
      <el-table :data="roomTypes" row-key="id" class="data-table">
        <el-table-column label="房型" min-width="150">
          <template #default="{ row }"><el-input v-model.trim="row.name" /></template>
        </el-table-column>
        <el-table-column label="床型说明" min-width="130">
          <template #default="{ row }"><el-input v-model.trim="row.bed_label" /></template>
        </el-table-column>
        <el-table-column label="默认窗户" min-width="120">
          <template #default="{ row }">
            <el-select v-model="row.default_window_type">
              <el-option v-for="item in meta.window_types" :key="item" :label="item" :value="item" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="挂牌价" min-width="120">
          <template #default="{ row }"><el-input-number v-model="row.list_price" :min="0" controls-position="right" /></template>
        </el-table-column>
        <el-table-column label="渠道价" min-width="120">
          <template #default="{ row }"><el-input-number v-model="row.channel_price" :min="0" controls-position="right" /></template>
        </el-table-column>
        <el-table-column label="预计实收" min-width="120">
          <template #default="{ row }"><el-input-number v-model="row.expected_price" :min="0" controls-position="right" /></template>
        </el-table-column>
        <el-table-column label="钟点价" min-width="140">
          <template #default="{ row }"><el-input v-model.trim="row.hourly_price" /></template>
        </el-table-column>
        <el-table-column label="状态" width="100">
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
              <el-button type="primary" round @click="saveType(row)">保存</el-button>
              <el-button round @click="toggleType(row)">{{ row.active ? '停用' : '启用' }}</el-button>
              <el-button round type="danger" @click="deleteType(row)">删除</el-button>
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
import { nullableNumber } from '../utils';
import { useViewport } from '../composables/useViewport';

const meta = reactive({ window_types: [] });
const roomTypes = ref([]);
const typeForm = reactive({
  name: '',
  bed_label: '',
  default_window_type: '',
  list_price: null,
  channel_price: null,
  expected_price: null,
  hourly_price: '',
});
const { fixedActionColumn } = useViewport();

function normalizeType(type) {
  return { ...type, active: Boolean(type.active) };
}

function typePayload(type, active = type.active) {
  return {
    ...type,
    active: active ? 1 : 0,
    list_price: nullableNumber(type.list_price),
    channel_price: nullableNumber(type.channel_price),
    expected_price: nullableNumber(type.expected_price),
  };
}

async function loadMeta() {
  const payload = await http.get('/meta');
  Object.assign(meta, payload);
  if (!typeForm.default_window_type) {
    typeForm.default_window_type = meta.window_types[0] || '未知';
  }
}

async function loadRoomTypes() {
  const payload = await http.get('/room-types');
  roomTypes.value = payload.room_types.map(normalizeType);
}

async function createType() {
  if (!typeForm.name) {
    ElMessage.warning('请填写房型名称');
    return;
  }
  await http.post('/room-types', {
    ...typeForm,
    list_price: nullableNumber(typeForm.list_price),
    channel_price: nullableNumber(typeForm.channel_price),
    expected_price: nullableNumber(typeForm.expected_price),
  });
  Object.assign(typeForm, {
    name: '',
    bed_label: '',
    default_window_type: meta.window_types[0] || '未知',
    list_price: null,
    channel_price: null,
    expected_price: null,
    hourly_price: '',
  });
  await Promise.all([loadMeta(), loadRoomTypes()]);
  ElMessage.success('已新增房型');
}

async function saveType(type) {
  await http.put(`/room-types/${type.id}`, typePayload(type));
  await Promise.all([loadMeta(), loadRoomTypes()]);
  ElMessage.success('房型价格已保存');
}

async function toggleType(type) {
  const nextActive = !type.active;
  await http.put(`/room-types/${type.id}`, typePayload(type, nextActive));
  await Promise.all([loadMeta(), loadRoomTypes()]);
  ElMessage.success(nextActive ? '房型已启用' : '房型已停用');
}

async function deleteType(type) {
  try {
    await ElMessageBox.confirm('确认删除这个房型？已有房间使用的房型不能删除，请使用停用保留历史。', '删除房型', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    });
  } catch {
    return;
  }
  await http.delete(`/room-types/${type.id}`);
  await Promise.all([loadMeta(), loadRoomTypes()]);
  ElMessage.success('房型已删除');
}

onMounted(async () => {
  await Promise.all([loadMeta(), loadRoomTypes()]);
});
</script>
