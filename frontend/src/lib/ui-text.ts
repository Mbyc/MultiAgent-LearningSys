import type { ResearchStatus, Speaker } from '@/lib/api-types'

export type SocketState = 'idle' | 'connecting' | 'open' | 'closed'
export type KnowledgeLevel = 'core' | 'foundation' | 'application'
export type GraphLayoutMode = 'auto' | 'backend' | 'dagre' | 'elk'

const researchStatusLabels: Record<ResearchStatus, string> = {
  pending: '排队中',
  running: '进行中',
  completed: '已完成',
  failed: '失败',
}

const socketStateLabels: Record<SocketState, string> = {
  idle: '未连接',
  connecting: '连接中',
  open: '已连接',
  closed: '已断开',
}

const knowledgeLevelLabels: Record<KnowledgeLevel, string> = {
  core: '核心',
  foundation: '基础',
  application: '应用',
}

const speakerLabels: Record<Speaker, string> = {
  user: '我',
  student_agent: '小学生代理',
  teacher_agent: '导师代理',
}

const layoutModeLabels: Record<GraphLayoutMode, string> = {
  auto: '自动',
  backend: '后端',
  dagre: 'Dagre',
  elk: 'ELK',
}

const reviewStatusLabels: Record<string, string> = {
  pending: '待处理',
  notified: '已提醒',
  completed: '已完成',
  skipped: '已跳过',
  failed: '失败',
  queued: '排队中',
  running: '进行中',
}

const researchNodeLabels: Record<string, string> = {
  queued: '排队中',
  check_cold_start: '检查冷启动',
  cold_start_notify: '冷启动提示',
  generate_plan: '生成研究计划',
  map_researchers: '拆分研究节点',
  final_synthesize: '最终整合',
  store_to_vector_db: '写入向量库',
  wait_index_ready: '等待索引就绪',
  notify_complete: '完成通知',
}

export function formatResearchStatus(status: ResearchStatus | string) {
  return researchStatusLabels[status as ResearchStatus] ?? status
}

export function formatSocketState(state: SocketState) {
  return socketStateLabels[state]
}

export function formatKnowledgeLevel(level: KnowledgeLevel | string) {
  return knowledgeLevelLabels[level as KnowledgeLevel] ?? level
}

export function formatSpeakerLabel(speaker: Speaker) {
  return speakerLabels[speaker]
}

export function formatLayoutMode(mode: GraphLayoutMode | string) {
  return layoutModeLabels[mode as GraphLayoutMode] ?? mode
}

export function formatReviewStatus(status: string) {
  return reviewStatusLabels[status] ?? status
}

export function formatResearchNodeLabel(node: string | null | undefined) {
  if (!node) {
    return '等待中'
  }

  return researchNodeLabels[node] ?? node
}
