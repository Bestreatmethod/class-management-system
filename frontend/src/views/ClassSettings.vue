<template>
  <div class="page">
    <div class="page-head">
      <div class="panel-h" style="margin: 0">班级设置</div>
      <div class="head-actions">
        <el-button round plain @click="showNotes = !showNotes">
          {{ showNotes ? '收起说明' : '查看说明' }}
        </el-button>
        <el-button v-if="auth.isTeacher" type="primary" round @click="openEdit">
          编辑班级信息
        </el-button>
      </div>
    </div>

    <div v-if="info" class="settings-wrap">
      <section
        class="cover cut"
        :style="coverStyle"
      >
        <div class="cover-mask">
          <div class="cover-name">{{ info.name || '未命名班级' }}</div>
          <div class="cover-sub">{{ info.description || '暂无班级简介' }}</div>
        </div>
      </section>

      <div class="grid">
        <section class="panel cut idbar">
          <div class="panel-h">基本信息</div>
          <div class="info-row">
            <span class="info-k">班级名称</span>
            <span class="info-v">{{ info.name || '—' }}</span>
          </div>
          <div class="info-row">
            <span class="info-k">班主任</span>
            <span class="info-v">{{ info.teacher_name || '—' }}</span>
          </div>
          <div class="info-row">
            <span class="info-k">班级简介</span>
            <span class="info-v desc">{{ info.description || '—' }}</span>
          </div>
          <div class="info-row">
            <span class="info-k">班级封面</span>
            <span class="info-v link">
              <a v-if="info.cover_image_url" :href="info.cover_image_url" target="_blank">查看已上传图片</a>
              <span v-else>未设置</span>
            </span>
          </div>
          <div class="info-row">
            <span class="info-k">最后更新</span>
            <span class="info-v">{{ fmt(info.updated_at) || '—' }}</span>
          </div>
        </section>

        <section v-if="showNotes" class="panel cut idbar">
          <div class="panel-h">说明</div>
          <ul class="notes">
            <li>本页展示全班共享的班级配置，所有登录成员均可查看。</li>
            <li>仅班主任可编辑班级名称、简介、封面与班主任归属。</li>
            <li>封面支持直接上传图片（png/jpg/gif/webp/bmp，≤5MB）；未上传则使用默认银蓝面板。</li>
          </ul>
          <div class="hint-status">
            你的身份：<b :class="{ teacher: auth.isTeacher }">{{ auth.displayRole }}</b>
            <span v-if="!auth.isTeacher" class="ro">· 只读</span>
          </div>
        </section>
      </div>
    </div>
    <div v-else class="empty">
      尚未设置班级信息<span v-if="auth.isTeacher">，点右上角「编辑班级信息」创建一条。</span>
    </div>

    <el-dialog v-model="editDialog" title="编辑班级信息" width="540px">
      <el-form label-width="88px">
        <el-form-item label="班级名称">
          <el-input v-model="form.name" placeholder="例如：计算机 2301 班" />
        </el-form-item>
        <el-form-item label="班级简介">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="一句话介绍班级"
          />
        </el-form-item>
        <el-form-item label="班级封面">
          <div class="cover-editor">
            <div class="cover-preview" :style="previewStyle">
              <span v-if="!info?.cover_image_url">未设置封面</span>
            </div>
            <div class="cover-actions">
              <el-upload
                :show-file-list="false"
                accept="image/png,image/jpeg,image/gif,image/webp,image/bmp"
                :before-upload="beforeCoverUpload"
                :http-request="uploadCover"
              >
                <el-button type="primary" plain round :loading="uploading">选择图片上传</el-button>
              </el-upload>
              <el-button
                v-if="info?.cover_image_url"
                text
                :disabled="uploading"
                @click="removeCover"
              >移除封面</el-button>
              <div class="cover-tip">上传后立即生效，≤5MB</div>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="班主任">
          <el-select v-model="form.teacher_id" style="width: 100%" clearable placeholder="选择班主任">
            <el-option
              v-for="m in members"
              :key="m.id"
              :label="`${m.name}（${m.student_no}）`"
              :value="m.id"
            />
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
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/utils/request'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const showNotes = ref(false)
const info = ref(null)
const members = ref([])
const editDialog = ref(false)
const saving = ref(false)
const uploading = ref(false)
const form = ref({ name: '', description: '', teacher_id: null })

