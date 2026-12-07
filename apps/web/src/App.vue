<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Activity, ArrowUp, Bot, ChevronDown, CircleHelp, Database, FileText, FolderKanban, LayoutDashboard, LogOut, MessageSquarePlus, Paperclip, Plus, Search, Settings2, ShieldCheck, Sparkles } from 'lucide-vue-next'

type User = { id: string; email: string; display_name: string; is_admin: boolean }
type Project = { id: string; name: string; description: string; archived: boolean; created_at: string; updated_at: string }
type Conversation = { id: string; project_id: string; title: string; created_at: string; updated_at: string }
type Message = { id: string; conversation_id: string; role: string; content: string; status: string; created_at: string }
type Artifact = { id: string; task_id: string; name: string; relative_path: string; mime_type: string; size: number; version_number: number; updated_at: string }
type AgentTask = { id: string; project_id: string; conversation_id: string | null; title: string; prompt: string; status: string; result: string; error: string; created_at: string; started_at: string | null; finished_at: string | null }
type ModelConfig = { id: string; name: string; provider: string; api_base_url: string; model_id: string; model_type: string; enabled: boolean; is_default: boolean; created_at: string }

const API = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
const token = ref(localStorage.getItem('eaiw_access_token') || '')
const user = ref<User | null>(null)
const authMode = ref<'login' | 'bootstrap'>('login')
const authBusy = ref(false)
const authError = ref('')
const authForm = ref({ email: '', password: '', bootstrap_key: '', organization_name: '', display_name: '' })
const projects = ref<Project[]>([])
const conversations = ref<Conversation[]>([])
const messages = ref<Message[]>([])
const agentTasks = ref<AgentTask[]>([])
const taskArtifacts = ref<Record<string, Artifact[]>>({})
let taskPollTimer: ReturnType<typeof setInterval> | null = null
const activeProjectId = ref('')
const activeConversationId = ref('')
const prompt = ref('')
const busy = ref(false)
const pageError = ref('')
const showModelSettings = ref(false)
const modelConfigs = ref<ModelConfig[]>([])
const modelForm = ref({ name: '', provider: 'OpenAI-compatible', api_base_url: 'https://api.openai.com/v1', model_id: '', model_type: 'chat', api_key: '', enabled: true, is_default: false })
const modelBusy = ref(false)
const modelNotice = ref('')
const activeProject = computed(() => projects.value.find(p => p.id === activeProjectId.value) ?? null)
const activeConversation = computed(() => conversations.value.find(c => c.id === activeConversationId.value) ?? null)

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Content-Type', 'application/json')
  if (token.value) headers.set('Authorization', `Bearer ${token.value}`)
  const response = await fetch(`${API}${path}`, { ...init, headers })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(body.detail || `请求失败（${response.status}）`)
  return body as T
}

async function authenticate() {
  authBusy.value = true
  authError.value = ''
  try {
    const path = authMode.value === 'bootstrap' ? '/api/v1/auth/bootstrap' : '/api/v1/auth/login'
    const payload = authMode.value === 'bootstrap'
      ? { ...authForm.value }
      : { email: authForm.value.email, password: authForm.value.password }
    const result = await request<{ access_token: string; user: User }>(path, { method: 'POST', body: JSON.stringify(payload) })
    token.value = result.access_token
    localStorage.setItem('eaiw_access_token', token.value)
    user.value = result.user
    try {
      await loadProjects()
    } catch (error) {
      pageError.value = error instanceof Error ? error.message : '项目加载失败'
    }
  } catch (error) {
    authError.value = error instanceof Error ? error.message : '登录失败'
  } finally {
    authBusy.value = false
  }
}

async function openModelSettings() {
  showModelSettings.value = true
  modelNotice.value = ''
  try { modelConfigs.value = await request<ModelConfig[]>('/api/v1/admin/models') }
  catch (error) { modelNotice.value = error instanceof Error ? error.message : '无法加载模型配置' }
}

async function saveModel() {
  modelBusy.value = true
  modelNotice.value = ''
  try {
    await request<ModelConfig>('/api/v1/admin/models', { method: 'POST', body: JSON.stringify(modelForm.value) })
    modelForm.value = { ...modelForm.value, name: '', model_id: '', api_key: '', is_default: false }
    modelConfigs.value = await request<ModelConfig[]>('/api/v1/admin/models')
    modelNotice.value = '模型配置已保存，密钥已加密存储。'
  } catch (error) { modelNotice.value = error instanceof Error ? error.message : '保存失败' }
  finally { modelBusy.value = false }
}

