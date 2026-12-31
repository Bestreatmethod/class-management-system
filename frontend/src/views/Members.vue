<template>
  <div class="page">
    <div class="page-head">
      <div class="panel-h" style="margin: 0">班级成员</div>
      <el-button v-if="auth.isTeacher" type="primary" round @click="openAdd">添加成员</el-button>
    </div>

    <div class="stats">
      <div class="stat cut">
        <span class="stat-n">{{ members.length }}</span>
        <span class="stat-l">全部成员</span>
      </div>
      <div class="stat cut">
        <span class="stat-n">{{ inClassCount }}</span>
        <span class="stat-l">在班</span>
      </div>
      <div class="stat cut">
        <span class="stat-n">{{ committeeCount }}</span>
        <span class="stat-l">班委</span>
      </div>
      <div class="stat cut">
        <span class="stat-n">{{ leftCount }}</span>
        <span class="stat-l">已移除</span>
      </div>
    </div>

    <div v-if="members.length" class="member-grid">
      <article
        v-for="m in members"
        :key="m.id"
        class="member-card cut"
        :class="{ inactive: !m.is_active }"
      >
        <div class="m-top">
          <div class="avatar">{{ (m.name || '?').slice(0, 1) }}</div>
          <div class="m-id">
            <div class="m-name">{{ m.name }}<span v-if="!m.is_active" class="left-badge">已移除</span></div>
            <div class="m-no">{{ m.student_no }}</div>
          </div>
          <span class="m-role" :class="{ teacher: m.system_role === 'teacher' }">
            {{ roleLabel(m) }}
          </span>
        </div>
        <div class="m-meta">
          <span>{{ m.phone || '未填手机号' }}</span>
          <span>加入 {{ fmt(m.created_at) }}</span>
        </div>
        <div v-if="auth.isTeacher" class="m-ops">
          <template v-if="m.system_role !== 'teacher'">
            <el-select
              :model-value="m.role_in_class || 'member'"
              size="small"
              style="width: 128px"
              @change="(v) => setRole(m, v)"
            >
              <el-option v-for="r in roles" :key="r.value" :label="r.label" :value="r.value" />
            </el-select>
            <el-button
              v-if="m.is_active"
              size="small"
              plain
              type="danger"
              @click="onRemove(m)"
            >移除</el-button>
            <span v-else class="m-left-tip">已不在班</span>
          </template>
          <span v-else class="m-left-tip">班主任账号 · 不可操作</span>
        </div>
      </article>
    </div>
    <div v-else class="empty">暂无成员，点右上角「添加成员」录入第一位同学。</div>

    <el-dialog v-model="addDialog" title="添加成员" width="500px">
      <el-form label-width="88px">
        <el-form-item label="学号">
          <el-input v-model="form.student_no" placeholder="登录名，需唯一" />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="form.name" placeholder="真实姓名" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="form.phone" placeholder="选填" />
        </el-form-item>
        <el-form-item label="班级职务">
          <el-select v-model="form.role_in_class" style="width: 100%">
            <el-option v-for="r in roles" :key="r.value" :label="r.label" :value="r.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始密码">
          <el-input v-model="form.initial_password" placeholder="留空默认 123456" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitAdd">添加</el-button>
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

const roles = [
  { value: 'monitor', label: '班长' },
  { value: 'league_secretary', label: '团支书' },
  { value: 'study_committee', label: '学习委员' },
  { value: 'life_committee', label: '生活委员' },
  { value: 'member', label: '成员' },
]
const ROLE_LABEL = Object.fromEntries(roles.map((r) => [r.value, r.label]))

const members = ref([])
const addDialog = ref(false)
const saving = ref(false)
const form = ref({ student_no: '', name: '', phone: '', role_in_class: 'member', initial_password: '' })

const inClassCount = computed(() => members.value.filter((m) => m.is_active).length)
const leftCount = computed(() => members.value.filter((m) => !m.is_active).length)
const committeeCount = computed(() =>
  members.value.filter((m) => m.is_active && m.role_in_class && m.role_in_class !== 'member').length
)

