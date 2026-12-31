<template>
  <div class="page">
    <div class="page-head">
      <div class="panel-h" style="margin: 0">请假记录</div>
      <el-button type="primary" round @click="dialog = true">我要请假</el-button>
    </div>

    <div class="leave-filter">
      <el-select v-model="filterStatus" placeholder="全部状态" style="width: 160px" @change="load">
        <el-option label="全部状态" value="" />
        <el-option label="待审批" value="pending" />
        <el-option label="已通过" value="approved" />
        <el-option label="已驳回" value="rejected" />
        <el-option label="已取消" value="cancelled" />
      </el-select>
      <span class="filter-count">共 {{ total }} 条</span>
    </div>

    <div v-if="list.length" class="ann-grid">
      <article
        v-for="l in list"
        :key="l.id"
        class="ann-card cut"
        :class="{ mine: isOwn(l) }"
        @click="openDetail(l)"
      >
        <div class="ann-top">
          <span class="tag">{{ l.type }}</span>
          <span class="st" :class="l.status">{{ statusLabel(l.status) }}</span>
        </div>

        <div class="leave-time">
          <span class="lh">起</span>{{ fmt(l.start_time) }}
          <span class="sep">→</span>
          <span class="lh">止</span>{{ fmt(l.end_time) }}
        </div>

        <div class="leave-reason">{{ l.reason || '（无事由说明）' }}</div>

        <div v-if="canApprove && l.applicant_name" class="leave-applicant">
          申请人：{{ l.applicant_name }}（{{ roleText(l.applicant_role) }}）
        </div>

        <div
          v-if="(l.status === 'approved' || l.status === 'rejected') && l.approve_comment"
          class="leave-comment"
        >
          {{ l.status === 'approved' ? '审批意见' : '驳回原因' }}：{{ l.approve_comment }}
        </div>

        <div class="ann-foot">
          <span>#{{ l.id }}</span>
          <span v-if="!canApprove">{{ isOwn(l) ? '我的申请' : '' }}</span>
          <span>提交于 {{ fmt(l.created_at) }}</span>
        </div>

        <!-- 快捷操作：点击卡片展开详情，这里保留审批/取消入口 -->
        <div class="leave-ops" @click.stop>
          <template v-if="canApprove && l.status === 'pending'">
            <el-button size="small" type="success" plain @click="approve(l)">通过</el-button>
            <el-button size="small" type="danger" plain @click="reject(l)">驳回</el-button>
          </template>
          <el-button
            v-if="isOwn(l) && l.status === 'pending'"
            size="small"
            plain
            @click="cancel(l)"
          >取消</el-button>
        </div>
      </article>
    </div>
    <div v-else class="empty">暂无请假记录，点右上角「我要请假」发起一条。</div>

    <!-- 发起请假 -->
    <el-dialog v-model="dialog" title="我要请假" width="520px">
      <el-form label-width="76px">
        <el-form-item label="请假类型">
          <el-select v-model="form.type" style="width: 100%">
            <el-option label="事假" value="事假" />
            <el-option label="病假" value="病假" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间">
          <el-date-picker
            v-model="form.start_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择开始时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-date-picker
            v-model="form.end_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择结束时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="请假事由">
          <el-input v-model="form.reason" type="textarea" :rows="3" placeholder="简要说明请假原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="posting" @click="submit">提交申请</el-button>
      </template>
    </el-dialog>

    <!-- 展开详情 + 发布人编辑/删除 -->
    <el-dialog
      v-model="detailVisible"
      :title="'请假详情 #' + (detail?.id || '')"
      width="560px"
      class="leave-detail-dialog"
    >
      <div v-if="detail" class="leave-detail">
        <div class="ann-top">
          <span class="tag">{{ detail.type }}</span>
          <span class="st" :class="detail.status">{{ statusLabel(detail.status) }}</span>
        </div>
        <div class="leave-meta">
          <span>申请人：{{ detail.applicant_name || '—' }}</span>
          <span>提交时间：{{ fmt(detail.created_at) }}</span>
          <span>编号：#{{ detail.id }}</span>
        </div>
        <div class="leave-time-detail">
          <span class="lh">起</span>{{ fmt(detail.start_time) }}
          <span class="sep">→</span>
          <span class="lh">止</span>{{ fmt(detail.end_time) }}
        </div>
        <div class="leave-reason-detail">
          {{ detail.reason || '（无事由说明）' }}
        </div>
        <div
          v-if="(detail.status === 'approved' || detail.status === 'rejected') && detail.approve_comment"
          class="leave-comment"
        >
          {{ detail.status === 'approved' ? '审批意见' : '驳回原因' }}：{{ detail.approve_comment }}
        </div>
      </div>
      <template #footer>
        <el-button
          v-if="canEditLeave(detail)"
          type="primary"
          plain
          @click="openEdit(detail)"
        >编辑</el-button>
        <el-button
          v-if="canDeleteLeave(detail)"
          type="danger"
          plain
          @click="onDelete(detail)"
        >删除</el-button>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 编辑请假 -->
    <el-dialog v-model="editDialog" title="编辑请假" width="520px">
      <el-form label-width="76px">
        <el-form-item label="请假类型">
          <el-select v-model="editForm.type" style="width: 100%">
            <el-option label="事假" value="事假" />
            <el-option label="病假" value="病假" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间">
          <el-date-picker
            v-model="editForm.start_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择开始时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-date-picker
            v-model="editForm.end_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择结束时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="请假事由">
          <el-input v-model="editForm.reason" type="textarea" :rows="3" placeholder="简要说明请假原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/utils/request'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

