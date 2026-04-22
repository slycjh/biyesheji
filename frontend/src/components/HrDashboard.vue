<script setup>
import { ref } from "vue";
import { ElMessage } from 'element-plus';
import {
  Plus,
  Briefcase,
  Refresh,
  DataAnalysis,
  Location,
  UserFilled,
  SwitchButton,
  Sunny,
  MagicStick,
  Delete,
  ChatDotRound,
  Edit
} from "@element-plus/icons-vue";

const props = defineProps({
  jobs: { type: Array, default: () => [] },
  matches: { type: Array, default: () => [] },
  user: { type: Object, default: () => ({}) },
  loading: { type: Boolean, default: false }
});

const emit = defineEmits(["create-job", "refresh", "logout", "delete-job", "delete-match", "invite-match", "update-job"]);

const activeMenu = ref("jobs");

const initiateChat = (row) => {
  emit('invite-match', row.id, () => {
    ElMessage.success(`已向候选人 ${row.candidate_name || '该候选人'} 发送进一步沟通邀请`);
    row.is_invited = true;
  });
};

const themeMode = ref(localStorage.getItem("theme-mode") || "light");
if (themeMode.value === "dark") {
  document.body.classList.add("dark-theme");
}

function toggleTheme() {
  themeMode.value = themeMode.value === "light" ? "dark" : "light";
  document.body.classList.toggle("dark-theme", themeMode.value === "dark");
  localStorage.setItem("theme-mode", themeMode.value);
}

const jobForm = ref({
  title: "",
  description: "",
  required_skills: "",
  location: "远程 / 全国",
  salary_range: "",
  experience: "",
  education: ""
});

function submitJob() {
  emit("create-job", { ...jobForm.value }, () => {
    jobForm.value = { 
        title: "", description: "", required_skills: "", location: "远程 / 全国",
        salary_range: "", experience: "", education: ""
    };
  });
}

const interviewDialogVisible = ref(false);
const activeInterviewRecord = ref(null);

function viewInterviewRecord(record) {
  activeInterviewRecord.value = record;
  interviewDialogVisible.value = true;
}
// 编辑岗位相关状态
const editDialogVisible = ref(false);
const editingJobId = ref(null);
const editJobForm = ref({
  title: "", description: "", required_skills: "",
  location: "", salary_range: "", experience: "", education: ""
});

// 打开编辑弹窗并回填数据
function openEditDialog(row) {
  editingJobId.value = row.id;
  // 浅拷贝数据，防止在未保存时直接修改了表格里的数据
  editJobForm.value = { ...row };
  editDialogVisible.value = true;
}

// 提交编辑数据
function submitEditJob() {
  emit("update-job", editingJobId.value, { ...editJobForm.value }, () => {
    editDialogVisible.value = false;
  });
}
</script>

