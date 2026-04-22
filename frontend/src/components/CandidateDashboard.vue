<script setup>
import { computed, ref, watch, nextTick } from "vue";
import { ElMessage } from "element-plus";
import {
  Document,
  Search,
  ChatLineRound,
  CirclePlus,
  Star,
  Position,
  Upload,
  DataAnalysis,
  RefreshLeft,
  SwitchButton,
  UserFilled,
  Histogram,
  DataBoard,
  ChatDotRound,
  EditPen,
  Files,
  Histogram as HistoryIcon,
  MagicStick,
  Cpu,
  UploadFilled,
  Back,
  Compass,
  CircleCheck,
  Delete,
  Odometer
} from "@element-plus/icons-vue";
import { api } from "../api";

const props = defineProps({
  jobs: { type: Array, default: () => [] },
  resumes: { type: Array, default: () => [] },
  matches: { type: Array, default: () => [] },
  interviews: { type: Array, default: () => [] },
  user: { type: Object, default: () => ({}) },
  loading: { type: Boolean, default: false },
  token: { type: String, default: "" }
});

const emit = defineEmits([
  "logout", "refresh", "create-resume", "delete-resume", 
  "run-match", "run-match-all", "delete-match", "update-resume",
  "upload-resume", "delete-interview"
]);

const activeInterviewSession = ref(null);
const interviewMessages = ref([]);
const chatInput = ref("");
const sendingChat = ref(false);
const chatScrollRef = ref(null);
const internalLoading = ref(false);

const activeMenu = ref("dashboard");
const historyResumeId = ref("");
const activeResult = ref(null);
const showRanking = ref(false);
const resumeForm = ref({ raw_text: "" });
const matchForm = ref({ resume_id: "", job_id: "" });
const matchingAll = ref(false);
const allMatchesRanking = ref([]);
const interviewForm = ref({ resume_id: "", job_id: "" });
const uploadFileList = ref([]);
const targetDialogVisible = ref(false);
const targetDraft = ref({ resumeId: null, value: "" });

const selectedResume = computed(() => props.resumes.find((r) => String(r.id) === String(matchForm.value.resume_id)) || null);

function toggleTheme() {
  themeMode.value = themeMode.value === "light" ? "dark" : "light";
  document.body.classList.toggle("dark-theme", themeMode.value === "dark");
  localStorage.setItem("theme-mode", themeMode.value);
}

const themeMode = ref(localStorage.getItem("theme-mode") || "light");
if (themeMode.value === "dark") {
  document.body.classList.add("dark-theme");
}

function handleUploadChange(file) {
  uploadFileList.value = [file];
}

function handleUploadRemove() {
  uploadFileList.value = [];
}

function submitUpload() {
  if (!uploadFileList.value.length) return;
  emit("upload-resume", uploadFileList.value[0].raw, () => {
    uploadFileList.value = [];
  });
}

function submitResume() {
  emit("create-resume", { raw_text: resumeForm.value.raw_text }, () => {
    resumeForm.value = { raw_text: "" };
  });
}

function openTargetDialog(row) {
  targetDraft.value = { resumeId: row.id, value: "" };
  targetDialogVisible.value = true;
}

function addTargetPositionFromDialog() {
  const row = props.resumes.find((r) => String(r.id) === String(targetDraft.value.resumeId));
  const value = targetDraft.value.value.trim();
  if (!row || !value) return;
  const current = String(row.target_position || "")
    .split(/[,，]/)
    .map((item) => item.trim())
    .filter(Boolean);
  current.push(value);
  const unique = [...new Set(current)];
  emit("update-resume", row.id, { target_position: unique.join(", ") });
  targetDialogVisible.value = false;
  targetDraft.value = { resumeId: null, value: "" };
}

function deleteResume(id) {
  emit("delete-resume", id);
}

const justTriggered = ref(false)

watch(() => props.matches, (newMatches, oldMatches) => {
  // Only auto-update the dashboard if a NEW match was just added to the list
  if (justTriggered.value && newMatches && newMatches.length > (oldMatches?.length || 0)) {
    activeResult.value = newMatches[0]
    justTriggered.value = false
  }
})

const handleRowClick = (row) => {
  activeResult.value = row
}

function submitMatch() {
  if (!matchForm.value.resume_id || !matchForm.value.job_id) return ElMessage.warning("请先选好简历和岗位");
  emit("run-match", matchForm.value, (result) => {
    activeResult.value = result;
  });
}

function runMatchAll() {
  if (!matchForm.value.resume_id) return ElMessage.warning("请选择要扫描的简历");
  matchingAll.value = true;
  emit("run-match-all", { resume_id: matchForm.value.resume_id }, (results) => {
    allMatchesRanking.value = (results || []).slice(0, 3);
    matchingAll.value = false;
    showRanking.value = true;
    // Removed activeResult assignment to keep analysis board focused only on specific matches
  });
}

const filteredMatches = computed(() => {
  if (!historyResumeId.value) return props.matches;
  return props.matches.filter(m => String(m.resume) === String(historyResumeId.value));
});

function scrollToBottom() {
  nextTick(() => {
    if (chatScrollRef.value) {
      chatScrollRef.value.scrollTop = chatScrollRef.value.scrollHeight;
    }
  });
}

async function startInterviewSession() {
  if (!interviewForm.value.resume_id || !interviewForm.value.job_id) {
    return ElMessage.warning("请选择要进行面试的简历和岗位");
  }
  internalLoading.value = true;
  try {
    const res = await api.startInterview(props.token, {
      resume_id: interviewForm.value.resume_id,
      job_id: interviewForm.value.job_id
    });
    activeInterviewSession.value = res;
    
    let history = res.chat_history;
    if (typeof history === 'string') {
      try { history = JSON.parse(history); } catch (e) { history = []; }
    }
    interviewMessages.value = Array.isArray(history) ? history : [];
    
    chatInput.value = "";
    scrollToBottom();
  } catch (err) {
    ElMessage.error("启动失败：" + err.message);
  } finally {
    internalLoading.value = false;
  }
}

