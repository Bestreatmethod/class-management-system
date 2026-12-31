<template>
  <div class="page">
    <div class="page-head">
      <div class="panel-h" style="margin: 0">通知列表</div>
      <el-button type="primary" round @click="dialog = true">发布新通知</el-button>
    </div>

    <div class="ann-grid">
      <article
        v-for="a in list"
        :key="a.id"
        class="ann-card cut"
        :class="{ pinned: a.is_pinned }"
        @click="openDetail(a)"
      >
        <div class="ann-top">
          <span class="tag" :class="a.category">{{ a.category }}</span>
          <span v-if="a.is_pinned" class="pin">置顶</span>
          <span class="rd" :class="a.is_read ? 'read' : 'unread'">
            {{ a.is_read ? '已读' : '未读' }}
          </span>
        </div>
        <h3 class="ann-title">{{ a.title }}</h3>
        <p class="ann-content">{{ a.content || '（无正文）' }}</p>
        <div class="ann-foot">
          <span>#{{ a.id }}</span>
          <span>{{ a.author_name || '—' }}</span>
          <span>{{ fmt(a.created_at) }}</span>
        </div>
      </article>
      <div v-if="!list.length" class="empty">暂无通知，点右上角发布一条试试。</div>
    </div>

    <!-- 发布 -->
    <el-dialog v-model="dialog" title="发布通知" width="520px">
      <el-form :model="form" label-width="72px">
        <el-form-item label="标题">
          <el-input v-model="form.title" placeholder="通知标题" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" style="width: 100%">
            <el-option label="班务" value="班务" />
            <el-option label="团务" value="团务" />
            <el-option label="教务" value="教务" />
            <el-option label="活动" value="活动" />
          </el-select>
        </el-form-item>
        <el-form-item label="正文">
          <el-input v-model="form.content" type="textarea" :rows="4" placeholder="通知内容" />
        </el-form-item>
        <el-form-item label="置顶">
          <el-switch v-model="form.is_pinned" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="posting" @click="submit">发布</el-button>
      </template>
    </el-dialog>

    <!-- 放大浏览 + 操作 -->
    <el-dialog
      v-model="detailVisible"
      :title="detail?.title || '通知详情'"
      width="640px"
      class="ann-detail-dialog"
    >
      <div v-if="detail" class="ann-detail">
        <div class="ann-top">
          <span class="tag" :class="detail.category">{{ detail.category }}</span>
          <span v-if="detail.is_pinned" class="pin">置顶</span>
          <span class="rd" :class="detail.is_read ? 'read' : 'unread'">
            {{ detail.is_read ? '已读' : '未读' }}
          </span>
        </div>
        <div class="ann-meta">
          <span>发布人：{{ detail.author_name || '—' }}</span>
          <span>发布时间：{{ fmt(detail.created_at) }}</span>
          <span>编号：#{{ detail.id }}</span>
        </div>
        <div class="ann-body">{{ detail.content || '（无正文）' }}</div>
      </div>
      <template #footer>
        <el-button
          v-if="canEdit(detail)"
          type="primary"
          plain
          @click="openEdit(detail)"
        >编辑</el-button>
        <el-button
          v-if="canEdit(detail)"
          type="danger"
          plain
          @click="onDelete(detail)"
        >删除</el-button>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 编辑 -->
    <el-dialog v-model="editDialog" title="编辑通知" width="520px">
      <el-form :model="editForm" label-width="72px">
        <el-form-item label="标题">
          <el-input v-model="editForm.title" placeholder="通知标题" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="editForm.category" style="width: 100%">
            <el-option label="班务" value="班务" />
            <el-option label="团务" value="团务" />
            <el-option label="教务" value="教务" />
            <el-option label="活动" value="活动" />
          </el-select>
        </el-form-item>
        <el-form-item label="正文">
          <el-input v-model="editForm.content" type="textarea" :rows="4" placeholder="通知内容" />
        </el-form-item>
        <el-form-item label="置顶">
          <el-switch v-model="editForm.is_pinned" />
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
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/utils/request'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const list = ref([])
const dialog = ref(false)
const posting = ref(false)
const form = ref({ title: '', content: '', category: '班务', is_pinned: false })

const detail = ref(null)
const detailVisible = ref(false)

const editDialog = ref(false)
const saving = ref(false)
const editForm = ref({ id: null, title: '', content: '', category: '班务', is_pinned: false })

// 发布者本人 或 班主任 可编辑/删除（与后端 can_modify_announcement 一致）
function canEdit(a) {
  if (!a || !auth.user) return false
  return auth.isTeacher || a.author_id === auth.user.id
}

async function load() {
  const res = await api.get('/announcements?page=1&page_size=50')
  if (res.code === 0) list.value = res.data.items
}

async function openDetail(a) {
  detail.value = a
  detailVisible.value = true
  if (!a.is_read) {
    try {
      await api.post(`/announcements/${a.id}/read`)
      a.is_read = true
    } catch (e) {
      /* 忽略：仅影响未读角标展示 */
    }
  }
}

function openEdit(a) {
  editForm.value = {
    id: a.id,
    title: a.title,
    content: a.content || '',
    category: a.category,
    is_pinned: a.is_pinned,
  }
  editDialog.value = true
}

async function saveEdit() {
  if (!editForm.value.title.trim()) {
    ElMessage.warning('标题不能为空')
    return
  }
  saving.value = true
  try {
    const res = await api.put(`/announcements/${editForm.value.id}`, editForm.value)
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

async function onDelete(a) {
  try {
    await ElMessageBox.confirm(
      `确定删除通知「${a.title}」吗？此操作不可恢复。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch (e) {
    return
  }
  try {
    const res = await api.delete(`/announcements/${a.id}`)
    if (res.code === 0) {
      ElMessage.success('已删除')
      detailVisible.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '删除失败')
    }
  } catch (e) {
    /* 忽略网络错误提示由拦截器处理 */
  }
}

async function submit() {
  if (!form.value.title.trim()) {
    ElMessage.warning('标题不能为空')
    return
  }
  posting.value = true
  try {
    const res = await api.post('/announcements', form.value)
    if (res.code === 0) {
      ElMessage.success('已发布到通知板')
      dialog.value = false
      form.value = { title: '', content: '', category: '班务', is_pinned: false }
      await load()
    } else {
      ElMessage.error(res.msg || '发布失败')
    }
  } finally {
    posting.value = false
  }
}

function fmt(s) {
  return s ? s.replace('T', ' ').slice(0, 16) : ''
}

onMounted(load)
</script>
