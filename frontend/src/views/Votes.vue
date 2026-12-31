<template>
  <div class="page">
    <div class="page-head">
      <div class="panel-h" style="margin: 0">投票列表</div>
      <el-button v-if="canCreate" type="primary" round @click="openCreate">发起投票</el-button>
    </div>

    <div class="vote-filter">
      <el-select v-model="filterStatus" placeholder="全部状态" style="width: 160px" @change="load">
        <el-option label="全部" value="" />
        <el-option label="进行中" value="open" />
        <el-option label="已结束" value="closed" />
      </el-select>
      <span class="filter-count">共 {{ total }} 个投票</span>
    </div>

    <div v-if="list.length" class="ann-grid">
      <article
        v-for="v in list"
        :key="v.id"
        class="ann-card cut"
        :class="{ mine: isOwner(v) }"
        @click="openDetail(v)"
      >
        <div class="ann-top">
          <span class="tag st" :class="v.status">{{ v.status === 'open' ? '进行中' : '已结束' }}</span>
          <span v-if="v.is_multiple" class="tag multi">多选</span>
          <span v-if="v.is_anonymous" class="tag anon">匿名</span>
        </div>
        <h3 class="ann-title">{{ v.title }}</h3>
        <p class="ann-content">{{ v.description || '（无说明）' }}</p>
        <div class="vote-mini">
          {{ v.options?.length || 0 }} 个选项 · {{ v.total_voters || 0 }} 人参与
        </div>
        <div class="ann-foot">
          <span>#{{ v.id }}</span>
          <span>{{ v.creator_name || '—' }}</span>
          <span v-if="v.deadline">截止 {{ fmt(v.deadline) }}</span>
          <span v-else>长期</span>
        </div>
      </article>
    </div>
    <div v-else class="empty">
      暂无投票，{{ canCreate ? '点右上角发起一个吧。' : '等待班委发起投票。' }}
    </div>

    <!-- 发起投票 -->
    <el-dialog v-model="createVisible" title="发起投票" width="560px">
      <el-form label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="form.title" placeholder="投票标题" maxlength="200" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="补充说明（选填）" />
        </el-form-item>
        <el-form-item label="选项">
          <div class="opt-list">
            <div v-for="(o, idx) in form.options" :key="idx" class="opt-row">
              <el-input v-model="form.options[idx]" placeholder="选项内容" />
              <el-button
                text
                type="danger"
                :disabled="form.options.length <= 2"
                @click="removeOption(idx)"
              >✕</el-button>
            </div>
            <el-button text type="primary" @click="addOption">+ 添加选项</el-button>
          </div>
        </el-form-item>
        <el-form-item label="多选">
          <el-switch v-model="form.is_multiple" />
        </el-form-item>
        <el-form-item v-if="form.is_multiple" label="最多选">
          <el-input-number v-model="form.max_choices" :min="1" :max="form.options.length" />
        </el-form-item>
        <el-form-item label="截止时间">
          <el-date-picker
            v-model="form.deadline"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="不选则长期有效"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="posting" @click="submit">发起投票</el-button>
      </template>
    </el-dialog>

    <!-- 投票详情 + 投票 / 结果 -->
    <el-dialog
      v-model="detailVisible"
      :title="detail?.title || '投票详情'"
      width="600px"
    >
      <div v-if="detail" class="vote-detail">
        <div class="ann-top">
          <span class="tag st" :class="detail.status">{{ detail.status === 'open' ? '进行中' : '已结束' }}</span>
          <span v-if="detail.is_multiple" class="tag multi">多选</span>
          <span v-if="detail.is_anonymous" class="tag anon">匿名</span>
        </div>
        <div class="vote-desc">{{ detail.description || '（无说明）' }}</div>
        <div class="vote-meta">
          <span>发起人：{{ detail.creator_name || '—' }}</span>
          <span>发起时间：{{ fmt(detail.created_at) }}</span>
          <span v-if="detail.deadline">截止：{{ fmt(detail.deadline) }}</span>
          <span>编号：#{{ detail.id }}</span>
        </div>

        <!-- 投票区（进行中且未投） -->
        <div v-if="detail.status === 'open' && !resultData?.has_voted" class="vote-box">
          <div class="vote-box-h">
            请选择{{ detail.is_multiple ? `（最多 ${detail.max_choices} 项）` : '一项' }}
          </div>
          <el-radio-group v-if="!detail.is_multiple" v-model="choice">
            <el-radio v-for="o in detail.options" :key="o.id" :value="o.id" class="vote-opt">
              {{ o.option_text }}
            </el-radio>
          </el-radio-group>
          <el-checkbox-group v-else v-model="choice">
            <el-checkbox v-for="o in detail.options" :key="o.id" :value="o.id" class="vote-opt">
              {{ o.option_text }}
            </el-checkbox>
          </el-checkbox-group>
          <el-button type="primary" :loading="voting" style="margin-top: 14px" @click="submitVote">
            提交投票
          </el-button>
        </div>

        <!-- 结果区 -->
        <div v-else class="result-box">
          <div class="result-h">
            <span v-if="resultData?.has_voted" class="voted">您已投票</span>
            <span v-else-if="detail.status === 'closed'" class="ended">投票已结束</span>
            <span>共 {{ resultData?.total_voters || 0 }} 人参与</span>
          </div>
          <div v-for="o in resultData?.options" :key="o.option_id" class="result-row">
            <div class="result-label">
              <span>{{ o.option_text }}</span>
              <span class="result-num">{{ o.count }} 票</span>
            </div>
            <div class="result-bar">
              <div class="result-fill" :style="{ width: pct(o) + '%' }" />
            </div>
            <div class="result-pct">{{ pct(o) }}%</div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button
          v-if="canManage(detail) && detail.status === 'open'"
          type="warning"
          plain
          @click="onClose(detail)"
        >结束投票</el-button>
        <el-button
          v-if="canManage(detail)"
          type="danger"
          plain
          @click="onDelete(detail)"
        >删除</el-button>
        <el-button @click="detailVisible = false">关闭</el-button>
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

