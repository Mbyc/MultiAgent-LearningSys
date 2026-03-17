import { create } from 'zustand'

import { requestJsonWithAuth } from '@/lib/api-client'

export interface KnowledgeNode {
  id: string
  title: string
  level: 'core' | 'foundation' | 'application'
  mastery: number
  needsReview: boolean
  position: { x: number; y: number }
  parentId: string | null
}

export interface KnowledgeEdge {
  id: string
  source: string
  target: string
  edgeType: 'dependency' | 'prerequisite'
}

export interface BKTState {
  knowledgeNodeId: string
  pLt: number
  pL0: number
  pT: number
  pG: number
  pS: number
  interactionCount: number
  lastInteraction: string | null
  needsReview: boolean
}

export interface KnowledgeNodeDetail {
  node: KnowledgeNode
  bktState: BKTState | null
  summary: string | null
  metadata: Record<string, unknown>
}

export interface ReviewQueueItem {
  id: string
  knowledgeNodeId: string
  title: string
  scheduledAt: string
  status: string
}

interface KnowledgeMapResponse {
  nodes: Array<{
    id: string
    title: string
    level: KnowledgeNode['level']
    mastery: number
    needs_review: boolean
    position: { x: number; y: number }
    parent_id?: string | null
  }>
  edges: Array<{
    id: string
    source: string
    target: string
    edge_type: KnowledgeEdge['edgeType']
  }>
}

interface KnowledgeNodeDetailResponse {
  node: KnowledgeMapResponse['nodes'][number]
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

interface ReviewQueueResponse {
  items: Array<{
    id: string
    knowledge_node_id: string
    title: string
    scheduled_at: string
    status: string
  }>
}

interface KnowledgeState {
  nodes: KnowledgeNode[]
  edges: KnowledgeEdge[]
  reviewQueue: ReviewQueueItem[]
  selectedNodeId: string | null
  selectedNodeDetail: KnowledgeNodeDetail | null
  error: string | null
  fetchMap: () => Promise<void>
  fetchReviewQueue: () => Promise<void>
  fetchNodeDetail: (nodeId: string) => Promise<void>
  setSelectedNode: (nodeId: string | null) => void
  clearError: () => void
}

function toNode(node: KnowledgeMapResponse['nodes'][number]): KnowledgeNode {
  return {
    id: node.id,
    title: node.title,
    level: node.level,
    mastery: node.mastery,
    needsReview: node.needs_review,
    position: node.position,
    parentId: node.parent_id ?? null,
  }
}

export const useKnowledgeStore = create<KnowledgeState>()((set) => ({
  nodes: [],
  edges: [],
  reviewQueue: [],
  selectedNodeId: null,
  selectedNodeDetail: null,
  error: null,

  fetchMap: async () => {
    try {
      const payload = await requestJsonWithAuth<KnowledgeMapResponse>('/api/knowledge/map')
      set({
        nodes: payload.nodes.map(toNode),
        edges: payload.edges.map((edge) => ({
          id: edge.id,
          source: edge.source,
          target: edge.target,
          edgeType: edge.edge_type,
        })),
        error: null,
      })
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : 'Failed to load knowledge map.',
      })
    }
  },

  fetchReviewQueue: async () => {
    try {
      const payload = await requestJsonWithAuth<ReviewQueueResponse>('/api/knowledge/review-queue')
      set({
        reviewQueue: payload.items.map((item) => ({
          id: item.id,
          knowledgeNodeId: item.knowledge_node_id,
          title: item.title,
          scheduledAt: item.scheduled_at,
          status: item.status,
        })),
        error: null,
      })
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : 'Failed to load review queue.',
      })
    }
  },

  fetchNodeDetail: async (nodeId) => {
    set({ selectedNodeId: nodeId })

    try {
      const payload = await requestJsonWithAuth<KnowledgeNodeDetailResponse>(
        `/api/knowledge/nodes/${nodeId}`,
      )

      set({
        selectedNodeDetail: {
          node: toNode(payload.node),
          bktState: payload.bkt_state
            ? {
                knowledgeNodeId: payload.bkt_state.knowledge_node_id,
                pLt: payload.bkt_state.p_lt,
                pL0: payload.bkt_state.p_l0,
                pT: payload.bkt_state.p_t,
                pG: payload.bkt_state.p_g,
                pS: payload.bkt_state.p_s,
                interactionCount: payload.bkt_state.interaction_count,
                lastInteraction: payload.bkt_state.last_interaction,
                needsReview: payload.bkt_state.needs_review,
              }
            : null,
          summary: payload.summary,
          metadata: payload.metadata,
        },
        error: null,
      })
    } catch (error) {
      set({
        selectedNodeDetail: null,
        error: error instanceof Error ? error.message : 'Failed to load node details.',
      })
    }
  },

  setSelectedNode: (nodeId) => set({ selectedNodeId: nodeId }),

  clearError: () => set({ error: null }),
}))
