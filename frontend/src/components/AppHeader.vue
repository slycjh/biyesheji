<script setup>
import { UserFilled, SwitchButton } from "@element-plus/icons-vue";

defineProps({
  user: { type: Object, default: () => ({}) }
});

defineEmits(["logout"]);
</script>

<template>
  <header class="app-header glass-panel">
    <div class="brand">
      <div class="logo-box">
        <el-icon :size="20" color="white"><UserFilled /></el-icon>
      </div>
    </div>

    <div class="user-action">
      <div class="user-info">
        <span class="welcome">{{ user?.username }}</span>
        <el-tag size="small" :type="user?.role === 'hr' ? 'danger' : 'success'" effect="plain" class="role-tag">
          {{ user?.role === 'hr' ? '招聘官' : '候选人' }}
        </el-tag>
      </div>
      <el-button type="danger" link @click="$emit('logout')" class="logout-btn">
        <el-icon><SwitchButton /></el-icon>
        <span class="ml-4">退出</span>
      </el-button>
    </div>
  </header>
</template>

<style scoped>
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-radius: 18px;
  margin-bottom: 16px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-box {
  background: var(--primary);
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.2);
}

.brand-text {
  display: flex;
  flex-direction: column;
}

.main-title {
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.2;
}

.tagline {
  font-size: 0.75rem;
  color: var(--text-muted);
  font-weight: 500;
}

.user-action {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.welcome {
  color: var(--text-muted);
  font-size: 0.9rem;
}

.username {
  font-weight: 600;
  color: var(--text-main);
}

.role-tag {
  border-radius: 6px;
  font-weight: 600;
}

.logout-btn {
  font-weight: 700;
  display: flex;
  align-items: center;
}

.ml-4 { margin-left: 4px; }

@media (max-width: 640px) {
  .tagline, .welcome {
    display: none;
  }
}
</style>
