<script setup>
import { computed, ref } from "vue";
import { User, Lock, ArrowRight } from "@element-plus/icons-vue";

const props = defineProps({
  loading: { type: Boolean, default: false },
  error: { type: String, default: "" }
});

const emit = defineEmits(["login", "register"]);

const selectedRole = ref("candidate");
const mode = ref("login"); // 'login' | 'register'
const loginForm = ref({ username: "", password: "" });
const registerForm = ref({ username: "", password: "" });

const roleLabel = computed(() => (selectedRole.value === "hr" ? "招聘者" : "应聘者"));

function submitLogin() {
  emit("login", {
    ...loginForm.value,
    role: selectedRole.value
  });
}

function submitRegister() {
  emit("register", {
    ...registerForm.value,
    role: selectedRole.value
  });
}
</script>

<template>
  <section class="auth-container">
    <div class="auth-card glass-panel">
      <div class="auth-header">
        <h1>{{ mode === 'login' ? '欢迎回来' : '开启职业新篇章' }}</h1>
        <p>{{ mode === 'login' ? '请选择身份并登录您的账户' : '加入我们，探索更多可能' }}</p>
      </div>

      <div class="role-selector mb-24">
        <div 
          class="role-opt" 
          :class="{ active: selectedRole === 'candidate' }"
          @click="selectedRole = 'candidate'"
        >
          应聘者
        </div>
        <div 
          class="role-opt" 
          :class="{ active: selectedRole === 'hr' }"
          @click="selectedRole = 'hr'"
        >
          招聘者
        </div>
      </div>

      <el-alert v-if="props.error" :title="props.error" type="error" show-icon :closable="false" class="mb-24" />

      <transition name="fade" mode="out-in">
        <div v-if="mode === 'login'" key="login" class="form-wrapper">
          <el-form label-position="top">
            <el-form-item label="用户名">
              <el-input v-model="loginForm.username" placeholder="请输入用户名" :prefix-icon="User" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="loginForm.password" type="password" show-password placeholder="请输入密码" :prefix-icon="Lock" />
            </el-form-item>
            <el-button type="primary" class="w-full mt-24" :loading="props.loading" @click="submitLogin">
              登录工作台 <el-icon class="ml-8"><ArrowRight /></el-icon>
            </el-button>
          </el-form>
          <div class="auth-footer mt-24">
            还没有账号？ <span @click="mode = 'register'">立即注册</span>
          </div>
        </div>

        <div v-else key="register" class="form-wrapper">
          <el-form label-position="top">
            <el-form-item label="用户名">
              <el-input v-model="registerForm.username" placeholder="建议使用真实姓名" :prefix-icon="User" />
            </el-form-item>
            <el-form-item label="设置密码">
              <el-input v-model="registerForm.password" type="password" show-password placeholder="至少 6 位字符" :prefix-icon="Lock" />
            </el-form-item>
            <el-button type="primary" class="w-full mt-24" :loading="props.loading" @click="submitRegister">
              创建账号并登录 <el-icon class="ml-8"><ArrowRight /></el-icon>
            </el-button>
          </el-form>
          <div class="auth-footer mt-24">
            已有账号？ <span @click="mode = 'login'">返回登录</span>
          </div>
        </div>
      </transition>
    </div>
  </section>
</template>

<style scoped>
.auth-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 80vh;
  padding: 20px;
}

.auth-card {
  width: 100%;
  max-width: 480px;
  padding: 3rem 2.5rem;
}

.auth-header {
  text-align: center;
  margin-bottom: 2.5rem;
}

.auth-header h1 {
  font-size: 2rem;
  margin-bottom: 0.5rem;
}

.auth-header p {
  color: var(--text-muted);
}

.role-selector {
  display: flex;
  background: var(--bg-panel-muted);
  padding: 4px;
  border-radius: 12px;
  gap: 4px;
}

.role-opt {
  flex: 1;
  text-align: center;
  padding: 10px;
  border-radius: 9px;
  cursor: pointer;
  font-weight: 600;
  color: var(--text-muted);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.role-opt.active {
  background: var(--bg-panel);
  color: var(--primary);
  box-shadow: var(--shadow-md);
  transform: scale(1.02);
}

body.dark-theme .role-opt.active {
  box-shadow: 0 4px 12px rgba(99, 102, 241, 0.2);
}

.w-full {
  width: 100%;
}

.auth-footer {
  text-align: center;
  font-size: 0.95rem;
  color: var(--text-muted);
}

.auth-footer span {
  color: var(--primary);
  font-weight: 600;
  cursor: pointer;
}

.auth-footer span:hover {
  text-decoration: underline;
}

/* Animations */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.fade-enter-from {
  opacity: 0;
  transform: translateY(10px);
}

.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