async function sendChatMessage() {
  if (!chatInput.value.trim() || sendingChat.value || !activeInterviewSession.value) return;
  const msg = chatInput.value.trim();
  chatInput.value = "";
  
  // Optimistic update
  interviewMessages.value.push({ role: "user", content: msg });
  scrollToBottom();
  
    sendingChat.value = true;
  try {
    const res = await api.chatInterview(props.token, activeInterviewSession.value.id, { message: msg });
    activeInterviewSession.value = res;
    
    let history = res.chat_history;
    if (typeof history === 'string') {
      try { history = JSON.parse(history); } catch (e) { history = []; }
    }
    interviewMessages.value = Array.isArray(history) ? history : [];
    
    scrollToBottom();
  } catch (err) {
    ElMessage.error("对话失败：" + err.message);
  } finally {
    sendingChat.value = false;
  }
}


function quitInterview() {
  activeInterviewSession.value = null;
  interviewMessages.value = [];
}

const deleteMatch = (id) => {
  emit("delete-match", id);
};

const deleteInterview = (id) => {
  emit("delete-interview", id);
};
</script>

<template>
  <div class="page-shell">
    <aside class="side-nav">
      <div class="brand-panel">
        <div class="brand-icon">AI</div>
        <div class="brand-meta">
          <div class="brand-title">招聘智能助手</div>
        </div>
      </div>

      <el-menu :default-active="activeMenu" @select="m => activeMenu = m" class="nav-list" :router="false">
        <el-menu-item index="dashboard"><el-icon><DataBoard /></el-icon>控制中心</el-menu-item>
        <el-menu-item index="resumes"><el-icon><Document /></el-icon>简历管理</el-menu-item>
        <el-menu-item index="history"><el-icon><Histogram /></el-icon>匹配记录</el-menu-item>
        <el-menu-item index="interview"><el-icon><ChatDotRound /></el-icon>模拟面试</el-menu-item>
        <el-menu-item index="interview-history"><el-icon><DataAnalysis /></el-icon>面试记录</el-menu-item>
      </el-menu>

      <div class="side-card">
        <div class="side-card-title">系统数据</div>
        <div class="side-stat"><span>岗位</span><strong>{{ props.jobs.length }}</strong></div>
        <div class="side-stat"><span>简历</span><strong>{{ props.resumes.length }}</strong></div>
        <div class="side-stat"><span>匹配</span><strong>{{ props.matches.length }}</strong></div>
      </div>

      <div class="user-card">
        <div class="user-row">
          <el-avatar :size="36" class="user-avatar">{{ props.user?.username?.[0] || 'U' }}</el-avatar>
          <div class="user-meta">
            <div class="user-name">{{ props.user?.username }}</div>
          </div>
        </div>
        <div class="user-actions">
          <el-button class="action-btn-side" type="primary" @click="toggleTheme">
            <el-icon><Star /></el-icon>
            <span>{{ themeMode === 'dark' ? '浅色' : '深色' }}</span>
          </el-button>
          <el-button class="action-btn-side" type="danger" @click="$emit('logout')" style="margin-left: 0;">
            <el-icon><SwitchButton /></el-icon>
            <span>退出</span>
          </el-button>
        </div>
      </div>

      <el-dialog v-model="targetDialogVisible" title="添加求职意向" width="420px" append-to-body teleported>
        <div class="target-dialog-body">
          <el-input v-model="targetDraft.value" placeholder="请输入一个求职意向" @keyup.enter="addTargetPositionFromDialog" />
        </div>
        <template #footer>
          <el-button @click="targetDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="addTargetPositionFromDialog">保存</el-button>
        </template>
      </el-dialog>
    </aside>

    <main class="main-panel">
