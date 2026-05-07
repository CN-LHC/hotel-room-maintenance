export function todayLocal() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;
  return new Date(now - offset).toISOString().slice(0, 10);
}

export function money(value) {
  if (value === null || value === undefined || value === '') return '-';
  return `¥${Number(value).toFixed(0)}`;
}

export function nullableNumber(value) {
  return value === '' || value === undefined ? null : value;
}

export function roomTypeLabel(type) {
  return `${type.name} / ${type.bed_label || '未填写床型'} / ${type.default_window_type || '未知'}`;
}

export function statusTagType(status) {
  if (['today_checkin', 'stayover'].includes(status)) return 'primary';
  if (status === 'due_out') return 'warning';
  if (['out_of_service', 'dirty'].includes(status)) return 'danger';
  return 'success';
}
