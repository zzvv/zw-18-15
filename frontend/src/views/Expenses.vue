<template>
  <div>
    <div class="toolbar">
      <el-button type="primary" @click="openCreateDialog()" v-if="isOnlySubmitter">新增费用</el-button>
      <el-select v-model="filterStatus" placeholder="状态筛选" clearable style="width: 140px; margin-left: 12px;">
        <el-option label="草稿" value="draft" />
        <el-option label="已提交" value="submitted" />
        <el-option label="已通过" value="approved" />
        <el-option label="已驳回" value="rejected" />
        <el-option label="已归档" value="archived" />
      </el-select>
      <el-select v-model="filterType" placeholder="费用类型" clearable style="width: 140px; margin-left: 12px;">
        <el-option label="加油" value="fuel" />
        <el-option label="维修" value="repair" />
        <el-option label="保险" value="insurance" />
        <el-option label="过路费" value="toll" />
        <el-option label="停车费" value="parking" />
        <el-option label="其他" value="other" />
      </el-select>
    </div>

    <el-alert
      v-if="isOnlySubmitter"
      type="info"
      :closable="false"
      show-icon
      style="margin-bottom: 12px;"
      title="费用录入须知"
      description="请准确录入费用信息，提交后将由财务审核。如被驳回，请根据驳回原因补充说明后重新提交。"
    />
    <el-alert
      v-if="isFinance"
      type="warning"
      :closable="false"
      show-icon
      style="margin-bottom: 12px;"
      title="财务审核工作台"
      description="您当前为财务审核角色，请认真核对费用信息，可审核通过或驳回（需填写原因）。已通过的费用由管理员进行归档。"
    />
    <el-alert
      v-if="isAdmin"
      type="error"
      :closable="false"
      show-icon
      style="margin-bottom: 12px;"
      title="管理员工作台"
      description="您拥有最高管理权限，可审核费用，可编辑删除异常数据，已通过的费用由您进行归档。请谨慎操作。"
    />

    <el-table :data="filteredList" size="small" border>
      <el-table-column prop="vehicle" label="车辆" width="110">
        <template #default="{ row }">{{ row.vehicle?.plate_no || '-' }}</template>
      </el-table-column>
      <el-table-column prop="expense_type" label="类型" width="80">
        <template #default="{ row }">{{ typeLabel(row.expense_type) }}</template>
      </el-table-column>
      <el-table-column prop="amount" label="金额" width="90">
        <template #default="{ row }">¥{{ row.amount }}</template>
      </el-table-column>
      <el-table-column prop="date" label="日期" width="100">
        <template #default="{ row }">{{ fmtDate(row.date) }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="submitter" label="提交人" width="90">
        <template #default="{ row }">{{ row.submitter?.real_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
      <el-table-column label="操作" width="300" fixed="right">
        <template #default="{ row }">
          <el-button size="small" link type="primary" @click="viewDetail(row)">详情</el-button>

          <template v-if="showEditButton(row)">
            <el-button size="small" link type="primary" @click="openEditDialog(row)">
              {{ row.status === 'rejected' ? '补充说明' : '编辑' }}
            </el-button>
          </template>

          <template v-if="showDeleteButton(row)">
            <el-button size="small" link type="danger" @click="handleDelete(row)">删除</el-button>
          </template>

          <template v-if="showSubmitButton(row)">
            <el-button size="small" link type="success" @click="handleSubmit(row)">
              {{ row.status === 'rejected' ? '重新提交' : '提交审核' }}
            </el-button>
          </template>

          <template v-if="showApproveButtons(row)">
            <el-button size="small" link type="success" @click="handleApprove(row)">审核通过</el-button>
            <el-button size="small" link type="danger" @click="openRejectDialog(row)">驳回</el-button>
          </template>

          <template v-if="showArchiveButton(row)">
            <el-button size="small" link type="info" @click="handleArchive(row)">归档</el-button>
          </template>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="480px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="车辆">
          <el-select v-model="form.vehicle_id" style="width: 100%" :disabled="!isEditing">
            <el-option v-for="v in vehicles" :key="v.id" :label="v.plate_no" :value="v.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="费用类型">
          <el-select v-model="form.expense_type" style="width: 100%" :disabled="!isEditing">
            <el-option label="加油" value="fuel" />
            <el-option label="维修" value="repair" />
            <el-option label="保险" value="insurance" />
            <el-option label="过路费" value="toll" />
            <el-option label="停车费" value="parking" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="金额">
          <el-input v-model="form.amount" type="number" :disabled="!isEditing" />
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker v-model="form.date" type="date" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%" :disabled="!isEditing" />
        </el-form-item>
        <el-form-item label="里程">
          <el-input v-model="form.mileage" type="number" :disabled="!isEditing" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" :disabled="!isEditing" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">关闭</el-button>
        <el-button v-if="isEditing" type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="rejectDialogVisible" title="驳回费用申请" width="450px">
      <el-alert
        type="warning"
        :closable="false"
        show-icon
        style="margin-bottom: 16px;"
        title="请填写驳回原因"
        description="提交人将看到此原因，并可根据您的意见补充说明后重新提交。"
      />
      <el-form label-width="80px">
        <el-form-item label="驳回原因" required>
          <el-input v-model="rejectReason" type="textarea" :rows="5" placeholder="请详细说明驳回原因，如：缺少发票、金额不符、日期有误等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmReject">确认驳回</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="费用详情" width="600px">
      <el-descriptions :column="2" border size="small" v-if="currentExpense">
        <el-descriptions-item label="车辆">{{ currentExpense.vehicle?.plate_no || '-' }}</el-descriptions-item>
        <el-descriptions-item label="类型">{{ typeLabel(currentExpense.expense_type) }}</el-descriptions-item>
        <el-descriptions-item label="金额">¥{{ currentExpense.amount }}</el-descriptions-item>
        <el-descriptions-item label="日期">{{ fmtDate(currentExpense.date) }}</el-descriptions-item>
        <el-descriptions-item label="里程">{{ currentExpense.mileage || '-' }} 公里</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(currentExpense.status)">{{ statusLabel(currentExpense.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="提交人">{{ currentExpense.submitter?.real_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="审核人">{{ currentExpense.reviewer?.real_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="提交时间">{{ fmtDateTime(currentExpense.submitted_at) }}</el-descriptions-item>
        <el-descriptions-item label="审核时间">{{ fmtDateTime(currentExpense.reviewed_at) }}</el-descriptions-item>
        <el-descriptions-item label="归档时间">{{ fmtDateTime(currentExpense.archived_at) }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ fmtDateTime(currentExpense.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ currentExpense.remark || '-' }}</el-descriptions-item>
        <el-descriptions-item label="驳回原因" :span="2" v-if="currentExpense.reject_reason">
          <el-alert type="error" :closable="false" show-icon :title="currentExpense.reject_reason" />
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>

        <template v-if="showEditButton(currentExpense)">
          <el-button type="primary" @click="editFromDetail">
            {{ currentExpense.status === 'rejected' ? '补充说明' : '编辑' }}
          </el-button>
        </template>

        <template v-if="showSubmitButton(currentExpense)">
          <el-button type="success" @click="submitFromDetail">
            {{ currentExpense.status === 'rejected' ? '重新提交' : '提交审核' }}
          </el-button>
        </template>

        <template v-if="showApproveButtons(currentExpense)">
          <el-button type="success" @click="approveFromDetail">审核通过</el-button>
          <el-button type="danger" @click="rejectFromDetail">驳回</el-button>
        </template>

        <template v-if="showArchiveButton(currentExpense)">
          <el-button type="info" @click="archiveFromDetail">归档</el-button>
        </template>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listExpenses, createExpense, updateExpense, deleteExpense, submitExpense, approveExpense, rejectExpense, archiveExpense } from '../api/expense.js'