<template v-if="activeMenu === 'resumes'">
        <!-- Row 1: Manual Entry & Radar Upload -->
        <el-row :gutter="24" class="equal-height-row mb-24">
          <el-col :md="12">
            <el-card shadow="never" class="glass-card h-full manual-resume-card">
              <template #header>
                <div class="title-section">
                  <div class="header-icon-box" style="background: rgba(79, 70, 229, 0.1);"><el-icon><EditPen /></el-icon></div>
                  <h3 class="header-text">手动快捷录入</h3>
                </div>
              </template>
              <el-form label-position="top">
                <el-form-item label="简历全文文本">
                  <el-input 
                    v-model="resumeForm.raw_text" 
                    type="textarea" 
                    :rows="8" 
                    class="glass-textarea"
                    placeholder="在这里粘贴您的简历全文内容..." 
                  />
                </el-form-item>
                <div class="flex-center-justify mt-12">
                  <el-button type="primary" :loading="props.loading" @click="submitResume" class="save-resume-btn">
                    <el-icon class="mr-8"><CircleCheck /></el-icon> 立即保存简历档案
                  </el-button>
                </div>
              </el-form>
            </el-card>
          </el-col>
          
          <el-col :md="12">
            <el-card shadow="never" class="glass-card h-full radar-upload-card">
              <template #header>
                <div class="card-header-refined">
                  <div class="title-section">
                    <div class="header-icon-box" style="background: rgba(168, 85, 247, 0.15);"><el-icon><MagicStick /></el-icon></div>
                    <h3 class="header-text">AI 智能雷达解析</h3>
                  </div>
                </div>
              </template>
              <div class="radar-upload-container">
                <el-upload 
                  drag
                  :auto-upload="false" 
                  :limit="1" 
                  accept=".pdf,.docx,.doc" 
                  :on-change="handleUploadChange" 
                  :on-remove="handleUploadRemove" 
                  :file-list="uploadFileList"
                  class="radar-uploader-refined"
                >
                  <div class="radar-main">
                    <div class="radar-pulse-circle">
                      <el-icon class="radar-icon-main"><UploadFilled /></el-icon>
                    </div>
                    <div class="radar-text-box">
                      <div class="main-text">将简历档案拖拽至此</div>
                      <div class="sub-text">或 <span>点击扫描本地文件</span></div>
                      <div class="type-hint">支持 PDF / Word 格式 · AI 自动研判</div>
                    </div>
                  </div>
                </el-upload>
                <transition name="el-zoom-in-top">
                  <div v-if="uploadFileList.length" class="radar-action-bar">
                    <el-button type="primary" :loading="props.loading" @click="submitUpload" class="glow-action-btn">
                      <el-icon class="mr-8"><Cpu /></el-icon> 启动 AI 深度解析并保存
                    </el-button>
                  </div>
                </transition>
              </div>
            </el-card>
          </el-col>
        </el-row>

        <!-- Existing assets table -->
        <el-row :gutter="24" class="mb-24">
          <el-col :md="24">
            <el-card shadow="never" class="glass-card full-width-card wide-saved-card">
              <template #header>
                <div class="card-header-refined">
                  <div class="title-section">
                    <div class="header-icon-box"><el-icon><Files /></el-icon></div>
                    <h3 class="header-text">已保存简历库</h3>
                  </div>
                  <el-button link type="primary" :loading="props.loading" @click="$emit('refresh')">
                    <el-icon class="mr-4"><RefreshLeft /></el-icon>同步云端
                  </el-button>
                </div>
              </template>
              <el-table :data="props.resumes" stripe class="asset-table" style="width: 100%">
                <el-table-column label="简历人" width="160">
                  <template #default="{ row }">
                    <div class="resume-user-profile">
                      <el-avatar class="profile-avatar" :size="32">{{ row.full_name?.[0] || '?' }}</el-avatar>
                      <span class="profile-name">{{ row.full_name }}</span>
                    </div>
                  </template>
                </el-table-column>

                <el-table-column label="教育背景" min-width="140">
                  <template #default="{ row }">
                    <div class="resume-education-col">
                      <div class="school-name" v-if="row.school" style="font-weight: 500; color: var(--text-main);">{{ row.school }}</div>
                      <div class="edu-meta" style="font-size: 12px; color: var(--text-muted); margin-top: 4px;" v-if="row.education || row.major">
                        <span v-if="row.education">{{ row.education }}</span>
                        <span v-if="row.education && row.major"> · </span>
                        <span v-if="row.major">{{ row.major }}</span>
                      </div>
                      <div v-if="!row.school && !row.education && !row.major" style="font-size: 12px; color: var(--text-muted); opacity: 0.5;">未解析到学历数据</div>
                    </div>
                  </template>
                </el-table-column>
                
                <el-table-column label="求职意向" min-width="180">
                  <template #default="{ row }">
                    <div class="resume-pill-stack">
                      <template v-if="row.target_position">
                        <span v-for="(item, index) in String(row.target_position).split(/[,，]/).map(i => i.trim()).filter(Boolean)" :key="item + index" class="pill-tag role">{{ item }}</span>
                      </template>
                      <el-button size="small" link type="primary" @click="openTargetDialog(row)" class="add-pill-pill">
                        <el-icon><CirclePlus /></el-icon>
                        <span class="ml-4">添加意向</span>
                      </el-button>
                    </div>
                  </template>
                </el-table-column>

                <el-table-column label="核心能力标签" min-width="240">
                  <template #default="{ row }">
                    <div class="resume-pill-stack">
                      <span v-for="s in (row.skills || '').split(',').filter(Boolean)" :key="s" class="pill-tag skill">{{ s }}</span>
                    </div>
                  </template>
                </el-table-column>

                <el-table-column label="档案管理" width="100" align="center">
                  <template #default="{ row }">
                    <div class="row-action-set">
                      <el-popconfirm title="确定废弃此简历档案？" @confirm="deleteResume(row.id)" width="200">
                        <template #reference>
                          <el-button circle class="delete-icon-btn" type="danger" plain size="small">
                            <el-icon><Delete /></el-icon>
                          </el-button>
                        </template>
                      </el-popconfirm>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </el-col>
        </el-row>
      </template>

      <template v-else-if="activeMenu === 'dashboard'">
        <!-- Row 2: Specific Match & Analysis Board -->
        <el-row :gutter="24" class="equal-height-row mb-24">
          <el-col :md="8">
            <el-card shadow="never" class="glass-card h-full compact-match-card">
              <template #header>
                <div class="title-section">
                  <div class="header-icon-box" style="background: rgba(79, 70, 229, 0.1);"><el-icon><EditPen /></el-icon></div>
                  <h3 class="header-text">专项深度匹配</h3>
                </div>
              </template>
              <el-form label-position="top">
                <el-form-item label="核心简历"><el-select v-model="matchForm.resume_id" placeholder="选一份简历" style="width: 100%"><el-option v-for="r in props.resumes" :key="r.id" :label="r.full_name" :value="r.id" /></el-select></el-form-item>
                <el-form-item label="投递岗位"><el-select v-model="matchForm.job_id" placeholder="选一个岗位" style="width: 100%"><el-option v-for="j in props.jobs" :key="j.id" :label="j.title" :value="j.id" /></el-select></el-form-item>
                <div class="flex-center-justify mt-12">
                  <el-button type="primary" :loading="props.loading" @click="submitMatch" class="match-btn">开始精准评估</el-button>
                </div>
              </el-form>
            </el-card>
          </el-col>
          <el-col :md="16">
            <el-card shadow="never" class="glass-card h-full active-analysis-board animate__animated animate__fadeIn">
              <template #header>
                <div class="card-header-refined">
                  <div class="title-section">
                    <div class="header-icon-box" :style="activeResult ? 'background: rgba(16, 185, 129, 0.1);' : 'background: rgba(255,255,255,0.05);'"><el-icon><Odometer /></el-icon></div>
                    <h3 class="header-text">当前深度解析评估</h3>
                  </div>
                  <el-tag :type="activeResult ? 'success' : 'info'" effect="plain" class="rounded-tag">{{ activeResult ? '数据已同步' : '引擎待命' }}</el-tag>
                </div>
              </template>
              <div class="analysis-body-grid" :class="{ 'skeleton-mode': !activeResult }">
                <div class="score-display-section">
                  <div class="grand-score-circle" :class="activeResult ? (activeResult.score >= 80 ? 'high' : activeResult.score >= 60 ? 'mid' : 'low') : 'uninit'">
                    <span class="val">{{ activeResult ? activeResult.score : '--' }}</span>
                    <span class="unit">MATCH</span>
                  </div>
                  <div class="target-job-pill">{{ activeResult ? activeResult.job_title : '待评估岗位名' }}</div>
                </div>
                <div class="detail-display-section">
                  <div class="insight-label">AI 核心研判总结：</div>
                  <div class="insight-content" :class="{ 'pulse-text': !activeResult }">
                    <template v-if="activeResult">
                      {{ activeResult.candidate_summary }}
                    </template>
                    <template v-else>
                      <div class="skeleton-line w-full"></div>
                      <div class="skeleton-line w-3/4 mt-8"></div>
                      <div class="skeleton-text mt-4">等待任务初始化：请在左侧选择简历与岗位进行深度评估...</div>
                    </template>
                  </div>
                  <div class="insight-footer">
                    <el-tag size="small" type="info">关联简历: {{ activeResult ? activeResult.resume_name : '--' }}</el-tag>
                    <el-tag size="small" :type="activeResult ? 'success' : 'info'">{{ activeResult ? '智能诊断就绪' : '等待信号...' }}</el-tag>
                  </div>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>

        <!-- Row 3: Recommend Scan & Ranking Table -->
        <el-row :gutter="24" class="equal-height-row mb-24">
          <el-col :md="8">
            <el-card shadow="never" class="glass-card h-full recommend-match-card">
              <template #header>
                <div class="title-section">
                  <div class="header-icon-box" style="background: rgba(16, 185, 129, 0.1);"><el-icon><DataAnalysis /></el-icon></div>
                  <h3 class="header-text">智能全栈推荐</h3>
                </div>
              </template>
              <div class="mb-16 text-sm opacity-70">让 AI 扫描所有在招岗位，为您挖掘契合度最高的 Top 3 机会。</div>
              <el-form label-position="top">
                <el-form-item label="分析简历"><el-select v-model="matchForm.resume_id" placeholder="选一份简历" style="width: 100%"><el-option v-for="r in props.resumes" :key="r.id" :label="r.full_name" :value="r.id" /></el-select></el-form-item>
                <div class="flex-center-justify mt-12">
                  <el-button type="success" :loading="matchingAll" @click="runMatchAll" class="match-btn" plain><el-icon class="mr-4"><Position /></el-icon>一键全场扫描</el-button>
                </div>
              </el-form>
            </el-card>
          </el-col>
          <el-col :md="16">
            <el-card shadow="never" class="glass-card h-full animate__animated animate__fadeIn">
              <template #header>
                <div class="card-header-refined">
                  <div class="title-section">
                    <div class="header-icon-box"><el-icon><Histogram /></el-icon></div>
                    <h3 class="header-text">契合度排行榜</h3>
                  </div>
                  <el-tag v-if="showRanking && allMatchesRanking.length" size="small" type="warning" class="top3-tag">🏆 优选建议</el-tag>
                </div>
              </template>
              
              <!-- Data State -->
              <el-table v-if="showRanking" :data="allMatchesRanking.slice(0, 5)" border stripe style="width: 100%" @row-click="handleRowClick" class="clickable-table">
                <el-table-column label="排名" width="70" align="center">
                  <template #default="{ $index }">
                    <div class="rank-badge" :class="`rank-${$index + 1}`" v-if="$index < 3">{{ $index + 1 }}</div>
                    <div class="rank-badge rank-other" v-else>{{ $index + 1 }}</div>
                  </template>
                </el-table-column>
                <el-table-column prop="job_title" label="岗位名称" min-width="140" />
                <el-table-column label="AI 评分" width="100" align="center">
                  <template #default="{ row }"><div class="score-badge small" :class="row.score >= 80 ? 'high' : row.score >= 60 ? 'mid' : 'low'">{{ row.score }}</div></template>
                </el-table-column>
                <el-table-column prop="candidate_summary" label="核心契合点 / 待改进建议" min-width="260" show-overflow-tooltip />
              </el-table>

              <!-- Skeleton/Empty State -->
              <div v-else class="ranking-skeleton-box">
                <div class="skeleton-row" v-for="i in 3" :key="i">
                  <div class="skeleton-circle"></div>
                  <div class="skeleton-line-group">
                    <div class="skeleton-line w-1/4"></div>
                    <div class="skeleton-line w-full opacity-40 mt-8"></div>
                  </div>
                </div>
                <div class="skeleton-overlay">
                  <el-icon class="pulse-icon"><Compass /></el-icon>
                  <span class="skeleton-tip">待开启全栈扫描：请点击左侧绿色按钮挖掘您的 Top 3 推荐岗位</span>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </template>

      <template v-else-if="activeMenu === 'history'">
        <el-card shadow="never" class="glass-card mb-24">
          <template #header>
            <div class="card-header-refined">
              <div class="title-section">
                <div class="header-icon-box"><el-icon><Histogram /></el-icon></div>
                <h3 class="header-text">智能匹配历史档案</h3>
              </div>
              <div class="filter-pill-box">
                <div class="filter-label-group">
                  <el-icon class="search-icon"><Search /></el-icon>
                  <span class="label">关联简历检索</span>
                </div>
                <el-divider direction="vertical" class="mx-12" />
                <el-select v-model="historyResumeId" placeholder="全部关联简历" clearable class="custom-pill-select" style="width: 180px">
                  <el-option v-for="r in props.resumes" :key="r.id" :label="r.full_name" :value="r.id" />
                </el-select>
              </div>
            </div>
          </template>
          <el-table :data="filteredMatches" border stripe style="width: 100%">
            <el-table-column label="岗位" width="180">
              <template #default="{ row }">
                <span style="font-weight: 500;">{{ row.job_title }}</span>
                <div v-if="row.is_invited" class="mt-4">
                  <el-tag size="small" type="success" effect="dark" round class="animate__animated animate__pulse animate__infinite">
                    <el-icon class="mr-4"><ChatDotRound /></el-icon>HR 发来邀约
                  </el-tag>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="resume_name" label="关联简历" width="120" />
            <el-table-column label="契合评分" width="110" align="center">
              <template #default="{ row }"><div class="score-badge small" :class="row.score >= 80 ? 'high' : row.score >= 60 ? 'mid' : 'low'">{{ row.score }}</div></template>
            </el-table-column>
            <el-table-column prop="candidate_summary" label="AI 深度点评 & 评估模型反馈" min-width="400">
                <template #default="{ row }">
                   <div class="ai-review-bubble">{{ row.candidate_summary }}</div>
                </template>
            </el-table-column>
            <el-table-column prop="created_at" label="匹配日期" width="180"><template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template></el-table-column>
            <el-table-column label="管理" width="80" align="center">
              <template #default="{ row }">
                <el-popconfirm title="确定彻底删除此条匹配历史档案？" @confirm="deleteMatch(row.id)" width="220">
                  <template #reference>
                    <el-button circle class="delete-icon-btn" type="danger" plain size="small">
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </template>

      <template v-else-if="activeMenu === 'interview'">
        <div class="interview-page">
          <div v-if="!activeInterviewSession" class="interview-setup">
            <div class="setup-card glass-card animate__animated animate__zoomIn !p-10 !border-0" style="padding: 48px; border-radius: 24px; width: 100%; max-width: 680px; box-shadow: 0 20px 40px rgba(0,0,0,0.2);">
              <div class="setup-header">
                <div class="setup-icon"><el-icon :size="48"><ChatDotRound /></el-icon></div>
                <h2>AI 模拟面试</h2>
                <p class="setup-desc">选择简历和岗位，AI 面试官将进行专业对话式面试</p>
              </div>
              <div class="setup-form" style="margin: 0 auto;">
                <el-form label-position="top" size="large">
                  <el-row :gutter="24">
                    <el-col :span="12">
                      <el-form-item label="选择简历">
                        <el-select v-model="interviewForm.resume_id" placeholder="请选择简历" class="w-full">
                          <el-option v-for="r in props.resumes" :key="r.id" :label="r.full_name" :value="r.id" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="目标岗位">
                        <el-select v-model="interviewForm.job_id" placeholder="请选择岗位" class="w-full">
                          <el-option v-for="j in props.jobs" :key="j.id" :label="j.title" :value="j.id" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                  </el-row>
                  <div class="setup-action mt-8">
                    <el-button type="primary" size="large" class="match-btn" :loading="internalLoading" @click="startInterviewSession">
                      <el-icon class="mr-8"><Position /></el-icon> 开启沉浸式面试
                    </el-button>
                  </div>
                </el-form>
              </div>
            </div>
          </div>

          <div v-else class="interview-chat-theatre">
            <div class="theatre-sidebar">
              <div class="info-card">
                <div class="context-item">
                  <label>当前面试官</label>
                  <div class="value">AI 技术专家</div>
                </div>
                <div class="context-item">
                  <label>目标岗位</label>
                  <div class="value">{{ activeInterviewSession.job_title }}</div>
                </div>
                
                <div v-if="activeInterviewSession.feedback" class="result-summary-card mt-24">
                  <div class="result-header">面试深度评测</div>
                  <div class="result-score-box">
                    <div class="score">{{ activeInterviewSession.score }}</div>
                    <div class="label">综合胜任力评分</div>
                  </div>
                  <div class="result-text">{{ activeInterviewSession.feedback }}</div>
                </div>
              </div>

              <el-button type="danger" plain class="quit-interview-btn" @click="quitInterview">
                <el-icon class="mr-8"><Back /></el-icon> 结束并退出面试
              </el-button>
            </div>

            <div class="theatre-main">
              <div class="chat-viewport" ref="chatScrollRef">
                <transition-group name="chat-list" tag="div" class="message-stack">
                  <div v-for="(msg, idx) in interviewMessages" :key="idx" class="msg-wrapper" :class="msg.role">
                    <div :class="msg.role === 'assistant' ? 'ai-ava' : 'user-ava'">
                      <el-icon v-if="msg.role === 'assistant'"><Cpu /></el-icon>
                      <el-icon v-else><UserFilled /></el-icon>
                    </div>
                    <div class="msg-bubble">
                      {{ msg.content }}
                    </div>
                  </div>

                  <div v-if="sendingChat" key="sending" class="msg-wrapper assistant">
                    <div class="ai-ava">
                      <el-icon><Cpu /></el-icon>
                    </div>
                    <div class="msg-bubble typing-bubble">
                      <div class="typing-indicator">
                        <span></span><span></span><span></span>
                      </div>
                    </div>
                  </div>
                </transition-group>
              </div>

              <div class="chat-control-area">
                <div class="input-wrapper">
                  <el-input
                    v-model="chatInput"
                    type="textarea"
                    :rows="3"
                    resize="none"
                    placeholder="请输入您的回答... (Ctrl+Enter 发送)"
                    @keyup.ctrl.enter="sendChatMessage"
                    :disabled="sendingChat || !!activeInterviewSession.feedback"
                  />
                </div>
                <div class="input-footer">
                  <div class="hint">智能面试官正在倾听您的回答</div>
                  <el-button 
                    type="primary" 
                    size="large"
                    :loading="sendingChat" 
                    @click="sendChatMessage" 
                    :disabled="!!activeInterviewSession.feedback || !chatInput.trim()" 
                    class="send-btn"
                  >
                    发送消息
                  </el-button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </template>

      <template v-else-if="activeMenu === 'interview-history'">
        <el-card shadow="never" class="glass-card mb-24">
          <template #header>
            <div class="card-header-refined">
              <div class="title-section">
                <div class="header-icon-box"><el-icon><DataAnalysis /></el-icon></div>
                <h3 class="header-text">AI 模拟面试档案墙</h3>
              </div>
            </div>
          </template>
          <el-table :data="props.interviews" border stripe style="width: 100%">
            <el-table-column prop="job_title" label="面试岗段" width="180">
              <template #default="{ row }">
                <span style="font-weight: 500;">{{ row.job_title }}</span>
              </template>
            </el-table-column>
            <el-table-column label="综合评估" width="110" align="center">
              <template #default="{ row }">
                <div class="score-badge small" :class="row.score >= 80 ? 'high' : row.score >= 60 ? 'mid' : 'low'">{{ row.score > 0 ? row.score : '未出分' }}</div>
              </template>
            </el-table-column>
            <el-table-column label="深度胜任力全栈测评报告" min-width="400">
              <template #default="{ row }">
                <div class="ai-review-bubble">
                  {{ row.feedback || '（暂无报告）被中止的或未达触发底线的对局' }}
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="面试时间" width="180">
               <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
            </el-table-column>
            <el-table-column label="管理" width="80" align="center">
              <template #default="{ row }">
                <el-popconfirm title="确定彻底删除此条模拟面试档案？" @confirm="deleteInterview(row.id)" width="220">
                  <template #reference>
                    <el-button circle class="delete-icon-btn" type="danger" plain size="small">
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </template>
    </main>
  </div>
