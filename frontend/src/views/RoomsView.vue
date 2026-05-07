<template>
  <main>
    <el-card class="module-card" shadow="never">
      <template #header>
        <div>
          <h2>新增房间</h2>
          <p>新增时只选择房型，床型说明和默认窗户会跟随房型自动带出。</p>
        </div>
      </template>
      <el-form class="create-room-form" :model="roomForm" label-position="top" @submit.prevent>
        <el-form-item label="房号">
          <el-input v-model.trim="roomForm.room_no" placeholder="如：D301" />
        </el-form-item>
        <el-form-item label="房型">
          <el-select v-model="roomForm.room_type_id" filterable placeholder="请选择房型">
            <el-option
              v-for="type in activeRoomTypes"
              :key="type.id"
              :label="roomTypeLabel(type)"
              :value="type.id"
            />
          </el-select>
        </el-form-item>
        <div class="type-preview">
          <el-descriptions v-if="selectedRoomType" :column="previewColumns" border size="small">
            <el-descriptions-item label="房型">{{ selectedRoomType.name }}</el-descriptions-item>
            <el-descriptions-item label="床型说明">
              {{ selectedRoomType.bed_label || '未填写' }}
            </el-descriptions-item>
            <el-descriptions-item label="默认窗户">
              {{ selectedRoomType.default_window_type || '未知' }}
            </el-descriptions-item>
          </el-descriptions>
          <el-text v-else type="info">选择房型后，会在这里展示床型说明和默认窗户。</el-text>
        </div>
        <el-button type="primary" @click="createRoom">新增房间</el-button>
      </el-form>
    </el-card>

    <el-card class="module-card" shadow="never">
      <template #header>
        <div class="module-head">
          <h2>房间列表</h2>
          <el-text type="info">拖动排序会自动保存；床型和窗户跟随房型，不在房间列表中单独修改。</el-text>
        </div>
      </template>
      <div class="table-wrap">
        <table class="rooms-draggable-table">
          <thead>
            <tr>
              <th>排序</th>
              <th>房号</th>
              <th>房型</th>
              <th>床型</th>
              <th>窗户</th>
              <th>楼层</th>
              <th>备注</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <draggable
            v-model="rooms"
            item-key="id"
            tag="tbody"
            handle=".drag-handle"
            ghost-class="drag-ghost"
            chosen-class="drag-chosen"
            :animation="180"
            @start="rememberRoomOrder"
            @end="saveRoomOrder"
          >
            <template #item="{ element: room }">
              <tr>
                <td>
                  <el-button link type="primary" class="drag-handle" aria-label="拖动排序">
                    <el-icon><Rank /></el-icon>
                  </el-button>
                </td>
                <td><el-input v-model.trim="room.room_no" /></td>
                <td>
                  <el-select
                    v-model="room.room_type_id"
                    filterable
                    @change="applyRoomTypeToRoom(room)"
                  >
                    <el-option
                      v-for="type in selectableRoomTypes(room)"
                      :key="type.id"
                      :label="type.active ? type.name : `${type.name}（已停用）`"
                      :value="type.id"
                      :disabled="!type.active && type.id !== room.room_type_id"
                    />
                  </el-select>
                </td>
                <td>
                  <el-tag effect="plain">{{ room.bed_size || '-' }}</el-tag>
                </td>
                <td>
                  <el-tag effect="plain" type="success">{{ room.window_type || '未知' }}</el-tag>
                </td>
                <td><el-input v-model.trim="room.floor" /></td>
                <td><el-input v-model.trim="room.notes" /></td>
                <td>
                  <el-tag
                    effect="plain"
                    :type="room.active ? 'success' : 'danger'"
                    :class="room.active ? 'status-tag-active' : 'status-tag-inactive'"
                  >
                    {{ room.active ? '启用' : '停用' }}
                  </el-tag>
                </td>
                <td>
                  <el-space>
                    <el-button type="primary" round @click="saveRoom(room)">保存</el-button>
                    <el-button round @click="toggleRoom(room)">{{ room.active ? '停用' : '启用' }}</el-button>
                    <el-button round type="danger" @click="deleteRoom(room)">删除</el-button>
                  </el-space>
                </td>
              </tr>
            </template>
          </draggable>
        </table>
      </div>
    </el-card>
  </main>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Rank } from '@element-plus/icons-vue';