<template>
  <div class="page-shell">
    <aside class="side-nav">
      <div class="brand-panel">
        <div class="brand-icon">HR</div>
        <div class="brand-meta">
          <div class="brand-title">岗位管理中心</div>
        </div>
      </div>

      <nav class="nav-list">
        <button class="nav-item" :class="{ active: activeMenu === 'jobs' }" @click="activeMenu = 'jobs'">
          <el-icon><Briefcase /></el-icon>
          <span>岗位管理</span>
        </button>
        <button class="nav-item" :class="{ active: activeMenu === 'overview' }" @click="activeMenu = 'overview'">
          <el-icon><UserFilled /></el-icon>
          <span>候选概览</span>
        </button>
      </nav>

      <div class="side-card">
        <div class="side-card-title">系统数据</div>
        <div class="side-stat"><span>在线职位</span><strong>{{ props.jobs.length }}</strong></div>
        <div class="side-stat"><span>候选匹配</span><strong>{{ props.matches.length }}</strong></div>
        <div class="side-stat"><span>当前状态</span><strong>运行中</strong></div>
      </div>

      <div class="user-card">
        <div class="user-row">
          <el-avatar :size="36" class="user-avatar">{{ props.user?.username?.[0] || 'U' }}</el-avatar>
          <div class="user-meta">
            <div class="user-name">{{ props.user?.username }}</div>
          </div>
        </div>
        <div class="user-actions mt-12">
          <el-button class="action-btn-side w-full" type="primary" @click="toggleTheme">
            <el-icon><MagicStick v-if="themeMode === 'dark'" /><Sunny v-else /></el-icon>
            <span>{{ themeMode === 'dark' ? '浅色' : '深色' }}</span>
          </el-button>
          <el-button class="action-btn-side w-full" type="danger" @click="$emit('logout')" style="margin-left: 0;">
            <el-icon><SwitchButton /></el-icon>
            <span>退出系统</span>
          </el-button>
        </div>
      </div>
    </aside>

    <main class="main-panel">
      <!-- 岗位管理页面 -->
      <el-row :gutter="24" v-if="activeMenu === 'jobs'">
        <el-col :span="24">
          <el-card shadow="never" class="glass-card mb-24">
            <template #header>
              <div class="card-title-flex">
                <el-icon><Plus /></el-icon>
                <span>发布新职位</span>
              </div>
            </template>
            <el-form label-position="top">
              <el-row :gutter="20">
                <el-col :span="10">
                  <el-form-item label="职位标题">
                    <el-input v-model="jobForm.title" placeholder="如：高级前端开发工程师" />
                  </el-form-item>
                </el-col>
                <el-col :span="14">
                  <el-form-item label="核心技能要求">
                    <el-input v-model="jobForm.required_skills" placeholder="使用逗号分隔，如：Vue3, Vite, Three.js" />
                  </el-form-item>
                </el-col>
              </el-row>
              
              <el-row :gutter="20">
                <el-col :span="6">
                  <el-form-item label="工作地点">
                    <el-input v-model="jobForm.location" :prefix-icon="Location" placeholder="如：北京/远程" />
                  </el-form-item>
                </el-col>
                <el-col :span="6">
                  <el-form-item label="薪资范围">
                    <el-input v-model="jobForm.salary_range" placeholder="如：15k-30k" />
                  </el-form-item>
                </el-col>
                <el-col :span="6">
                  <el-form-item label="经验要求">
                    <el-input v-model="jobForm.experience" placeholder="如：3-5年" />
                  </el-form-item>
                </el-col>
                <el-col :span="6">
                  <el-form-item label="学历要求">
                    <el-input v-model="jobForm.education" placeholder="如：本科及以上" />
                  </el-form-item>
                </el-col>
              </el-row>

              <el-row :gutter="20" style="align-items: flex-end;">
                <el-col :span="20">
                  <el-form-item label="职位详细描述" style="margin-bottom: 0;">
                    <el-input v-model="jobForm.description" type="textarea" :rows="2" placeholder="请详细说明职位职责与要求..." resize="none" />
                  </el-form-item>
                </el-col>
                <el-col :span="4">
                  <el-form-item style="margin-bottom: 0;">
                    <el-button type="primary" :loading="props.loading" @click="submitJob" style="width: 100%; height: 53px; border-radius: 8px;">
                      <el-icon class="mr-4"><Plus /></el-icon> 立即发布
                    </el-button>
                  </el-form-item>
                </el-col>
              </el-row>
            </el-form>
          </el-card>
        </el-col>

        <el-col :span="24">
          <el-card shadow="never" class="glass-card mb-24">
            <template #header>
              <div class="card-title-flex space-between">
                <div class="flex-center">
                  <el-icon class="mr-8"><Briefcase /></el-icon>
                  <span>管理中的职位</span>
                </div>
                <el-button link type="primary" @click="$emit('refresh')" :loading="props.loading">
                  <el-icon class="mr-4"><Refresh /></el-icon> 刷新数据
                </el-button>
              </div>
            </template>
            <el-table :data="props.jobs" stripe style="width: 100%">
              <el-table-column prop="title" label="职位名称" min-width="160">
                <template #default="{ row }">
                  <span class="job-title-row">{{ row.title }}</span>
                  <div class="job-meta-row mt-4" style="font-size: 12px; color: var(--text-muted);">
                    <span v-if="row.salary_range">{{ row.salary_range }} · </span>
                    <span v-if="row.experience">{{ row.experience }} · </span>
                    <span v-if="row.education">{{ row.education }}</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column prop="location" label="地点" width="120" />
              <el-table-column label="技能标签" min-width="200">
                <template #default="{ row }">
                  <el-tag v-for="s in (row.required_skills || '').split(',')" :key="s" size="small" class="mr-4 mb-4">
                    {{ s }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="120" align="center">
                <template #default="{ row }">
                  <div style="display: flex; gap: 8px; justify-content: center;">
                    <el-button circle plain type="primary" size="small" @click="openEditDialog(row)">
                      <el-icon><Edit /></el-icon>
                    </el-button>

                    <el-popconfirm title="确定删除此职位及其匹配记录？" @confirm="$emit('delete-job', row.id)" width="220">
                      <template #reference>
                        <el-button circle plain type="danger" size="small"><el-icon><Delete /></el-icon></el-button>
                      </template>
                    </el-popconfirm>
                  </div>
                </template>
              </el-table-column>

            </el-table>
          </el-card>
        </el-col>
      </el-row>

      <!-- 候选概览页面 -->
      <div v-if="activeMenu === 'overview'" class="animate__animated animate__fadeIn">
        <el-card shadow="never" class="glass-card h-full">
          <template #header>
            <div class="card-title-flex space-between">
              <div class="card-title-flex">
                <el-icon class="mr-8"><UserFilled /></el-icon>
                <span>候选人档案与综合概览</span>
              </div>
              <el-button link type="primary" @click="$emit('refresh')" :loading="props.loading">
                <el-icon class="mr-4"><Refresh /></el-icon> 刷新数据
              </el-button>
            </div>
          </template>
            <el-table :data="props.matches" stripe style="width: 100%; table-layout: fixed;">
              <el-table-column label="候选人信息" width="180">
                <template #default="{ row }">
                  <div class="candidate-cell">
                    <el-avatar :size="32" class="mr-8">{{ row.candidate_name?.[0] || 'U' }}</el-avatar>
                    <div class="name-info">
                      <div class="name">{{ row.candidate_name }}</div>
                      <div class="sub">{{ row.resume_name }}</div>
                    </div>
                  </div>
                </template>
              </el-table-column>
              <el-table-column prop="job_title" label="匹配职位" width="160" />
              <el-table-column label="匹配度" width="100" align="center">
                <template #default="{ row }">
                  <div class="match-wrap">
                    <div class="score-badge" :class="row.score >= 80 ? 'high' : row.score >= 60 ? 'mid' : 'low'">
                      {{ row.score }}
                    </div>
                  </div>
                </template>
              </el-table-column>
              <el-table-column prop="hr_summary" label="AI 背调研判" min-width="400">
                <template #default="{ row }">
                   <div style="margin: 12px 0; padding: 14px 18px 14px 44px; background: rgba(79, 70, 229, 0.04); border-radius: 10px; border: 1px solid rgba(79, 70, 229, 0.15); font-size: 13px; line-height: 1.65; color: var(--text-main); white-space: pre-wrap; position: relative; transition: all 0.3s ease;" onmouseover="this.style.background='rgba(79, 70, 229, 0.08)'" onmouseout="this.style.background='rgba(79, 70, 229, 0.04)'">
                      <el-icon style="position: absolute; top: 16px; left: 16px; color: var(--el-color-primary); font-size: 18px;"><Monitor /></el-icon>
                      {{ row.hr_summary }}
                   </div>
                </template>
              </el-table-column>
              <el-table-column label="管理操作" width="160" align="center">
                <template #default="{ row }">
                  <div style="display: flex; gap: 8px; justify-content: center;">
                    <el-tooltip :content="row.interview_record ? '查看候选人模拟面试记录' : '暂无模拟面试记录'" placement="top">
                      <el-button circle type="success" plain size="small" :disabled="!row.interview_record" @click="viewInterviewRecord(row.interview_record)">
                        <el-icon><DataAnalysis /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-tooltip :content="row.is_invited ? '已发出通讯邀约' : '发起进一步交流'" placement="top">
                      <el-button circle :type="row.is_invited ? 'info' : 'primary'" :disabled="row.is_invited" size="small" @click="initiateChat(row)">
                        <el-icon><ChatDotRound /></el-icon>
                      </el-button>
                    </el-tooltip>
                    <el-popconfirm title="确定彻底移除该候选档案？" @confirm="$emit('delete-match', row.id)" width="220">
                      <template #reference>
                        <el-button circle plain type="danger" size="small"><el-icon><Delete /></el-icon></el-button>
                      </template>
                    </el-popconfirm>
                  </div>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </div>

      <el-dialog v-model="interviewDialogVisible" title="候选人深度模拟面试档案" width="600px" append-to-body teleported>
        <div class="target-dialog-body" v-if="activeInterviewRecord">
           <div style="margin-bottom: 24px; text-align: center;">
             <div style="font-size: 14px; color: var(--text-muted); margin-bottom: 8px;">综合得分评定</div>
             <div class="score-badge" :class="activeInterviewRecord.score >= 80 ? 'high' : activeInterviewRecord.score >= 60 ? 'mid' : 'low'" style="font-size: 32px; padding: 12px 24px; display: inline-flex; width: auto; height: auto;">
                {{ activeInterviewRecord.score > 0 ? activeInterviewRecord.score : '无评估成绩' }}
             </div>
           </div>
           
           <div style="font-size: 14px; font-weight: bold; margin-bottom: 12px; color: var(--text-main);">AI 全栈面评报告：</div>
           <div style="padding: 16px; background: rgba(79, 70, 229, 0.05); border-radius: 12px; border: 1px solid rgba(79, 70, 229, 0.1); line-height: 1.6; color: var(--text-main); font-size: 14px; white-space: pre-wrap;">
              {{ activeInterviewRecord.feedback || '该对局被强制中止或未生成完整反馈评估' }}
           </div>
           <div style="margin-top: 16px; font-size: 12px; color: var(--text-muted); text-align: right;">
             面试记录时间: {{ new Date(activeInterviewRecord.created_at).toLocaleString() }}
           </div>
        </div>
        <template #footer>
          <el-button @click="interviewDialogVisible = false">关闭窗口</el-button>
        </template>
      </el-dialog>
      <el-dialog v-model="editDialogVisible" title="编辑职位信息" width="650px" append-to-body teleported>
      <el-form label-position="top">
        <el-row :gutter="20">
          <el-col :span="10">
            <el-form-item label="职位标题">
              <el-input v-model="editJobForm.title" />
            </el-form-item>
          </el-col>
          <el-col :span="14">
            <el-form-item label="核心技能要求">
              <el-input v-model="editJobForm.required_skills" placeholder="使用逗号分隔" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="6">
            <el-form-item label="工作地点">
              <el-input v-model="editJobForm.location" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="薪资范围">
              <el-input v-model="editJobForm.salary_range" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="经验要求">
              <el-input v-model="editJobForm.experience" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="学历要求">
              <el-input v-model="editJobForm.education" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="职位详细描述" style="margin-bottom: 0;">
              <el-input v-model="editJobForm.description" type="textarea" :rows="4" resize="none" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="props.loading" @click="submitEditJob">保存修改</el-button>
      </template>
    </el-dialog>
    </main>
  </div>
</template>

<style scoped>
.page-shell {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 24px;
}

.side-nav {
  position: sticky;
  top: 1rem;
  height: calc(100vh - 2rem);
  background: linear-gradient(180deg, rgba(255,255,255,0.96), rgba(240,253,244,0.95));
  border-radius: 26px;
  padding: 20px;
  box-shadow: 0 20px 60px rgba(148, 163, 184, 0.18);
  border: 1px solid rgba(226, 232, 240, 0.9);
  display: flex;
  flex-direction: column;
}

.brand-panel {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 8px 18px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.18);
  margin: 0 2px;
}

