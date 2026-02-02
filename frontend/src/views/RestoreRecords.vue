<template>
  <div class="restore-records">
    <el-card>
      <template #header>
        <span>恢复记录列表</span>
      </template>

      <el-table
        :header-cell-style="{ 'text-align': 'center' }"
        :cell-style="{ 'text-align': 'center' }"
        :data="records"
        v-loading="loading"
        stripe
      >
        <el-table-column prop="id" label="ID" width="100" />
        <el-table-column
          prop="backup_record_id"
          label="备份记录ID"
          width="120"
        />
        <el-table-column prop="restore_time" label="恢复时间" width="180" />
        <el-table-column prop="restore_user" label="执行用户" width="180" />
        <el-table-column label="恢复邮件数" width="150">
          <template #default="scope">
            {{ scope.row.mail_ids ? scope.row.mail_ids.length : 0 }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="150">
          <template #default="scope">
            <el-tag
              :type="scope.row.status === 'success' ? 'success' : 'danger'"
            >
              {{ scope.row.status === "success" ? "成功" : "失败" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="error_message" label="错误信息" />
      </el-table>

      <!-- 分页 -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.per_page"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadData"
        class="pagination"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { getRestoreRecords } from "@/api";

const loading = ref(false);
const records = ref([]);
const pagination = ref({
  page: 1,
  per_page: 20,
  total: 0,
});

const loadData = async () => {
  loading.value = true;
  try {
    const res = await getRestoreRecords({
      page: pagination.value.page,
      per_page: pagination.value.per_page,
    });
    records.value = res.data.records;
    pagination.value = {
      ...pagination.value,
      ...res.data.pagination,
    };
  } catch (error) {
    ElMessage.error("加载数据失败");
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  loadData();
});
</script>

<style scoped>
.restore-records {
  padding: 20px;
  width: 100%;
  box-sizing: border-box;
}

.restore-records :deep(.el-card) {
  width: 100%;
}

.pagination {
  margin-top: 20px;
  justify-content: flex-end;
}
</style>