</template>

<style scoped>
.h-full { height: 100% !important; }
.equal-height-row { display: flex; flex-wrap: wrap; }
.equal-height-row :deep(.el-col) { display: flex; flex-direction: column; }
.equal-height-row :deep(.el-card) { flex: 1; display: flex; flex-direction: column; }
.equal-height-row :deep(.el-card__body) { flex: 1; }

.page-shell { display: grid; grid-template-columns: 260px 1fr; gap: 24px; min-height: 100vh; padding: 20px; }
.side-nav {
  position: sticky; top: 20px; height: calc(100vh - 40px); background: var(--bg-card);
  border-radius: 24px; padding: 20px; border: 1px solid var(--glass-border); display: flex; flex-direction: column;
}
.brand-panel { display: flex; align-items: center; gap: 12px; padding: 10px 0 20px; border-bottom: 1px solid var(--glass-border); margin-bottom: 12px; }
.brand-icon { width: 44px; height: 44px; border-radius: 12px; display: flex; align-items: center; justify-content: center; background: linear-gradient(135deg, #34d399, #38bdf8); color: white; font-weight: 900; }
.brand-title { font-weight: 800; color: var(--text-main); }
.brand-subtitle { font-size: 11px; color: var(--text-muted); }

.nav-list { border-right: none !important; background: transparent !important; flex: 1; margin: 12px 0; }
:deep(.el-menu-item) {
  display: flex !important; align-items: center !important; gap: 12px !important; height: 50px !important; margin-bottom: 6px !important;
  border-radius: 12px !important; color: var(--text-main) !important; transition: all .2s ease !important;
}
:deep(.el-menu-item.is-active) {
  background: linear-gradient(135deg, rgba(52,211,153,.1), rgba(56,189,248,.1)) !important;
  color: var(--primary) !important; font-weight: 700 !important;
}
:deep(.el-menu-item:hover) { background: rgba(0,0,0,0.03) !important; transform: translateX(4px); }

.side-card { background: rgba(52,211,153,0.05); border-radius: 16px; padding: 16px; border: 1px solid rgba(52,211,153,0.1); margin-bottom: 20px; }
.side-card-title { font-size: 12px; font-weight: 800; color: var(--primary); margin-bottom: 10px; text-transform: uppercase; letter-spacing: 1px; }
.side-stat { display: flex; justify-content: space-between; font-size: 13px; color: var(--text-main); margin-bottom: 6px; }

.user-card { margin-top: auto; padding: 20px; border-radius: 16px; background: rgba(148,163,184,0.05); border: 1px solid var(--glass-border); }
.user-row { display: flex; align-items: center; gap: 16px; margin-bottom: 20px; }
.user-name { font-weight: 700; color: var(--text-main); font-size: 14px; }
.user-actions { display: flex; flex-direction: column; gap: 10px; }
.action-btn-side {
  height: 38px !important;
  padding: 0 12px !important;
  border-radius: 10px !important;
  font-size: 13px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 6px !important;
  border: 1px solid rgba(var(--primary-rgb), 0.1) !important;
  transition: all 0.3s ease !important;
}
.action-btn-side:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}

.main-panel { min-width: 0; }
.glass-card { border-radius: 20px !important; border: 1px solid var(--glass-border) !important; }
.card-header-refined {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}
.title-section {
  display: flex;
  align-items: center;
  gap: 12px;
}
.header-text {
  font-size: 1.25rem;
  font-weight: 800;
  margin: 0;
  color: var(--text-main);
  letter-spacing: -0.01em;
}
.header-icon-box {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: rgba(79, 70, 229, 0.08);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--primary);
  box-shadow: inset 0 0 0 1px rgba(79, 70, 229, 0.1);
}