// 班主任 / 班长 拥有审批权限（与后端 has_permission('leave:approve') 一致）
const canApprove = computed(() => auth.isTeacher || auth.user?.role_in_class === 'monitor')

const list = ref([])
const total = ref(0)
const filterStatus = ref('')

const dialog = ref(false)
const posting = ref(false)
const form = ref({ type: '事假', start_time: '', end_time: '', reason: '' })

const detail = ref(null)
const detailVisible = ref(false)

const editDialog = ref(false)
const saving = ref(false)
const editForm = ref({ id: null, type: '事假', start_time: '', end_time: '', reason: '' })

function isOwn(l) {
  return auth.user && l.applicant_id === auth.user.id
}

// 发布人可编辑：本人且请假为待审批/已取消；班主任可编辑任意
function canEditLeave(l) {
  if (!l || !auth.user) return false
  if (auth.isTeacher) return true
  return isOwn(l) && (l.status === 'pending' || l.status === 'cancelled')
}

// 发布人可删除：本人且请假非已通过（已通过仅班主任可删）；班主任可删除任意
function canDeleteLeave(l) {
  if (!l || !auth.user) return false
  if (auth.isTeacher) return true
  return isOwn(l) && l.status !== 'approved'
}

function statusLabel(s) {
  return { pending: '待审批', approved: '已通过', rejected: '已驳回', cancelled: '已取消' }[s] || s
}

function roleText(role) {
  const map = {
    monitor: '班长', league_secretary: '团支书',
    study_committee: '学习委员', life_committee: '生活委员', member: '成员',
  }
  return map[role] || '成员'
}

async function load() {
  const params = new URLSearchParams({ page: '1', page_size: '100' })
  if (filterStatus.value) params.set('status', filterStatus.value)
  const res = await api.get(`/leaves?${params.toString()}`)
  if (res.code === 0) {
    list.value = res.data.items
    total.value = res.data.total
  }
}

function openDetail(l) {
  detail.value = l
  detailVisible.value = true
}

function openEdit(l) {
  editForm.value = {
    id: l.id,
    type: l.type,
    start_time: fmt(l.start_time),
    end_time: fmt(l.end_time),
    reason: l.reason || '',
  }
  editDialog.value = true
}

async function saveEdit() {
  if (!editForm.value.start_time || !editForm.value.end_time) {
    ElMessage.warning('请选择起止时间')
    return
  }
  if (editForm.value.end_time < editForm.value.start_time) {
    ElMessage.warning('结束时间不能早于开始时间')
    return
  }
  saving.value = true
  try {
    const res = await api.put(`/leaves/${editForm.value.id}`, {
      type: editForm.value.type,
      start_time: editForm.value.start_time,
      end_time: editForm.value.end_time,
      reason: editForm.value.reason,
    })
    if (res.code === 0) {
      ElMessage.success('已更新')
      editDialog.value = false
      detailVisible.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '更新失败')
    }
  } finally {
    saving.value = false
  }
}

