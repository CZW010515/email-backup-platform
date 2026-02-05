<template>
  <div class="backup-records">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>备份记录列表</span>
          <el-button type="primary" @click="handleTriggerBackup">
            <el-icon><Plus /></el-icon>
            手动触发备份
          </el-button>
        </div>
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

      <!-- 表格 -->
      <el-table
        :data="records"
        v-loading="loading"
        stripe
        class="full-width-table"
        :header-cell-style="{ 'text-align': 'center' }"
        :cell-style="{ 'text-align': 'center' }"
      >
        <el-table-column prop="id" label="ID" width="100" />
        <el-table-column prop="backup_time" label="备份时间" width="200" :formatter="(row, col, val) => formatDateTime(val)" />
        <el-table-column prop="mail_count" label="邮件数量" width="150" />
        <el-table-column
          prop="backup_size_mb"
          label="备份大小(MB)"
          width="150"
        />
        <el-table-column prop="status" label="状态" width="150">
          <template #default="scope">
            <el-tag
              :type="scope.row.status === 'success' ? 'success' : 'danger'"
            >
              {{ scope.row.status === "success" ? "成功" : "失败" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="encryption_method"
          label="加密方式"
          min-width="120"
        />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="scope">
            <el-button
              type="primary"
              size="small"
              @click="handleViewDetail(scope.row.id)"
            >
              查看详情
            </el-button>
            <el-button
              type="success"
              size="small"
              @click="handleRestore(scope.row.id)"
            >
              恢复
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.per_page"
        :page-sizes="[10, 20, 50, 100]"
        :total="pagination.total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
        class="pagination"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { Plus } from "@element-plus/icons-vue";
import { getBackupRecords, triggerBackup } from "@/api";
import { formatDateTime } from "@/utils/format";

const router = useRouter();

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

// 加载数据
const loadData = async () => {
  loading.value = true;
  try {
    const params = {
      page: pagination.value.page,
      per_page: pagination.value.per_page,
      ...searchForm.value,
    };
    // 移除空值
    Object.keys(params).forEach((key) => {
      if (params[key] === "" || params[key] === null) {
        delete params[key];
      }
    });

    const res = await getBackupRecords(params);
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

// 查询
const handleSearch = () => {
  pagination.value.page = 1;
  loadData();
};

// 重置
const handleReset = () => {
  searchForm.value = {
    status: "",
    start_date: "",
    end_date: "",
  };
  handleSearch();
};

// 分页变化
const handleSizeChange = () => {
  loadData();
};

const handlePageChange = () => {
  loadData();
};

// 查看详情
const handleViewDetail = (id) => {
  router.push(`/backup-records/${id}`);
};

// 恢复
const handleRestore = (id) => {
  router.push(`/backup-records/${id}?action=restore`);
};

// 手动触发备份
const handleTriggerBackup = async () => {
  try {
    await ElMessageBox.confirm("确定要手动触发备份吗？", "提示", {
      confirmButtonText: "确定",
      cancelButtonText: "取消",
      type: "warning",
    });

    const res = await triggerBackup();
    const msg = res.data?.message ?? res.message;
    if (res.data?.status === "no_new_mails") {
      ElMessage.info(msg || "没有新邮件需要备份");
    } else if (res.data?.status === "success") {
      ElMessage.success(msg || "备份完成");
    } else {
      ElMessage.success(msg || "备份任务已完成");
    }
    loadData();
  } catch (error) {
    if (error !== "cancel") {
      const msg = error?.response?.data?.message ?? error?.message ?? "触发备份失败";
      ElMessage.error(msg);
    }
  }
};

onMounted(() => {
  loadData();
});
</script>

<style scoped>
.backup-records {
  padding: 20px;
  width: 100%;
  box-sizing: border-box;
}

.backup-records :deep(.el-card) {
  width: 100%;
}

.backup-records :deep(.el-card__body) {
  width: 100%;
  box-sizing: border-box;
}

.full-width-table {
  width: 100% !important;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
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
