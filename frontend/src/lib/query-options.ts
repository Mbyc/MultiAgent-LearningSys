import { queryOptions } from '@tanstack/react-query'

import { requestJsonWithAuth } from '@/lib/api-client'
import type {
  KnowledgeMapResponse,
  KnowledgeNodeDetailResponse,
  ResearchReportResponse,
  ResearchStatusResponse,
  ReviewQueueResponse,
} from '@/lib/api-types'

export const researchStatusQueryKey = (sessionId: string) =>
  ['research', 'status', sessionId] as const

export const researchReportQueryKey = (sessionId: string) =>
  ['research', 'report', sessionId] as const

export const knowledgeMapQueryKey = ['knowledge', 'map'] as const
export const reviewQueueQueryKey = ['knowledge', 'review-queue'] as const
export const knowledgeNodeDetailQueryKey = (nodeId: string) =>
  ['knowledge', 'detail', nodeId] as const

export function researchStatusQueryOptions(sessionId: string) {
  return queryOptions({
    queryKey: researchStatusQueryKey(sessionId),
    queryFn: () => requestJsonWithAuth<ResearchStatusResponse>(`/api/research/${sessionId}/status`),
    meta: { persist: true },
  })
}

export function researchReportQueryOptions(sessionId: string) {
  return queryOptions({
    queryKey: researchReportQueryKey(sessionId),
    queryFn: () => requestJsonWithAuth<ResearchReportResponse>(`/api/research/${sessionId}/report`),
    meta: { persist: false },
  })
}

export function knowledgeMapQueryOptions() {
  return queryOptions({
    queryKey: knowledgeMapQueryKey,
    queryFn: () => requestJsonWithAuth<KnowledgeMapResponse>('/api/knowledge/map'),
    meta: { persist: false },
  })
}

export function reviewQueueQueryOptions() {
  return queryOptions({
    queryKey: reviewQueueQueryKey,
    queryFn: () => requestJsonWithAuth<ReviewQueueResponse>('/api/knowledge/review-queue'),
    meta: { persist: true },
  })
}

export function knowledgeNodeDetailQueryOptions(nodeId: string) {
  return queryOptions({
    queryKey: knowledgeNodeDetailQueryKey(nodeId),
    queryFn: () => requestJsonWithAuth<KnowledgeNodeDetailResponse>(`/api/knowledge/nodes/${nodeId}`),
    meta: { persist: false },
  })
}