async function onDelete(l) {
  try {
    await ElMessageBox.confirm(
      `确定删除这条请假（#${l.id}）吗？此操作不可恢复。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch (e) {
    return
  }
  try {
    const res = await api.delete(`/leaves/${l.id}`)
    if (res.code === 0) {
      ElMessage.success('已删除')
      detailVisible.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '删除失败')
    }
  } catch (e) {
    /* 网络错误由拦截器统一提示 */
  }
}

async function submit() {
  if (!form.value.start_time || !form.value.end_time) {
    ElMessage.warning('请选择起止时间')
    return
  }
  if (form.value.end_time < form.value.start_time) {
    ElMessage.warning('结束时间不能早于开始时间')
    return
  }
  posting.value = true
  try {
    const res = await api.post('/leaves', {
      type: form.value.type,
      start_time: form.value.start_time,
      end_time: form.value.end_time,
      reason: form.value.reason,
    })
    if (res.code === 0) {
      ElMessage.success('请假已提交，等待审批')
      dialog.value = false
      form.value = { type: '事假', start_time: '', end_time: '', reason: '' }
      await load()
    } else {
      ElMessage.error(res.msg || '提交失败')
    }
  } finally {
    posting.value = false
  }
}

async function approve(l) {
  try {
    await ElMessageBox.confirm(
      `确定通过 ${l.applicant_name || '该'} 的请假申请吗？`,
      '审批通过',
      { type: 'success', confirmButtonText: '通过', cancelButtonText: '取消' }
    )
  } catch (e) {
    return
  }
  const res = await api.put(`/leaves/${l.id}/approve`, {})
  if (res.code === 0) {
    ElMessage.success('已通过')
    await load()
  } else {
    ElMessage.error(res.msg || '操作失败')
  }
}

async function reject(l) {
  let comment = ''
  try {
    const r = await ElMessageBox.prompt('请输入驳回原因（可选）', '驳回申请', {
      type: 'warning', confirmButtonText: '驳回', cancelButtonText: '取消', inputType: 'textarea',
    })
    comment = r.value || ''
  } catch (e) {
    return
  }
  const res = await api.put(`/leaves/${l.id}/reject`, { comment })
  if (res.code === 0) {
    ElMessage.success('已驳回')
    await load()
  } else {
    ElMessage.error(res.msg || '操作失败')
  }
}

async function cancel(l) {
  try {
    await ElMessageBox.confirm('确定取消这条请假申请吗？取消后不可恢复。', '取消申请', {
      type: 'warning', confirmButtonText: '取消申请', cancelButtonText: '返回',
    })
  } catch (e) {
    return
  }
  const res = await api.put(`/leaves/${l.id}/cancel`, {})
  if (res.code === 0) {
    ElMessage.success('已取消')
    await load()
  } else {
    ElMessage.error(res.msg || '操作失败')
  }
}

function fmt(s) {
  return s ? s.replace('T', ' ').slice(0, 16) : ''
}

onMounted(load)
</script>

<style scoped>
.leave-filter { display: flex; align-items: center; gap: 14px; margin-bottom: 16px; }
.filter-count { color: var(--muted); font-size: 13px; }

.ann-card.mine { border-color: rgba(159, 182, 212, .35); }

.leave-time {
  display: flex; align-items: center; gap: 6px;
  color: var(--text); font-size: 14px; margin-bottom: 10px;
  font-variant-numeric: tabular-nums;
}
.leave-time .lh { color: var(--muted); font-size: 12px; }
.leave-time .sep { color: var(--accent-2); margin: 0 4px; }

.leave-reason {
  color: var(--text-2); font-size: 13px; line-height: 1.6;
  margin-bottom: 10px; max-height: 76px; overflow: hidden;
  white-space: pre-wrap; word-break: break-word;
}
.leave-applicant {
  color: var(--accent-2); font-size: 12px; margin-bottom: 8px;
}
.leave-comment {
  color: var(--text-2); font-size: 12px; line-height: 1.6;
  background: var(--panel-2); border: 1px solid var(--line-soft);
  border-radius: 4px; padding: 8px 10px; margin-bottom: 10px;
}
.leave-ops { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }

/* 展开详情 */
.leave-meta { display: flex; flex-wrap: wrap; gap: 16px; color: var(--text-2); font-size: 12px; margin: 12px 0 14px; padding-bottom: 12px; border-bottom: 1px solid var(--line-soft); }
.leave-time-detail { display: flex; align-items: center; gap: 6px; color: var(--text); font-size: 14px; margin-bottom: 12px; font-variant-numeric: tabular-nums; }
.leave-time-detail .lh { color: var(--muted); font-size: 12px; }
.leave-time-detail .sep { color: var(--accent-2); margin: 0 4px; }
.leave-reason-detail { color: var(--text); font-size: 14px; line-height: 1.8; white-space: pre-wrap; word-break: break-word; }

/* 状态标签（语义色，小面积）。已通过=绿（成功）；待审批=银；已驳回=红；已取消=灰 */
.st { font-size: 11px; padding: 2px 9px; border-radius: 3px; border: 1px solid var(--line); margin-left: auto; }
.st.pending { color: var(--silver); border-color: rgba(198, 204, 214, .45); }
.st.approved { color: var(--success); border-color: rgba(63, 178, 127, .5); }
.st.rejected { color: var(--danger); border-color: rgba(248, 113, 113, .5); }
.st.cancelled { color: var(--muted); border-color: var(--line); }
</style>