// 发起投票权限（与后端 ROLE_PERMISSIONS 的 vote:create 一致：班主任超级权限 + 班长/团支书）
const canCreate = computed(() =>
  auth.isTeacher || ['monitor', 'league_secretary'].includes(auth.user?.role_in_class)
)

const list = ref([])
const total = ref(0)
const filterStatus = ref('')

const createVisible = ref(false)
const posting = ref(false)
const form = ref({
  title: '',
  description: '',
  options: ['', ''],
  is_multiple: false,
  max_choices: 1,
  deadline: '',
})

const detail = ref(null)
const detailVisible = ref(false)
const resultData = ref(null)
const choice = ref([])
const voting = ref(false)

function isOwner(v) {
  return auth.user && v.creator_id === auth.user.id
}
// 发起人或班主任可结束 / 删除（与后端 close/delete 判定一致）
function canManage(v) {
  if (!v || !auth.user) return false
  return auth.isTeacher || isOwner(v)
}

function fmt(s) {
  return s ? s.replace('T', ' ').slice(0, 16) : ''
}

function pct(o) {
  const t = resultData.value?.total_voters || 0
  return t ? Math.round((o.count / t) * 100) : 0
}

async function load() {
  const params = new URLSearchParams({ page: '1', page_size: '100' })
  if (filterStatus.value) params.set('status', filterStatus.value)
  const res = await api.get(`/votes?${params.toString()}`)
  if (res.code === 0) {
    list.value = res.data.items
    total.value = res.data.total
  }
}

async function fetchResult(id) {
  const res = await api.get(`/votes/${id}/result`)
  if (res.code === 0) resultData.value = res.data
}

async function openDetail(v) {
  detail.value = v
  detailVisible.value = true
  choice.value = v.is_multiple ? [] : ''
  await fetchResult(v.id)
}

function openCreate() {
  form.value = {
    title: '',
    description: '',
    options: ['', ''],
    is_multiple: false,
    max_choices: 1,
    deadline: '',
  }
  createVisible.value = true
}

function addOption() {
  form.value.options.push('')
}
function removeOption(idx) {
  if (form.value.options.length > 2) form.value.options.splice(idx, 1)
}