.filter-pill-box {
  display: flex;
  align-items: center;
  background: var(--bg-page);
  padding: 4px 16px;
  border-radius: 18px;
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  transition: var(--transition-gentle);
}
.filter-pill-box:hover {
  border-color: var(--primary);
  box-shadow: var(--shadow-md);
}

.filter-label-group {
  display: flex;
  align-items: center;
  gap: 8px;
}
.filter-label-group .search-icon { color: var(--primary); font-size: 16px; }
.filter-label-group .label { font-size: 13px; font-weight: 700; color: var(--text-muted); white-space: nowrap; }

.mx-12 { margin: 0 16px; }

:deep(.custom-pill-select) .el-input__wrapper {
  background: transparent !important;
  box-shadow: none !important;
  padding: 0 !important;
}

.ai-review-bubble {
  background: var(--mint-light);
  border-left: 4px solid var(--mint);
  padding: 16px 20px;
  border-radius: 16px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-main);
  white-space: pre-wrap;
  margin: 10px 0;
  box-shadow: var(--shadow-sm);
}

body.dark-theme .filter-pill-box { background: rgba(15, 23, 42, 0.4); }
body.dark-theme .ai-review-bubble { background: rgba(16, 185, 129, 0.08); border-left-color: var(--mint); }

.layout-spacer-card {
  min-height: 232px;
  background: rgba(255, 255, 255, 0.02);
  border: 2px dashed var(--glass-border);
  border-radius: var(--card-radius);
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}
.pulse-animation {
  animation: spacerPulse 3s infinite ease-in-out;
}
@keyframes spacerPulse {
  0% { opacity: 0.3; transform: scale(0.98); }
  50% { opacity: 0.6; transform: scale(1.02); }
  100% { opacity: 0.3; transform: scale(0.98); }
}
.pulse-icon { animation: iconPulse 2s infinite ease-in-out; }
@keyframes iconPulse {
  0% { transform: scale(1); filter: drop-shadow(0 0 0px var(--primary)); }
  50% { transform: scale(1.2); filter: drop-shadow(0 0 10px var(--primary)); }
  100% { transform: scale(1); filter: drop-shadow(0 0 0px var(--primary)); }
}