import draggable from 'vuedraggable';
import { http } from '../api';
import { roomTypeLabel } from '../utils';
import { useViewport } from '../composables/useViewport';

const rooms = ref([]);
const roomTypes = ref([]);
const roomForm = reactive({ room_no: '', room_type_id: '' });
const roomDragOriginalIds = ref([]);
const { previewColumns } = useViewport();

const activeRoomTypes = computed(() => roomTypes.value.filter(type => type.active));
const selectedRoomType = computed(() =>
  activeRoomTypes.value.find(type => type.id === roomForm.room_type_id),
);

function normalizeRoom(room) {
  return { ...room, active: Boolean(room.active) };
}

function normalizeType(type) {
  return { ...type, active: Boolean(type.active) };
}

function selectableRoomTypes(room) {
  const currentType = roomTypes.value.find(type => type.id === room.room_type_id);
  const options = [...activeRoomTypes.value];
  if (currentType && !options.some(type => type.id === currentType.id)) {
    options.push(currentType);
  }
  return options;
}

function roomPayload(room, active = room.active) {
  return {
    room_no: room.room_no,
    room_type_id: room.room_type_id,
    floor: room.floor,
    notes: room.notes,
    active: active ? 1 : 0,
  };
}

async function loadRoomsAndTypes() {
  const [roomsPayload, typesPayload] = await Promise.all([
    http.get('/rooms'),
    http.get('/room-types'),
  ]);
  rooms.value = roomsPayload.rooms.map(normalizeRoom);
  roomTypes.value = typesPayload.room_types.map(normalizeType);
}

async function createRoom() {
  if (!roomForm.room_no || !roomForm.room_type_id) {
    ElMessage.warning('请填写房号并选择房型');
    return;
  }
  await http.post('/rooms', roomForm);
  roomForm.room_no = '';
  roomForm.room_type_id = '';
  await loadRoomsAndTypes();
  ElMessage.success('已新增房间');
}

function applyRoomTypeToRoom(room) {
  const type = roomTypes.value.find(item => item.id === room.room_type_id);
  if (!type) return;
  room.bed_size = type.bed_label || '';
  room.window_type = type.default_window_type || '未知';
}

async function saveRoom(room) {
  await http.put(`/rooms/${room.id}`, roomPayload(room));
  await loadRoomsAndTypes();
  ElMessage.success('房间基础信息已保存');
}

async function toggleRoom(room) {
  const nextActive = !room.active;
  await http.put(`/rooms/${room.id}`, roomPayload(room, nextActive));
  await loadRoomsAndTypes();
  ElMessage.success(nextActive ? '房间已启用' : '房间已停用');
}

async function deleteRoom(room) {
  try {
    await ElMessageBox.confirm('确认删除这个房间？已有历史每日记录的房间不能删除，请使用停用保留历史。', '删除房间', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    });
  } catch {
    return;
  }
  await http.delete(`/rooms/${room.id}`);
  await loadRoomsAndTypes();
  ElMessage.success('房间已删除');
}

function roomIds() {
  return rooms.value.map(room => room.id);
}

function rememberRoomOrder() {
  roomDragOriginalIds.value = roomIds();
}

async function saveRoomOrder() {
  const orderedIds = roomIds();
  if (orderedIds.join(',') === roomDragOriginalIds.value.join(',')) {
    roomDragOriginalIds.value = [];
    return;
  }

  try {
    await http.put('/rooms/reorder', { room_ids: orderedIds });
    ElMessage.success('房间顺序已保存');
  } catch (error) {
    restoreRoomOrder();
    ElMessage.error(error.message);
  } finally {
    roomDragOriginalIds.value = [];
  }
}

function restoreRoomOrder() {
  const roomMap = new Map(rooms.value.map(room => [room.id, room]));
  rooms.value = roomDragOriginalIds.value.map(id => roomMap.get(id)).filter(Boolean);
}

onMounted(loadRoomsAndTypes);
</script>