.brand-icon {
  width: 44px;
  height: 44px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #34d399, #38bdf8);
  color: white;
  font-weight: 900;
}

.brand-title { font-weight: 800; color: var(--text-main); }
.brand-subtitle { font-size: 12px; color: var(--text-muted); margin-top: 2px; }

.nav-list { display: grid; gap: 10px; margin: 16px 0; padding: 0 2px; }
.nav-item {
  display: flex; align-items: center; gap: 10px; width: 100%;
  border: none; border-radius: 16px; padding: 14px 18px; background: transparent;
  color: var(--text-main); cursor: pointer; text-align: left; transition: .2s ease;
}
.nav-item.active, .nav-item:hover {
  background: linear-gradient(135deg, rgba(52,211,153,.18), rgba(56,189,248,.18));
  color: #0f766e; transform: translateX(2px);
}

.side-card {
  background: linear-gradient(180deg, rgba(236,253,245,.9), rgba(255,255,255,.95));
  border-radius: 18px;
  padding: 16px;
  border: 1px solid rgba(167, 243, 208, .8);
  margin: 0 2px;
}
.side-card-title { font-weight: 800; margin-bottom: 10px; color: var(--primary); }
.side-stat { display: flex; justify-content: space-between; padding: 8px 0; color: var(--text-main); }