import { listVehicles } from '../api/vehicle.js'
import { useUserStore } from '../stores/user.js'

const userStore = useUserStore()
const list = ref([])
const vehicles = ref([])
const filterType = ref('')
const filterStatus = ref('')
const dialogVisible = ref(false)
const rejectDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const form = ref({})
const isEditing = ref(false)
const dialogTitle = ref('')
const editId = ref(null)
const rejectReason = ref('')
const currentExpense = ref(null)

const isAdmin = computed(() => userStore.isAdmin)
const isFinance = computed(() => userStore.isFinance)
const isReviewer = computed(() => isAdmin.value || isFinance.value)
const isOnlySubmitter = computed(() => !isReviewer.value)

const filteredList = computed(() => {
  let result = list.value
  if (filterType.value) {
    result = result.filter(e => e.expense_type === filterType.value)
  }
  if (filterStatus.value) {
    result = result.filter(e => e.status === filterStatus.value)
  }
  return result
})

function isOwnExpense(row) {
  return row.submitter_id === userStore.userInfo?.id
}

function showEditButton(row) {
  if (isOnlySubmitter.value) {
    return isOwnExpense(row) && (row.status === 'draft' || row.status === 'rejected')
  }
  if (isAdmin.value) {
    return row.status !== 'archived'
  }
  return false
}

function showDeleteButton(row) {
  if (isOnlySubmitter.value) {
    return isOwnExpense(row) && row.status === 'draft'
  }
  if (isAdmin.value) {
    return true
  }
  return false
}

function showSubmitButton(row) {
  if (!isOnlySubmitter.value) return false
  return isOwnExpense(row) && (row.status === 'draft' || row.status === 'rejected')
}

function showApproveButtons(row) {
  if (!isReviewer.value) return false
  return row.status === 'submitted'
}

function showArchiveButton(row) {
  if (!isAdmin.value) return false
  return row.status === 'approved'
}

function statusLabel(status) {
  const map = {
    draft: '草稿',
    submitted: '已提交',
    approved: '已通过',
    rejected: '已驳回',
    archived: '已归档'
  }
  return map[status] || status
}

