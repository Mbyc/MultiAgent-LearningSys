export type ResearchStatus = 'pending' | 'running' | 'completed' | 'failed'
export type Speaker = 'user' | 'student_agent' | 'teacher_agent'

export interface StartResearchResponse {
  session_id: string
  thread_id: string
  is_cold_start: boolean
  message: string
}

export interface ResearchStatusResponse {
  session_id: string
  status: ResearchStatus
  progress_pct: number
  current_node: string | null
  thread_id: string | null
}

export interface ResearchReportResponse {
  session_id: string
  topic: string
  final_report: string
  completed_at: string | null
}

export interface ResearchProgressEvent {
  session_id?: string
  thread_id?: string | null
  status?: ResearchStatus
  progress_pct?: number
  current_node?: string | null
  message?: string
}

export interface StartFeynmanResponse {
  thread_id: string
  topic: string
  knowledge_node_id: string
  opening_speaker: Speaker
  opening_message: string
  dialog_depth: number
}

export interface FeynmanMessageResponse {
  speaker: Speaker
  content: string
  dialog_depth: number
}

export interface EndFeynmanResponse {
  thread_id: string
  summary_id: string | null
  message: string
}

export interface FeynmanReplyEvent {
  kind: 'feynman_reply'
  thread_id: string
  speaker: Speaker
  content: string
  dialog_depth: number
}

export interface TestLlmConnectionResponse {
  success: boolean
  model: string
  resolved_api_base: string
  message: string
}

export interface KnowledgeMapNodeDto {
  id: string
  title: string
  level: 'core' | 'foundation' | 'application'
  mastery: number
  needs_review: boolean
  position: { x: number; y: number }
  parent_id?: string | null
}

export interface KnowledgeEdgeDto {
  id: string
  source: string
  target: string
  edge_type: 'dependency' | 'prerequisite'
}

export interface KnowledgeMapResponse {
  nodes: KnowledgeMapNodeDto[]
  edges: KnowledgeEdgeDto[]
}

export interface KnowledgeNodeDetailResponse {
  node: KnowledgeMapNodeDto
  bkt_state: {
    knowledge_node_id: string
    p_lt: number
    p_l0: number
    p_t: number
    p_g: number
    p_s: number
    interaction_count: number
    last_interaction: string | null
    needs_review: boolean
  } | null
  summary: string | null
  metadata: Record<string, unknown>
}

export interface KnowledgeNodeFullDetailResponse extends KnowledgeNodeDetailResponse {}

export interface ReviewQueueResponse {
  items: Array<{
    id: string
    knowledge_node_id: string
    title: string
    scheduled_at: string
    status: string
  }>
}

export interface MessageResponse {
  message: string
}
