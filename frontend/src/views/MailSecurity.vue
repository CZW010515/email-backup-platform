<template>
  <div class="mail-security">
    <el-card>
      <template #header>
        <span>垃圾邮件拦截</span>
      </template>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="违禁词正则" name="keywords">
          <div class="toolbar">
            <el-button type="primary" @click="openKeywordDialog()">添加规则</el-button>
          </div>
          <el-table
            :data="keywords"
            v-loading="kwLoading"
            stripe
            class="full-width-table"
          >
            <el-table-column prop="id" label="ID" width="72" />
            <el-table-column prop="enabled" label="启用" width="90">
              <template #default="{ row }">
                <el-switch
                  :model-value="row.enabled"
                  :disabled="row._toggling"
                  @change="(v) => toggleKeyword(row, v)"
                />
              </template>
            </el-table-column>
            <el-table-column prop="is_builtin" label="内置" width="80">
              <template #default="{ row }">
                <el-tag v-if="row.is_builtin" type="info" size="small">是</el-tag>
                <span v-else>—</span>
              </template>
            </el-table-column>
            <el-table-column prop="pattern" label="正则" min-width="220" show-overflow-tooltip />
            <el-table-column prop="label" label="说明" min-width="140" show-overflow-tooltip />
            <el-table-column label="操作" width="160" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link @click="openKeywordDialog(row)">编辑</el-button>
                <el-button
                  type="danger"
                  link
                  :disabled="row.is_builtin"
                  @click="removeKeyword(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="发件黑名单" name="blacklist">
          <el-form :inline="true" class="bl-form" @submit.prevent="submitBlacklist">
            <el-form-item label="邮箱">
              <el-input
                v-model="blForm.email"
                placeholder="user@example.com"
                clearable
                style="width: 280px"
              />
            </el-form-item>
            <el-form-item label="备注">
              <el-input v-model="blForm.note" placeholder="可选" clearable style="width: 200px" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="blSubmitting" @click="submitBlacklist">
                添加
              </el-button>
            </el-form-item>
          </el-form>
          <el-table :data="blacklist" v-loading="blLoading" stripe>
            <el-table-column prop="id" label="ID" width="72" />
            <el-table-column prop="email" label="邮箱" min-width="220" />
            <el-table-column prop="note" label="备注" min-width="140" show-overflow-tooltip />
            <el-table-column prop="created_at" label="创建时间" width="200" />
            <el-table-column label="操作" width="100" fixed="right">
              <template #default="{ row }">
                <el-button type="danger" link @click="removeBlacklist(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="拦截记录" name="interceptions">
          <div class="toolbar interception-toolbar">
            <el-button type="danger" plain @click="clearInterceptions">清空记录</el-button>
            <span v-if="intTotal >= 0" class="hint">共 {{ intTotal }} 条</span>
          </div>
          <el-table :data="interceptions" v-loading="intLoading" stripe>
            <el-table-column prop="ts" label="时间" width="200" />
            <el-table-column prop="reason" label="原因" width="100">
              <template #default="{ row }">
                <el-tag :type="row.reason === 'blacklist' ? 'warning' : 'danger'" size="small">
                  {{ row.reason === "blacklist" ? "黑名单" : "违禁词" }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="detail" label="详情" min-width="160" show-overflow-tooltip />
            <el-table-column prop="from" label="发件人" min-width="200" show-overflow-tooltip />
            <el-table-column prop="subject" label="主题" min-width="200" show-overflow-tooltip />
          </el-table>
          <div class="pager-wrap">
            <el-pagination
              v-model:current-page="intPage"
              v-model:page-size="intPageSize"
              :total="intTotal"
              :page-sizes="[20, 50, 100]"
              layout="total, sizes, prev, pager, next"
              @current-change="loadInterceptions"
              @size-change="onIntSizeChange"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog
      v-model="kwDialogVisible"
      :title="kwEditing ? '编辑违禁词规则' : '添加违禁词规则'"
      width="520px"
      destroy-on-close
      @closed="resetKwForm"
    >
      <el-form :model="kwForm" label-width="88px">
        <el-form-item label="正则" required>
          <el-input
            v-model="kwForm.pattern"
            type="textarea"
            :rows="3"
            placeholder="Python re 语法，保存前会校验"
          />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="kwForm.label" maxlength="200" show-word-limit />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="kwForm.enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="kwDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="kwSaving" @click="saveKeyword">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  getSpamKeywords,
  postSpamKeyword,
  putSpamKeyword,
  deleteSpamKeyword,
  getSpamBlacklist,
  postSpamBlacklist,
  deleteSpamBlacklist,
  getSpamInterceptions,
  deleteSpamInterceptions,
} from "@/api";

