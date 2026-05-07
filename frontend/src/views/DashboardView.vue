<template>
  <main>
    <el-card class="toolbar-card dashboard-date-card" shadow="never">
      <el-date-picker
        v-model="businessDate"
        type="date"
        value-format="YYYY-MM-DD"
        placeholder="选择维护日期"
        @change="loadDashboard"
      />
      <el-button @click="useToday">今天</el-button>
    </el-card>

    <section class="summary-grid">
      <el-card
        v-for="card in summaryCards"
        :key="card.label"
        class="stat-card"
        :class="{
          'stat-card-success': card.tone === 'success',
          'stat-card-danger': card.tone === 'danger',
        }"
        shadow="never"
      >
        <span>{{ card.label }}</span>
        <strong>{{ card.value }}</strong>
      </el-card>
    </section>

    <el-card class="toolbar-card" shadow="never">
      <el-input v-model="filters.keyword" clearable placeholder="搜索房号、房型、客人、备注" />
      <el-select
        v-model="filters.roomTypes"
        clearable
        collapse-tags
        collapse-tags-tooltip
        filterable
        multiple
        placeholder="全部房型"
      >
        <el-option v-for="item in meta.room_types" :key="item.id" :label="item.name" :value="item.name" />
      </el-select>
      <el-select
        v-model="filters.statuses"
        clearable
        collapse-tags
        collapse-tags-tooltip
        multiple
        placeholder="全部状态"
      >
        <el-option v-for="item in meta.statuses" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
      <el-select
        v-model="filters.channels"
        clearable
        collapse-tags
        collapse-tags-tooltip
        filterable
        multiple
        placeholder="全部渠道"
      >
        <el-option v-for="item in channels" :key="item.id" :label="item.name" :value="String(item.id)" />
      </el-select>
    </el-card>

    <section class="room-grid">
      <el-card
        v-for="room in filteredRooms"
        :key="room.id"
        class="room-card"
        :class="`status-${room.status}`"
        shadow="hover"
        @click="openDailyDrawer(room)"
      >
        <div class="room-top">
          <div class="room-no">{{ room.room_no }}</div>
          <el-tag :type="statusTagType(room.status)" :class="dailyStatusClass(room.status)" round>
            {{ statusLabels[room.status] || room.status }}
          </el-tag>
        </div>
        <p class="room-type">{{ room.room_type }} / {{ room.bed_size || '-' }} / {{ room.window_type || '未知' }}</p>
        <div class="facts">
          <div class="fact"><small>推荐价</small><strong>{{ money(room.expected_price || room.channel_price || room.list_price) }}</strong></div>
          <div class="fact"><small>渠道</small><strong>{{ room.channel || '未登记' }}</strong></div>
          <div class="fact"><small>客人</small><strong>{{ room.guest_name || '-' }}</strong></div>
          <div class="fact"><small>实收</small><strong>{{ money(room.actual_price) }}</strong></div>
        </div>
        <p v-if="room.maintenance_note || room.day_count" class="note">
          {{ room.day_count }} {{ room.maintenance_note }}
        </p>
      </el-card>
    </section>
  </main>

  <el-drawer v-model="dailyDrawerOpen" :title="drawerTitle" :size="drawerSize">
    <p class="drawer-meta">{{ drawerMeta }}</p>
    <el-form :model="dailyForm" label-position="top">
      <el-form-item label="当天状态">
        <el-select v-model="dailyForm.status" @change="syncOccupiedByStatus">
          <el-option v-for="item in meta.statuses" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-checkbox v-model="dailyForm.occupied">当前入住</el-checkbox>
      </el-form-item>
      <el-form-item label="订单渠道">
        <el-select v-model="dailyForm.channel_id" clearable placeholder="不登记渠道">
          <el-option v-for="item in channels" :key="item.id" :label="item.name" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="客人姓名"><el-input v-model.trim="dailyForm.guest_name" /></el-form-item>
      <el-form-item label="开票价"><el-input-number v-model="dailyForm.invoice_price" :min="0" controls-position="right" /></el-form-item>
      <el-form-item label="实收"><el-input-number v-model="dailyForm.actual_price" :min="0" controls-position="right" /></el-form-item>
      <el-form-item label="天数/续住"><el-input v-model.trim="dailyForm.day_count" placeholder="如：3天、未登记" /></el-form-item>
      <el-form-item label="订单房型">
        <el-select v-model="dailyForm.source_room_type" clearable filterable placeholder="请选择订单房型">
          <el-option v-for="item in meta.room_types" :key="item.id" :label="item.name" :value="item.name" />
        </el-select>
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="dailyForm.maintenance_note" type="textarea" :rows="4" placeholder="行李、维修、未登记等" />
      </el-form-item>
      <el-button type="primary" size="large" @click="saveDaily">保存当天记录</el-button>
    </el-form>
  </el-drawer>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue';