async function testModel(id: string) {
  modelNotice.value = '正在测试模型连接…'
  try {
    const result = await request<{ success: boolean; message?: string; response_preview?: string }>(`/api/v1/admin/models/${id}/test`, { method: 'POST' })
    modelNotice.value = result.success ? `连接成功：${result.response_preview || '模型已响应'}` : (result.message || '模型连接失败')
  } catch (error) { modelNotice.value = error instanceof Error ? error.message : '测试失败' }
}

async function deleteModel(id: string) {
  if (!window.confirm('确定删除该模型配置吗？')) return
  try {
    await request<void>(`/api/v1/admin/models/${id}`, { method: 'DELETE' })
    modelConfigs.value = await request<ModelConfig[]>('/api/v1/admin/models')
    modelNotice.value = '模型配置已删除。'
  } catch (error) { modelNotice.value = error instanceof Error ? error.message : '删除失败' }
}

function logout() {
  token.value = ''
  user.value = null
  projects.value = []
  conversations.value = []
  messages.value = []
  localStorage.removeItem('eaiw_access_token')
}

async function loadProjects() {
  projects.value = await request<Project[]>('/api/v1/projects')
  if (!projects.value.some(p => p.id === activeProjectId.value)) {
    activeProjectId.value = projects.value[0]?.id || ''
  }
  if (activeProjectId.value) await loadConversations()
}

async function loadConversations() {
  if (!activeProjectId.value) return
  conversations.value = await request<Conversation[]>(`/api/v1/projects/${activeProjectId.value}/conversations`)
  if (!conversations.value.some(c => c.id === activeConversationId.value)) {
    activeConversationId.value = conversations.value[0]?.id || ''
  }
  if (activeConversationId.value) await loadMessages()
  else messages.value = []
  await loadAgentTasks()
}

async function loadAgentTasks() {
  if (!activeProjectId.value) { agentTasks.value = []; taskArtifacts.value = {}; return }
  agentTasks.value = await request<AgentTask[]>('/api/v1/projects/' + activeProjectId.value + '/tasks')
  await Promise.all(agentTasks.value.filter(task => task.status === 'completed').map(task => loadTaskArtifacts(task.id)))
}

async function loadTaskArtifacts(id: string) {
  try { taskArtifacts.value[id] = await request<Artifact[]>(`/api/v1/tasks/${id}/artifacts`) }
  catch (error) { pageError.value = error instanceof Error ? error.message : '产物加载失败' }
}

async function downloadArtifact(item: Artifact) {
  try {
    const response = await fetch(`${API}/api/v1/artifacts/${item.id}/download`, {
      headers: token.value ? { Authorization: `Bearer ${token.value}` } : {}
    })
    if (!response.ok) throw new Error('下载失败')
    const url = URL.createObjectURL(await response.blob())
    const link = document.createElement('a')
    link.href = url
    link.download = item.name
    link.click()
    URL.revokeObjectURL(url)
  } catch (error) { pageError.value = error instanceof Error ? error.message : '下载失败' }
}

async function refreshAgentTask(id: string) {
  try {
    const task = await request<AgentTask>('/api/v1/tasks/' + id)
    const index = agentTasks.value.findIndex(item => item.id === id)
    if (index >= 0) agentTasks.value[index] = task
  } catch { /* transient polling failures do not erase task history */ }
}

async function pollAgentTasks() {
  const running = agentTasks.value.filter(task => ['queued', 'running', 'paused'].includes(task.status))
  await Promise.all(running.map(task => refreshAgentTask(task.id)))
}

async function loadMessages() {
  if (!activeConversationId.value) return
  messages.value = await request<Message[]>(`/api/v1/conversations/${activeConversationId.value}/messages`)
}

async function selectProject(id: string) {
  activeProjectId.value = id
  activeConversationId.value = ''
  pageError.value = ''
  try { await loadConversations() } catch (error) { pageError.value = error instanceof Error ? error.message : '加载会话失败' }
}