const activeTab = ref("keywords");
const kwLoading = ref(false);
const keywords = ref([]);
const kwDialogVisible = ref(false);
const kwEditing = ref(null);
const kwForm = ref({ pattern: "", label: "", enabled: true });
const kwSaving = ref(false);

const blLoading = ref(false);
const blacklist = ref([]);
const blForm = ref({ email: "", note: "" });
const blSubmitting = ref(false);

const intLoading = ref(false);
const interceptions = ref([]);
const intTotal = ref(0);
const intPage = ref(1);
const intPageSize = ref(50);

async function loadKeywords() {
  kwLoading.value = true;
  try {
    const res = await getSpamKeywords();
    keywords.value = (res.data || []).map((r) => ({ ...r, _toggling: false }));
  } finally {
    kwLoading.value = false;
  }
}

async function loadBlacklist() {
  blLoading.value = true;
  try {
    const res = await getSpamBlacklist();
    blacklist.value = res.data || [];
  } finally {
    blLoading.value = false;
  }
}

async function loadInterceptions() {
  intLoading.value = true;
  try {
    const offset = (intPage.value - 1) * intPageSize.value;
    const res = await getSpamInterceptions({
      limit: intPageSize.value,
      offset,
    });
    const payload = res.data || {};
    interceptions.value = payload.items || [];
    intTotal.value = payload.total ?? 0;
  } finally {
    intLoading.value = false;
  }
}

function onIntSizeChange() {
  intPage.value = 1;
  loadInterceptions();
}

watch(activeTab, (name) => {
  if (name === "keywords") loadKeywords();
  if (name === "blacklist") loadBlacklist();
  if (name === "interceptions") loadInterceptions();
});

onMounted(() => {
  loadKeywords();
});

function openKeywordDialog(row) {
  kwEditing.value = row || null;
  if (row) {
    kwForm.value = {
      pattern: row.pattern || "",
      label: row.label || "",
      enabled: !!row.enabled,
    };
  } else {
    kwForm.value = { pattern: "", label: "", enabled: true };
  }
  kwDialogVisible.value = true;
}

function resetKwForm() {
  kwEditing.value = null;
  kwForm.value = { pattern: "", label: "", enabled: true };
}

async function saveKeyword() {
  kwSaving.value = true;
  try {
    if (kwEditing.value) {
      await putSpamKeyword(kwEditing.value.id, {
        pattern: kwForm.value.pattern,
        label: kwForm.value.label,
        enabled: kwForm.value.enabled,
      });
      ElMessage.success("已更新");
    } else {
      await postSpamKeyword({
        pattern: kwForm.value.pattern,
        label: kwForm.value.label,
        enabled: kwForm.value.enabled,
      });
      ElMessage.success("已添加");
    }
    kwDialogVisible.value = false;
    await loadKeywords();
  } catch {
    /* 全局拦截已提示 */
  } finally {
    kwSaving.value = false;
  }
}

async function toggleKeyword(row, enabled) {
  const prev = row.enabled;
  row._toggling = true;
  try {
    await putSpamKeyword(row.id, { enabled });
    row.enabled = enabled;
    ElMessage.success("已更新");
  } catch {
    row.enabled = prev;
  } finally {
    row._toggling = false;
  }
}

function removeKeyword(row) {
  ElMessageBox.confirm("确定删除该规则？", "提示", { type: "warning" })
    .then(async () => {
      await deleteSpamKeyword(row.id);
      ElMessage.success("已删除");
      await loadKeywords();
    })
    .catch(() => {});
}

async function submitBlacklist() {
  blSubmitting.value = true;
  try {
    await postSpamBlacklist({
      email: blForm.value.email,
      note: blForm.value.note,
    });
    ElMessage.success("已添加");
    blForm.value = { email: "", note: "" };
    await loadBlacklist();
  } catch {
    /* */
  } finally {
    blSubmitting.value = false;
  }
}

function removeBlacklist(row) {
  ElMessageBox.confirm(`从黑名单移除 ${row.email}？`, "提示", { type: "warning" })
    .then(async () => {
      await deleteSpamBlacklist(row.id);
      ElMessage.success("已删除");
      await loadBlacklist();
    })
    .catch(() => {});
}

function clearInterceptions() {
  ElMessageBox.confirm("确定清空所有拦截记录？此操作不可恢复。", "警告", {
    type: "warning",
  })
    .then(async () => {
      await deleteSpamInterceptions();
      ElMessage.success("已清空");
      intPage.value = 1;
      await loadInterceptions();
    })
    .catch(() => {});
}
</script>

<style scoped>
.mail-security {
  padding: 0;
}
.toolbar {
  margin-bottom: 12px;
}
.interception-toolbar {
  display: flex;
  align-items: center;
  gap: 16px;
}
.hint {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.bl-form {
  margin-bottom: 12px;
}
.pager-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
.full-width-table {
  width: 100%;
}
</style>
