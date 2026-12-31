<template>
  <div class="page">
    <div class="page-head">
      <div class="panel-h" style="margin: 0">活动列表</div>
      <el-button v-if="canCreate" type="primary" round @click="openCreate">发起活动</el-button>
    </div>

    <div class="act-filter">
      <el-select v-model="filterStatus" placeholder="全部状态" style="width: 160px">
        <el-option label="全部" value="" />
        <el-option label="进行中" value="open" />
        <el-option label="已结束" value="ended" />
      </el-select>
      <span class="filter-count">共 {{ filtered.length }} 个活动</span>
    </div>

    <div v-if="filtered.length" class="ann-grid">
      <article
        v-for="a in filtered"
        :key="a.id"
        class="ann-card cut"
        :class="{ mine: isOwner(a) }"
        @click="openDetail(a)"
      >
        <div class="ann-top">
          <span class="tag st" :class="a.status">{{ statusText(a.status) }}</span>
          <span v-if="a.signed_up" class="tag signed">已报名</span>
        </div>
        <h3 class="ann-title">{{ a.title }}</h3>
        <p class="ann-content">{{ a.description || '（无说明）' }}</p>
        <div class="act-meta">
          <span v-if="a.location">📍 {{ a.location }}</span>
          <span v-if="a.start_time">🕒 {{ fmt(a.start_time) }}</span>
        </div>
        <div class="vote-mini">
          {{ a.signup_count }} 人报名<span v-if="a.max_participants"> / 限 {{ a.max_participants }} 人</span>
        </div>
        <div class="ann-foot">
          <span>#{{ a.id }}</span>
          <span>{{ a.creator_name || '—' }}</span>
        </div>
      </article>
    </div>
    <div v-else class="empty">
      暂无活动，{{ canCreate ? '点右上角发起一个吧。' : '等待班委发起活动。' }}
    </div>

    <!-- 发起 / 编辑 活动 -->
    <el-dialog v-model="formVisible" :title="editing ? '编辑活动' : '发起活动'" width="560px">
      <el-form label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="form.title" placeholder="活动标题" maxlength="200" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="活动说明（选填）" />
        </el-form-item>
        <el-form-item label="地点">
          <el-input v-model="form.location" placeholder="活动地点（选填）" />
        </el-form-item>
        <el-form-item label="开始">
          <el-date-picker
            v-model="form.start_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="不选则不展示"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束">
          <el-date-picker
            v-model="form.end_time"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="不选则不展示"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="人数限制">
          <el-input-number v-model="form.max_participants" :min="1" :controls="true" />
          <span class="hint">留空为不限</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="posting" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <!-- 活动详情 -->
    <el-dialog v-model="detailVisible" :title="detail?.title || '活动详情'" width="600px">
      <div v-if="detail" class="act-detail">
        <div class="ann-top">
          <span class="tag st" :class="detail.status">{{ statusText(detail.status) }}</span>
          <span v-if="detail.signed_up" class="tag signed">已报名</span>
        </div>
        <div class="vote-desc">{{ detail.description || '（无说明）' }}</div>
        <div class="vote-meta">
          <span>地点：{{ detail.location || '未填写' }}</span>
          <span v-if="detail.start_time">开始：{{ fmt(detail.start_time) }}</span>
          <span v-if="detail.end_time">结束：{{ fmt(detail.end_time) }}</span>
          <span>报名：{{ detail.signup_count }} 人<span v-if="detail.max_participants"> / 限 {{ detail.max_participants }} 人</span></span>
        </div>
        <div class="vote-meta">
          <span>发起人：{{ detail.creator_name || '—' }}</span>
          <span>编号：#{{ detail.id }}</span>
        </div>

        <!-- 报名操作区（仅进行中） -->
        <div v-if="detail.status === 'open'" class="act-actions">
          <el-button
            v-if="!detail.signed_up"
            type="primary"
            :loading="signing"
            @click="onSignup(detail)"
          >报名</el-button>
          <el-button
            v-else
            type="info"
            plain
            :loading="signing"
            @click="onCancelSignup(detail)"
          >取消报名</el-button>
        </div>
      </div>
      <template #footer>
        <el-button
          v-if="canViewSignups(detail)"
          type="primary"
          plain
          @click="openSignups(detail)"
        >报名名单</el-button>
        <el-button
          v-if="canManage(detail) && detail.status === 'open'"
          @click="openEdit(detail)"
        >编辑</el-button>
        <el-button
          v-if="canManage(detail) && detail.status === 'open'"
          type="warning"
          plain
          @click="onCancelActivity(detail)"
        >取消活动</el-button>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 报名名单 -->
    <el-dialog v-model="signupsVisible" title="报名名单" width="520px">
      <div v-if="signups.length" class="signup-list">
        <div v-for="s in signups" :key="s.user_id" class="signup-row">
          <span class="su-name">{{ s.name || '—' }}</span>
          <span class="su-no">{{ s.student_no || '—' }}</span>
          <span class="su-role">{{ roleText(s.role_in_class) }}</span>
        </div>
      </div>
      <div v-else class="empty">暂无报名记录</div>
      <template #footer>
        <span class="filter-count">共 {{ signups.length }} 人报名</span>
        <el-button @click="signupsVisible = false">关闭</el-button>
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