async function createProject() {
  const name = window.prompt('请输入项目名称')
  if (!name?.trim()) return
  try {
    const project = await request<Project>('/api/v1/projects', { method: 'POST', body: JSON.stringify({ name: name.trim(), description: '' }) })
    projects.value.unshift(project)
    await selectProject(project.id)
  } catch (error) { pageError.value = error instanceof Error ? error.message : '创建项目失败' }
}

async function newConversation() {
  if (!activeProjectId.value) return
  try {
    const conversation = await request<Conversation>(`/api/v1/projects/${activeProjectId.value}/conversations`, {
      method: 'POST', body: JSON.stringify({ title: '新会话' })
    })
    conversations.value.unshift(conversation)
    activeConversationId.value = conversation.id
    messages.value = []
  } catch (error) { pageError.value = error instanceof Error ? error.message : '创建会话失败' }
}

function taskStatusLabel(status: string) {
  const labels: Record<string, string> = { queued: '排队中', running: '执行中', paused: '已暂停', completed: '已完成', failed: '失败' }
  return labels[status] || status
}

async function runAgentTask() {
  const taskPrompt = prompt.value.trim()
  if (!taskPrompt || busy.value || !activeProjectId.value) return
  busy.value = true
  pageError.value = ''
  try {
    if (!activeConversationId.value) await newConversation()
    const task = await request<AgentTask>('/api/v1/projects/' + activeProjectId.value + '/tasks', {
      method: 'POST',
      body: JSON.stringify({ title: taskPrompt.slice(0, 80), prompt: taskPrompt, conversation_id: activeConversationId.value || null })
    })
    agentTasks.value.unshift(task)
    prompt.value = ''
    if (task.status === 'failed') pageError.value = task.error || 'Agent 任务启动失败'
  } catch (error) { pageError.value = error instanceof Error ? error.message : 'Agent 任务创建失败' }
  finally { busy.value = false }
}

async function sendMessage() {
  const content = prompt.value.trim()
  if (!content || busy.value || !activeProjectId.value) return
  busy.value = true
  pageError.value = ''
  try {
    if (!activeConversationId.value) await newConversation()
    if (!activeConversationId.value) throw new Error('无法创建会话')
    const turn = await request<{ user_message: Message; assistant_message: Message | null; warning: string | null; model: string | null }>(`/api/v1/conversations/${activeConversationId.value}/chat`, {
      method: 'POST', body: JSON.stringify({ content })
    })
    messages.value.push(turn.user_message)
    if (turn.assistant_message) messages.value.push(turn.assistant_message)
    pageError.value = turn.warning || ''
    prompt.value = ''
  } catch (error) { pageError.value = error instanceof Error ? error.message : '消息保存失败' }
  finally { busy.value = false }
}

onMounted(async () => {
  taskPollTimer = setInterval(() => { if (token.value) void pollAgentTasks() }, 4000)
  if (!token.value) return
  try {
    user.value = await request<User>('/api/v1/auth/me')
    await loadProjects()
  } catch {
    logout()
  }
})
onUnmounted(() => { if (taskPollTimer) clearInterval(taskPollTimer) })
</script>

