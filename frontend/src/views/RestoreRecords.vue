<template>
  <div class="restore-records">
    <el-card>
      <template #header>
        <span>恢复记录列表</span>
      </template>

      <!-- 筛选条件 -->
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="状态" class="form-item-status">
          <el-select
            v-model="searchForm.status"
            placeholder="请选择状态"
            clearable
          >
            <el-option label="成功" value="success" />
            <el-option label="失败" value="failed" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始日期">
          <el-date-picker
            v-model="searchForm.start_date"
            type="datetime"
            placeholder="选择开始日期"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DDTHH:mm:ss"
            clearable
          />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker
            v-model="searchForm.end_date"
            type="datetime"
            placeholder="选择结束日期"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DDTHH:mm:ss"
            clearable
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">查询</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table
        :data="records"
        v-loading="loading"
        stripe
        class="full-width-table"
        :header-cell-style="{ 'text-align': 'center' }"
        :cell-style="{ 'text-align': 'center' }"
      >
        <el-table-column prop="id" label="ID" width="100" />
        <el-table-column
          prop="backup_record_id"
          label="备份记录ID"
          width="120"
        />
        <el-table-column prop="restore_time" label="恢复时间" width="200" :formatter="(row, col, val) => formatDateTime(val)" />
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
import { formatDateTime } from "@/utils/format";

const loading = ref(false);
const records = ref([]);
const searchForm = ref({
  status: "",
  start_date: "",
  end_date: "",
});
const pagination = ref({
  page: 1,
  per_page: 20,
  total: 0,
});

const loadData = async () => {
  loading.value = true;
  try {
    const params = {
      page: pagination.value.page,
      per_page: pagination.value.per_page,
      ...searchForm.value,
    };
    Object.keys(params).forEach((key) => {
      if (params[key] === "" || params[key] == null) delete params[key];
    });
    const res = await getRestoreRecords(params);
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

const handleSearch = () => {
  pagination.value.page = 1;
  loadData();
};

const handleReset = () => {
  searchForm.value = { status: "", start_date: "", end_date: "" };
  handleSearch();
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

.restore-records :deep(.el-card__body) {
  width: 100%;
  box-sizing: border-box;
}

.full-width-table {
  width: 100% !important;
}

.search-form {
  margin-bottom: 20px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 24px;
}

.search-form :deep(.el-form-item) {
  margin-right: 0;
  margin-bottom: 0;
}

.search-form .form-item-status :deep(.el-select) {
  min-width: 140px;
}

.search-form :deep(.el-date-editor) {
  width: 200px;
}

.pagination {
  margin-top: 20px;
  justify-content: flex-end;
}
</style>