import { ElMessage } from 'element-plus';
import { http } from '../api';
import { money, nullableNumber, statusTagType, todayLocal } from '../utils';
import { useViewport } from '../composables/useViewport';

const meta = reactive({ today: '', statuses: [], room_types: [] });
const dashboard = reactive({ summary: {}, rooms: [] });
const channels = ref([]);
const businessDate = ref(todayLocal());
const filters = reactive({ keyword: '', roomTypes: [], statuses: [], channels: [] });
const dailyDrawerOpen = ref(false);
const selectedRoom = ref(null);
const { drawerSize } = useViewport();

const dailyForm = reactive({
  room_id: null,
  status: 'clean',
  occupied: false,
  channel_id: null,
  guest_name: '',
  invoice_price: null,
  actual_price: null,
  day_count: '',
  source_room_type: '',
  maintenance_note: '',
});

const statusLabels = computed(() => Object.fromEntries(meta.statuses.map(item => [item.value, item.label])));
const summaryCards = computed(() => {
  const summary = dashboard.summary || {};
  return [
    ['总房间', summary.total ?? 0],
    ['当前入住', summary.occupied ?? 0, 'success'],
    ['干净房', summary.clean ?? 0],
    ['脏房', summary.dirty ?? 0, 'danger'],
    ['待退房', summary.due_out ?? 0],
  ].map(([label, value, tone]) => ({ label, value, tone }));
});
const filteredRooms = computed(() => {
  const keyword = filters.keyword.trim().toLowerCase();
  return dashboard.rooms.filter(room => {
    const haystack = [
      room.room_no,
      room.room_type,
      room.guest_name,
      room.maintenance_note,
      room.channel,
      room.source_room_type,
    ]
      .join(' ')
      .toLowerCase();
    return (
      (!keyword || haystack.includes(keyword)) &&
      (!filters.roomTypes.length || filters.roomTypes.includes(room.room_type)) &&
      (!filters.statuses.length || filters.statuses.includes(room.status)) &&
      (!filters.channels.length || filters.channels.includes(String(room.channel_id)))
    );
  });
});
const drawerTitle = computed(() =>
  selectedRoom.value ? `${selectedRoom.value.room_no} / ${selectedRoom.value.room_type}` : '维护房间',
);
const drawerMeta = computed(() => {
  if (!selectedRoom.value) return '';
  const room = selectedRoom.value;
  return `${room.window_type || '未知'} / 推荐价 ${money(room.expected_price || room.channel_price || room.list_price)}`;
});

async function loadMeta() {
  const payload = await http.get('/meta');
  Object.assign(meta, payload);
}

async function loadChannels() {
  const payload = await http.get('/channels');
  channels.value = payload.channels
    .map(channel => ({ ...channel, active: Boolean(channel.active) }))
    .filter(channel => channel.active);
}

async function loadDashboard() {
  const payload = await http.get('/dashboard', { params: { date: businessDate.value } });
  dashboard.summary = payload.summary;
  dashboard.rooms = payload.rooms;
}

function useToday() {
  businessDate.value = meta.today || todayLocal();
  loadDashboard();
}

function openDailyDrawer(room) {
  selectedRoom.value = room;
  Object.assign(dailyForm, {
    room_id: room.id,
    status: room.status || 'clean',
    occupied: Boolean(room.occupied),
    channel_id: room.channel_id || null,
    guest_name: room.guest_name || '',
    invoice_price: room.invoice_price ?? null,
    actual_price: room.actual_price ?? null,
    day_count: room.day_count || '',
    source_room_type: room.source_room_type || room.room_type || '',
    maintenance_note: room.maintenance_note || '',
  });
  dailyDrawerOpen.value = true;
}

function syncOccupiedByStatus() {
  const selected = meta.statuses.find(item => item.value === dailyForm.status);
  if (selected) dailyForm.occupied = Boolean(selected.occupied);
}

function dailyStatusClass(status) {
  if (['today_checkin', 'stayover'].includes(status)) return 'daily-status-occupied';
  if (status === 'dirty') return 'daily-status-dirty';
  if (status === 'due_out') return 'daily-status-due-out';
  if (status === 'out_of_service') return 'daily-status-offline';
  return '';
}

async function saveDaily() {
  await http.post('/daily-records', {
    business_date: businessDate.value,
    ...dailyForm,
    invoice_price: nullableNumber(dailyForm.invoice_price),
    actual_price: nullableNumber(dailyForm.actual_price),
    channel_id: dailyForm.channel_id || null,
  });
  dailyDrawerOpen.value = false;
  await loadDashboard();
  ElMessage.success('已保存当天房态');
}

onMounted(async () => {
  await Promise.all([loadMeta(), loadChannels()]);
  businessDate.value = meta.today || businessDate.value;
  await loadDashboard();
});
</script>