// 发起活动权限（与后端 activity:create 一致：班主任 + 班长/团支书）
const canCreate = computed(() =>
  auth.isTeacher || ['monitor', 'league_secretary'].includes(auth.user?.role_in_class)
)
// 班委（班主任 + 班长/团支书/学委/生委）可编辑/取消/查看名单（与后端 _is_committee 一致）
const COMMITTEE = ['monitor', 'league_secretary', 'study_committee', 'life_committee']
const isCommittee = computed(() => auth.isTeacher || COMMITTEE.includes(auth.user?.role_in_class))

const list = ref([])
const filterStatus = ref('')

const formVisible = ref(false)
const editing = ref(false)
const posting = ref(false)
const editingId = ref(null)
const form = ref(blankForm())

const detail = ref(null)
const detailVisible = ref(false)
const signing = ref(false)

const signupsVisible = ref(false)
const signups = ref([])

function blankForm() {
  return {
    title: '',
    description: '',
    location: '',
    start_time: '',
    end_time: '',
    max_participants: null,
  }
}

const filtered = computed(() => {
  if (!filterStatus.value) return list.value
  if (filterStatus.value === 'open') return list.value.filter((a) => a.status === 'open')
  // ended = cancelled or finished
  return list.value.filter((a) => a.status !== 'open')
})

function isOwner(a) {
  return auth.user && a.creator_id === auth.user.id
}
// 发起人或班委可编辑 / 取消（与后端 update/cancel 判定一致）
function canManage(a) {
  if (!a || !auth.user) return false
  return isCommittee.value || isOwner(a)
}
// 仅班委可查看报名名单（与后端 list_signups 判定一致）
function canViewSignups(a) {
  return isCommittee.value
}

function statusText(s) {
  return { open: '进行中', cancelled: '已取消', finished: '已结束' }[s] || s
}
function roleText(r) {
  return { monitor: '班长', league_secretary: '团支书', study_committee: '学习委员', life_committee: '生活委员', member: '成员' }[r] || '成员'
}
function fmt(s) {
  return s ? s.replace('T', ' ').slice(0, 16) : ''
}
function isoToPicker(s) {
  return s ? s.replace('T', ' ').slice(0, 16) : ''
}

async function load() {
  const res = await api.get('/activities?page=1&page_size=100')
  if (res.code === 0) list.value = res.data.items
}

async function openDetail(a) {
  detail.value = a
  detailVisible.value = true
}

function openCreate() {
  editing.value = false
  editingId.value = null
  form.value = blankForm()
  formVisible.value = true
}

function openEdit(a) {
  editing.value = true
  editingId.value = a.id
  form.value = {
    title: a.title,
    description: a.description || '',
    location: a.location || '',
    start_time: isoToPicker(a.start_time),
    end_time: isoToPicker(a.end_time),
    max_participants: a.max_participants,
  }
  formVisible.value = true
  detailVisible.value = false
}