.clickable-table :deep(.el-table__row) {
  cursor: pointer;
  transition: var(--transition-gentle);
}
.compact-match-card {
  height: 350px;
  display: flex;
  flex-direction: column;
}
.compact-match-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.active-analysis-board {
  min-height: 350px;
}

.analysis-body-grid {
  display: flex;
  gap: 48px;
  align-items: center;
  min-height: 200px;
  padding: 12px 0;
}
.score-display-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
  padding-right: 48px;
  border-right: 1px solid var(--glass-border);
}
.grand-score-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: white;
  box-shadow: var(--shadow-xl);
  border: 8px solid #f1f5f9;
}
.grand-score-circle .val { font-size: 42px; font-weight: 900; line-height: 1; }
.grand-score-circle .unit { font-size: 10px; font-weight: 700; opacity: 0.5; margin-top: 4px; }

.grand-score-circle.high { border-color: #dcfce7; color: #166534; box-shadow: 0 0 20px rgba(22, 101, 52, 0.1); }
.grand-score-circle.mid { border-color: #fef9c3; color: #854d0e; }
.grand-score-circle.low { border-color: #fee2e2; color: #991b1b; }
.grand-score-circle.uninit { border-color: rgba(255, 255, 255, 0.05); color: rgba(255, 255, 255, 0.1); background: transparent; box-shadow: none; }

.skeleton-mode { opacity: 0.5; }
.skeleton-line {
  height: 12px;
  background: linear-gradient(90deg, rgba(255,255,255,0.05) 25%, rgba(255,255,255,0.1) 50%, rgba(255,255,255,0.05) 75%);
  background-size: 200% 100%;
  animation: skeletonShimmer 2s infinite linear;
  border-radius: 4px;
}
@keyframes skeletonShimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
.pulse-text { animation: textPulse 2s infinite ease-in-out; }
@keyframes textPulse {
  0% { opacity: 0.3; }
  50% { opacity: 0.6; }
  100% { opacity: 0.3; }
}

.ranking-skeleton-box {
  position: relative;
  padding: 20px 0;
  min-height: 240px;
}
.skeleton-row {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 24px;
}
.skeleton-circle {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.05);
  flex-shrink: 0;
}
.skeleton-line-group {
  flex: 1;
}
.skeleton-overlay {
  position: absolute;
  top: 0; left: 0; width: 100%; height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  background: rgba(var(--bg-card-rgb), 0.4);
  backdrop-filter: blur(2px);
  color: var(--text-muted);
  font-size: 14px;
  gap: 16px;
  border-radius: 12px;
  z-index: 2;
}
.skeleton-tip {
  max-width: 80%;
  line-height: 1.6;
}
.radar-upload-container {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  height: 100%;
  padding: 20px 0;
}
.radar-uploader-refined {
  width: 100%;
}
.radar-uploader-refined :deep(.el-upload-dragger) {
  background: rgba(255, 255, 255, 0.02);
  border: 2px dashed rgba(168, 85, 247, 0.2);
  border-radius: 16px;
  padding: 40px;
  transition: all 0.3s;
}
.radar-uploader-refined :deep(.el-upload-dragger:hover) {
  border-color: var(--primary);
  background: rgba(var(--primary-rgb), 0.05);
}
.radar-main {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
}
.radar-pulse-circle {
  width: 80px;
  height: 80px;
  background: linear-gradient(135deg, var(--primary), #a855f7);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 0 20px rgba(168, 85, 247, 0.4);
  animation: radarPulse 2s infinite;
}
.radar-icon-main {
  font-size: 32px;
  color: white;
}
.radar-text-box {
  text-align: center;
}
.radar-text-box .main-text {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.radar-text-box .sub-text {
  font-size: 14px;
  color: var(--text-muted);
}
.radar-text-box .sub-text span {
  color: var(--primary);
  font-weight: 500;
}
.radar-text-box .type-hint {
  font-size: 12px;
  color: var(--text-muted);
  opacity: 0.5;
  margin-top: 12px;
}
.radar-action-bar {
  margin-top: 32px;
}
.glow-action-btn {
  padding: 12px 32px;
  border-radius: 12px;
  font-weight: 600;
  box-shadow: 0 4px 15px rgba(var(--primary-rgb), 0.3);
}

.score-badge {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  margin: 0 auto !important;
  font-weight: 800 !important;
  border-radius: 50% !important;
  transition: all 0.3s ease !important;
  border: 1px solid transparent;
}
.score-badge.small { 
  width: 40px !important; 
  height: 40px !important; 
  font-size: 13px !important; 
}
.score-badge.high { background: #dcfce7; color: #166534; border-color: #bbf7d0; }
.score-badge.mid { background: #fef9c3; color: #854d0e; border-color: #fef08a; }
.score-badge.low { background: #fee2e2; color: #991b1b; border-color: #fecaca; }

.score-display { display: flex; align-items: center; gap: 20px; margin-bottom: 20px; }
.score-num { width: 70px; height: 70px; border-radius: 16px; background: linear-gradient(135deg, #f59e0b, #ea580c); color: white; display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 800; }
.score-text { font-size: 18px; font-weight: 800; color: var(--primary); }

.detail-display-section { 
  flex: 1; 
  min-width: 0; 
  padding-left: 12px;
}

.insight-label {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-muted);
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.insight-content { 
  font-size: 15px; 
  line-height: 2.0; 
  color: var(--text-main); 
  background: rgba(var(--primary-rgb), 0.03);
  padding: 24px 28px;
  border-radius: 16px;
  border: 1px solid var(--glass-border);
}

.insight-footer {
  margin-top: 32px;
  display: flex;
  gap: 16px;
  align-items: center;
}

.target-job-pill {
  margin-top: 24px;
  padding: 4px 16px;
  background: var(--bg-page);
  border-radius: 20px;
  font-size: 14px;
  font-weight: 700;
  color: var(--text-muted);
  border: 1px solid var(--glass-border);
}

.flex-center-justify {
  display: flex;
  justify-content: center;
  width: 100%;
}
.match-btn {
  min-width: 160px;
  height: 42px;
  border-radius: 12px;
  font-weight: 700;
  box-shadow: var(--shadow-md);
}
.score-badge.small { width: 36px; height: 36px; font-size: 12px; }
.score-badge.high { background: #dcfce7; color: #166534; }
.score-badge.mid { background: #fef9c3; color: #854d0e; }
.score-badge.low { background: #fee2e2; color: #991b1b; }

.sticky-top { position: sticky; top: 20px; }
.score-display { display: flex; align-items: center; gap: 20px; margin-bottom: 20px; }
.score-num { width: 70px; height: 70px; border-radius: 16px; background: linear-gradient(135deg, #f59e0b, #ea580c); color: white; display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 800; }
.score-text { font-size: 18px; font-weight: 800; color: var(--primary); }

@media (max-width: 1200px) { .page-shell { grid-template-columns: 1fr; } .side-nav { position: relative; top: 0; height: auto; } }
/* --- Resume Management Enhancements --- */
.upload-radar-zone {
  position: relative;
  transition: var(--transition-gentle);
}
.radar-uploader :deep(.el-upload-dragger) {
  background: rgba(var(--primary-rgb), 0.02);
  border: 2px dashed var(--glass-border);
  border-radius: 20px;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  padding: 40px 20px;
}
.radar-uploader :deep(.el-upload-list) {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 15px;
}
.radar-uploader :deep(.el-upload-list__item) {
  width: auto;
  min-width: 200px;
  background: rgba(var(--primary-rgb), 0.04);
  border-radius: 8px;
  border: 1px solid var(--glass-border);
}
.radar-circle-bg {
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, var(--primary), #a855f7);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
  color: white;
  font-size: 28px;
  box-shadow: 0 8px 16px rgba(var(--primary-rgb), 0.3);
  position: relative;
}
.radar-circle-bg::after {
  content: '';
  position: absolute;
  top: -4px; right: -4px; bottom: -4px; left: -4px;
  border-radius: 50%;
  border: 2px solid var(--primary);
  opacity: 0;
  animation: radarPulse 2s infinite;
}
@keyframes radarPulse {
  0% { transform: scale(1); opacity: 0.5; }
  100% { transform: scale(1.4); opacity: 0; }
}

.manual-entry-divider {
  display: flex;
  align-items: center;
  text-align: center;
  color: var(--text-muted);
  font-size: 13px;
}
.manual-entry-divider::before, .manual-entry-divider::after {
  content: '';
  flex: 1;
  border-bottom: 1px solid var(--glass-border);
}
.manual-entry-divider span { padding: 0 15px; opacity: 0.6; }

.glass-textarea :deep(.el-textarea__inner) {
  background: rgba(var(--primary-rgb), 0.02);
  border: 1px solid var(--glass-border);
  border-radius: 16px;
  color: var(--text-main);
  padding: 15px;
  transition: all 0.3s ease;
}
.glass-textarea :deep(.el-textarea__inner:focus) {
  border-color: var(--primary);
  box-shadow: 0 0 15px rgba(var(--primary-rgb), 0.1);
}

.asset-table {
  --el-table-border-color: transparent;
  --el-table-header-bg-color: transparent;
}
/* --- Theme-Aware Color Variables for Tags --- */
.page-shell {
  --tag-role-bg: rgba(79, 70, 229, 0.08);
  --tag-role-text: #4338ca;
  --tag-skill-bg: rgba(147, 51, 234, 0.08);
  --tag-skill-text: #7e22ce;
  --pill-add-border: rgba(79, 70, 229, 0.3);
  --del-btn-bg: rgba(220, 38, 38, 0.08);
  --del-btn-text: #dc2626;
  --del-btn-border: rgba(220, 38, 38, 0.25);
}

:global(body.dark-theme) .page-shell {
  --tag-role-bg: rgba(96, 165, 250, 0.1);
  --tag-role-text: #93c5fd;
  --tag-skill-bg: rgba(192, 132, 252, 0.12);
  --tag-skill-text: #d8b4fe;
  --pill-add-border: rgba(148, 163, 184, 0.3);
  --del-btn-bg: rgba(248, 113, 113, 0.15);
  --del-btn-text: #f87171;
  --del-btn-border: rgba(248, 113, 113, 0.3);
}

.resume-user-profile {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 100%;
}
.profile-avatar {
  background: linear-gradient(135deg, #10b981, #3b82f6);
  font-weight: 800;
  color: white;
  flex-shrink: 0;
}
.profile-name { font-weight: 700; color: var(--text-main); font-size: 14px; }

.resume-pill-stack {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
  padding: 8px 0;
}

.add-pill-pill {
  border: 1px dashed var(--pill-add-border);
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  transition: all 0.3s ease;
  background: transparent !important;
  color: var(--tag-role-text) !important;
}
.add-pill-pill:hover {
  background: var(--tag-role-bg) !important;
  border-style: solid;
}

.pill-tag {
  padding: 5px 14px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
  transition: all 0.2s ease;
  border: 1px solid transparent;
  display: flex;
  align-items: center;
  line-height: 1;
}
.pill-tag.role {
  background: var(--tag-role-bg);
  color: var(--tag-role-text);
  border-color: rgba(79, 70, 229, 0.1);
}
.pill-tag.skill {
  background: var(--tag-skill-bg);
  color: var(--tag-skill-text);
  border-color: rgba(147, 51, 234, 0.1);
}
.pill-tag:hover {
  transform: scale(1.05);
  box-shadow: 0 2px 12px rgba(0,0,0,0.15);
}

.row-action-set {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}
.delete-icon-btn {
  background: var(--del-btn-bg) !important;
  border: 1px solid var(--del-btn-border) !important;
  font-size: 16px;
  color: var(--del-btn-text) !important;
  opacity: 1;
  transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}
.delete-icon-btn:hover {
  background: var(--del-btn-text) !important;
  color: white !important;
  border-color: var(--del-btn-text) !important;
  transform: rotate(15deg) scale(1.15);
  box-shadow: 0 4px 12px rgba(220, 38, 38, 0.3);
}

.interview-page { display: flex; flex-direction: column; height: 100%; }
.interview-setup { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 60px 40px; }
.setup-header { text-align: center; margin-bottom: 40px; }
.setup-icon { width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #10b981, #3b82f6); display: flex; align-items: center; justify-content: center; color: white; margin: 0 auto 20px; }
.setup-header h2 { font-size: 28px; font-weight: 800; color: var(--text-main); margin-bottom: 8px; }
.setup-desc { font-size: 15px; color: var(--text-muted); }
.setup-form { width: 100%; max-width: 600px; }
.setup-action { display: flex; justify-content: center; margin-top: 24px; }
</style>