async function submit() {
  if (!form.value.title.trim()) {
    ElMessage.warning('标题不能为空')
    return
  }
  const opts = form.value.options.map((s) => s.trim()).filter(Boolean)
  if (opts.length < 2) {
    ElMessage.warning('至少填写 2 个选项')
    return
  }
  posting.value = true
  try {
    const res = await api.post('/votes', {
      title: form.value.title.trim(),
      description: form.value.description || '',
      options: opts,
      is_multiple: form.value.is_multiple,
      max_choices: form.value.is_multiple ? form.value.max_choices : 1,
      deadline: form.value.deadline || null,
    })
    if (res.code === 0) {
      ElMessage.success('投票已发起')
      createVisible.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '发起失败')
    }
  } finally {
    posting.value = false
  }
}

async function submitVote() {
  const ids = Array.isArray(choice.value) ? choice.value : [choice.value]
  if (!ids.length) {
    ElMessage.warning('请先选择选项')
    return
  }
  if (
    detail.value.is_multiple &&
    detail.value.max_choices &&
    ids.length > detail.value.max_choices
  ) {
    ElMessage.warning(`最多选择 ${detail.value.max_choices} 项`)
    return
  }
  voting.value = true
  try {
    const res = await api.post(`/votes/${detail.value.id}/submit`, { option_ids: ids })
    if (res.code === 0) {
      ElMessage.success('投票成功')
      choice.value = detail.value.is_multiple ? [] : ''
      await fetchResult(detail.value.id)
      await load()
    } else {
      ElMessage.error(res.msg || '投票失败')
    }
  } finally {
    voting.value = false
  }
}

async function onClose(v) {
  try {
    await ElMessageBox.confirm('确定结束该投票吗？结束后不可再投。', '结束投票', {
      type: 'warning',
      confirmButtonText: '结束',
      cancelButtonText: '取消',
    })
  } catch (e) {
    return
  }
  const res = await api.put(`/votes/${v.id}/close`, {})
  if (res.code === 0) {
    ElMessage.success('已结束投票')
    detailVisible.value = false
    await load()
  } else {
    ElMessage.error(res.msg || '操作失败')
  }
}

async function onDelete(v) {
  try {
    await ElMessageBox.confirm(
      `确定删除投票「${v.title}」吗？相关投票记录会一并清除，不可恢复。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch (e) {
    return
  }
  try {
    const res = await api.delete(`/votes/${v.id}`)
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

onMounted(load)
</script>

<style scoped>
.vote-filter {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
}
.filter-count {
  color: var(--muted);
  font-size: 13px;
}

.ann-card.mine {
  border-color: rgba(159, 182, 212, 0.35);
}

/* 状态标签：进行中=银蓝提示 / 已结束=灰 */
.tag.st { font-size: 11px; padding: 2px 9px; border-radius: 3px; border: 1px solid var(--line); }
.tag.st.open { color: var(--accent); border-color: rgba(74, 144, 226, 0.5); }
.tag.st.closed { color: var(--muted); border-color: var(--line); }
.tag.multi { color: var(--accent-2); border-color: rgba(159, 182, 212, 0.4); }
.tag.anon { color: var(--silver); border-color: rgba(198, 204, 214, 0.4); }

.vote-mini {
  color: var(--text-2);
  font-size: 13px;
  margin-bottom: 12px;
}

/* 发起投票表单 */
.opt-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.opt-row {
  display: flex;
  gap: 8px;
  align-items: center;
}
.opt-row .el-input {
  flex: 1;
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
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line-soft);
}

/* 投票区 */
.vote-box-h {
  color: var(--text-2);
  font-size: 13px;
  margin-bottom: 10px;
}
.vote-opt {
  display: block;
  margin: 8px 0 !important;
  white-space: normal;
  color: var(--text);
}

/* 结果区 */
.result-h {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--text-2);
  font-size: 13px;
  margin-bottom: 14px;
}
.result-h .voted { color: var(--success); }
.result-h .ended { color: var(--muted); }
.result-row {
  margin-bottom: 12px;
}
.result-label {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--text);
  margin-bottom: 6px;
}
.result-num {
  color: var(--accent-2);
}
.result-bar {
  height: 8px;
  background: var(--panel-2);
  border: 1px solid var(--line-soft);
  border-radius: 4px;
  overflow: hidden;
}
.result-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  transition: width 0.4s ease;
}
.result-pct {
  color: var(--muted);
  font-size: 12px;
  margin-top: 4px;
  text-align: right;
}
</style>