.user-card {
  margin-top: auto;
  padding: 16px 18px;
  border-radius: 20px;
  background: linear-gradient(180deg, rgba(236,253,245,.95), rgba(255,255,255,.98));
  border: 1px solid rgba(167, 243, 208, .8);
  box-shadow: 0 10px 24px rgba(148, 163, 184, 0.12);
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: stretch;
  margin-left: 2px;
  margin-right: 2px;
}
.user-row {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: 12px;
  width: 100%;
  align-items: center;
}
.user-avatar {
  flex-shrink: 0;
  background: linear-gradient(135deg, #34d399, #38bdf8);
  color: white;
}
.user-meta {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}
.user-name {
  font-weight: 800;
  color: var(--text-main);
  line-height: 1.1;
}
.user-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.action-btn-side {
  height: 38px;
  border-radius: 12px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.logout-btn-side {
  display: none;
}

.main-panel { min-width: 0; }
.flex-center { display: flex; align-items: center; }
.card-title-flex { display: flex; align-items: center; gap: 8px; font-weight: 700; color: var(--text-main); }
.card-title-flex.space-between { justify-content: space-between; }
.w-full { width: 100%; }
.mr-4 { margin-right: 4px; }
.mr-8 { margin-right: 8px; }
.mb-12 { margin-bottom: 0.75rem; }
.mt-12 { margin-top: 0.75rem; }
.stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.stat-item { padding: 1.5rem; text-align: center; }
.stat-item .val { font-size: 2rem; font-weight: 800; color: var(--primary); line-height: 1; margin-bottom: 4px; }
.stat-item .lab { font-size: 0.85rem; color: var(--text-muted); font-weight: 600; }
.job-title-row { color: var(--text-main); font-weight: 700; }
.candidate-cell { display: flex; align-items: center; }
.name-info .name { font-weight: 700; font-size: 0.95rem; }
.name-info .sub { font-size: 0.75rem; color: var(--text-muted); }
.score-badge { width: 50px; height: 50px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 0.95rem; }
.score-badge.high { background: #ecfdf5; color: #059669; border: 1px solid #10b98133; }
.score-badge.mid { background: #fffbeb; color: #d97706; border: 1px solid #f59e0b33; }
.score-badge.low { background: #fef2f2; color: #dc2626; border: 1px solid #ef444433; }
.match-wrap { display: flex; flex-direction: column; align-items: center; }

@media (max-width: 1100px) {
  .page-shell { grid-template-columns: 1fr; }
  .side-nav { position: relative; top: 0; height: auto; }
}
</style>