function statusType(status) {
  const map = {
    draft: 'info',
    submitted: 'warning',
    approved: 'success',
    rejected: 'danger',
    archived: 'info'
  }
  return map[status] || ''
}

function typeLabel(type) {
  const map = {
    fuel: '加油',
    repair: '维修',
    toll: '过路费',
    parking: '停车费',
    insurance: '保险',
    other: '其他'
  }
  return map[type] || type
}

function fmtDate(d) {
  if (!d) return '-'
  return d.split('T')[0]
}

function fmtDateTime(d) {
  if (!d) return '-'
  return d.replace('T', ' ').substring(0, 16)
}

async function load() {
  list.value = await listExpenses()
  vehicles.value = await listVehicles()
}

function openCreateDialog() {
  form.value = {}
  isEditing.value = true
  dialogTitle.value = '新增费用'
  editId.value = null
  dialogVisible.value = true
}

function openEditDialog(row) {
  form.value = { ...row }
  isEditing.value = true
  dialogTitle.value = row.status === 'rejected' ? '补充说明' : '编辑费用'
  editId.value = row.id
  dialogVisible.value = true
}

async function submitForm() {
  if (editId.value) {
    await updateExpense(editId.value, form.value)
    ElMessage.success('更新成功')
  } else {
    await createExpense(form.value)
    ElMessage.success('创建成功')
  }
  dialogVisible.value = false
  await load()
}

async function handleDelete(row) {
  try {
    const msg = isAdmin.value ? '确定要删除这条费用记录吗？管理员可删除任何状态的记录，此操作不可撤销。' : '确定要删除这条费用记录吗？'
    await ElMessageBox.confirm(msg, '提示', { type: 'warning' })
    await deleteExpense(row.id)
    ElMessage.success('删除成功')
    await load()
  } catch {}
}

async function handleSubmit(row) {
  try {
    const isReSubmit = row.status === 'rejected'
    const msg = isReSubmit
      ? '确定重新提交这条费用记录？将再次进入审核流程。'
      : '确定提交这条费用记录进行审核吗？提交后将无法修改，等待财务审核。'
    await ElMessageBox.confirm(msg, '提示', { type: 'info' })
    await submitExpense(row.id)
    ElMessage.success(isReSubmit ? '重新提交成功，等待财务审核' : '提交成功，等待财务审核')
    await load()
  } catch {}
}

async function handleApprove(row) {
  try {
    await ElMessageBox.confirm('确定审核通过这条费用记录吗？', '提示', { type: 'success' })
    await approveExpense(row.id)
    ElMessage.success('审核通过')
    await load()
  } catch {}
}

function openRejectDialog(row) {
  rejectReason.value = ''
  editId.value = row.id
  rejectDialogVisible.value = true
}

async function confirmReject() {
  if (!rejectReason.value.trim()) {
    ElMessage.warning('请输入驳回原因，以便提交人了解问题并补充说明')
    return
  }
  await rejectExpense(editId.value, { reject_reason: rejectReason.value })
  ElMessage.success('已驳回，提交人将收到驳回原因并可补充说明后重新提交')
  rejectDialogVisible.value = false
  await load()
}

async function handleArchive(row) {
  try {
    await ElMessageBox.confirm('确定归档这条费用记录吗？归档后不可修改。', '提示', { type: 'info' })
    await archiveExpense(row.id)
    ElMessage.success('归档成功')
    await load()
  } catch {}
}

function viewDetail(row) {
  currentExpense.value = row
  detailDialogVisible.value = true
}

function editFromDetail() {
  detailDialogVisible.value = false
  openEditDialog(currentExpense.value)
}

async function submitFromDetail() {
  try {
    const isReSubmit = currentExpense.value.status === 'rejected'
    const msg = isReSubmit
      ? '确定重新提交这条费用记录？将再次进入审核流程。'
      : '确定提交这条费用记录进行审核吗？提交后将无法修改，等待财务审核。'
    await ElMessageBox.confirm(msg, '提示', { type: 'info' })
    await submitExpense(currentExpense.value.id)
    ElMessage.success(isReSubmit ? '重新提交成功，等待财务审核' : '提交成功，等待财务审核')
    detailDialogVisible.value = false
    await load()
  } catch {}
}

async function approveFromDetail() {
  try {
    await ElMessageBox.confirm('确定审核通过这条费用记录吗？', '提示', { type: 'success' })
    await approveExpense(currentExpense.value.id)
    ElMessage.success('审核通过')
    detailDialogVisible.value = false
    await load()
  } catch {}
}

function rejectFromDetail() {
  detailDialogVisible.value = false
  openRejectDialog(currentExpense.value)
}

async function archiveFromDetail() {
  try {
    await ElMessageBox.confirm('确定归档这条费用记录吗？归档后不可修改。', '提示', { type: 'info' })
    await archiveExpense(currentExpense.value.id)
    ElMessage.success('归档成功')
    detailDialogVisible.value = false
    await load()
  } catch {}
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 12px; }
</style>
