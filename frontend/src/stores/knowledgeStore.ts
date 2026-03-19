import { create } from 'zustand'

import type {
  KnowledgeMapResponse,
  KnowledgeNodeDetailResponse,
  MessageResponse,
} from '@/lib/api-types'
import { requestJsonWithAuth } from '@/lib/api-client'
import { queryClient } from '@/lib/query-client'
import {
  knowledgeMapQueryKey,
  knowledgeMapQueryOptions,
  reviewQueueQueryKey,
  reviewQueueQueryOptions,
} from '@/lib/query-options'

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
  deleteNode: (nodeId: string) => Promise<string>
  setSelectedNode: (nodeId: string | null) => void
  clearSelectedNodeDetail: () => void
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

function toPreviewMetadata(metadata: Record<string, unknown>) {
  const preview: Record<string, unknown> = {}

  for (const [key, value] of Object.entries(metadata)) {
    if (key === 'summary') {
      continue
    }

    if (typeof value === 'string') {
      preview[key] = value.length <= 180 ? value : `${value.slice(0, 177).trimEnd()}...`
      continue
    }

    preview[key] = value
  }

  return preview
}

function toNodeDetail(payload: KnowledgeNodeDetailResponse): KnowledgeNodeDetail {
  return {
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
    metadata: toPreviewMetadata(payload.metadata),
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
      const payload = await queryClient.fetchQuery(knowledgeMapQueryOptions())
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
        error: error instanceof Error ? error.message : '加载知识图谱失败。',
      })
    }
  },

  fetchReviewQueue: async () => {
    try {
      const payload = await queryClient.fetchQuery(reviewQueueQueryOptions())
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
        error: error instanceof Error ? error.message : '加载复习队列失败。',
      })
    }
  },

  fetchNodeDetail: async (nodeId) => {
    set({ selectedNodeId: nodeId })

    try {
      const payload = await requestJsonWithAuth<KnowledgeNodeDetailResponse>(
        `/api/knowledge/nodes/${nodeId}`,
      )

      set((state) => {
        if (state.selectedNodeId !== nodeId) {
          return state
        }

        return {
          selectedNodeDetail: toNodeDetail(payload),
          error: null,
        }
      })
    } catch (error) {
      set({
        selectedNodeDetail: null,
        error: error instanceof Error ? error.message : '加载节点详情失败。',
      })
    }
  },

  deleteNode: async (nodeId) => {
    try {
      const payload = await requestJsonWithAuth<MessageResponse>(`/api/knowledge/nodes/${nodeId}`, {
        method: 'DELETE',
      })

      await Promise.allSettled([
        queryClient.invalidateQueries({ queryKey: knowledgeMapQueryKey }),
        queryClient.invalidateQueries({ queryKey: reviewQueueQueryKey }),
      ])

      const { fetchMap, fetchReviewQueue } = useKnowledgeStore.getState()
      await Promise.allSettled([fetchMap(), fetchReviewQueue()])

      set((state) => ({
        selectedNodeId:
          state.selectedNodeId === nodeId ? null : state.selectedNodeId,
        selectedNodeDetail:
          state.selectedNodeDetail?.node.id === nodeId ? null : state.selectedNodeDetail,
        error: null,
      }))

      return payload.message
    } catch (error) {
      const message = error instanceof Error ? error.message : '删除知识节点失败。'
      set({ error: message })
      throw new Error(message)
    }
  },

  setSelectedNode: (nodeId) => set({ selectedNodeId: nodeId }),

  clearSelectedNodeDetail: () =>
    set({
      selectedNodeId: null,
      selectedNodeDetail: null,
    }),

  clearError: () => set({ error: null }),
}))
