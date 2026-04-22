<script setup>
import { computed, onMounted, ref } from "vue";
import { ElMessage } from 'element-plus';
import { api } from "./api";
import AuthPortal from "./components/AuthPortal.vue";
import CandidateDashboard from "./components/CandidateDashboard.vue";
import HrDashboard from "./components/HrDashboard.vue";

const token = ref(localStorage.getItem("token") || "");
const user = ref(null);
const error = ref("");
const loading = ref(false);

const jobs = ref([]);
const resumes = ref([]);
const matches = ref([]);
const interviews = ref([]);
const activeInterview = ref(null);

const isAuthed = computed(() => !!token.value);
const isHR = computed(() => user.value?.role === "hr");
const hrJobs = computed(() => jobs.value.filter((j) => j.created_by === user.value?.id));

async function withLoading(fn) {
  loading.value = true;
  error.value = "";
  try {
    await fn();
  } catch (e) {
    error.value = e.message || "操作失败";
  } finally {
    loading.value = false;
  }
}

async function bootstrap() {
  if (!token.value) return;
  try {
    user.value = await api.me(token.value);
    await refreshAll();
  } catch {
    logout();
  }
}

async function refreshAll() {
  await withLoading(async () => {
    const [jobData, resumeData, matchData, interviewData] = await Promise.all([
      api.listJobs(token.value),
      api.listResumes(token.value),
      api.listMatches(token.value),
      api.listInterviews(token.value)
    ]);
    jobs.value = jobData;
    resumes.value = resumeData;
    matches.value = matchData;
    interviews.value = interviewData;
  });
}

async function login(payload) {
  await withLoading(async () => {
    const data = await api.login({
      username: payload.username,
      password: payload.password
    });
    if (data.user.role !== payload.role) {
      throw new Error("身份入口与账号角色不一致，请切换入口后再登录");
    }
    token.value = data.token;
    user.value = data.user;
    localStorage.setItem("token", data.token);
    await refreshAll();
  });
}

async function register(payload) {
  await withLoading(async () => {
    const data = await api.register(payload);
    token.value = data.token;
    user.value = data.user;
    localStorage.setItem("token", data.token);
    await refreshAll();
  });
}

function logout() {
  token.value = "";
  user.value = null;
  jobs.value = [];
  resumes.value = [];
  matches.value = [];
  activeInterview.value = null;
  localStorage.removeItem("token");
}

async function createJob(form, onDone) {
  await withLoading(async () => {
    await api.createJob(token.value, form);
    await refreshAll();
    if (onDone) onDone();
  });
}

async function createResume(form, onDone) {
  await withLoading(async () => {
    await api.createResume(token.value, form);
    await refreshAll();
    if (onDone) onDone();
  });
}

async function uploadResume(file, onDone) {
  await withLoading(async () => {
    await api.uploadResume(token.value, file);
    await refreshAll();
    if (onDone) onDone();
  });
}

async function deleteResume(resumeId) {
  await withLoading(async () => {
    await api.deleteResume(token.value, resumeId);
    await refreshAll();
  });
}

async function updateResume(resumeId, payload) {
  await withLoading(async () => {
    await api.updateResume(token.value, resumeId, payload);
    await refreshAll();
  });
}

async function runMatch(form, onDone) {
  await withLoading(async () => {
    const result = await api.match(token.value, form);
    await refreshAll();
    if (onDone) onDone(result);
  });
}

async function runMatchAll(form, onDone) {
  await withLoading(async () => {
    const results = await api.matchAll(token.value, form);
    await refreshAll();
    if (onDone) onDone(results);
  });
}

async function onDeleteMatch(id) {
  await withLoading(async () => {
    await api.deleteMatch(token.value, id);
    await refreshAll();
    ElMessage.success("评估记录已从档案库废弃");
  });
}

async function onDeleteJob(id) {
  await withLoading(async () => {
    await api.deleteJob(token.value, id);
    await refreshAll();
    ElMessage.success("职位已成功删除");
  });
}

// 新增：处理 HR 传来的更新岗位事件
async function updateJob(jobId, payload, onDone) {
  await withLoading(async () => {
    await api.updateJob(token.value, jobId, payload);
    await refreshAll(); // 重新拉取所有数据
    if (onDone) onDone();
    ElMessage.success("职位已成功更新");
  });
}

async function onDeleteInterview(id) {
  await withLoading(async () => {
    await api.deleteInterview(token.value, id);
    await refreshAll();
    ElMessage.success("模拟面试记录已删除");
  });
}

async function onInviteMatch(matchId, callback) {
  await withLoading(async () => {
    await api.inviteMatch(token.value, matchId);
    if(callback) callback();
  });
}

async function generateInterview(form) {
  await withLoading(async () => {
    activeInterview.value = await api.startInterview(token.value, form);
  });
}

async function submitAnswer(form, onDone) {
  if (!activeInterview.value) return;
  await withLoading(async () => {
    activeInterview.value = await api.answerInterview(token.value, activeInterview.value.id, form);
    if (onDone) onDone();
  });
}

onMounted(bootstrap);
</script>

<template>
  <main :class="isAuthed ? 'app-shell app-shell--full' : 'app-shell app-shell--full'">
    <AuthPortal v-if="!isAuthed" :loading="loading" :error="error" @login="login" @register="register" />

    <template v-else>
      <el-alert v-if="error" :title="error" type="error" :closable="false" class="mb-16" />

      <HrDashboard
        v-if="isHR"
        :jobs="hrJobs"
        :matches="matches"
        :user="user"
        :loading="loading"
        @logout="logout"
        @create-job="createJob"
        @delete-job="onDeleteJob"
        @refresh="refreshAll"
        @delete-match="onDeleteMatch"
        @invite-match="onInviteMatch"
        @update-job="updateJob"
      />

      <CandidateDashboard
        v-else
        :jobs="jobs"
        :resumes="resumes"
        :matches="matches"
        :interviews="interviews"
        :token="token"
        :user="user"
        :loading="loading"
        @logout="logout"
        @create-resume="createResume"
        @delete-resume="deleteResume"
        @update-resume="updateResume"
        @upload-resume="uploadResume"
        @run-match="runMatch"
        @run-match-all="runMatchAll"
        @delete-match="onDeleteMatch"
        @delete-interview="onDeleteInterview"
        @refresh="refreshAll"
      />
    </template>
  </main>
</template>
