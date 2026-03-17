/**
 * 知识导图状态管理（Zustand）
 *
 * 完整实现见 Phase 5 (T5.3)
 */

import { create } from 'zustand'
import { api } from '@/lib/api-client'

export interface KnowledgeNode {
  id: string
  title: string
  level: 'core' | 'foundation' | 'application'
  mastery: number        // P(L_t)，0.0~1.0
  needsReview: boolean
  position: { x: number; y: number }
  parentId?: string
}

export interface KnowledgeEdge {
  id: string
  source: string
  target: string
  edgeType: 'dependency' | 'prerequisite'
}

interface KnowledgeState {
  nodes: KnowledgeNode[]
  edges: KnowledgeEdge[]
  selectedNodeId: string | null
  fetchMap: () => Promise<void>
  updateBKT: (nodeId: string, mastery: number) => void
  setSelectedNode: (nodeId: string | null) => void
}

export const useKnowledgeStore = create<KnowledgeState>()((set) => ({
  nodes: [],
  edges: [],
  selectedNodeId: null,

  fetchMap: async () => {
    const response = await api.get('/api/knowledge/map')
    if (!response.ok) return
    const data = await response.json() as {
      nodes: Array<{
        id: string
        title: string
        level: string
        mastery: number
        needs_review: boolean
        position: { x: number; y: number }
        parent_id?: string
      }>
      edges: Array<{
        id: string
        source: string
        target: string
        edge_type: string
      }>
    }
    set({
      nodes: data.nodes.map((n) => ({
        id: n.id,
        title: n.title,
        level: n.level as KnowledgeNode['level'],
        mastery: n.mastery,
        needsReview: n.needs_review,
        position: n.position,
        parentId: n.parent_id,
      })),
      edges: data.edges.map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
        edgeType: e.edge_type as KnowledgeEdge['edgeType'],
      })),
    })
  },

  updateBKT: (nodeId, mastery) =>
    set((state) => ({
      nodes: state.nodes.map((n) =>
        n.id === nodeId ? { ...n, mastery, needsReview: mastery < 0.75 } : n,
      ),
    })),

  setSelectedNode: (nodeId) => set({ selectedNodeId: nodeId }),
}))