function roleLabel(m) {
  if (m.system_role === 'teacher') return '班主任'
  return ROLE_LABEL[m.role_in_class] || '成员'
}

async function load() {
  const res = await api.get('/class/members')
  if (res.code === 0) members.value = res.data
}

function openAdd() {
  form.value = { student_no: '', name: '', phone: '', role_in_class: 'member', initial_password: '' }
  addDialog.value = true
}

async function submitAdd() {
  if (!form.value.student_no.trim() || !form.value.name.trim()) {
    ElMessage.warning('学号和姓名不能为空')
    return
  }
  saving.value = true
  try {
    const payload = {
      student_no: form.value.student_no.trim(),
      name: form.value.name.trim(),
      phone: form.value.phone || null,
      role_in_class: form.value.role_in_class,
    }
    if (form.value.initial_password) payload.initial_password = form.value.initial_password
    const res = await api.post('/class/members', payload)
    if (res.code === 0) {
      ElMessage.success('成员已添加')
      addDialog.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '添加失败')
    }
  } finally {
    saving.value = false
  }
}

async function setRole(m, role) {
  const res = await api.put(`/class/members/${m.id}/role`, { role_in_class: role })
  if (res.code === 0) {
    m.role_in_class = role
    ElMessage.success(`${m.name} 的职务已更新为${ROLE_LABEL[role]}`)
  } else {
    ElMessage.error(res.msg || '职务更新失败')
    await load()
  }
}

async function onRemove(m) {
  try {
    await ElMessageBox.confirm(
      `确定将「${m.name}」移出班级吗？移出后该成员将无法登录（可在数据库恢复）。`,
      '移除确认',
      { type: 'warning', confirmButtonText: '移除', cancelButtonText: '取消' }
    )
  } catch (e) {
    return
  }
  const res = await api.delete(`/class/members/${m.id}`)
  if (res.code === 0) {
    ElMessage.success('成员已移除')
    await load()
  } else {
    ElMessage.error(res.msg || '移除失败')
  }
}

function fmt(s) {
  return s ? s.replace('T', ' ').slice(0, 10) : ''
}

onMounted(load)
</script>

<style scoped>
.stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-bottom: 18px; }
.stat {
  background: var(--panel); border: 1px solid var(--line);
  padding: 14px 18px; display: flex; align-items: baseline; gap: 10px;
}
.stat-n { font-size: 22px; font-weight: 700; color: var(--accent-2); }
.stat-l { font-size: 13px; color: var(--text-2); }
.member-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.member-card {
  position: relative; background: var(--panel); border: 1px solid var(--line);
  padding: 16px 18px; transition: border-color .15s ease;
}
.member-card:hover { border-color: var(--accent); }
.member-card.inactive { opacity: .6; }
.m-top { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.avatar {
  width: 42px; height: 42px; flex: none; border-radius: 50%;
  display: grid; place-items: center; font-size: 18px; font-weight: 700;
  background: var(--panel-3); color: var(--accent-2); border: 1px solid var(--line);
}
.m-id { flex: 1; min-width: 0; }
.m-name { font-size: 15px; font-weight: 700; }
.m-no { color: var(--muted); font-size: 12px; margin-top: 2px; }
.left-badge {
  font-size: 11px; font-weight: 400; color: var(--muted);
  border: 1px solid var(--line); padding: 1px 6px; margin-left: 8px; border-radius: 3px;
}
.m-role {
  flex: none; font-size: 12px; padding: 2px 9px; border-radius: 3px;
  background: var(--panel-3); color: var(--text-2); border: 1px solid var(--line);
}
.m-role.teacher { color: var(--accent); border-color: rgba(74, 144, 226, .45); }
.m-meta {
  display: flex; justify-content: space-between; gap: 10px;
  color: var(--text-2); font-size: 12px;
  border-top: 1px solid var(--line-soft); padding-top: 10px;
}
.m-ops { display: flex; align-items: center; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
.m-left-tip { color: var(--muted); font-size: 12px; }
@media (max-width: 860px) {
  .stats { grid-template-columns: repeat(2, 1fr); }
}
</style>