const coverStyle = computed(() =>
  info.value?.cover_image_url ? { backgroundImage: `url("${info.value.cover_image_url}")` } : {}
)
const previewStyle = computed(() =>
  info.value?.cover_image_url ? { backgroundImage: `url("${info.value.cover_image_url}")` } : {}
)

async function load() {
  const res = await api.get('/class/info')
  if (res.code === 0) info.value = res.data
  if (auth.isTeacher) {
    const mr = await api.get('/class/members')
    if (mr.code === 0) members.value = mr.data
  }
}

function openEdit() {
  form.value = {
    name: info.value?.name || '',
    description: info.value?.description || '',
    teacher_id: info.value?.teacher_id ?? null,
  }
  editDialog.value = true
}

function beforeCoverUpload(file) {
  const allowed = ['image/png', 'image/jpeg', 'image/gif', 'image/webp', 'image/bmp']
  if (!allowed.includes(file.type)) {
    ElMessage.error('仅支持 png/jpg/gif/webp/bmp 图片')
    return false
  }
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.error('图片不能超过 5MB')
    return false
  }
  return true
}

async function uploadCover(options) {
  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', options.file)
    const res = await api.post('/class/cover', fd)
    if (res.code === 0) {
      ElMessage.success('封面已上传')
      await load()
    } else {
      ElMessage.error(res.msg || '上传失败')
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.msg || '上传失败')
  } finally {
    uploading.value = false
  }
}

async function removeCover() {
  uploading.value = true
  try {
    const res = await api.delete('/class/cover')
    if (res.code === 0) {
      ElMessage.success('封面已移除')
      await load()
    } else {
      ElMessage.error(res.msg || '移除失败')
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.msg || '移除失败')
  } finally {
    uploading.value = false
  }
}

async function saveEdit() {
  if (!form.value.name.trim()) {
    ElMessage.warning('班级名称不能为空')
    return
  }
  saving.value = true
  try {
    const res = await api.put('/class/info', {
      name: form.value.name.trim(),
      description: form.value.description,
      teacher_id: form.value.teacher_id,
    })
    if (res.code === 0) {
      ElMessage.success('班级信息已更新')
      editDialog.value = false
      await load()
    } else {
      ElMessage.error(res.msg || '保存失败')
    }
  } finally {
    saving.value = false
  }
}

function fmt(s) {
  return s ? s.replace('T', ' ').slice(0, 16) : ''
}

onMounted(load)
</script>

<style scoped>
.head-actions { display: flex; gap: 10px; align-items: center; }
.settings-wrap { display: flex; flex-direction: column; gap: 18px; }
.cover {
  position: relative;
  min-height: 180px;
  background-color: var(--panel-2);
  background-size: cover;
  background-position: center;
  border: 1px solid var(--line);
  display: flex;
  align-items: flex-end;
}
.cover-mask {
  width: 100%;
  padding: 26px 28px;
  background: linear-gradient(0deg, rgba(9, 11, 15, .88), rgba(9, 11, 15, .1));
}
.cover-name { font-size: 24px; font-weight: 700; letter-spacing: 2px; }
.cover-sub { color: var(--silver); font-size: 13px; margin-top: 6px; }
.info-row {
  display: flex; gap: 16px;
  padding: 11px 0;
  border-bottom: 1px solid var(--line-soft);
  font-size: 13px;
}
.info-row:last-child { border-bottom: none; }
.info-k { width: 88px; flex: none; color: var(--muted); }
.info-v { color: var(--text); word-break: break-word; }
.info-v.desc { white-space: pre-wrap; }
.info-v.link { color: var(--accent-2); font-size: 12px; }
.info-v.link a { color: inherit; text-decoration: none; border-bottom: 1px dashed currentColor; }
.cover-editor { display: flex; gap: 14px; align-items: stretch; width: 100%; }
.cover-preview {
  width: 150px; height: 84px; flex: none;
  border: 1px solid var(--line); border-radius: 8px;
  background-color: var(--panel-2); background-size: cover; background-position: center;
  display: flex; align-items: center; justify-content: center;
  color: var(--muted); font-size: 11px;
}
.cover-actions { display: flex; flex-direction: column; align-items: flex-start; gap: 8px; justify-content: center; }
.cover-tip { color: var(--muted); font-size: 11px; }
.notes { margin: 0; padding-left: 18px; color: var(--text-2); font-size: 13px; line-height: 1.9; }
.hint-status { margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--line-soft); font-size: 13px; color: var(--text-2); }
.hint-status b { color: var(--text); }
.hint-status b.teacher { color: var(--accent); }
.hint-status .ro { color: var(--muted); }
</style>