<template>
  <div v-if="!token" class="auth-page">
    <div class="auth-brand"><div class="brand-mark"><Sparkles :size="20" /></div><div><strong>智序 AI</strong><span>企业智能工作空间</span></div></div>
    <div class="auth-card">
      <div class="auth-icon"><ShieldCheck :size="23" /></div>
      <div class="auth-eyebrow">ENTERPRISE AI WORKSPACE</div>
      <h1>{{ authMode === 'login' ? '欢迎回来' : '初始化企业工作区' }}</h1>
      <p>{{ authMode === 'login' ? '登录后继续你的项目与 AI 工作。' : '首次部署时创建企业和首位管理员账号。' }}</p>
      <form @submit.prevent="authenticate">
        <template v-if="authMode === 'bootstrap'">
          <label>企业 / 工作区名称</label><input v-model="authForm.organization_name" required minlength="2" placeholder="例如：某某科技有限公司" />
          <label>管理员姓名</label><input v-model="authForm.display_name" required placeholder="请输入姓名" />
          <label>一次性初始化密钥</label><input v-model="authForm.bootstrap_key" required type="password" placeholder="从首次启动脚本输出中获取" />
        </template>
        <label>管理员邮箱</label><input v-model="authForm.email" required type="email" autocomplete="username" placeholder="name@company.com" />
        <label>密码</label><input v-model="authForm.password" required type="password" :minlength="authMode === 'bootstrap' ? 12 : 1" autocomplete="current-password" placeholder="请输入密码" />
        <div v-if="authError" class="auth-error">{{ authError }}</div>
        <button class="auth-submit" :disabled="authBusy"><span>{{ authBusy ? '正在验证…' : authMode === 'login' ? '登录工作空间' : '创建企业管理员' }}</span><ArrowUp :size="17" /></button>
      </form>
      <button class="auth-switch" @click="authMode = authMode === 'login' ? 'bootstrap' : 'login'; authError = ''">{{ authMode === 'login' ? '首次部署？初始化企业管理员' : '已有账号？返回登录' }}</button>
      <div class="auth-foot"><ShieldCheck :size="14" />企业数据访问受身份与权限策略保护</div>
    </div>
  </div>

  <div v-else class="shell">
    <aside class="sidebar">
      <div class="brand"><div class="brand-mark"><Sparkles :size="19" /></div><div><strong>智序 AI</strong><span>企业智能工作空间</span></div></div>
      <div class="workspace-switch"><div class="workspace-avatar">企</div><div class="workspace-copy"><b>企业工作区</b><small>持续上下文 Agent</small></div><ChevronDown :size="15" /></div>
      <div class="nav-label">工作空间</div>
      <button class="nav-item selected"><LayoutDashboard :size="17" />工作台</button>
      <button class="nav-item"><FolderKanban :size="17" />全部项目</button>
      <button class="nav-item"><Activity :size="17" />任务运行</button>
      <div class="project-heading"><span>我的项目</span><button aria-label="新建项目" @click="createProject"><Plus :size="16" /></button></div>
      <div class="project-list">
        <button v-for="project in projects" :key="project.id" class="project-item" :class="{ active: activeProjectId === project.id }" @click="selectProject(project.id)">
          <span class="project-dot"></span><span class="project-text"><b>{{ project.name }}</b><small>{{ project.description || '尚未添加项目说明' }}</small></span>
        </button>
        <div v-if="!projects.length" class="empty-project">还没有项目，点击上方 + 创建</div>
      </div>
      <div class="sidebar-bottom">
        <button class="nav-item"><Database :size="17" />数据源（开发中）</button>
        <button class="nav-item"><ShieldCheck :size="17" />安全与权限</button>
        <button v-if="user?.is_admin" class="nav-item" @click="openModelSettings"><Settings2 :size="17" />模型与设置</button>
        <div class="user-card"><div class="user-avatar">{{ user?.display_name?.slice(0,1) || '管' }}</div><div><b>{{ user?.display_name }}</b><small>{{ user?.is_admin ? '企业管理员' : '企业成员' }}</small></div><button class="logout-button" title="退出登录" @click="logout"><LogOut :size="15" /></button></div>
      </div>
    </aside>

    <main class="main">
      <header class="topbar"><div class="breadcrumbs"><span>工作台</span><span class="slash">/</span><b>{{ activeProject?.name || '项目' }}</b></div><div class="top-actions"><button class="icon-button"><Search :size="17" /></button><button class="help-button"><CircleHelp :size="16" />帮助中心</button><div class="top-avatar">{{ user?.display_name?.slice(0,1) || '管' }}</div></div></header>
      <section class="content">
        <div class="welcome-row"><div><div class="eyebrow"><span class="pulse"></span> YOUR AI WORKSPACE</div><h1>让工作，从想法开始。</h1><p>在一个持续协作的空间里，分析数据、探索问题、创建内容，让 AI 帮你把事情真正做完。</p></div><div class="welcome-art"><div class="art-orbit orbit-one"></div><div class="art-orbit orbit-two"></div><div class="art-core"><Sparkles :size="28" /></div><span class="art-node node-one"><Database :size="15" /></span><span class="art-node node-two"><FileText :size="15" /></span></div></div>
        <div v-if="pageError" class="page-error">{{ pageError }}</div>
        <div v-if="!activeProject" class="workbench empty-workbench"><div class="chat-symbol"><FolderKanban :size="27" /></div><h2>创建你的第一个项目</h2><p>项目将保存后续对话、任务、文件和产物。</p><button class="primary-action" @click="createProject"><Plus :size="16" />新建项目</button></div>
        <div v-else class="workbench">
          <div class="workbench-head"><div class="project-icon"><FolderKanban :size="18" /></div><div class="project-meta"><b>{{ activeProject.name }}</b><span>{{ activeProject.description || '项目会话与工作记录保存在企业工作区' }}</span></div><button class="subtle-button" @click="newConversation"><MessageSquarePlus :size="14" />新建会话</button></div>
          <div class="message-list" v-if="messages.length">
            <div v-for="message in messages" :key="message.id" class="message-row" :class="message.role"><div class="message-avatar">{{ message.role === 'user' ? user?.display_name?.slice(0,1) : 'AI' }}</div><div class="message-body"><div class="message-role">{{ message.role === 'user' ? '我' : 'AI 助手' }}</div><div class="message-content">{{ message.content }}</div><div class="message-meta">{{ new Date(message.created_at).toLocaleString() }} · {{ message.status === 'received' ? '已保存' : message.status }}</div></div></div>
          </div>
          <div v-else class="chat-empty"><div class="chat-symbol"><Bot :size="27" /></div><h2>今天想完成什么任务？</h2><p>先把目标告诉我。配置默认对话模型后即可进行多轮 AI 对话；Agent 工具执行能力正在接入。</p></div>
          <div class="composer"><div class="composer-tools"><span class="context-pill"><FolderKanban :size="13" />{{ activeProject.name }}</span><span class="composer-hint">消息会保存到当前项目会话</span></div><textarea v-model="prompt" rows="2" placeholder="描述你想完成的工作……" @keydown.ctrl.enter.prevent="sendMessage" /><div class="composer-footer"><div class="attach-actions"><button disabled title="下一阶段接入"><Paperclip :size="16" />添加文件</button><button disabled title="下一阶段接入"><Database :size="16" />关联数据源</button></div><div class="composer-submit-actions"><button class="run-task-button" :disabled="!prompt.trim() || busy" @click="runAgentTask"><Bot :size="15" /><span>执行任务</span></button><button class="send-button" :disabled="!prompt.trim() || busy" @click="sendMessage"><span>{{ busy ? '处理中' : '发送消息' }}</span><ArrowUp :size="16" /></button></div></div></div>
        </div>
        <div v-if="agentTasks.length" class="task-panel"><div class="section-heading"><div><h3>Agent 任务</h3><span>任务在独立工作目录中执行，状态自动更新</span></div><button class="subtle-button" @click="pollAgentTasks">刷新状态</button></div><div v-for="task in agentTasks" :key="task.id" class="task-card"><div class="task-status" :class="task.status"><span></span>{{ taskStatusLabel(task.status) }}</div><div class="task-card-main"><b>{{ task.title }}</b><small>{{ new Date(task.created_at).toLocaleString() }}</small><p v-if="task.error" class="task-error">{{ task.error }}</p><p v-else-if="task.result" class="task-result">{{ task.result }}</p><p v-else class="task-prompt">{{ task.prompt }}</p></div><div v-if="taskArtifacts[task.id]?.length" class="artifact-list"><div class="artifact-heading"><FileText :size="13" />生成的文件（{{ taskArtifacts[task.id].length }}）</div><div v-for="artifact in taskArtifacts[task.id]" :key="artifact.id" class="artifact-item"><div><b>{{ artifact.name }}</b><small>{{ artifact.relative_path }} · {{ (artifact.size / 1024).toFixed(1) }} KB · V{{ artifact.version_number }}</small></div><button @click="downloadArtifact(artifact)">下载</button></div></div><button class="task-refresh" @click="refreshAgentTask(task.id)">刷新</button></div></div>
        <div class="section-heading"><div><h3>项目会话</h3><span>当前项目的历史会话</span></div></div>
        <div class="conversation-list"><button v-for="conversation in conversations" :key="conversation.id" :class="{ active: activeConversationId === conversation.id }" @click="activeConversationId = conversation.id; loadMessages()"><MessageSquarePlus :size="15" /><span>{{ conversation.title }}</span><small>{{ new Date(conversation.updated_at).toLocaleDateString() }}</small></button><div v-if="!conversations.length" class="conversation-empty">发送第一条消息后会自动创建会话</div></div>
        <div class="notice"><ShieldCheck :size="16" /><span>账号认证与项目数据隔离已启用</span><i>Agent 沙箱任务已接入；数据源授权、产物版本和细粒度权限仍在开发</i></div>
      </section>
    </main>
  </div>
</template>
