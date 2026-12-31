<template>
  <div class="page">
    <div class="page-head">
      <div class="panel-h" style="margin: 0">文件库</div>
      <el-button type="primary" round @click="openUpload">上传文件</el-button>
    </div>

    <div class="file-filter">
      <el-select v-model="filterCat" placeholder="全部分类" style="width: 180px" @change="load">
        <el-option label="全部分类" value="" />
        <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
      </el-select>
      <span class="filter-count">共 {{ total }} 个文件</span>
    </div>

    <div v-if="list.length" class="ann-grid">
      <article
        v-for="f in list"
        :key="f.id"
        class="ann-card cut"
      >
        <div class="ann-top">
          <span class="tag">{{ f.category }}</span>
          <span class="ver">v{{ f.version }}</span>
        </div>
        <h3 class="ann-title" :title="f.title">{{ f.title }}</h3>
        <div class="ann-foot">
          <span>{{ f.uploader_name || '—' }}</span>
          <span>{{ fmt(f.created_at) }}</span>
          <span>{{ fmtSize(f.file_size) }}</span>
        </div>
        <div class="file-ops">
          <el-button size="small" @click="download(f)">下载</el-button>
          <el-button v-if="canEdit(f)" size="small" plain @click="openEdit(f)">编辑</el-button>
          <el-button v-if="canEdit(f)" size="small" plain type="danger" @click="onDelete(f)">删除</el-button>
        </div>
      </article>
    </div>
    <div v-else class="empty">暂无文件，点右上角上传一个试试。</div>

    <!-- 上传 -->
    <el-dialog v-model="upDialog" title="上传文件" width="520px">
      <el-form label-width="72px">
        <el-form-item label="文件">
          <input type="file" @change="onPickUpload" />
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="upForm.title" placeholder="默认使用文件名" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="upForm.category" style="width: 100%">
            <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="upDialog = false">取消</el-button>
        <el-button type="primary" :loading="uploading" :disabled="!upFile" @click="submitUpload">
          上传
        </el-button>
      </template>
    </el-dialog>

    <!-- 编辑 -->
    <el-dialog v-model="editDialog" title="编辑文件" width="520px">
      <el-form label-width="72px">
        <el-form-item label="替换文件">
          <input type="file" @change="onPickEdit" />
          <div class="hint">留空则仅修改标题/分类，不更新版本</div>
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="editForm.title" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="editForm.category" style="width: 100%">
            <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
          </el-select>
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

const categories = ['学习资料', '班务文件', '活动材料', '团务文件', '其他']
// 分类 -> 可改该分类的班委（与后端 CATEGORY_COMMITTEE 一致）
const CATEGORY_COMMITTEE = {
  学习资料: 'study_committee',
  活动材料: 'life_committee',
  团务文件: 'league_secretary',
}

const list = ref([])
const total = ref(0)
const filterCat = ref('')

const upDialog = ref(false)
const uploading = ref(false)
const upFile = ref(null)
const upForm = ref({ title: '', category: '学习资料' })

const editDialog = ref(false)
const saving = ref(false)
const editFile = ref(null)
const editForm = ref({ id: null, title: '', category: '学习资料' })

// 班主任 / 班长 / 上传者本人 / 该分类对应班委 可改（与后端 can_modify_file 一致）
function canEdit(f) {
  const u = auth.user
  if (!f || !u) return false
  if (auth.isTeacher) return true
  if (u.role_in_class === 'monitor') return true
  if (f.uploader_id === u.id) return true
  if (CATEGORY_COMMITTEE[f.category] === u.role_in_class) return true
  return false
}

async function load() {
  const params = new URLSearchParams({ page: '1', page_size: '100' })
  if (filterCat.value) params.set('category', filterCat.value)
  const res = await api.get(`/files?${params.toString()}`)
  if (res.code === 0) {
    list.value = res.data.items
    total.value = res.data.total
  }
}

function openUpload() {
  upFile.value = null
  upForm.value = { title: '', category: '学习资料' }
  upDialog.value = true
}

function onPickUpload(e) {
  const file = e.target.files?.[0]
  if (file) {
    upFile.value = file
    upForm.value.title = file.name
  }
}

async function submitUpload() {
  if (!upFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }
  const fd = new FormData()
  fd.append('file', upFile.value)
  fd.append('title', upForm.value.title || upFile.value.name)
  fd.append('category', upForm.value.category)
  uploading.value = true
  try {
    const res = await api.post('/files', fd)
    if (res.code === 0) {
      ElMessage.success('上传成功')
      upDialog.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '上传失败')
    }
  } finally {
    uploading.value = false
  }
}

function openEdit(f) {
  editFile.value = null
  editForm.value = { id: f.id, title: f.title, category: f.category }
  editDialog.value = true
}

function onPickEdit(e) {
  editFile.value = e.target.files?.[0] || null
}

async function saveEdit() {
  if (!editForm.value.title.trim()) {
    ElMessage.warning('标题不能为空')
    return
  }
  const fd = new FormData()
  fd.append('title', editForm.value.title)
  fd.append('category', editForm.value.category)
  if (editFile.value) fd.append('file', editFile.value)
  saving.value = true
  try {
    const res = await api.put(`/files/${editForm.value.id}`, fd)
    if (res.code === 0) {
      ElMessage.success(editFile.value ? '已更新（版本 +1）' : '已更新')
      editDialog.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '更新失败')
    }
  } finally {
    saving.value = false
  }
}

async function download(f) {
  try {
    const blob = await api.get(`/files/${f.id}/download`, { responseType: 'blob' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = f.title
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  } catch (e) {
    ElMessage.error('下载失败，文件可能已丢失')
  }
}

async function onDelete(f) {
  try {
    await ElMessageBox.confirm(
      `确定删除文件「${f.title}」吗？此操作不可恢复。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch (e) {
    return
  }
  try {
    const res = await api.delete(`/files/${f.id}`)
    if (res.code === 0) {
      ElMessage.success('已删除')
      await load()
    } else {
      ElMessage.error(res.msg || '删除失败')
    }
  } catch (e) {
    /* 网络错误由拦截器处理 */
  }
}

function fmtSize(bytes) {
  const n = Number(bytes) || 0
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / 1024 / 1024).toFixed(1)} MB`
}

function fmt(s) {
  return s ? s.replace('T', ' ').slice(0, 16) : ''
}

onMounted(load)
</script>

<style scoped>
.file-filter { display: flex; align-items: center; gap: 14px; margin-bottom: 16px; }
.filter-count { color: var(--muted); font-size: 13px; }
.file-ops { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
.ver {
  font-size: 12px; color: var(--silver); border: 1px solid var(--line);
  padding: 1px 7px; letter-spacing: 1px;
}
.hint { color: var(--muted); font-size: 12px; margin-top: 4px; }
input[type='file'] { color: var(--text); font-size: 13px; }
</style>