async function submitForm() {
  if (!form.value.title.trim()) {
    ElMessage.warning('标题不能为空')
    return
  }
  posting.value = true
  try {
    const payload = {
      title: form.value.title.trim(),
      description: form.value.description || '',
      location: form.value.location || '',
      start_time: form.value.start_time || null,
      end_time: form.value.end_time || null,
      max_participants: form.value.max_participants,
    }
    const res = editing.value
      ? await api.put(`/activities/${editingId.value}`, payload)
      : await api.post('/activities', payload)
    if (res.code === 0) {
      ElMessage.success(editing.value ? '活动已更新' : '活动已发布')
      formVisible.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '保存失败')
    }
  } finally {
    posting.value = false
  }
}

async function onSignup(a) {
  signing.value = true
  try {
    const res = await api.post(`/activities/${a.id}/signup`)
    if (res.code === 0) {
      ElMessage.success('报名成功')
      await load()
      detail.value = list.value.find((x) => x.id === a.id) || detail.value
      if (detail.value) detail.value = { ...detail.value, signed_up: true }
    } else {
      ElMessage.error(res.msg || '报名失败')
    }
  } finally {
    signing.value = false
  }
}

async function onCancelSignup(a) {
  signing.value = true
  try {
    const res = await api.delete(`/activities/${a.id}/signup`)
    if (res.code === 0) {
      ElMessage.success('已取消报名')
      await load()
      if (detail.value) detail.value = { ...detail.value, signed_up: false }
    } else {
      ElMessage.error(res.msg || '操作失败')
    }
  } finally {
    signing.value = false
  }
}

async function onCancelActivity(a) {
  try {
    await ElMessageBox.confirm(
      `确定取消活动「${a.title}」吗？取消后不可恢复进行中状态。`,
      '取消活动',
      { type: 'warning', confirmButtonText: '取消活动', cancelButtonText: '返回' }
    )
  } catch (e) {
    return
  }
  const res = await api.delete(`/activities/${a.id}`)
  if (res.code === 0) {
    ElMessage.success('活动已取消')
    detailVisible.value = false
    await load()
  } else {
    ElMessage.error(res.msg || '操作失败')
  }
}

async function openSignups(a) {
  const res = await api.get(`/activities/${a.id}/signups`)
  if (res.code === 0) {
    signups.value = res.data.signups || []
    signupsVisible.value = true
  } else {
    ElMessage.error(res.msg || '获取名单失败')
  }
}

onMounted(load)
</script>

<style scoped>
.act-filter {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
}
.filter-count {
  color: var(--muted);
  font-size: 13px;
}
.hint {
  color: var(--muted);
  font-size: 12px;
  margin-left: 10px;
}

.ann-card.mine {
  border-color: rgba(159, 182, 212, 0.35);
}
.ann-card .act-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  color: var(--text-2);
  font-size: 13px;
  margin-bottom: 8px;
}

/* 状态标签 */
.tag.st { font-size: 11px; padding: 2px 9px; border-radius: 3px; border: 1px solid var(--line); }
.tag.st.open { color: var(--accent); border-color: rgba(74, 144, 226, 0.5); }
.tag.st.cancelled { color: var(--muted); border-color: var(--line); }
.tag.st.finished { color: var(--muted); border-color: var(--line); }
.tag.signed { color: var(--success); border-color: rgba(63, 178, 127, 0.5); }

.vote-mini {
  color: var(--text-2);
  font-size: 13px;
  margin-bottom: 12px;
}

/* 详情 */
.vote-desc {
  color: var(--text);
  font-size: 14px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
  margin-bottom: 12px;
}
.vote-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  color: var(--text-2);
  font-size: 12px;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line-soft);
}
.act-actions {
  margin-top: 8px;
}

/* 报名名单 */
.signup-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 360px;
  overflow: auto;
}
.signup-row {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 8px 12px;
  border: 1px solid var(--line-soft);
  border-radius: 4px;
  background: var(--panel-2);
}
.su-name { color: var(--text); font-size: 14px; min-width: 80px; }
.su-no { color: var(--text-2); font-size: 13px; }
.su-role { color: var(--accent-2); font-size: 12px; margin-left: auto; }
</style>
